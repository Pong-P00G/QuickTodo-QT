from ...core.database import todos
from ...models import User 
from ...models import todo
from deps import get_current_user
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/todo", tags=["todo"])

@router.get("/todos")
async def get_todos(user: User = Depends(get_current_user)):
    return await todos.get_todos(user.user_id)


# Get by id
# @router.get("/{todo_id}")
# async def  get_todo_by_id(todo: todo = Depends(get_todo_by_id)):
#     result = await 