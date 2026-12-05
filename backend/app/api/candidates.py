import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from sqlalchemy import case, select, update
from sqlalchemy.orm import Session

from app.core.auth import get_current_owner
from app.core.config import settings
from app.core.db import get_db
from app.models import Candidate, Job, ProcessingRun
from app.schemas.candidate import CandidateDetail, CandidateOut, RunOut, UploadResult
from app.services import storage
from app.services.parser import SUPPORTED_EXTENSIONS
from app.workers.tasks import embed_candidate, ocr_candidate, process_candidate

router = APIRouter(tags=["candidates"])

CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _get_job_or_404(db: Session, job_id: uuid.UUID, owner: uuid.UUID) -> Job:
    job = db.get(Job, job_id)
    if job is None or job.owner_id != owner:
        raise HTTPException(404, "İlan bulunamadı")
    return job


def _candidate_for_upload(file: UploadFile, job_id: uuid.UUID, owner: uuid.UUID, run_id: uuid.UUID):
    """Dosyayı Storage'a alır; metin çıkarma arka plan görevinde yapılır."""
    name = Path(file.filename or "cv").name
    ext = Path(name).suffix.lower()
    candidate = Candidate(
        owner_id=owner,
        job_id=job_id,
        run_id=run_id,
        file_path=f"{owner}/{job_id}/{uuid.uuid4()}{ext}",
        original_filename=name,
        status="uploaded",
    )
    try:
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Desteklenmeyen dosya türü: {ext or 'uzantısız'}")
        data = file.file.read()
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise ValueError(f"Dosya {settings.max_upload_mb} MB sınırını aşıyor")
        storage.upload_cv(candidate.file_path, data, CONTENT_TYPES[ext])
        candidate.status = "uploaded"
    except Exception as e:  # noqa: BLE001  (bir CV bozuk diye diğer 799'u durdurmayız)
        candidate.status = "failed"
        candidate.error = f"{type(e).__name__}: {e}"
    return candidate


@router.post("/jobs/{job_id}/candidates", response_model=UploadResult, status_code=201)
def upload_candidates(
    job_id: uuid.UUID,
    files: list[UploadFile],
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Bir ilana toplu CV yükler (PDF/DOCX). Her dosya bağımsız işlenir."""
    _get_job_or_404(db, job_id, owner)
    if not files:
        raise HTTPException(422, "En az bir dosya gerekli")
    try:
        storage.check_configured()
    except storage.StorageNotConfigured as e:
        raise HTTPException(503, str(e)) from e  # ayar sorunu dosya hatası değildir

    run = ProcessingRun(owner_id=owner, job_id=job_id, status="running", total=len(files))
    db.add(run)
    db.flush()  # run.id oluşsun

    candidates = [_candidate_for_upload(f, job_id, owner, run.id) for f in files]
    db.add_all(candidates)
    run.failed = sum(c.status == "failed" for c in candidates)
    if run.failed == run.total:
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
    db.commit()

    for candidate in candidates:
        if candidate.status != "uploaded":
            continue
        try:
            process_candidate.delay(str(candidate.id))
        except Exception as e:  # broker down after upload: report this candidate as failed
            candidate.status = "failed"
            candidate.error = f"Kuyruğa eklenemedi: {type(e).__name__}: {e}"
            db.execute(
                update(ProcessingRun)
                .where(ProcessingRun.id == run.id)
                .values(
                    failed=ProcessingRun.failed + 1,
                    status=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total, "failed"),
                        else_="running",
                    ),
                    finished_at=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total,
                         datetime.now(timezone.utc)),
                        else_=ProcessingRun.finished_at,
                    ),
                )
                .execution_options(synchronize_session=False)
            )
    db.commit()
    for c in candidates:
        db.refresh(c)
    db.refresh(run)
    return UploadResult(run=run, candidates=candidates)


@router.get("/runs/{run_id}", response_model=RunOut)
def get_processing_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    run = db.get(ProcessingRun, run_id)
    if run is None or run.owner_id != owner:
        raise HTTPException(404, "İşleme çalışması bulunamadı")
    return run


@router.post("/jobs/{job_id}/ocr", response_model=RunOut, status_code=202)
def ocr_scanned_candidates(
    job_id: uuid.UUID,
    limit: int = Query(1000, ge=1, le=1000),
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Queue scanned PDFs for Gemini OCR; the run can be polled at `/runs/{id}`."""
    _get_job_or_404(db, job_id, owner)
    if not settings.gemini_api_key:
        raise HTTPException(503, "OCR için GEMINI_API_KEY gerekli.")
    stmt = (
        select(Candidate)
        .where(
            Candidate.job_id == job_id,
            Candidate.owner_id == owner,
            Candidate.status == "needs_ocr",
        )
        .order_by(Candidate.created_at)
        .with_for_update(skip_locked=True)
    )
    candidates = db.scalars(stmt).all()[:limit]
    run = ProcessingRun(
        owner_id=owner,
        job_id=job_id,
        status="running" if candidates else "done",
        total=len(candidates),
        finished_at=None if candidates else datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    for candidate in candidates:
        candidate.status = "ocr_processing"
        candidate.error = None
    db.commit()

    for candidate in candidates:
        try:
            ocr_candidate.delay(str(candidate.id), str(run.id))
        except Exception as exc:  # broker failure releases the candidate for retry
            candidate.status = "needs_ocr"
            candidate.error = f"Kuyruğa eklenemedi: {type(exc).__name__}: {exc}"
            db.execute(
                update(ProcessingRun)
                .where(ProcessingRun.id == run.id)
                .values(
                    failed=ProcessingRun.failed + 1,
                    status=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total, "failed"),
                        else_="running",
                    ),
                    finished_at=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total,
                         datetime.now(timezone.utc)),
                        else_=ProcessingRun.finished_at,
                    ),
                )
                .execution_options(synchronize_session=False)
            )
    db.commit()
    db.refresh(run)
    return run


