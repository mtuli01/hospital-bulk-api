import asyncio
import logging

import httpx

from app.config import settings
from app.models import HospitalRow
from app.store import JobStore, _now, job_store as default_store

logger = logging.getLogger(__name__)


async def _create_one(
    client: httpx.AsyncClient,
    hospital: HospitalRow,
    batch_id: str,
    semaphore: asyncio.Semaphore,
) -> dict:
    payload = {
        "name": hospital.name,
        "address": hospital.address,
        "creation_batch_id": batch_id,
    }
    if hospital.phone:
        payload["phone"] = hospital.phone

    async with semaphore:
        try:
            resp = await client.post(f"{settings.hospital_api_url}/hospitals/", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return {
                "row": hospital.row,
                "hospital_id": data["id"],
                "name": hospital.name,
                "address": hospital.address,
                "phone": hospital.phone,
                "status": "created",
            }
        except Exception as exc:
            logger.exception("Failed to create hospital row=%s name=%s", hospital.row, hospital.name)
            return {
                "row": hospital.row,
                "hospital_id": None,
                "name": hospital.name,
                "address": hospital.address,
                "phone": hospital.phone,
                "status": "failed",
                "error": str(exc),
            }


async def process_batch(
    job_id: str,
    batch_id: str,
    hospitals: list[HospitalRow],
    store: JobStore = None,
) -> None:
    store = store or default_store
    started_at = _now()
    store.update(job_id, status="processing")

    semaphore = asyncio.Semaphore(settings.semaphore_limit)

    async with httpx.AsyncClient(timeout=30.0) as client:
        results = await asyncio.gather(
            *[_create_one(client, h, batch_id, semaphore) for h in hospitals]
        )

        for result in results:
            store.append_hospital(job_id, result)

        created = [r for r in results if r["status"] == "created"]

        if not created:
            store.update(job_id, status="failed", completed_at=_now())
            return

        store.update(job_id, status="activating")
        activated = False

        try:
            resp = await client.patch(
                f"{settings.hospital_api_url}/hospitals/batch/{batch_id}/activate"
            )
            resp.raise_for_status()
            activated = True
        except Exception:
            logger.exception("Failed to activate batch_id=%s", batch_id)

    if activated:
        store.mark_activated(job_id)

    completed_at = _now()
    store.update(
        job_id,
        status="completed" if len(created) == len(results) else "partial",
        batch_activated=activated,
        completed_at=completed_at,
        processing_time_seconds=(completed_at - started_at).total_seconds(),
    )
