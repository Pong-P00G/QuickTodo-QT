"""Shared scheduling helpers for reminders."""

from datetime import datetime, timedelta


def next_daily_occurrence(remind_at: datetime, now: datetime) -> datetime:
    """Daily routines always point at the next future run."""
    step = timedelta(days=1)
    while remind_at <= now:
        remind_at += step
    return remind_at
