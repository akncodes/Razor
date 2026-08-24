"""
ReviveAI — ORM Database Models
All tables for the platform: customers, payments, recovery cases, audit trail.
"""
import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    String, Integer, BigInteger, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Enum, Index, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


# ─────────────────────────────────────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────────────────────────────────────

class EventType(str, PyEnum):
    PAYMENT_FAILURE = "PAYMENT_FAILURE"
    CHECKOUT_ABANDONMENT = "CHECKOUT_ABANDONMENT"
    SUBSCRIPTION_FAILURE = "SUBSCRIPTION_FAILURE"
    INVOICE_OVERDUE = "INVOICE_OVERDUE"
    MANDATE_FAILURE = "MANDATE_FAILURE"
    PROMISE_TO_PAY_BREACH = "PROMISE_TO_PAY_BREACH"


class RecoveryCaseStatus(str, PyEnum):
    DETECTED = "DETECTED"
    RISK_ASSESSED = "RISK_ASSESSED"
    DIAGNOSED = "DIAGNOSED"
    STRATEGY_SELECTED = "STRATEGY_SELECTED"
    POLICY_CHECK = "POLICY_CHECK"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    EXECUTING = "EXECUTING"
    WAITING_FOR_OUTCOME = "WAITING_FOR_OUTCOME"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    RECOVERED = "RECOVERED"
    REASSESSING = "REASSESSING"
    STOPPED = "STOPPED"
    ESCALATED = "ESCALATED"
    EXPIRED = "EXPIRED"


class ActionType(str, PyEnum):
    PAYMENT_LINK = "PAYMENT_LINK"
    RETRY = "RETRY"
    WHATSAPP = "WHATSAPP"
    EMAIL = "EMAIL"
    VOICE_CALL = "VOICE_CALL"
    PROMISE_TO_PAY = "PROMISE_TO_PAY"
    HUMAN_ESCALATION = "HUMAN_ESCALATION"
    STOP = "STOP"


class ActionStatus(str, PyEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTING = "EXECUTING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class RiskLevel(str, PyEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class UserRole(str, PyEnum):
    ADMIN = "ADMIN"
    FINANCE_MANAGER = "FINANCE_MANAGER"
    RECOVERY_AGENT = "RECOVERY_AGENT"
    VIEWER = "VIEWER"


# ─────────────────────────────────────────────────────────────────────────────
# Users
# ─────────────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.VIEWER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# Customers
# ─────────────────────────────────────────────────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    razorpay_customer_id: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    name: Mapped[str | None] = mapped_column(String(255))
    lifetime_value: Mapped[int] = mapped_column(BigInteger, default=0)  # paise
    payment_success_count: Mapped[int] = mapped_column(Integer, default=0)
    payment_failure_count: Mapped[int] = mapped_column(Integer, default=0)
    whatsapp_opted_in: Mapped[bool] = mapped_column(Boolean, default=True)
    email_opted_in: Mapped[bool] = mapped_column(Boolean, default=True)
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    payments: Mapped[list["Payment"]] = relationship("Payment", back_populates="customer")
    recovery_cases: Mapped[list["RecoveryCase"]] = relationship("RecoveryCase", back_populates="customer")


# ─────────────────────────────────────────────────────────────────────────────
# Payments
# ─────────────────────────────────────────────────────────────────────────────

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    razorpay_order_id: Mapped[str | None] = mapped_column(String(100), index=True)
    customer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("customers.id"))
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)  # paise
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    method: Mapped[str | None] = mapped_column(String(50))
    description: Mapped[str | None] = mapped_column(Text)
    error_code: Mapped[str | None] = mapped_column(String(100))
    error_description: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    customer: Mapped["Customer | None"] = relationship("Customer", back_populates="payments")


# ─────────────────────────────────────────────────────────────────────────────
# Events (raw ingested events)
# ─────────────────────────────────────────────────────────────────────────────

class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    event_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="razorpay")
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_events_processed_created", "processed", "created_at"),)


