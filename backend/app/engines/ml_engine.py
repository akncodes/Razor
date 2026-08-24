"""
ReviveAI — ML Risk Engine
XGBoost model that predicts recovery probability and churn probability.

In MVP mode: uses a calibrated rule-based scoring function that mimics
a trained model output. Replace with a real trained model by dropping
a .pkl file at settings.ml_model_path.
"""
import os
import math
import logging
from dataclasses import dataclass

import numpy as np

try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class MLRiskResult:
    risk_score: int             # 0–100, higher = more risky
    recovery_probability: float # 0.0–1.0
    churn_probability: float    # 0.0–1.0
    revenue_at_risk: int        # paise
    features_used: list[str]
    model_version: str


def _build_feature_vector(customer: dict, payment: dict) -> dict:
    """Extract and normalise features from raw customer + payment dicts."""
    amount = payment.get("amount", 0) / 100  # convert paise → ₹

    ltv = customer.get("lifetime_value", 0) / 100
    failure_count = customer.get("payment_failure_count", 0)
    success_count = customer.get("payment_success_count", 0)
    total = failure_count + success_count
    success_rate = success_count / total if total > 0 else 0.5

    return {
        "transaction_amount": amount,
        "customer_lifetime_value": ltv,
        "payment_failure_count": failure_count,
        "payment_success_rate": success_rate,
        "days_overdue": payment.get("days_overdue", 0),
        "previous_recovery_success": customer.get("previous_recovery_success", 0),
        "customer_activity_score": customer.get("activity_score", 0.5),
        "payment_method_score": _method_score(payment.get("method")),
        "subscription_age_days": customer.get("subscription_age_days", 0),
        "average_payment_delay": customer.get("average_payment_delay", 0),
    }


def _method_score(method: str | None) -> float:
    """Higher score = more reliable payment method."""
    scores = {
        "card": 0.9,
        "netbanking": 0.8,
        "upi": 0.85,
        "wallet": 0.6,
        "emi": 0.7,
        "nach": 0.75,
    }
    return scores.get((method or "").lower(), 0.5)


def _mvp_scoring(features: dict) -> tuple[float, float]:
    """
    Calibrated heuristic scoring when no trained model is available.
    Returns (recovery_probability, churn_probability).
    """
    f = features
    # Base recovery probability from success rate
    base = f["payment_success_rate"] * 0.6

    # Amount factor — very large amounts are harder to recover
    amount_factor = 1.0 - min(f["transaction_amount"] / 500_000, 0.4)

    # LTV factor — high-LTV customers are more likely to pay
    ltv_factor = min(f["customer_lifetime_value"] / 100_000, 1.0) * 0.15

    # Recency / activity
    activity_factor = f["customer_activity_score"] * 0.1

    # Failure history penalty
    failure_penalty = min(f["payment_failure_count"] * 0.05, 0.25)

    # Previous recovery success bonus
    recovery_bonus = f["previous_recovery_success"] * 0.05

    # Method reliability
    method_factor = f["payment_method_score"] * 0.1

    recovery_prob = (
        base + ltv_factor + activity_factor + recovery_bonus + method_factor
        - failure_penalty
    ) * amount_factor

    recovery_prob = max(0.05, min(0.98, recovery_prob))

    # Churn probability is roughly inverse of recovery, with extra penalty for
    # high failure counts
    churn_prob = 1.0 - recovery_prob
    if f["payment_failure_count"] >= 3:
        churn_prob = min(churn_prob + 0.15, 0.95)

    return recovery_prob, churn_prob


_cached_model = None
_model_load_attempted = False


def _get_model():
    global _cached_model, _model_load_attempted
    if _model_load_attempted:
        return _cached_model
    _model_load_attempted = True
    if not JOBLIB_AVAILABLE:
        return None
    
    candidates = [
        settings.ml_model_path,
        os.path.join(os.path.dirname(__file__), "..", "..", "models", "recovery_model.pkl"),
        os.path.join(os.getcwd(), "models", "recovery_model.pkl"),
        os.path.join(os.getcwd(), "backend", "models", "recovery_model.pkl"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            try:
                _cached_model = joblib.load(path)
                logger.info("XGBoost recovery model loaded successfully from %s", path)
                return _cached_model
            except Exception as exc:
                logger.warning("Failed to load model from %s: %s", path, exc)
    return None


def predict(customer: dict, payment: dict) -> MLRiskResult:
    """
    Main prediction entry point.
    Tries to load a trained model; falls back to MVP heuristic scoring.
    """
    features = _build_feature_vector(customer, payment)
    model_version = "mvp-heuristic-v1"

    recovery_prob: float
    churn_prob: float

    # Load from cache or attempt load
    model = _get_model()
    if model is not None:
        try:
            feature_array = np.array([list(features.values())])
            recovery_prob = float(model.predict_proba(feature_array)[0][1])
            churn_prob = max(0.01, 1.0 - recovery_prob)
            model_version = "xgboost-v1"
        except Exception as exc:
            logger.warning("Inference with XGBoost failed, using heuristic: %s", exc)
            recovery_prob, churn_prob = _mvp_scoring(features)
    else:
        recovery_prob, churn_prob = _mvp_scoring(features)

    # Risk score (0–100, higher = more at risk)
    risk_score = int((1.0 - recovery_prob) * 100)

    # Revenue at risk = amount × churn probability
    amount_paise = payment.get("amount", 0)
    revenue_at_risk = int(amount_paise * churn_prob)

    return MLRiskResult(
        risk_score=risk_score,
        recovery_probability=round(recovery_prob, 4),
        churn_probability=round(churn_prob, 4),
        revenue_at_risk=revenue_at_risk,
        features_used=list(features.keys()),
        model_version=model_version,
    )
