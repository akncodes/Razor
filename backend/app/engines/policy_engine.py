"""
ReviveAI — Policy Engine
Pure Python rule validation. No AI. Every action MUST pass through here.
Provides bounded autonomy: the AI can propose, the Policy Engine decides.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

from app.core.config import settings


class PolicyDecision(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    REQUIRES_HUMAN_APPROVAL = "REQUIRES_HUMAN_APPROVAL"


@dataclass
class PolicyResult:
    decision: PolicyDecision
    reason: str
    block_code: str | None = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────────────────────────────────────────
# Business Hours (IST 09:00–21:00)
# ─────────────────────────────────────────────────────────────────────────────

def _is_business_hours() -> bool:
    """Returns True if current UTC time falls within IST business hours."""
    now_utc = _utcnow()
    # IST = UTC+5:30
    ist_hour = (now_utc.hour + 5) % 24 + (1 if now_utc.minute >= 30 else 0)
    return 9 <= ist_hour < 21


# ─────────────────────────────────────────────────────────────────────────────
# Core Validation
# ─────────────────────────────────────────────────────────────────────────────

def validate(
    action_type: str,
    amount: int,                # paise
    customer: dict,
    case: dict,
) -> PolicyResult:
    """
    Validate a proposed recovery action against all policy rules.

    Parameters
    ----------
    action_type : str
        One of the ActionType enum values.
    amount : int
        Transaction amount in paise.
    customer : dict
        Customer profile snapshot.
    case : dict
        Recovery case snapshot with retry_count, communication_count, etc.
    """

    # ── 1. Customer opt-out ───────────────────────────────────────────────────
    if customer.get("opted_out"):
        return PolicyResult(
            decision=PolicyDecision.REJECTED,
            reason="Customer has opted out of all recovery communications.",
            block_code="CUSTOMER_OPTOUT",
        )

    # ── 2. Channel-specific opt-out ───────────────────────────────────────────
    if action_type == "WHATSAPP" and not customer.get("whatsapp_opted_in", True):
        return PolicyResult(
            decision=PolicyDecision.REJECTED,
            reason="Customer has opted out of WhatsApp communications.",
            block_code="WHATSAPP_OPTOUT",
        )

    if action_type == "EMAIL" and not customer.get("email_opted_in", True):
        return PolicyResult(
            decision=PolicyDecision.REJECTED,
            reason="Customer has opted out of email communications.",
            block_code="EMAIL_OPTOUT",
        )

    # ── 3. Max retry count ───────────────────────────────────────────────────
    retry_count = case.get("retry_count", 0)
    if action_type == "RETRY" and retry_count >= settings.max_retry_count:
        return PolicyResult(
            decision=PolicyDecision.REJECTED,
            reason=f"Maximum retry count ({settings.max_retry_count}) reached.",
            block_code="MAX_RETRIES",
        )

    # ── 4. Max communication attempts ────────────────────────────────────────
    comm_count = case.get("communication_count", 0)
    if action_type in ("WHATSAPP", "EMAIL", "VOICE_CALL"):
        if comm_count >= settings.max_communication_attempts:
            return PolicyResult(
                decision=PolicyDecision.REJECTED,
                reason=f"Maximum communication attempts ({settings.max_communication_attempts}) reached.",
                block_code="MAX_COMM_ATTEMPTS",
            )

    # ── 5. High-value transaction → human approval required ──────────────────
    amount_inr = amount / 100
    if amount_inr >= settings.high_value_threshold:
        return PolicyResult(
            decision=PolicyDecision.REQUIRES_HUMAN_APPROVAL,
            reason=f"High-value transaction (₹{amount_inr:,.0f}) requires human approval before execution.",
            block_code="HIGH_VALUE",
        )

    # ── 6. Business hours check for voice calls ───────────────────────────────
    if action_type == "VOICE_CALL" and not _is_business_hours():
        return PolicyResult(
            decision=PolicyDecision.REJECTED,
            reason="Voice calls are only permitted during business hours (IST 09:00–21:00).",
            block_code="OUTSIDE_BUSINESS_HOURS",
        )

    # ── 7. Recovery window expired ────────────────────────────────────────────
    expires_at = case.get("expires_at")
    if expires_at:
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if _utcnow() > expires_at:
            return PolicyResult(
                decision=PolicyDecision.REJECTED,
                reason="Recovery window has expired for this case.",
                block_code="RECOVERY_EXPIRED",
            )

    # ── All checks passed ─────────────────────────────────────────────────────
    return PolicyResult(
        decision=PolicyDecision.APPROVED,
        reason="All policy checks passed.",
    )


def validate_llm_output(llm_output: dict) -> tuple[bool, str]:
    """
    Validate that the LLM returned a well-formed, safe decision contract.
    Returns (is_valid, error_message).
    """
    required_fields = [
        "diagnosis", "recommended_action", "reason", "confidence",
        "requires_human_approval",
    ]
    for field in required_fields:
        if field not in llm_output:
            return False, f"Missing required field in LLM output: '{field}'"

    if not (0.0 <= llm_output["confidence"] <= 1.0):
        return False, "confidence must be between 0.0 and 1.0"

    valid_actions = {
        "RETRY", "PAYMENT_LINK", "WHATSAPP", "EMAIL",
        "VOICE_CALL", "PROMISE_TO_PAY", "HUMAN_ESCALATION", "STOP",
    }
    if llm_output["recommended_action"] not in valid_actions:
        return False, f"Unknown action: {llm_output['recommended_action']}"

    return True, ""
