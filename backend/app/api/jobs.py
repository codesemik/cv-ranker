import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_owner
from app.core.db import get_db
from app.models import Candidate, Job
from app.schemas.job import CriteriaList, JobCreate, JobOut
from app.services import storage

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobOut, status_code=201)
def create_job(
    body: JobCreate,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    job = Job(
        owner_id=owner,
        title=body.title,
        description=body.description,
        criteria=[c.model_dump() for c in body.criteria],
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=list[JobOut])
def list_jobs(db: Session = Depends(get_db), owner: uuid.UUID = Depends(get_current_owner)):
    stmt = select(Job).where(Job.owner_id == owner).order_by(Job.created_at.desc())
    return db.scalars(stmt).all()


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    job = db.get(Job, job_id)
    if job is None or job.owner_id != owner:
        raise HTTPException(404, "İlan bulunamadı")
    return job


@router.put("/{job_id}/criteria", response_model=JobOut)
def set_criteria(
    job_id: uuid.UUID,
    criteria: CriteriaList,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """İlanın puanlama kriterlerini değiştirir. Daha önce puanlanmış adaylar için
    `POST /jobs/{id}/score?rescore=true` ile yeniden puanlama gerekir."""
    job = db.get(Job, job_id)
    if job is None or job.owner_id != owner:
        raise HTTPException(404, "İlan bulunamadı")
    job.criteria = [c.model_dump() for c in criteria]
    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=204)
def delete_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Delete an owned job, its CV records/scores, and stored CV files."""
    job = db.get(Job, job_id)
    if job is None or job.owner_id != owner:
        raise HTTPException(404, "İlan bulunamadı")

    candidates = db.scalars(
        select(Candidate).where(Candidate.job_id == job_id, Candidate.owner_id == owner)
    ).all()
    try:
        for candidate in candidates:
            storage.delete_cv(candidate.file_path)
    except Exception as exc:
        db.rollback()
        raise HTTPException(502, "CV dosyası depolamadan silinemedi; ilan korunuyor.") from exc

    db.delete(job)
    db.commit()
    return Response(status_code=204)