# ─────────────────────────────────────────────────────────────────────────────
# Recovery Cases
# ─────────────────────────────────────────────────────────────────────────────

class RecoveryCase(Base):
    __tablename__ = "recovery_cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    customer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("customers.id"))
    payment_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("payments.id"))
    event_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("events.id"))
    event_type: Mapped[EventType] = mapped_column(Enum(EventType))
    status: Mapped[RecoveryCaseStatus] = mapped_column(
        Enum(RecoveryCaseStatus), default=RecoveryCaseStatus.DETECTED, index=True
    )
    risk_level: Mapped[RiskLevel | None] = mapped_column(Enum(RiskLevel))
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)  # paise
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    amount_recovered: Mapped[int] = mapped_column(BigInteger, default=0)

    # ML Risk scores
    risk_score: Mapped[int | None] = mapped_column(Integer)          # 0–100
    recovery_probability: Mapped[float | None] = mapped_column(Float)
    churn_probability: Mapped[float | None] = mapped_column(Float)
    revenue_at_risk: Mapped[int | None] = mapped_column(BigInteger)  # paise

    # LLM Diagnosis
    diagnosis: Mapped[str | None] = mapped_column(String(100))
    ai_strategy: Mapped[str | None] = mapped_column(String(100))
    ai_reason: Mapped[str | None] = mapped_column(Text)
    ai_confidence: Mapped[float | None] = mapped_column(Float)
    requires_human_approval: Mapped[bool] = mapped_column(Boolean, default=False)

    # Tracking
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    communication_count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    customer: Mapped["Customer | None"] = relationship("Customer", back_populates="recovery_cases")
    actions: Mapped[list["RecoveryAction"]] = relationship("RecoveryAction", back_populates="case")
    agent_decisions: Mapped[list["AgentDecision"]] = relationship("AgentDecision", back_populates="case")


# ─────────────────────────────────────────────────────────────────────────────
# Recovery Actions
# ─────────────────────────────────────────────────────────────────────────────

class RecoveryAction(Base):
    __tablename__ = "recovery_actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("recovery_cases.id"), nullable=False)
    action_type: Mapped[ActionType] = mapped_column(Enum(ActionType), nullable=False)
    status: Mapped[ActionStatus] = mapped_column(Enum(ActionStatus), default=ActionStatus.PENDING)
    idempotency_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)
    result: Mapped[dict | None] = mapped_column(JSON)
    error_message: Mapped[str | None] = mapped_column(Text)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["RecoveryCase"] = relationship("RecoveryCase", back_populates="actions")


# ─────────────────────────────────────────────────────────────────────────────
# Agent Decisions (LLM audit trail)
# ─────────────────────────────────────────────────────────────────────────────

class AgentDecision(Base):
    __tablename__ = "agent_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("recovery_cases.id"), nullable=False)
    model: Mapped[str] = mapped_column(String(100))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    input_context: Mapped[dict | None] = mapped_column(JSON)
    output_decision: Mapped[dict | None] = mapped_column(JSON)
    tools_called: Mapped[list | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["RecoveryCase"] = relationship("RecoveryCase", back_populates="agent_decisions")


# ─────────────────────────────────────────────────────────────────────────────
# Audit Logs
# ─────────────────────────────────────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    actor: Mapped[str | None] = mapped_column(String(100))  # user_id or "system"
    before_state: Mapped[dict | None] = mapped_column(JSON)
    after_state: Mapped[dict | None] = mapped_column(JSON)
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id"),)


# ─────────────────────────────────────────────────────────────────────────────
# Communication Logs
# ─────────────────────────────────────────────────────────────────────────────

class CommunicationLog(Base):
    __tablename__ = "communication_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("recovery_cases.id"))
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"))
    channel: Mapped[str] = mapped_column(String(20))  # whatsapp, email, sms, voice
    direction: Mapped[str] = mapped_column(String(10), default="outbound")
    status: Mapped[str] = mapped_column(String(50))
    message_sid: Mapped[str | None] = mapped_column(String(100))  # Twilio SID
    content_preview: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
