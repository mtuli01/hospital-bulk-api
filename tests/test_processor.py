import httpx
import respx

from app.models import HospitalRow
from app.services.processor import process_batch
from app.store import JobStore

BASE = "https://hospital-directory.onrender.com"


def hospitals(n: int) -> list[HospitalRow]:
    return [HospitalRow(row=i, name=f"Hospital {i}", address=f"{i} Main St") for i in range(1, n + 1)]


async def test_successful_batch():
    store = JobStore()
    store.create("j1", "b1", 2)

    with respx.mock:
        respx.post(f"{BASE}/hospitals/").mock(
            return_value=httpx.Response(201, json={"id": 1, "name": "H", "active": False})
        )
        respx.patch(f"{BASE}/hospitals/batch/b1/activate").mock(
            return_value=httpx.Response(200)
        )
        await process_batch("j1", "b1", hospitals(2), store)

    job = store.get("j1")
    assert job["status"] == "completed"
    assert job["processed_hospitals"] == 2
    assert job["batch_activated"] is True
    assert all(h["status"] == "created_and_activated" for h in job["hospitals"])


async def test_all_fail():
    store = JobStore()
    store.create("j2", "b2", 2)

    with respx.mock:
        respx.post(f"{BASE}/hospitals/").mock(return_value=httpx.Response(500))
        await process_batch("j2", "b2", hospitals(2), store)

    assert store.get("j2")["status"] == "failed"
    assert store.get("j2")["batch_activated"] is False


async def test_partial_failure():
    store = JobStore()
    store.create("j3", "b3", 2)

    calls = 0

    def side_effect(req):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(201, json={"id": 1, "name": "H", "active": False})
        return httpx.Response(500)

    with respx.mock:
        respx.post(f"{BASE}/hospitals/").mock(side_effect=side_effect)
        respx.patch(f"{BASE}/hospitals/batch/b3/activate").mock(return_value=httpx.Response(200))
        await process_batch("j3", "b3", hospitals(2), store)

    job = store.get("j3")
    assert job["status"] == "partial"
    assert job["processed_hospitals"] == 1
    assert job["failed_hospitals"] == 1
