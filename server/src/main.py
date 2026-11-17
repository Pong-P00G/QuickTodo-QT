from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from server.src.api.v1.auth import router as auth_router
from server.src.schemas.user import UserRead
from src.api.v1.deps import get_current_user, require_admin
from src.models import Todo, User # importing the package registers every model

from src.core.database import Base, engine, get_db
from src.core.firebase import init_firebase

router = APIRouter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_firebase()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/todos")
async def list_todos(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.scalars(select(Todo).where(Todo.user_id == user.user_id))
    return result.all()


@router.get("/me", response_model=UserRead)
async def get_me(user: User = Depends(get_current_user)):
    return user

@router.get("/admin/users", response_model=list[UserRead])
async def list_all_users(admin: User = Depends(require_admin)):
    # only admins reach here
    ...