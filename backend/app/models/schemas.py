"""
ReviveAI — Pydantic Schemas (request/response models)
"""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────────────────
# Events
# ─────────────────────────────────────────────────────────────────────────────

class RazorpayWebhookPayload(BaseModel):
    """Razorpay webhook event envelope."""
    entity: str
    account_id: str | None = None
    event: str
    contains: list[str] = []
    payload: dict[str, Any]
    created_at: int | None = None


class SimulatedEventRequest(BaseModel):
    """For testing — simulate a payment failure event directly."""
    event_type: str = "payment.failed"
    amount: int = Field(..., description="Amount in paise")
    customer_email: str | None = None
    customer_phone: str | None = None
    customer_name: str | None = None
    razorpay_payment_id: str | None = None
    error_code: str | None = "BAD_REQUEST_ERROR"


# ─────────────────────────────────────────────────────────────────────────────
# Recovery Cases
# ─────────────────────────────────────────────────────────────────────────────

class RecoveryCaseResponse(BaseModel):
    id: str
    case_number: str
    event_type: str
    status: str
    risk_level: str | None
    amount: int
    currency: str
    amount_recovered: int
    risk_score: int | None
    recovery_probability: float | None
    ai_strategy: str | None
    diagnosis: str | None
    ai_confidence: float | None
    requires_human_approval: bool
    retry_count: int
    communication_count: int
    created_at: datetime
    updated_at: datetime
    customer_name: str | None = None

    class Config:
        from_attributes = True


class RecoveryCaseListResponse(BaseModel):
    items: list[RecoveryCaseResponse]
    total: int
    page: int
    page_size: int


class ApproveRejectRequest(BaseModel):
    action: str  # "approve" | "reject"
    note: str | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Analytics
# ─────────────────────────────────────────────────────────────────────────────

class DashboardMetrics(BaseModel):
    revenue_at_risk: int
    revenue_recovered: int
    active_cases: int
    total_cases: int
    recovery_rate: float
    ai_roi: float


# ─────────────────────────────────────────────────────────────────────────────
# Actions
# ─────────────────────────────────────────────────────────────────────────────

class ManualActionRequest(BaseModel):
    action_type: str
    note: str | None = None


class ActionResponse(BaseModel):
    success: bool
    action_type: str
    external_id: str | None
    payload: dict
    error: str | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Generic
# ─────────────────────────────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Any | None = None
