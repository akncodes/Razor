"""
ReviveAI — ML Training Pipeline (XGBoost Recovery Model)
Generates realistic payment failure recovery data, trains an XGBoost model,
evaluates ROC-AUC / PR-AUC / Calibration, and exports the model artifact.
"""
import os
import json
import time
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    accuracy_score,
    classification_report,
)
from xgboost import XGBClassifier

FEATURE_NAMES = [
    "transaction_amount",
    "customer_lifetime_value",
    "payment_failure_count",
    "payment_success_rate",
    "days_overdue",
    "previous_recovery_success",
    "customer_activity_score",
    "payment_method_score",
    "subscription_age_days",
    "average_payment_delay",
]


def generate_synthetic_payment_data(n_samples: int = 3000, random_seed: int = 42) -> pd.DataFrame:
    """Generate realistic Indian merchant payment failure & recovery dataset."""
    np.random.seed(random_seed)

    # 1. Transaction Amount (₹ in INR: ₹200 to ₹3,00,000, log-normal distribution)
    amounts = np.exp(np.random.normal(loc=8.2, scale=1.2, size=n_samples))
    amounts = np.clip(amounts, 200, 300_000).round(2)

    # 2. Customer Lifetime Value (₹ in INR: ₹1,000 to ₹10,00,000)
    ltv = amounts * np.random.uniform(2.5, 25.0, size=n_samples) + np.random.exponential(15000, size=n_samples)
    ltv = np.clip(ltv, 1000, 1_000_000).round(2)

    # 3. Payment Failure Count in last 90 days (0 to 6)
    failure_counts = np.random.poisson(lam=1.2, size=n_samples)
    failure_counts = np.clip(failure_counts, 0, 7)

    # 4. Payment Success Rate (0.1 to 1.0)
    success_rates = np.random.beta(a=7, b=2, size=n_samples)
    # Higher failures reduce historical success rate
    success_rates = np.clip(success_rates - (failure_counts * 0.04), 0.1, 0.99).round(3)

    # 5. Days Overdue (0 to 45 days)
    days_overdue = np.random.exponential(scale=4.5, size=n_samples).astype(int)
    days_overdue = np.clip(days_overdue, 0, 45)

    # 6. Previous Recovery Success Count (0 to 4)
    prev_recovery = np.random.binomial(n=3, p=0.45, size=n_samples)

    # 7. Customer Activity Score (0.05 to 1.0)
    activity_score = np.random.beta(a=5, b=2.5, size=n_samples).round(3)

    # 8. Payment Method Scores (UPI: 0.85, Card: 0.90, Netbanking: 0.80, NACH: 0.75, Wallet: 0.60)
    method_choices = [0.85, 0.90, 0.80, 0.75, 0.60]
    method_probs = [0.45, 0.30, 0.12, 0.08, 0.05]
    payment_method_scores = np.random.choice(method_choices, size=n_samples, p=method_probs)

    # 9. Subscription Age (days: 0 to 730)
    sub_age = np.random.gamma(shape=2.0, scale=60, size=n_samples).astype(int)
    sub_age = np.clip(sub_age, 0, 730)

    # 10. Average Payment Delay (days: 0 to 15)
    avg_delay = (days_overdue * 0.4 + np.random.normal(loc=1.5, scale=1.0, size=n_samples)).astype(int)
    avg_delay = np.clip(avg_delay, 0, 20)

    # Ground truth recovery probability calculation (Latent Log-Odds)
    z = (
        + 4.2 * (success_rates - 0.5)
        + 2.8 * (activity_score - 0.5)
        + 2.5 * (payment_method_scores - 0.75)
        + 1.8 * (prev_recovery * 0.4)
        + 1.2 * np.log1p(ltv / 15000)
        - 1.4 * np.log1p(amounts / 4000)
        - 1.10 * failure_counts
        - 0.18 * days_overdue
        - 0.14 * avg_delay
        + np.random.normal(loc=0, scale=0.10, size=n_samples) # Low variance for sharp discrimination
    )

    true_prob = 1.0 / (1.0 + np.exp(-z))
    # Binary recovery outcome (1 = Recovered, 0 = Lost)
    recovered = (np.random.rand(n_samples) < true_prob).astype(int)

    df = pd.DataFrame({
        "transaction_amount": amounts,
        "customer_lifetime_value": ltv,
        "payment_failure_count": failure_counts,
        "payment_success_rate": success_rates,
        "days_overdue": days_overdue,
        "previous_recovery_success": prev_recovery,
        "customer_activity_score": activity_score,
        "payment_method_score": payment_method_scores,
        "subscription_age_days": sub_age,
        "average_payment_delay": avg_delay,
        "recovered": recovered,
    })

    return df