@router.post("/jobs/{job_id}/embeddings", response_model=RunOut, status_code=202)
def prepare_candidate_embeddings(
    job_id: uuid.UUID,
    rescore: bool = False,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Queue missing local embeddings before the semantic scoring order is built."""
    _get_job_or_404(db, job_id, owner)
    statuses = ["parsed", "embedded", "scored", "filtered"] if rescore else ["parsed", "embedded"]
    stmt = (
        select(Candidate)
        .where(
            Candidate.job_id == job_id,
            Candidate.owner_id == owner,
            Candidate.status.in_(statuses),
            Candidate.embedding.is_(None),
        )
        .order_by(Candidate.created_at)
        .with_for_update(skip_locked=True)
    )
    candidates = db.scalars(stmt).all()
    previous_status = {candidate.id: candidate.status for candidate in candidates}
    run = ProcessingRun(
        owner_id=owner,
        job_id=job_id,
        status="running" if candidates else "done",
        total=len(candidates),
        finished_at=None if candidates else datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    for candidate in candidates:
        candidate.status = "embedding"
        candidate.error = None
    db.commit()

    for candidate in candidates:
        try:
            embed_candidate.delay(
                str(candidate.id), str(run.id), previous_status[candidate.id]
            )
        except Exception as exc:  # preserve scoring availability if Redis is down
            candidate.status = previous_status[candidate.id]
            candidate.error = f"Embedding kuyruğuna eklenemedi: {type(exc).__name__}: {exc}"
            db.execute(
                update(ProcessingRun)
                .where(ProcessingRun.id == run.id)
                .values(
                    failed=ProcessingRun.failed + 1,
                    status=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total, "failed"),
                        else_="running",
                    ),
                    finished_at=case(
                        (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total,
                         datetime.now(timezone.utc)),
                        else_=ProcessingRun.finished_at,
                    ),
                )
                .execution_options(synchronize_session=False)
            )
    db.commit()
    db.refresh(run)
    return run


@router.get("/jobs/{job_id}/candidates", response_model=list[CandidateOut])
def list_candidates(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    _get_job_or_404(db, job_id, owner)
    stmt = (
        select(Candidate)
        .where(Candidate.job_id == job_id, Candidate.owner_id == owner)
        .order_by(Candidate.created_at)
    )
    return db.scalars(stmt).all()


@router.get("/candidates/{candidate_id}", response_model=CandidateDetail)
def get_candidate(
    candidate_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    candidate = db.get(Candidate, candidate_id)
    if candidate is None or candidate.owner_id != owner:
        raise HTTPException(404, "Aday bulunamadı")
    return candidate


@router.delete("/candidates/{candidate_id}", status_code=204)
def delete_candidate(
    candidate_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Delete one owned CV file and all associated database records."""
    candidate = db.get(Candidate, candidate_id)
    if candidate is None or candidate.owner_id != owner:
        raise HTTPException(404, "Aday bulunamadı")
    try:
        storage.delete_cv(candidate.file_path)
    except Exception as exc:
        db.rollback()
        raise HTTPException(502, "CV dosyası depolamadan silinemedi; kayıt korunuyor.") from exc
    db.delete(candidate)
    db.commit()
    return Response(status_code=204)
