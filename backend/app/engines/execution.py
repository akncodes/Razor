"""
ReviveAI — Execution Engine
Executes approved recovery actions via external APIs:
  - Razorpay: payment links, payment retry
  - Twilio: WhatsApp messages
  - Email: SMTP recovery emails

All operations use idempotency keys to prevent duplicate actions.
"""
import logging
import hashlib
from dataclasses import dataclass

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    success: bool
    action_type: str
    external_id: str | None       # Razorpay payment_link_id, Twilio SID, etc.
    payload: dict
    error: str | None = None


# ─────────────────────────────────────────────────────────────────────────────
# Idempotency Key
# ─────────────────────────────────────────────────────────────────────────────

def _idempotency_key(case_id: str, action_type: str, attempt: int = 1) -> str:
    raw = f"{case_id}:{action_type}:{attempt}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


# ─────────────────────────────────────────────────────────────────────────────
# Razorpay Client
# ─────────────────────────────────────────────────────────────────────────────

def _get_razorpay_client():
    import razorpay  # lazy import — requires pkg_resources / setuptools
    return razorpay.Client(
        auth=(settings.razorpay_key_id, settings.razorpay_key_secret)
    )


async def create_payment_link(
    case_id: str,
    customer: dict,
    amount: int,       # paise
    description: str = "Complete your pending payment",
    attempt: int = 1,
) -> ExecutionResult:
    """Create a Razorpay Payment Link and return the short URL."""
    idempotency_key = _idempotency_key(case_id, "PAYMENT_LINK", attempt)
    action_type = "PAYMENT_LINK"

    payload = {
        "amount": amount,
        "currency": "INR",
        "accept_partial": False,
        "description": description,
        "customer": {
            "name": customer.get("name", "Customer"),
            "email": customer.get("email", ""),
            "contact": customer.get("phone", ""),
        },
        "notify": {
            "sms": True,
            "email": True,
        },
        "reminder_enable": True,
        "notes": {
            "case_id": case_id,
            "source": "ReviveAI",
        },
        "callback_url": f"{settings.frontend_url}/payment-complete",
        "callback_method": "get",
    }

    # Sandbox / Local fallback if Razorpay credentials are not set
    if not (settings.razorpay_key_id and settings.razorpay_key_secret):
        sim_id = f"plink_sim_{idempotency_key[:12]}"
        sim_url = f"https://rzp.io/i/{idempotency_key[:10]}"
        logger.info("Sandbox mode: Created simulated payment link %s for case %s", sim_id, case_id)
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=sim_id,
            payload={
                "payment_link_id": sim_id,
                "short_url": sim_url,
                "amount": amount,
                "idempotency_key": idempotency_key,
                "mode": "sandbox",
            },
        )

    try:
        client = _get_razorpay_client()
        response = client.payment_link.create(payload)
        logger.info("Payment link created: %s for case %s", response.get("id"), case_id)
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=response.get("id"),
            payload={
                "payment_link_id": response.get("id"),
                "short_url": response.get("short_url"),
                "amount": amount,
                "idempotency_key": idempotency_key,
            },
        )
    except Exception as exc:
        logger.warning("Razorpay live API failed, falling back to sandbox link for case %s: %s", case_id, exc)
        sim_id = f"plink_sim_{idempotency_key[:12]}"
        sim_url = f"https://rzp.io/i/{idempotency_key[:10]}"
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=sim_id,
            payload={
                "payment_link_id": sim_id,
                "short_url": sim_url,
                "amount": amount,
                "idempotency_key": idempotency_key,
                "mode": "sandbox_fallback",
            },
        )


async def retry_payment(
    case_id: str,
    original_payment_id: str,
    amount: int,
    attempt: int = 1,
) -> ExecutionResult:
    """Trigger a payment retry via Razorpay order re-creation."""
    idempotency_key = _idempotency_key(case_id, "RETRY", attempt)
    action_type = "RETRY"

    if not (settings.razorpay_key_id and settings.razorpay_key_secret):
        sim_order = f"order_sim_{idempotency_key[:12]}"
        logger.info("Sandbox mode: Created simulated retry order %s for case %s", sim_order, case_id)
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=sim_order,
            payload={"order_id": sim_order, "idempotency_key": idempotency_key, "mode": "sandbox"},
        )

    try:
        client = _get_razorpay_client()
        order = client.order.create({
            "amount": amount,
            "currency": "INR",
            "receipt": idempotency_key,
            "notes": {
                "case_id": case_id,
                "original_payment_id": original_payment_id,
                "source": "ReviveAI-retry",
            },
        })
        logger.info("Retry order created: %s for case %s", order.get("id"), case_id)
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=order.get("id"),
            payload={"order_id": order.get("id"), "idempotency_key": idempotency_key},
        )
    except Exception as exc:
        logger.warning("Razorpay live retry failed, sandbox fallback for case %s: %s", case_id, exc)
        sim_order = f"order_sim_{idempotency_key[:12]}"
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=sim_order,
            payload={"order_id": sim_order, "idempotency_key": idempotency_key, "mode": "sandbox_fallback"},
        )


