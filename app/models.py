from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class JobStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    activating = "activating"
    completed = "completed"
    partial = "partial"
    failed = "failed"


class HospitalRow(BaseModel):
    row: int
    name: str
    address: str
    phone: Optional[str] = None


class HospitalResult(BaseModel):
    row: int
    hospital_id: Optional[int] = None
    name: str
    status: str
    error: Optional[str] = None


class BulkJobResponse(BaseModel):
    job_id: str
    batch_id: str
    status: JobStatus
    total_hospitals: int
    processed_hospitals: int
    failed_hospitals: int
    batch_activated: bool
    hospitals: list[HospitalResult] = []
    started_at: datetime
    completed_at: Optional[datetime] = None
    processing_time_seconds: Optional[float] = None


class BulkCreateResponse(BaseModel):
    job_id: str
    status: str
    message: str


class CSVValidationResponse(BaseModel):
    valid: bool
    total_rows: int
    errors: list[str] = []
