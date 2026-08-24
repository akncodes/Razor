"""
ReviveAI — Redis Streams Event Worker
Consumes events from the Redis stream and triggers the recovery pipeline.
Run as a separate process: python -m app.workers.event_worker
"""
import asyncio
import json
import logging
import signal
import sys

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.database import AsyncSessionLocal, create_tables

logger = logging.getLogger("reviveai.worker")

STREAM_NAME = "reviveai:events"
CONSUMER_GROUP = "recovery-workers"
CONSUMER_NAME = "worker-1"
BLOCK_MS = 2000   # block for 2s waiting for new messages


async def _handle_message(data: dict, db: AsyncSession) -> None:
    """Process a single event message from the stream."""
    from app.db.models import Event, Customer, Payment, EventType
    from app.engines.rule_engine import classify_razorpay_event
    from app.services.recovery_pipeline import run_recovery_pipeline
    from sqlalchemy import select
    import uuid

    event_type_str = data.get("event_type", "")
    event_id = data.get("event_id", str(uuid.uuid4()))
    payload = json.loads(data.get("payload", "{}"))
    amount = int(data.get("amount", 0))

    # Check duplicate
    existing = await db.execute(select(Event).where(Event.event_id == event_id))
    if existing.scalar_one_or_none():
        logger.info("Worker: duplicate event %s — skipping.", event_id)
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

    event_type = classify_razorpay_event(event_type_str, payload)
    if not event_type:
        logger.info("Worker: no recovery action for %s", event_type_str)
        return

    await run_recovery_pipeline(db, event, None, None, event_type, amount)
    await db.commit()


async def run_worker() -> None:
    """Main worker loop — reads from Redis Streams or falls back to List queue."""
    logger.info("ReviveAI Event Worker starting...")

    # Ensure DB tables exist
    await create_tables()

    redis = await aioredis.from_url(settings.redis_url, decode_responses=True)
    use_streams = True

    # Try creating consumer group
    try:
        await redis.xgroup_create(STREAM_NAME, CONSUMER_GROUP, id="0", mkstream=True)
        logger.info("Consumer group '%s' created.", CONSUMER_GROUP)
    except Exception as exc:
        if "unknown command" in str(exc).lower():
            logger.info("Redis streams not supported on this server, switching to queue fallback.")
            use_streams = False
        else:
            logger.info("Consumer group '%s' ready.", CONSUMER_GROUP)

    logger.info("Worker listening (mode: %s)...", "STREAMS" if use_streams else "QUEUE")

    while True:
        try:
            if use_streams:
                try:
                    messages = await redis.xreadgroup(
                        CONSUMER_GROUP,
                        CONSUMER_NAME,
                        {STREAM_NAME: ">"},
                        count=10,
                        block=BLOCK_MS,
                    )
                except Exception as exc:
                    if "unknown command" in str(exc).lower():
                        use_streams = False
                        continue
                    raise exc

                if not messages:
                    continue

                for stream, msgs in messages:
                    for msg_id, data in msgs:
                        logger.info("Processing message %s", msg_id)
                        async with AsyncSessionLocal() as db:
                            try:
                                await _handle_message(data, db)
                                await redis.xack(STREAM_NAME, CONSUMER_GROUP, msg_id)
                            except Exception as exc:
                                logger.error("Error processing message %s: %s", msg_id, exc)
            else:
                # List fallback
                item = await redis.brpop("reviveai:events:queue", timeout=2)
                if item:
                    _, raw_data = item
                    data = json.loads(raw_data) if isinstance(raw_data, str) else raw_data
                    async with AsyncSessionLocal() as db:
                        try:
                            await _handle_message(data, db)
                        except Exception as exc:
                            logger.error("Error processing queue message: %s", exc)

        except asyncio.CancelledError:
            logger.info("Worker received cancel signal, shutting down...")
            break
        except Exception as exc:
            logger.error("Worker loop error: %s", exc)
            await asyncio.sleep(5)

    await redis.close()
    logger.info("ReviveAI Event Worker stopped.")


def handle_shutdown(signum, frame):
    logger.info("Received shutdown signal %s", signum)
    sys.exit(0)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    asyncio.run(run_worker())
