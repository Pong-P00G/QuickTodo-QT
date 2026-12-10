import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.v1.admin_audit import admin_router as admin_audit_router
from src.api.v1.admin_content import admin_router as admin_content_router
from src.api.v1.admin_inbox import admin_router as admin_inbox_router
from src.api.v1.admin_moderation import admin_router as admin_moderation_router
from src.api.v1.admin_system import admin_router as admin_system_router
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
from src.core.reminder_dispatch import reminder_dispatch_loop



@asynccontextmanager
async def lifespan(app: FastAPI):
    init_firebase()
    if settings.auto_create_schema:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    # Species and shop rows are catalog data, upserted on every boot. In
    # production the pre-deploy `alembic upgrade head` guarantees the tables.
    async with async_session() as session:
        await seed_catalog(session)

    # Push reminders while nobody has the app open. Every worker runs the loop;
    # the dispatcher's row locks keep a reminder from being sent twice.
    dispatch_task = None
    if settings.reminder_dispatch_seconds > 0:
        dispatch_task = asyncio.create_task(
            reminder_dispatch_loop(settings.reminder_dispatch_seconds)
        )

    yield

    if dispatch_task is not None:
        dispatch_task.cancel()
        with suppress(asyncio.CancelledError):
            await dispatch_task
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

# Admin-uploaded models and manifests. The mount is read-only; uploads go
# through the audited admin endpoint.
_garden_assets = Path(settings.garden_assets_dir)
_garden_assets.mkdir(parents=True, exist_ok=True)
app.mount("/garden-assets", StaticFiles(directory=str(_garden_assets)), name="garden-assets")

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
app.include_router(admin_system_router)
app.include_router(admin_content_router)
app.include_router(admin_moderation_router)
app.include_router(admin_inbox_router)
app.include_router(admin_audit_router)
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
