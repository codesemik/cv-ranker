"""Celery tasks for CV ingestion and scoring."""
from datetime import datetime, timezone
from pathlib import Path
import uuid

from sqlalchemy import case, update

from app.core.db import SessionLocal
from app.models import Candidate, Job, ProcessingRun, Score
from app.services import embeddings, ocr, scoring, storage
from app.services.pii import mask_pii
from app.services.parser import parse_cv
from app.workers.celery_app import celery_app


def _finish_candidate(db, candidate: Candidate, error: str | None = None) -> None:
    """Update run counters atomically so parallel workers cannot overwrite each other."""
    _finish_run_item(db, candidate.run_id, error)


def _finish_run_item(db, run_id: uuid.UUID | None, error: str | None = None) -> None:
    if run_id is None:
        return
    db.execute(
        update(ProcessingRun)
        .where(ProcessingRun.id == run_id)
        .values(
            completed=ProcessingRun.completed + (0 if error else 1),
            failed=ProcessingRun.failed + (1 if error else 0),
            status=case(
                (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total,
                 case(
                     (ProcessingRun.failed + (1 if error else 0) > 0, "failed"),
                     else_="done",
                 )),
                else_="running",
            ),
            finished_at=case(
                (ProcessingRun.completed + ProcessingRun.failed + 1 >= ProcessingRun.total,
                 datetime.now(timezone.utc)),
                else_=ProcessingRun.finished_at,
            ),
        ),
    )


@celery_app.task(name="app.workers.score_candidate")
def score_candidate(candidate_id: str, run_id: str, original_status: str) -> None:
    """Score one candidate and persist the result in the background worker."""
    with SessionLocal() as db:
        candidate = db.get(Candidate, uuid.UUID(candidate_id))
        if candidate is None or candidate.status != "scoring":
            return
        job = db.get(Job, candidate.job_id)
        if job is None:
            candidate.status = original_status
            candidate.error = "Puanlama hatası: İlan bulunamadı"
            _finish_run_item(db, uuid.UUID(run_id), error=candidate.error)
            db.commit()
            return
        try:
            if not candidate.masked_text:
                candidate.masked_text = mask_pii(candidate.raw_text or "")
            result = scoring.score_cv(
                scoring.get_llm_client(),
                job_title=job.title,
                job_description=job.description,
                criteria=job.criteria,
                cv_text=candidate.masked_text or "",
            )
            score = db.query(Score).filter(Score.candidate_id == candidate.id).first()
            if score is None:
                score = Score(owner_id=candidate.owner_id, candidate_id=candidate.id, job_id=job.id)
                db.add(score)
            score.criterion_scores = result.criterion_scores
            score.total_score = result.total_score
            score.rationale = result.summary
            score.model = result.model
            failed_required = scoring.failed_required_criteria(result.criterion_scores, job.criteria)
            candidate.status = "filtered" if failed_required else "scored"
            candidate.error = (
                "Zorunlu kriter eşiğinin altında: " + ", ".join(failed_required)
                if failed_required
                else None
            )
            _finish_run_item(db, uuid.UUID(run_id))
        except Exception as exc:  # candidate errors are recorded; the remaining batch continues
            candidate.status = original_status
            candidate.error = f"Puanlama: {type(exc).__name__}: {exc}"
            _finish_run_item(db, uuid.UUID(run_id), error=candidate.error)
        db.commit()


@celery_app.task(name="app.workers.ocr_candidate")
def ocr_candidate(candidate_id: str, run_id: str) -> None:
    """OCR one scanned PDF and return it to the normal parsed-candidate flow."""
    with SessionLocal() as db:
        candidate = db.get(Candidate, uuid.UUID(candidate_id))
        if candidate is None or candidate.status != "ocr_processing":
            return
        try:
            pdf_bytes = storage.download_cv(candidate.file_path)
            candidate.raw_text = ocr.extract_pdf_text(scoring.get_llm_client(), pdf_bytes)
            candidate.masked_text = mask_pii(candidate.raw_text)
            try:
                candidate.embedding = embeddings.embed_candidate(candidate.masked_text)
                candidate.status = "embedded"
                candidate.error = None
            except Exception as exc:  # OCR succeeded; scoring can use the extracted text
                candidate.status = "parsed"
                candidate.error = f"Embedding: {type(exc).__name__}: {exc}"
            _finish_run_item(db, uuid.UUID(run_id))
        except Exception as exc:  # retain needs_ocr so the user can retry
            candidate.status = "needs_ocr"
            candidate.error = f"OCR: {type(exc).__name__}: {exc}"
            _finish_run_item(db, uuid.UUID(run_id), error=candidate.error)
        db.commit()


@celery_app.task(name="app.workers.embed_candidate")
def embed_candidate(candidate_id: str, run_id: str, original_status: str) -> None:
    """Backfill a missing vector without changing an already scored candidate's state."""
    with SessionLocal() as db:
        candidate = db.get(Candidate, uuid.UUID(candidate_id))
        if candidate is None or candidate.status != "embedding":
            return
        try:
            if not candidate.masked_text:
                candidate.masked_text = mask_pii(candidate.raw_text or "")
            candidate.embedding = embeddings.embed_candidate(candidate.masked_text or "")
            candidate.status = (
                "embedded" if original_status in {"parsed", "embedded"} else original_status
            )
            candidate.error = None
            _finish_run_item(db, uuid.UUID(run_id))
        except Exception as exc:
            candidate.status = original_status
            candidate.error = f"Embedding: {type(exc).__name__}: {exc}"
            _finish_run_item(db, uuid.UUID(run_id), error=candidate.error)
        db.commit()


@celery_app.task(name="app.workers.process_candidate")
def process_candidate(candidate_id: str) -> None:
    """Download and parse a stored CV outside the HTTP request."""
    with SessionLocal() as db:
        candidate = db.get(Candidate, uuid.UUID(candidate_id))
        if candidate is None or candidate.status not in {"uploaded", "processing"}:
            return
        candidate.status = "processing"
        db.commit()
        try:
            data = storage.download_cv(candidate.file_path)
            result = parse_cv(data, Path(candidate.original_filename).name)
            candidate.raw_text = result.text
            candidate.masked_text = mask_pii(result.text)
            if result.needs_ocr:
                candidate.status = "needs_ocr"
                candidate.error = None
            else:
                try:
                    candidate.embedding = embeddings.embed_candidate(candidate.masked_text)
                    candidate.status = "embedded"
                    candidate.error = None
                except Exception as exc:  # scoring can still proceed without a vector
                    candidate.status = "parsed"
                    candidate.error = f"Embedding: {type(exc).__name__}: {exc}"
            _finish_candidate(db, candidate)
        except Exception as exc:  # one broken file must not stop the batch
            candidate.status = "failed"
            candidate.error = f"{type(exc).__name__}: {exc}"
            _finish_candidate(db, candidate, error=str(exc))
        db.commit()
