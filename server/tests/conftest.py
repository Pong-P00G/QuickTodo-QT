import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from fakes import FakeSession, make_user
from src.api.v1.deps import get_current_user
from src.core.database import get_db
from src.main import app


@pytest.fixture
def session() -> FakeSession:
    return FakeSession()


@pytest_asyncio.fixture
async def client(session):
    app.dependency_overrides[get_db] = lambda: session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http
    app.dependency_overrides.clear()


@pytest.fixture
def as_user():
    """Authenticate protected routes as ``make_user()``'s user."""

    def apply(user=None):
        current = user or make_user()
        app.dependency_overrides[get_current_user] = lambda: current
        return current

    yield apply
    app.dependency_overrides.pop(get_current_user, None)
