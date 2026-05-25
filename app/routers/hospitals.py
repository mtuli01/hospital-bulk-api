import uuid

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.models import (
    BulkCreateResponse,
    BulkJobResponse,
    CSVValidationResponse,
    HospitalResult,
    HospitalRow,
)
from app.services.csv_parser import parse_csv, validate_csv
from app.services.processor import process_batch
from app.store import job_store

_RESULT_FIELDS = ("row", "hospital_id", "name", "status", "error")


def _job_to_response(job: dict) -> BulkJobResponse:
    return BulkJobResponse(
        **{k: v for k, v in job.items() if k != "hospitals"},
        hospitals=[HospitalResult(**{k: h.get(k) for k in _RESULT_FIELDS}) for h in job["hospitals"]],
    )

router = APIRouter(prefix="/hospitals", tags=["hospitals"])


@router.post("/bulk", response_model=BulkCreateResponse, status_code=202)
async def bulk_create(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    content = await file.read()
    errors = validate_csv(content)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    hospitals = parse_csv(content)
    job_id = str(uuid.uuid4())
    batch_id = str(uuid.uuid4())
    job_store.create(job_id, batch_id, len(hospitals))
    background_tasks.add_task(process_batch, job_id, batch_id, hospitals)

    return BulkCreateResponse(
        job_id=job_id,
        status="processing",
        message=f"Processing {len(hospitals)} hospitals. Poll /hospitals/bulk/{job_id} for updates.",
    )


@router.post("/bulk/validate", response_model=CSVValidationResponse)
async def validate_file(file: UploadFile = File(...)):
    content = await file.read()
    errors = validate_csv(content)
    if errors:
        return CSVValidationResponse(valid=False, total_rows=0, errors=errors)
    return CSVValidationResponse(valid=True, total_rows=len(parse_csv(content)))


@router.get("/bulk/{job_id}", response_model=BulkJobResponse)
async def job_status(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_to_response(job)


@router.post("/bulk/{job_id}/resume", response_model=BulkCreateResponse)
async def resume_job(job_id: str, background_tasks: BackgroundTasks):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job["status"] not in ("failed", "partial"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot resume a job with status '{job['status']}'",
        )

    to_retry = [
        HospitalRow(row=h["row"], name=h["name"], address=h["address"], phone=h.get("phone"))
        for h in job["hospitals"]
        if h["status"] == "failed"
    ]

    if not to_retry:
        raise HTTPException(status_code=400, detail="No failed hospitals to retry")

    job["hospitals"] = [h for h in job["hospitals"] if h["status"] != "failed"]
    job["failed_hospitals"] = 0
    background_tasks.add_task(process_batch, job_id, job["batch_id"], to_retry)

    return BulkCreateResponse(
        job_id=job_id,
        status="processing",
        message=f"Retrying {len(to_retry)} failed hospitals",
    )
