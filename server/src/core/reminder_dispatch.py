"""Deliver due reminders as push notifications.

``GET /reminders/due`` already delivers alerts while a client is open. This
dispatcher covers the other case: the app is closed, so the reminder is pushed
through FCM and then consumed exactly as the client would consume it. Both
paths stamp ``sent_at`` (and roll daily routines forward), so a reminder fires
once no matter which one gets there first.
"""

import asyncio
import logging
from datetime import datetime

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..models import Device, Reminder
from .database import async_session, utcnow
from .push import push_available, send_push_to_tokens
from .reminder_schedule import next_daily_occurrence

logger = logging.getLogger(__name__)

# A single pass should never monopolise the loop or hold row locks for long.
DISPATCH_BATCH = 200

FALLBACK_BODY = "It's time for this reminder."


async def dispatch_due_reminders(
    session: AsyncSession, now: datetime | None = None
) -> int:
    """Push every reminder whose time has arrived and that has a device.

    Returns the number of reminders delivered. Rows are locked with
    ``SKIP LOCKED`` so a second worker cannot send the same reminder twice.
    """
    if not push_available():
        return 0

    now = now or utcnow()
    reminders = list(
        (
            await session.scalars(
                select(Reminder)
                .where(
                    Reminder.is_active.is_(True),
                    Reminder.remind_at <= now,
                    or_(
                        Reminder.is_daily.is_(True),
                        Reminder.sent_at.is_(None),
                    ),
                )
                .order_by(Reminder.remind_at)
                .limit(DISPATCH_BATCH)
                .with_for_update(skip_locked=True)
            )
        ).all()
    )
    if not reminders:
        return 0

    user_ids = {reminder.user_id for reminder in reminders}
    devices = list(
        (
            await session.scalars(
                select(Device).where(
                    Device.user_id.in_(user_ids),
                    Device.push_token.is_not(None),
                )
            )
        ).all()
    )
    tokens_by_user: dict[int, list[str]] = {}
    for device in devices:
        if device.push_token:
            tokens_by_user.setdefault(device.user_id, []).append(device.push_token)

    delivered = 0
    invalid_tokens: set[str] = set()

    for reminder in reminders:
        tokens = tokens_by_user.get(reminder.user_id, [])
        if not tokens:
            # Nothing to push to yet; leave it due so a later registration gets it.
            continue

        sent, invalid = await run_in_threadpool(
            send_push_to_tokens,
            tokens,
            reminder.title,
            reminder.message or FALLBACK_BODY,
            {
                "reminder_id": str(reminder.reminder_id),
                "todo_id": str(reminder.todo_id or ""),
                "project_id": str(reminder.project_id or ""),
                "url": "/reminders",
            },
        )
        invalid_tokens.update(invalid)
        if not sent:
            continue

        reminder.sent_at = now
        if reminder.is_daily:
            reminder.remind_at = next_daily_occurrence(reminder.remind_at, now)
        delivered += 1

    if invalid_tokens:
        # Keep the install record so it can register again, but drop the dead token.
        await session.execute(
            update(Device)
            .where(Device.push_token.in_(invalid_tokens))
            .values(push_token=None)
        )

    await session.commit()
    return delivered


async def reminder_dispatch_loop(interval_seconds: int) -> None:
    """Run the dispatcher forever, one pass per interval."""
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            async with async_session() as session:
                delivered = await dispatch_due_reminders(session)
                if delivered:
                    logger.info("Pushed %d due reminder(s)", delivered)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Reminder push dispatch failed; retrying next interval")