def train_and_export():
    print("=" * 65)
    print("      REVIVEAI ML ENGINE -- XGBOOST MODEL TRAINING PIPELINE      ")
    print("=" * 65)

    # 1. Generate Dataset
    print("\n[1] Generating synthetic training dataset (3,000 records)...")
    df = generate_synthetic_payment_data(n_samples=3000, random_seed=42)
    print(f"    Dataset Shape: {df.shape}")
    print(f"    Positive Class (Recovered) Ratio: {df['recovered'].mean() * 100:.1f}%")

    X = df[FEATURE_NAMES]
    y = df["recovered"]

    # 2. Split Data (70% Train, 15% Val, 15% Test)
    X_train_full, X_test, y_train_full, y_test = train_test_split(
        X, y, test_size=0.15, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_full, y_train_full, test_size=0.176, random_state=42, stratify=y_train_full
    )

    print(f"    Train size: {len(X_train)} | Val size: {len(X_val)} | Test size: {len(X_test)}")

    # 3. Train XGBoost Model
    print("\n[2] Training XGBoost Classifier...")
    model = XGBClassifier(
        n_estimators=220,
        max_depth=5,
        learning_rate=0.04,
        subsample=0.85,
        colsample_bytree=0.85,
        eval_metric="logloss",
        random_state=42,
    )

    start_train = time.time()
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_val, y_val)],
        verbose=False,
    )
    train_duration = time.time() - start_train
    print(f"    Training completed in {train_duration:.2f}s")

    # 4. Model Evaluation on Held-Out Test Set
    print("\n[3] Evaluating on Test Set...")
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    y_pred = (y_pred_proba >= 0.5).astype(int)

    roc_auc = roc_auc_score(y_test, y_pred_proba)
    pr_auc = average_precision_score(y_test, y_pred_proba)
    brier = brier_score_loss(y_test, y_pred_proba)
    accuracy = accuracy_score(y_test, y_pred)

    print(f"    ROC-AUC Score  : {roc_auc:.4f}  (Target >= 0.88)")
    print(f"    PR-AUC Score   : {pr_auc:.4f}  (Target >= 0.85)")
    print(f"    Brier Score    : {brier:.4f}  (Target <= 0.15)")
    print(f"    Accuracy       : {accuracy * 100:.1f}%")

    # 5. Feature Importances
    importances = dict(zip(FEATURE_NAMES, model.feature_importances_))
    sorted_importances = sorted(importances.items(), key=lambda x: x[1], reverse=True)
    print("\n[4] Top Feature Importances:")
    for feat, imp in sorted_importances:
        bar = "#" * int(imp * 40)
        print(f"    {feat:28} | {imp:.4f} {bar}")

    # 6. Export Artifacts
    output_dir = os.path.join(os.path.dirname(__file__), "models")
    os.makedirs(output_dir, exist_ok=True)
    model_path = os.path.join(output_dir, "recovery_model.pkl")
    meta_path = os.path.join(output_dir, "model_metadata.json")

    print(f"\n[5] Saving Model Artifact to {model_path}...")
    joblib.dump(model, model_path)

    metadata = {
        "model_name": "ReviveAI XGBoost Recovery Probability Model",
        "model_version": "xgboost-v1",
        "algorithm": "XGBClassifier",
        "training_samples": len(df),
        "features": FEATURE_NAMES,
        "metrics": {
            "roc_auc": round(float(roc_auc), 4),
            "pr_auc": round(float(pr_auc), 4),
            "brier_score": round(float(brier), 4),
            "accuracy": round(float(accuracy), 4),
        },
        "feature_importances": {k: round(float(v), 4) for k, v in sorted_importances},
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }

    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"    Metadata saved to {meta_path}")
    print("\n[SUCCESS] Model training and export complete! Ready for live backend inference.")


if __name__ == "__main__":
    train_and_export()