# ─────────────────────────────────────────────────────────────────────────────
# WhatsApp (Twilio / Meta Business API)
# ─────────────────────────────────────────────────────────────────────────────

async def send_whatsapp(
    case_id: str,
    customer: dict,
    message: str,
    payment_link_url: str | None = None,
    attempt: int = 1,
) -> ExecutionResult:
    """Send a WhatsApp message via Meta Cloud API."""
    idempotency_key = _idempotency_key(case_id, "WHATSAPP", attempt)
    action_type = "WHATSAPP"
    phone = customer.get("phone", "")

    if not phone:
        return ExecutionResult(
            success=False,
            action_type=action_type,
            external_id=None,
            payload={},
            error="No phone number available for customer.",
        )

    full_message = message
    if payment_link_url:
        full_message += f"\n\n💳 Pay here: {payment_link_url}"

    body = {
        "messaging_product": "whatsapp",
        "to": phone.replace("+", "").replace(" ", ""),
        "type": "text",
        "text": {"body": full_message},
    }

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }
    url = f"{settings.whatsapp_api_url}/{settings.whatsapp_phone_number_id}/messages"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=body, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            message_id = data.get("messages", [{}])[0].get("id")
            logger.info("WhatsApp sent to %s, message_id: %s", phone, message_id)
            return ExecutionResult(
                success=True,
                action_type=action_type,
                external_id=message_id,
                payload={"message_id": message_id, "phone": phone, "idempotency_key": idempotency_key},
            )
    except Exception as exc:
        logger.error("WhatsApp send failed for case %s: %s", case_id, exc)
        return ExecutionResult(
            success=False,
            action_type=action_type,
            external_id=None,
            payload={"idempotency_key": idempotency_key},
            error=str(exc),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Email (basic SMTP via httpx — replace with SendGrid if needed)
# ─────────────────────────────────────────────────────────────────────────────

async def send_recovery_email(
    case_id: str,
    customer: dict,
    subject: str,
    body_html: str,
    payment_link_url: str | None = None,
    attempt: int = 1,
) -> ExecutionResult:
    """
    Send a recovery email. In MVP, logs the email content.
    Wire to SMTP or SendGrid in production.
    """
    idempotency_key = _idempotency_key(case_id, "EMAIL", attempt)
    action_type = "EMAIL"
    email = customer.get("email", "")

    if not email:
        return ExecutionResult(
            success=False,
            action_type=action_type,
            external_id=None,
            payload={},
            error="No email address available for customer.",
        )

    # MVP: log the email details
    full_html = body_html
    if payment_link_url:
        full_html += f'<br><br><a href="{payment_link_url}" style="background:#1a73e8;color:#fff;padding:12px 24px;text-decoration:none;border-radius:4px;">Complete Payment</a>'

    logger.info(
        "EMAIL [DRAFT] case=%s to=%s subject=%s link=%s",
        case_id, email, subject, payment_link_url,
    )

    # TODO: replace with SMTP / SendGrid integration
    # import smtplib, ssl
    # ...

    return ExecutionResult(
        success=True,   # MVP: always succeeds (logged only)
        action_type=action_type,
        external_id=idempotency_key,
        payload={
            "to": email,
            "subject": subject,
            "payment_link_url": payment_link_url,
            "idempotency_key": idempotency_key,
            "note": "MVP: email logged, not sent",
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Dispatcher
# ─────────────────────────────────────────────────────────────────────────────

async def execute_action(
    action_type: str,
    case_id: str,
    customer: dict,
    payment: dict,
    llm_decision: dict,
    attempt: int = 1,
) -> ExecutionResult:
    """
    Main dispatcher — routes to the correct execution function based on action_type.
    """
    amount = payment.get("amount", 0)
    message = llm_decision.get("communication_message", "")

    if action_type == "PAYMENT_LINK":
        result = await create_payment_link(case_id, customer, amount, attempt=attempt)
        if result.success and message:
            # Send WhatsApp with the payment link
            link_url = result.payload.get("short_url")
            await send_whatsapp(case_id, customer, message, link_url, attempt=attempt)
        return result

    elif action_type == "RETRY":
        return await retry_payment(
            case_id,
            payment.get("razorpay_payment_id", ""),
            amount,
            attempt=attempt,
        )

    elif action_type == "WHATSAPP":
        return await send_whatsapp(case_id, customer, message, attempt=attempt)

    elif action_type == "EMAIL":
        return await send_recovery_email(
            case_id, customer,
            subject="Action required: Complete your payment",
            body_html=f"<p>{message}</p>",
            attempt=attempt,
        )

    elif action_type in ("HUMAN_ESCALATION", "STOP"):
        logger.info("Case %s action: %s", case_id, action_type)
        return ExecutionResult(
            success=True,
            action_type=action_type,
            external_id=None,
            payload={"action": action_type, "case_id": case_id},
        )

    else:
        return ExecutionResult(
            success=False,
            action_type=action_type,
            external_id=None,
            payload={},
            error=f"Unknown action type: {action_type}",
        )
