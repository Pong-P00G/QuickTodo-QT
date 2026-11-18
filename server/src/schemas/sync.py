from datetime import datetime

from pydantic import BaseModel

from .subtask import SubtaskRead
from .tag import TodoTagRead
from .todo import TodoRead


class SyncMeta(BaseModel):
    server_time: datetime
    has_more: bool
    next_cursor: str


class SyncResponse(BaseModel):
    # Tombstones are included on purpose: a delete on one device must reach the others.
    todos: list[TodoRead]
    subtasks: list[SubtaskRead]
    todo_tags: list[TodoTagRead]
    meta: SyncMeta
