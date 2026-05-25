import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.store import job_store


@pytest.fixture(autouse=True)
def reset_store():
    job_store._jobs.clear()
    yield
    job_store._jobs.clear()


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
