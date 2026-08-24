"""
ReviveAI — Recovery Cases API
GET    /api/recovery-cases            — list with filters
GET    /api/recovery-cases/{id}       — case detail
POST   /api/recovery-cases/{id}/approve  — human approval
POST   /api/recovery-cases/{id}/reject   — human rejection
"""
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from app.db.database import get_db
from app.db.models import RecoveryCase, RecoveryAction, Customer, Payment, RecoveryCaseStatus
from app.models.schemas import (
    RecoveryCaseResponse, RecoveryCaseListResponse,
    ApproveRejectRequest, SuccessResponse,
)
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/recovery-cases", tags=["Recovery Cases"])
logger = logging.getLogger(__name__)


def _case_to_response(case: RecoveryCase, customer: Customer | None) -> RecoveryCaseResponse:
    return RecoveryCaseResponse(
        id=case.id,
        case_number=case.case_number,
        event_type=case.event_type,
        status=case.status,
        risk_level=case.risk_level,
        amount=case.amount,
        currency=case.currency,
        amount_recovered=case.amount_recovered,
        risk_score=case.risk_score,
        recovery_probability=case.recovery_probability,
        ai_strategy=case.ai_strategy,
        diagnosis=case.diagnosis,
        ai_confidence=case.ai_confidence,
        requires_human_approval=case.requires_human_approval,
        retry_count=case.retry_count,
        communication_count=case.communication_count,
        created_at=case.created_at,
        updated_at=case.updated_at,
        customer_name=customer.name if customer else None,
    )


@router.get("", response_model=RecoveryCaseListResponse)
async def list_recovery_cases(
    status: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List recovery cases with optional filters."""
    stmt = select(RecoveryCase).order_by(desc(RecoveryCase.created_at))

    if status:
        try:
            stmt = stmt.where(RecoveryCase.status == RecoveryCaseStatus(status))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    if risk_level:
        stmt = stmt.where(RecoveryCase.risk_level == risk_level)

    # Total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()

    # Paginate
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    cases = (await db.execute(stmt)).scalars().all()

    # Load customers
    items = []
    for case in cases:
        customer = None
        if case.customer_id:
            result = await db.execute(select(Customer).where(Customer.id == case.customer_id))
            customer = result.scalar_one_or_none()
        items.append(_case_to_response(case, customer))

    return RecoveryCaseListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{case_id}", response_model=RecoveryCaseResponse)
async def get_recovery_case(case_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single recovery case by ID or case number."""
    # Try by ID first, then by case_number
    result = await db.execute(
        select(RecoveryCase).where(
            (RecoveryCase.id == case_id) | (RecoveryCase.case_number == case_id)
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found.")

    customer = None
    if case.customer_id:
        result = await db.execute(select(Customer).where(Customer.id == case.customer_id))
        customer = result.scalar_one_or_none()

    return _case_to_response(case, customer)


@router.post("/{case_id}/approve", response_model=SuccessResponse)
async def approve_case(
    case_id: str,
    body: ApproveRejectRequest,
    db: AsyncSession = Depends(get_db),
):
    """Human approves a pending recovery action."""
    result = await db.execute(
        select(RecoveryCase).where(
            (RecoveryCase.id == case_id) | (RecoveryCase.case_number == case_id)
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found.")

    if case.status != RecoveryCaseStatus.AWAITING_APPROVAL:
        raise HTTPException(status_code=400, detail=f"Case is not awaiting approval. Status: {case.status}")

    # Fetch customer and payment
    customer = None
    if case.customer_id:
        c_res = await db.execute(select(Customer).where(Customer.id == case.customer_id))
        customer = c_res.scalar_one_or_none()

    payment = None
    if case.payment_id:
        p_res = await db.execute(select(Payment).where(Payment.id == case.payment_id))
        payment = p_res.scalar_one_or_none()

    from app.services.recovery_pipeline import execute_recovery_action
    action_type = case.ai_strategy or "PAYMENT_LINK"
    decision = {
        "recommended_action": action_type,
        "communication_message": f"Hello {customer.name if customer else 'Customer'}, your pending payment of ₹{(case.amount / 100):,.2f} is ready to be completed.",
    }
    await execute_recovery_action(db, case, customer, payment, action_type, decision)
    await db.commit()

    await ws_manager.broadcast({
        "type": "CASE_APPROVED",
        "case_id": case.id,
        "case_number": case.case_number,
        "approved_by": "human",
        "note": body.note,
    })

    logger.info("Case %s approved and executed by human.", case.case_number)
    return SuccessResponse(message=f"Case {case.case_number} approved and executed.")


@router.post("/{case_id}/reject", response_model=SuccessResponse)
async def reject_case(
    case_id: str,
    body: ApproveRejectRequest,
    db: AsyncSession = Depends(get_db),
):
    """Human rejects a pending recovery action — case is stopped."""
    result = await db.execute(
        select(RecoveryCase).where(
            (RecoveryCase.id == case_id) | (RecoveryCase.case_number == case_id)
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found.")

    case.status = RecoveryCaseStatus.STOPPED
    case.updated_at = datetime.now(timezone.utc)
    await db.commit()

    await ws_manager.broadcast({
        "type": "CASE_REJECTED",
        "case_id": case.id,
        "case_number": case.case_number,
        "rejected_by": "human",
        "note": body.note,
    })

    logger.info("Case %s rejected by human.", case.case_number)
    return SuccessResponse(message=f"Case {case.case_number} stopped.")


@router.get("/{case_id}/communications")
async def get_case_communications(
    case_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve all outbound and inbound communication logs for a specific recovery case."""
    from app.db.models import CommunicationLog

    # Find the case first
    result = await db.execute(
        select(RecoveryCase).where(
            (RecoveryCase.id == case_id) | (RecoveryCase.case_number == case_id)
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found.")

    logs_result = await db.execute(
        select(CommunicationLog)
        .where(CommunicationLog.case_id == case.id)
        .order_by(CommunicationLog.created_at.desc())
    )
    logs = logs_result.scalars().all()

    return [
        {
            "id": log.id,
            "channel": log.channel,
            "direction": log.direction,
            "status": log.status,
            "message_sid": log.message_sid,
            "content_preview": log.content_preview,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
