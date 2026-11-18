from datetime import date

from pydantic import BaseModel


class InsightDay(BaseModel):
    date: date
    completed: int


class InsightsSummary(BaseModel):
    # Server pre-aggregates; the client never downloads 30 days of rows to count them.
    range: str
    period_days: int
    total: int
    completed: int
    completion_rate: float
    current_streak: int
    tasks_per_day: float
    overdue: int
    on_time: int
    days: list[InsightDay]
