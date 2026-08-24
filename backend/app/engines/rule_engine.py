"""
ReviveAI — Rule Engine
Deterministic classification and routing of payment events.
Routes simple cases directly to actions; complex cases to the ML engine.
"""
from dataclasses import dataclass
from enum import Enum

from app.db.models import EventType, RiskLevel
from app.core.config import settings


class RouteDecision(str, Enum):
    SIMPLE_AUTO = "SIMPLE_AUTO"     # Handle with rules alone
    NEEDS_ML = "NEEDS_ML"           # Escalate to ML engine
    IGNORE = "IGNORE"               # Not a revenue event


@dataclass
class RuleEngineResult:
    event_type: EventType
    route: RouteDecision
    risk_level: RiskLevel
    priority: int                   # 1 (highest) – 5 (lowest)
    reason: str
    auto_action: str | None = None  # pre-determined action for SIMPLE_AUTO


# ─────────────────────────────────────────────────────────────────────────────
# Event Classification Rules
# ─────────────────────────────────────────────────────────────────────────────

_RAZORPAY_TO_EVENT_TYPE: dict[str, EventType] = {
    "payment.failed": EventType.PAYMENT_FAILURE,
    "subscription.charged": EventType.SUBSCRIPTION_FAILURE,   # actually a failure event
    "subscription.halted": EventType.SUBSCRIPTION_FAILURE,
    "invoice.expired": EventType.INVOICE_OVERDUE,
    "order.paid": EventType.PAYMENT_FAILURE,                   # remapped by caller
    "mandate.confirmed": EventType.MANDATE_FAILURE,
}


def classify_razorpay_event(webhook_event: str, payload: dict) -> EventType | None:
    """Map a Razorpay webhook event string to an internal EventType."""
    return _RAZORPAY_TO_EVENT_TYPE.get(webhook_event)


def evaluate(
    event_type: EventType,
    amount: int,                # paise
    customer: dict,             # profile snapshot
) -> RuleEngineResult:
    """
    Core rule evaluation.
    Returns routing decision and initial risk level based on deterministic rules.
    """
    amount_inr = amount / 100

    # ── Checkout abandonment — always needs ML (behavioural prediction) ──────
    if event_type == EventType.CHECKOUT_ABANDONMENT:
        return RuleEngineResult(
            event_type=event_type,
            route=RouteDecision.NEEDS_ML,
            risk_level=RiskLevel.MEDIUM,
            priority=3,
            reason="Checkout abandonment requires behavioural ML analysis.",
        )

    # ── Subscription / mandate failure ───────────────────────────────────────
    if event_type in (EventType.SUBSCRIPTION_FAILURE, EventType.MANDATE_FAILURE):
        return RuleEngineResult(
            event_type=event_type,
            route=RouteDecision.NEEDS_ML,
            risk_level=RiskLevel.HIGH,
            priority=2,
            reason="Recurring payment failure — ML needed to evaluate churn risk.",
        )

    # ── Invoice overdue ───────────────────────────────────────────────────────
    if event_type == EventType.INVOICE_OVERDUE:
        return RuleEngineResult(
            event_type=event_type,
            route=RouteDecision.NEEDS_ML,
            risk_level=RiskLevel.HIGH,
            priority=2,
            reason="Invoice overdue — ML required to evaluate collection probability.",
        )

    # ── Payment failure — tiered by amount ───────────────────────────────────
    if event_type == EventType.PAYMENT_FAILURE:
        # Customer opted out → do nothing
        if customer.get("opted_out"):
            return RuleEngineResult(
                event_type=event_type,
                route=RouteDecision.IGNORE,
                risk_level=RiskLevel.LOW,
                priority=5,
                reason="Customer has opted out of recovery communications.",
            )

        # High value → always run full ML + LLM pipeline
        if amount_inr >= settings.high_value_threshold:
            return RuleEngineResult(
                event_type=event_type,
                route=RouteDecision.NEEDS_ML,
                risk_level=RiskLevel.CRITICAL,
                priority=1,
                reason=f"High-value transaction (₹{amount_inr:,.0f}) — full AI pipeline required.",
            )

        # Low value, first failure — simple auto-retry
        failure_count = customer.get("payment_failure_count", 0)
        if amount_inr < 500 and failure_count == 0:
            return RuleEngineResult(
                event_type=event_type,
                route=RouteDecision.SIMPLE_AUTO,
                risk_level=RiskLevel.LOW,
                priority=4,
                reason="Low-value, first-time failure — auto-retry without AI.",
                auto_action="RETRY",
            )

        # Medium / repeat failure → ML pipeline
        risk_level = RiskLevel.HIGH if failure_count >= 2 else RiskLevel.MEDIUM
        return RuleEngineResult(
            event_type=event_type,
            route=RouteDecision.NEEDS_ML,
            risk_level=risk_level,
            priority=2 if risk_level == RiskLevel.HIGH else 3,
            reason=f"Payment failure #{failure_count + 1} — ML risk assessment required.",
        )

    # ── Promise to pay breach ─────────────────────────────────────────────────
    if event_type == EventType.PROMISE_TO_PAY_BREACH:
        return RuleEngineResult(
            event_type=event_type,
            route=RouteDecision.NEEDS_ML,
            risk_level=RiskLevel.CRITICAL,
            priority=1,
            reason="Promise-to-pay breach — escalate immediately.",
        )

    return RuleEngineResult(
        event_type=event_type,
        route=RouteDecision.IGNORE,
        risk_level=RiskLevel.LOW,
        priority=5,
        reason="Unrecognised event type — no recovery action.",
    )
