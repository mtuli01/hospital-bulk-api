from datetime import datetime, timezone


def _now() -> datetime:
    return datetime.now(timezone.utc)
from typing import Optional


class JobStore:
    def __init__(self):
        self._jobs: dict = {}

    def create(self, job_id: str, batch_id: str, total: int) -> dict:
        job = {
            "job_id": job_id,
            "batch_id": batch_id,
            "status": "pending",
            "total_hospitals": total,
            "processed_hospitals": 0,
            "failed_hospitals": 0,
            "batch_activated": False,
            "hospitals": [],
            "started_at": _now(),
            "completed_at": None,
            "processing_time_seconds": None,
        }
        self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> Optional[dict]:
        return self._jobs.get(job_id)

    def update(self, job_id: str, **kwargs) -> None:
        if job_id in self._jobs:
            self._jobs[job_id].update(kwargs)

    def append_hospital(self, job_id: str, result: dict) -> None:
        job = self._jobs[job_id]
        job["hospitals"].append(result)
        if result["status"] == "created":
            job["processed_hospitals"] += 1
        else:
            job["failed_hospitals"] += 1

    def mark_activated(self, job_id: str) -> None:
        for h in self._jobs[job_id]["hospitals"]:
            if h["status"] == "created":
                h["status"] = "created_and_activated"


job_store = JobStore()
