from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.v1.auth import router as auth_router
from src.api.v1.garden import router as garden_router
from src.api.v1.insights import router as insights_router
from src.api.v1.me import router as me_router
from src.api.v1.notifications import router as notifications_router
from src.api.v1.projects import router as projects_router
from src.api.v1.reminders import router as reminders_router
from src.api.v1.subtasks import router as subtasks_router
from src.api.v1.sync import router as sync_router
from src.api.v1.tags import router as tags_router
from src.api.v1.todo import router as todo_router
from src.api.v1.todos import router as todos_router
from src.api.v1.user import admin_router, router as user_router
import src.models  # noqa: F401 - importing the package registers every model
from src.core.config import settings
from src.core.database import Base, async_session, engine
from src.core.firebase import init_firebase
from src.core.garden import seed_catalog



@asynccontextmanager
async def lifespan(app: FastAPI):
    init_firebase()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Species and shop rows are catalog data, upserted on every boot.
    async with async_session() as session:
        await seed_catalog(session)
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

# The SPA calls the API cross-origin (Vite on :3000, API on :8000). Credentials
# are allowed because auth also supports the same-origin session cookie.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(admin_router)
app.include_router(todo_router)
app.include_router(todos_router)
app.include_router(subtasks_router)
app.include_router(projects_router)
app.include_router(tags_router)
app.include_router(notifications_router)
app.include_router(insights_router)
app.include_router(sync_router)
app.include_router(me_router)
app.include_router(garden_router)
app.include_router(reminders_router)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


@app.get("/health")
def health_check():
    return {"status": "ok"}
