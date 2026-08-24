"""
ReviveAI — Recovery Pipeline Orchestrator
Connects all engines in sequence: Rule → ML → LLM (optional) → Policy → Execution.
This is the heart of ReviveAI.
"""
import logging
import uuid
from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.db.models import (
    RecoveryCase, RecoveryAction, AgentDecision, AuditLog,
    Customer, Payment, Event,
    EventType, RecoveryCaseStatus, ActionType, ActionStatus, RiskLevel,
)
from app.engines import rule_engine, ml_engine, policy_engine, execution
from app.engines.llm_agent import run_agent
from app.engines.rule_engine import RouteDecision
from app.engines.policy_engine import PolicyDecision
from app.websocket.manager import ws_manager
from app.core.config import settings

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _case_number() -> str:
    return f"RC_{uuid.uuid4().hex[:8].upper()}"


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Update case status
# ─────────────────────────────────────────────────────────────────────────────

async def _set_status(
    db: AsyncSession,
    case: RecoveryCase,
    status: RecoveryCaseStatus,
    **extra_fields,
) -> None:
    case.status = status
    case.updated_at = _utcnow()
    for k, v in extra_fields.items():
        setattr(case, k, v)
    await db.flush()
    # Broadcast via WebSocket
    await ws_manager.broadcast({
        "type": "RECOVERY_UPDATE",
        "case_id": case.id,
        "case_number": case.case_number,
        "status": status,
        **extra_fields,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Step 1: Create Recovery Case
# ─────────────────────────────────────────────────────────────────────────────

async def create_recovery_case(
    db: AsyncSession,
    event: Event,
    customer: Customer | None,
    payment: Payment | None,
    event_type: EventType,
    amount: int,
) -> RecoveryCase:
    case = RecoveryCase(
        id=str(uuid.uuid4()),
        case_number=_case_number(),
        customer_id=customer.id if customer else None,
        payment_id=payment.id if payment else None,
        event_id=event.id,
        event_type=event_type,
        status=RecoveryCaseStatus.DETECTED,
        amount=amount,
        expires_at=_utcnow() + timedelta(hours=settings.recovery_window_hours),
    )
    db.add(case)
    await db.flush()

    await ws_manager.broadcast({
        "type": "RECOVERY_CREATED",
        "case_id": case.id,
        "case_number": case.case_number,
        "amount": amount,
        "event_type": event_type,
        "customer_name": customer.name if customer else "Unknown",
    })
    logger.info("Recovery case created: %s (₹%s)", case.case_number, amount / 100)
    return case


# ─────────────────────────────────────────────────────────────────────────────
# Step 2: Rule Engine
# ─────────────────────────────────────────────────────────────────────────────

async def run_rule_engine(
    db: AsyncSession,
    case: RecoveryCase,
    customer: Customer | None,
    payment: Payment | None,
) -> rule_engine.RuleEngineResult:
    customer_dict = {
        "opted_out": customer.opted_out if customer else False,
        "whatsapp_opted_in": customer.whatsapp_opted_in if customer else True,
        "email_opted_in": customer.email_opted_in if customer else True,
        "payment_failure_count": customer.payment_failure_count if customer else 0,
        "payment_success_count": customer.payment_success_count if customer else 0,
    }
    result = rule_engine.evaluate(case.event_type, case.amount, customer_dict)

    if result.route == RouteDecision.IGNORE:
        await _set_status(db, case, RecoveryCaseStatus.STOPPED)
        logger.info("Case %s ignored by rule engine: %s", case.case_number, result.reason)
    else:
        await _set_status(db, case, RecoveryCaseStatus.RISK_ASSESSED,
                          risk_level=result.risk_level)

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Step 3: ML Risk Engine
# ─────────────────────────────────────────────────────────────────────────────

async def run_ml_engine(
    db: AsyncSession,
    case: RecoveryCase,
    customer: Customer | None,
    payment: Payment | None,
) -> ml_engine.MLRiskResult:
    customer_dict = {
        "lifetime_value": customer.lifetime_value if customer else 0,
        "payment_failure_count": customer.payment_failure_count if customer else 0,
        "payment_success_count": customer.payment_success_count if customer else 0,
        "activity_score": 0.6,
        "previous_recovery_success": 0,
        "subscription_age_days": 0,
        "average_payment_delay": 0,
    }
    payment_dict = {
        "amount": case.amount,
        "method": payment.method if payment else None,
        "days_overdue": 0,
    }
    result = ml_engine.predict(customer_dict, payment_dict)

    await _set_status(
        db, case, RecoveryCaseStatus.DIAGNOSED,
        risk_score=result.risk_score,
        recovery_probability=result.recovery_probability,
        churn_probability=result.churn_probability,
        revenue_at_risk=result.revenue_at_risk,
    )

    await ws_manager.broadcast({
        "type": "AI_RISK_SCORE",
        "case_id": case.id,
        "risk_score": result.risk_score,
        "recovery_probability": result.recovery_probability,
    })
    return result


# ─────────────────────────────────────────────────────────────────────────────
# Step 4 (optional): LLM Agent
# ─────────────────────────────────────────────────────────────────────────────

async def run_llm_agent(
    db: AsyncSession,
    case: RecoveryCase,
    customer: Customer | None,
    payment: Payment | None,
    ml_result: ml_engine.MLRiskResult,
) -> dict:
    context = {
        "case_id": case.id,
        "amount": case.amount,
        "event_type": case.event_type,
        "error_code": payment.error_code if payment else None,
        "customer": {
            "id": customer.id if customer else None,
            "name": customer.name if customer else "Unknown",
            "email": customer.email if customer else None,
            "phone": customer.phone if customer else None,
            "lifetime_value": customer.lifetime_value if customer else 0,
            "payment_failure_count": customer.payment_failure_count if customer else 0,
            "whatsapp_opted_in": customer.whatsapp_opted_in if customer else True,
            "email_opted_in": customer.email_opted_in if customer else True,
            "opted_out": customer.opted_out if customer else False,
        },
        "payment": {
            "id": payment.id if payment else None,
            "razorpay_payment_id": payment.razorpay_payment_id if payment else None,
            "amount": case.amount,
            "method": payment.method if payment else None,
            "error_code": payment.error_code if payment else None,
        },
        "risk_score": {
            "risk_score": ml_result.risk_score,
            "recovery_probability": ml_result.recovery_probability,
            "churn_probability": ml_result.churn_probability,
            "revenue_at_risk": ml_result.revenue_at_risk,
        },
        "case": {
            "retry_count": case.retry_count,
            "communication_count": case.communication_count,
            "expires_at": case.expires_at.isoformat() if case.expires_at else None,
        },
        "payment_history": [],
        "recovery_history": [],
    }

    decision, metadata = await run_agent(case.id, context)

    # Persist agent decision
    agent_log = AgentDecision(
        id=str(uuid.uuid4()),
        case_id=case.id,
        model=metadata.get("model", settings.llm_model),
        latency_ms=metadata.get("latency_ms"),
        tools_called=metadata.get("tools_called", []),
        input_context=context,
        output_decision=decision,
    )
    db.add(agent_log)

    await _set_status(
        db, case, RecoveryCaseStatus.STRATEGY_SELECTED,
        diagnosis=decision.get("diagnosis"),
        ai_strategy=decision.get("recommended_action"),
        ai_reason=decision.get("reason"),
        ai_confidence=decision.get("confidence"),
        requires_human_approval=decision.get("requires_human_approval", False),
    )

    await ws_manager.broadcast({
        "type": "AI_DECISION",
        "case_id": case.id,
        "case_number": case.case_number,
        "strategy": decision.get("recommended_action"),
        "diagnosis": decision.get("diagnosis"),
        "confidence": decision.get("confidence"),
        "requires_approval": decision.get("requires_human_approval", False),
    })

    return decision


# ─────────────────────────────────────────────────────────────────────────────
# Step 5: Policy Check
# ─────────────────────────────────────────────────────────────────────────────

async def run_policy_check(
    db: AsyncSession,
    case: RecoveryCase,
    customer: Customer | None,
    action_type: str,
) -> policy_engine.PolicyResult:
    customer_dict = {
        "opted_out": customer.opted_out if customer else False,
        "whatsapp_opted_in": customer.whatsapp_opted_in if customer else True,
        "email_opted_in": customer.email_opted_in if customer else True,
    }
    case_dict = {
        "retry_count": case.retry_count,
        "communication_count": case.communication_count,
        "expires_at": case.expires_at,
    }

    result = policy_engine.validate(action_type, case.amount, customer_dict, case_dict)
    await _set_status(db, case, RecoveryCaseStatus.POLICY_CHECK)

    if result.decision == PolicyDecision.REQUIRES_HUMAN_APPROVAL:
        await _set_status(db, case, RecoveryCaseStatus.AWAITING_APPROVAL)

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Step 6: Execute Action
# ─────────────────────────────────────────────────────────────────────────────

async def execute_recovery_action(
    db: AsyncSession,
    case: RecoveryCase,
    customer: Customer | None,
    payment: Payment | None,
    action_type: str,
    llm_decision: dict,
) -> execution.ExecutionResult:
    customer_dict = {
        "id": customer.id if customer else None,
        "name": customer.name if customer else "Customer",
        "email": customer.email if customer else None,
        "phone": customer.phone if customer else None,
    }
    payment_dict = {
        "amount": case.amount,
        "razorpay_payment_id": payment.razorpay_payment_id if payment else None,
    }

    await _set_status(db, case, RecoveryCaseStatus.EXECUTING)

    result = await execution.execute_action(
        action_type=action_type,
        case_id=case.id,
        customer=customer_dict,
        payment=payment_dict,
        llm_decision=llm_decision,
        attempt=case.retry_count + 1,
    )

    # Persist action record
    action = RecoveryAction(
        id=str(uuid.uuid4()),
        case_id=case.id,
        action_type=action_type,
        status=ActionStatus.SUCCESS if result.success else ActionStatus.FAILED,
        idempotency_key=result.payload.get("idempotency_key", str(uuid.uuid4())),
        payload=result.payload,
        result=result.payload if result.success else {"error": result.error},
        error_message=result.error,
        executed_at=_utcnow(),
    )
    db.add(action)

    if result.success:
        if action_type == "RETRY":
            case.retry_count += 1
        elif action_type in ("WHATSAPP", "EMAIL", "SMS", "VOICE_CALL", "PAYMENT_LINK"):
            case.communication_count += 1
            # Dispatch and log communication
            try:
                from app.services.communication import dispatch_communication
                channel = "whatsapp" if action_type in ("WHATSAPP", "PAYMENT_LINK") else "email" if action_type == "EMAIL" else "sms"
                link_url = result.payload.get("short_url") if isinstance(result.payload, dict) else None
                await dispatch_communication(
                    db=db,
                    case_id=case.id,
                    customer_id=case.customer_id,
                    channel=channel,
                    customer_data=customer_dict,
                    amount_paise=case.amount,
                    case_number=case.case_number,
                    payment_link_url=link_url,
                )
            except Exception as e:
                logger.warning("Failed to dispatch communication log: %s", e)

        await _set_status(db, case, RecoveryCaseStatus.WAITING_FOR_OUTCOME)
    else:
        await _set_status(db, case, RecoveryCaseStatus.FAILURE)

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Main Pipeline Entry Point
# ─────────────────────────────────────────────────────────────────────────────

async def run_recovery_pipeline(
    db: AsyncSession,
    event: Event,
    customer: Customer | None,
    payment: Payment | None,
    event_type: EventType,
    amount: int,
) -> None:
    """
    Full recovery pipeline from event detection to action execution.
    """
    # 1. Create case
    case = await create_recovery_case(db, event, customer, payment, event_type, amount)

    # 2. Rule engine
    rule_result = await run_rule_engine(db, case, customer, payment)
    if rule_result.route == RouteDecision.IGNORE:
        await db.commit()
        return

    # 3. Simple auto-action (no ML/LLM needed)
    if rule_result.route == RouteDecision.SIMPLE_AUTO:
        simple_decision = {
            "diagnosis": "temporary_payment_failure",
            "recommended_action": rule_result.auto_action or "RETRY",
            "reason": rule_result.reason,
            "confidence": 0.75,
            "expected_recovery": amount,
            "requires_human_approval": False,
            "communication_message": "",
        }
        policy_result = await run_policy_check(db, case, customer, simple_decision["recommended_action"])
        if policy_result.decision == PolicyDecision.APPROVED:
            await execute_recovery_action(db, case, customer, payment,
                                          simple_decision["recommended_action"], simple_decision)
        await db.commit()
        return

    # 4. ML engine
    ml_result = await run_ml_engine(db, case, customer, payment)

    # 5. LLM agent (only if ML score warrants it)
    needs_llm = ml_result.risk_score >= 50 or case.event_type in (
        EventType.SUBSCRIPTION_FAILURE, EventType.MANDATE_FAILURE, EventType.PROMISE_TO_PAY_BREACH
    )

    if needs_llm:
        llm_decision = await run_llm_agent(db, case, customer, payment, ml_result)
    else:
        # Rule-based decision for low-risk cases
        llm_decision = {
            "diagnosis": "temporary_payment_failure",
            "recommended_action": "PAYMENT_LINK",
            "reason": "Low risk — automated payment link strategy selected.",
            "confidence": ml_result.recovery_probability,
            "expected_recovery": amount,
            "requires_human_approval": False,
            "communication_message": f"Hi {customer.name if customer else 'there'}, please complete your payment.",
        }
        await _set_status(db, case, RecoveryCaseStatus.STRATEGY_SELECTED,
                          ai_strategy="PAYMENT_LINK", ai_confidence=ml_result.recovery_probability)

    # 6. Policy check
    action_type = llm_decision.get("recommended_action", "PAYMENT_LINK")
    policy_result = await run_policy_check(db, case, customer, action_type)

    if policy_result.decision == PolicyDecision.REJECTED:
        await _set_status(db, case, RecoveryCaseStatus.STOPPED)
        logger.info("Case %s stopped by policy: %s", case.case_number, policy_result.reason)
        await db.commit()
        return

    if policy_result.decision == PolicyDecision.REQUIRES_HUMAN_APPROVAL:
        # Stay in AWAITING_APPROVAL — human will approve/reject via API
        logger.info("Case %s awaiting human approval.", case.case_number)
        await db.commit()
        return

    # 7. Execute
    await execute_recovery_action(db, case, customer, payment, action_type, llm_decision)
    await db.commit()
    logger.info("Pipeline complete for case %s", case.case_number)
