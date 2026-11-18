import base64
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db, utcnow
from ...models import Subtask, Todo, TodoTag, User
from ...schemas import SyncMeta, SyncResponse
from .deps import get_current_user

router = APIRouter(prefix="/sync", tags=["sync"])

LIMIT = 500


def _encode_cursor(moment: datetime) -> str:
    raw = json.dumps({"t": moment.isoformat()}, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cursor(value: str) -> datetime:
    try:
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        moment = datetime.fromisoformat(json.loads(raw)["t"])
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid cursor")
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


@router.get("", response_model=SyncResponse)
async def delta_sync(
    since: datetime | None = None,
    cursor: str | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """One atomic payload for launch, reconnect and pull-to-refresh."""
    threshold = datetime(1970, 1, 1, tzinfo=timezone.utc)
    if since is not None:
        threshold = since if since.tzinfo else since.replace(tzinfo=timezone.utc)
    if cursor is not None:
        threshold = max(threshold, _decode_cursor(cursor))

    todos = list(
        (
            await session.scalars(
                select(Todo)
                .where(Todo.user_id == user.user_id, Todo.updated_at > threshold)
                .order_by(Todo.updated_at, Todo.todo_id)
                .limit(LIMIT + 1)
            )
        ).all()
    )

    has_more = len(todos) > LIMIT
    todos = todos[:LIMIT]
    todo_ids = [todo.todo_id for todo in todos]

    subtasks = []
    todo_tags = []
    if todo_ids:
        subtasks = list(
            (
                await session.scalars(
                    select(Subtask).where(Subtask.todo_id.in_(todo_ids))
                )
            ).all()
        )
        todo_tags = list(
            (
                await session.scalars(
                    select(TodoTag).where(TodoTag.todo_id.in_(todo_ids))
                )
            ).all()
        )

    server_time = utcnow()
    # While there are more rows the cursor must stay on the last delivered row,
    # otherwise the next page would skip everything in between.
    next_cursor = todos[-1].updated_at if has_more and todos else server_time

    return SyncResponse(
        todos=todos,
        subtasks=subtasks,
        todo_tags=todo_tags,
        meta=SyncMeta(
            server_time=server_time,
            has_more=has_more,
            next_cursor=_encode_cursor(next_cursor),
        ),
    )
