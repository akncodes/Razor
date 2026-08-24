"""
ReviveAI — Event Ingestion API
POST /api/events       — Razorpay webhook receiver
POST /api/simulate     — Test event simulator (dev only)
"""
import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Header, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_db
from app.db.models import Event, Customer, Payment, EventType
from app.models.schemas import SimulatedEventRequest, SuccessResponse
from app.engines.rule_engine import classify_razorpay_event
from app.services.recovery_pipeline import run_recovery_pipeline
from app.core.config import settings

router = APIRouter(prefix="/api", tags=["Events"])
logger = logging.getLogger(__name__)


def _verify_razorpay_signature(body: bytes, signature: str) -> bool:
    """Verify Razorpay webhook HMAC-SHA256 signature."""
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def _get_or_create_customer(db: AsyncSession, customer_data: dict) -> Customer | None:
    """Get existing customer by Razorpay ID or email, or create a new one."""
    razorpay_id = customer_data.get("id") or customer_data.get("contact")
    email = customer_data.get("email")
    phone = customer_data.get("contact")
    name = customer_data.get("name")

    # Try razorpay_customer_id first
    if razorpay_id:
        result = await db.execute(
            select(Customer).where(Customer.razorpay_customer_id == razorpay_id)
        )
        customer = result.scalar_one_or_none()
        if customer:
            return customer

    # Try by email
    if email:
        result = await db.execute(select(Customer).where(Customer.email == email))
        customer = result.scalar_one_or_none()
        if customer:
            return customer

    # Create new
    customer = Customer(
        id=str(uuid.uuid4()),
        razorpay_customer_id=razorpay_id,
        email=email,
        phone=phone,
        name=name,
    )
    db.add(customer)
    await db.flush()
    return customer


async def _process_webhook(payload: dict, event_id: str, event_type_str: str):
    """Background task: process the event through the recovery pipeline."""
    from app.db.database import AsyncSessionLocal
    try:
        # Parse payment details from Razorpay payload
        payment_entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
        amount = payment_entity.get("amount", 0)
        rzp_payment_id = payment_entity.get("id")
        error_code = payment_entity.get("error_code")
        error_desc = payment_entity.get("error_description")
        method = payment_entity.get("method")
        customer_data = {
            "id": payment_entity.get("customer_id"),
            "email": payment_entity.get("email"),
            "contact": payment_entity.get("contact"),
            "name": payment_entity.get("name") or payload.get("customer_name"),
        }

        async with AsyncSessionLocal() as db:
            # Idempotency check
            existing = await db.execute(select(Event).where(Event.event_id == event_id))
            if existing.scalar_one_or_none():
                logger.info("Duplicate event %s — skipping.", event_id)
                return

            # Persist event
            event = Event(
                id=str(uuid.uuid4()),
                event_id=event_id,
                event_type=event_type_str,
                payload=payload,
            )
            db.add(event)
            await db.flush()

            # Customer + Payment
            customer = await _get_or_create_customer(db, customer_data)
            payment = Payment(
                id=str(uuid.uuid4()),
                razorpay_payment_id=rzp_payment_id,
                customer_id=customer.id if customer else None,
                amount=amount,
                status="failed",
                method=method,
                error_code=error_code,
                error_description=error_desc,
                metadata_json=payment_entity,
            )
            db.add(payment)
            await db.flush()

            # Classify event
            event_type = classify_razorpay_event(event_type_str, payload)
            if not event_type:
                logger.info("No revenue event type for: %s", event_type_str)
                await db.commit()
                return

            # Run pipeline
            await run_recovery_pipeline(db, event, customer, payment, event_type, amount)
            await db.commit()

    except Exception as exc:
        logger.error("Pipeline failed for event %s: %s", event_id, exc, exc_info=True)


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/events", response_model=SuccessResponse)
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    x_razorpay_signature: str | None = Header(default=None, alias="X-Razorpay-Signature"),
):
    """Receive and process Razorpay webhook events."""
    body = await request.body()

    # Verify signature in production
    if settings.is_production and x_razorpay_signature:
        if not _verify_razorpay_signature(body, x_razorpay_signature):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type_str = payload.get("event", "unknown")
    event_id = f"rzp_{payload.get('account_id', '')}_{payload.get('created_at', '')}_{event_type_str}"

    # Process asynchronously
    background_tasks.add_task(_process_webhook, payload, event_id, event_type_str)

    return SuccessResponse(message="Event received and queued for processing.")


@router.post("/simulate", response_model=SuccessResponse)
@router.post("/events/simulate", response_model=SuccessResponse)
async def simulate_event(
    request: SimulatedEventRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    DEV ONLY — Simulate a Razorpay payment failure event for testing.
    """
    if settings.is_production:
        raise HTTPException(status_code=403, detail="Simulation disabled in production.")

    simulated_payload = {
        "entity": "event",
        "event": request.event_type,
        "customer_name": request.customer_name or "Demo Customer",
        "payload": {
            "payment": {
                "entity": {
                    "id": request.razorpay_payment_id or f"pay_sim_{uuid.uuid4().hex[:10]}",
                    "amount": request.amount,
                    "currency": "INR",
                    "status": "failed",
                    "method": "card",
                    "email": request.customer_email or "test@example.com",
                    "contact": request.customer_phone or "+919999999999",
                    "name": request.customer_name or "Demo Customer",
                    "error_code": request.error_code or "BAD_REQUEST_ERROR",
                    "error_description": "Simulated payment failure",
                    "customer_id": None,
                }
            }
        },
    }
    event_id = f"sim_{uuid.uuid4().hex}"
    background_tasks.add_task(_process_webhook, simulated_payload, event_id, request.event_type)

    return SuccessResponse(message=f"Simulated '{request.event_type}' event queued.")
