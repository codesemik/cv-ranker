import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    original_filename: str
    status: str
    error: str | None
    created_at: datetime


class CandidateDetail(CandidateOut):
    raw_text: str | None


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    status: str
    total: int
    completed: int
    failed: int


class UploadResult(BaseModel):
    run: RunOut
    candidates: list[CandidateOut]
