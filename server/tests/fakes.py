"""Shared fakes for the endpoint tests.

The auth, todo and project routes only need a small slice of AsyncSession plus
plain SQLAlchemy model instances. Faking that keeps the tests independent of
Postgres while still exercising every branch of the route code.
"""

from datetime import timedelta

from src.core.database import utcnow
from src.core.security import hash_refresh_token
from src.models import (
    Device,
    Notification,
    Project,
    RefreshToken,
    Reminder,
    Subtask,
    Tag,
    Todo,
    User,
)
from src.models.user import UserRoleEnum

PRIMARY_KEYS = {
    "users": "user_id",
    "projects": "project_id",
    "todos": "todo_id",
    "tags": "tag_id",
    "subtasks": "subtask_id",
    "devices": "device_id",
    "notifications": "notification_id",
    "todo_tags": "todo_tag_id",
    "refresh_tokens": "refresh_token_id",
    "reminders": "reminder_id",
}


class FakeScalarResult:
    def __init__(self, rows=()):
        self._rows = list(rows)
        # Mirrors the rowcount an UPDATE/DELETE result exposes.
        self.rowcount = len(self._rows)

    def all(self):
        return self._rows


class FakeSession:
    """Enough of AsyncSession for the routes, with per-call result queues.

    ``scalar_results`` / ``scalars_results`` / ``execute_results`` are consumed in
    order; the singular ``*_result`` attributes are the fallback for every later
    call, which keeps simple tests short.
    """

    def __init__(self):
        self.scalar_result = None
        self.scalar_results = []
        self.get_result = None
        self.scalars_result = []
        self.scalars_results = []
        self.execute_result = []
        self.execute_results = []
        self.added = []
        self.deleted = []
        self.statements = []
        self.commits = 0
        self.flushes = 0
        self.rollbacks = 0
        self.flush_error = None
        self._next_ids = {table: 500 for table in PRIMARY_KEYS}

    # -- reads -------------------------------------------------------------
    async def scalar(self, statement):
        self.statements.append(statement)
        if self.scalar_results:
            return self.scalar_results.pop(0)
        return self.scalar_result

    async def scalars(self, statement):
        self.statements.append(statement)
        if self.scalars_results:
            return FakeScalarResult(self.scalars_results.pop(0))
        return FakeScalarResult(self.scalars_result)

    async def execute(self, statement):
        self.statements.append(statement)
        if self.execute_results:
            return FakeScalarResult(self.execute_results.pop(0))
        return FakeScalarResult(self.execute_result)

    async def get(self, model, primary_key):
        return self.get_result

    async def refresh(self, row):
        """No-op for the fake; SQLAlchemy refresh is not needed here."""
        return None

    # -- writes ------------------------------------------------------------
    def add(self, row):
        self.added.append(row)

    def add_all(self, rows):
        self.added.extend(rows)

    async def flush(self):
        self.flushes += 1
        if self.flush_error is not None:
            raise self.flush_error
        for row in self.added:
            field = PRIMARY_KEYS.get(getattr(row, "__tablename__", ""))
            if field and getattr(row, field, None) is None:
                setattr(row, field, self._next_ids[row.__tablename__])
                self._next_ids[row.__tablename__] += 1
            # Column defaults only fire on INSERT; the routes serialize straight
            # after flush, so fill the timestamps a real INSERT would set.
            if hasattr(row, "created_at") and row.created_at is None:
                row.created_at = utcnow()
            if hasattr(row, "updated_at") and row.updated_at is None:
                row.updated_at = utcnow()
            if isinstance(row, Project) and row.color is None:
                row.color = "#D9F45C"
            if isinstance(row, Todo):
                if row.priority is None:
                    row.priority = 2
                if row.is_completed is None:
                    row.is_completed = False
            if isinstance(row, Reminder):
                if row.is_active is None:
                    row.is_active = True

    async def commit(self):
        await self.flush()
        self.commits += 1

    async def rollback(self):
        self.rollbacks += 1

    async def delete(self, row):
        self.deleted.append(row)


def make_user(**overrides) -> User:
    now = utcnow()
    values = {
        "user_id": 7,
        "firebase_uid": "firebase-uid-7",
        "email": "ada@example.com",
        "username": None,
        "photo_url": None,
        "role": UserRoleEnum.USER,
        "is_active": True,
        "is_verified": True,
        "last_login": now,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return User(**values)


def make_project(**overrides) -> Project:
    now = utcnow()
    values = {
        "project_id": 1,
        "user_id": 7,
        "project_name": "Workload",
        "description": None,
        "color": "#D9F45C",
        "icon": None,
        "position": 0,
        "archived_at": None,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return Project(**values)


def make_todo(**overrides) -> Todo:
    now = utcnow()
    values = {
        "todo_id": 1,
        "user_id": 7,
        "project_id": None,
        "title": "Ship the release",
        "description": None,
        "is_completed": False,
        "priority": 2,
        "due_date": None,
        "completed_at": None,
        "deleted_at": None,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return Todo(**values)


def make_tag(**overrides) -> Tag:
    now = utcnow()
    values = {
        "tag_id": 1,
        "user_id": 7,
        "tag_name": "Urgent",
        "description": None,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return Tag(**values)


def make_subtask(**overrides) -> Subtask:
    now = utcnow()
    values = {
        "subtask_id": 1,
        "todo_id": 1,
        "title": "Draft the outline",
        "is_completed": False,
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return Subtask(**values)


def make_notification(**overrides) -> Notification:
    values = {
        "notification_id": 1,
        "user_id": 7,
        "todo_id": None,
        "title": "Task due soon",
        "message": None,
        "is_read": False,
        "remind_at": None,
        "sent_at": None,
        "created_at": utcnow(),
    }
    values.update(overrides)
    return Notification(**values)


def make_reminder(**overrides) -> Reminder:
    values = {
        "reminder_id": 1,
        "user_id": 7,
        "todo_id": 1,
        "project_id": None,
        "title": "Take the trash out",
        "message": "Bin goes to the curb tonight.",
        "remind_at": utcnow(),
        "is_active": True,
        "is_daily": False,
        "sent_at": None,
        "created_at": utcnow(),
        "updated_at": utcnow(),
    }
    values.update(overrides)
    return Reminder(**values)


def make_device(**overrides) -> Device:
    now = utcnow()
    values = {
        "device_id": 1,
        "user_id": 7,
        "device_identifier": "install-abc",
        "platform": "ios",
        "push_token": "old-token",
        "created_at": now,
        "updated_at": now,
    }
    values.update(overrides)
    return Device(**values)


def make_refresh_row(**overrides) -> RefreshToken:
    values = {
        "refresh_token_id": 42,
        "user_id": 7,
        "token": hash_refresh_token("current-refresh-token"),
        "device_id": "device-1",
        "user_agent": "pytest",
        "expires_at": utcnow() + timedelta(days=7),
        "revoked_at": None,
        "replaced_by": None,
    }
    values.update(overrides)
    return RefreshToken(**values)


__all__ = [
    "FakeScalarResult",
    "FakeSession",
    "make_device",
    "make_notification",
    "make_project",
    "make_refresh_row",
    "make_reminder",
    "make_subtask",
    "make_tag",
    "make_todo",
    "make_user",
]
