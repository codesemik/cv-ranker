from datetime import datetime, timezone
import csv
import io
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from google import genai
from sqlalchemy import case, select, update
from sqlalchemy.orm import Session

from app.core.auth import get_current_owner
from app.core.config import settings
from app.core.db import get_db
from app.models import Candidate, Job, ProcessingRun, Score
from app.schemas.candidate import RunOut
from app.schemas.score import RankedCandidate
from app.services import embeddings, scoring
from app.workers.tasks import score_candidate

router = APIRouter(tags=["scoring"])
logger = logging.getLogger(__name__)


def llm_client() -> genai.Client:
    """Anahtar yoksa istek boşuna yola çıkmadan anlaşılır bir hata ver."""
    if not settings.gemini_api_key:
        raise HTTPException(
            503,
            "GEMINI_API_KEY boş. Anahtarı .env dosyasına yaz ve `docker compose up -d` ile "
            "backend'i yeniden oluştur.",
        )
    return scoring.get_llm_client()


def _get_job_or_404(db: Session, job_id: uuid.UUID, owner: uuid.UUID) -> Job:
    job = db.get(Job, job_id)
    if job is None or job.owner_id != owner:
        raise HTTPException(404, "İlan bulunamadı")
    return job


@router.post("/jobs/{job_id}/score", response_model=RunOut, status_code=202)
def score_job(
    job_id: uuid.UUID,
    rescore: bool = Query(False, description="True ise daha önce puanlananlar da yeniden puanlanır"),
    limit: int = Query(1000, ge=1, le=1000, description="Bir işte en fazla kaç aday kuyruğa alınsın"),
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
    _: genai.Client = Depends(llm_client),
):
    """Puanlanabilir adayları kuyruğa gönderir; durum `/runs/{id}` üzerinden izlenir."""
    job = _get_job_or_404(db, job_id, owner)
    if not job.criteria:
        raise HTTPException(422, "İlanda kriter yok. Önce PUT /jobs/{id}/criteria ile kriter ekle.")

    statuses = (
        ["parsed", "embedded", "scored", "filtered"]
        if rescore
        else ["parsed", "embedded"]
    )
    try:
        job_embedding = embeddings.embed_job(job.title, job.description, job.criteria)
        sort_by_similarity = True
    except Exception:
        logger.exception("Job embedding failed; falling back to upload order")
        job_embedding = None
        sort_by_similarity = False
    stmt = (
        select(Candidate)
        .where(
            Candidate.job_id == job_id,
            Candidate.owner_id == owner,
            Candidate.status.in_(statuses),
        )
    )
    if sort_by_similarity:
        stmt = stmt.order_by(
            Candidate.embedding.cosine_distance(job_embedding).asc().nulls_last()
        )
    else:
        stmt = stmt.order_by(Candidate.created_at)
    batch = db.scalars(stmt.limit(limit).with_for_update(skip_locked=True)).all()
    previous_status = {candidate.id: candidate.status for candidate in batch}
    run = ProcessingRun(
        owner_id=owner,
        job_id=job_id,
        status="running" if batch else "done",
        total=len(batch),
        finished_at=None if batch else datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    for candidate in batch:
        candidate.status = "scoring"
        candidate.error = None
    db.commit()

    for candidate in batch:
        try:
            score_candidate.delay(
                str(candidate.id), str(run.id), previous_status[candidate.id]
            )
        except Exception as exc:  # broker failure releases candidate so the user can retry
            candidate.status = previous_status[candidate.id]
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


@router.get("/jobs/{job_id}/ranking", response_model=list[RankedCandidate])
def ranking(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Puanlanmış adaylar, toplam puana göre azalan sırada (gerekçeleriyle)."""
    _get_job_or_404(db, job_id, owner)
    stmt = (
        select(Candidate, Score)
        .join(Score, Score.candidate_id == Candidate.id)
        .where(
            Candidate.job_id == job_id,
            Candidate.owner_id == owner,
            Candidate.status == "scored",
        )
        .order_by(Score.total_score.desc(), Candidate.original_filename)
    )
    return [
        RankedCandidate(
            rank=i,
            candidate_id=c.id,
            original_filename=c.original_filename,
            total_score=float(s.total_score),
            summary=s.rationale,
            criterion_scores=s.criterion_scores,
        )
        for i, (c, s) in enumerate(db.execute(stmt).all(), start=1)
    ]


@router.get("/jobs/{job_id}/ranking.csv")
def export_ranking_csv(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    owner: uuid.UUID = Depends(get_current_owner),
):
    """Export the owner's visible ranking as spreadsheet-safe UTF-8 CSV."""
    _get_job_or_404(db, job_id, owner)
    stmt = (
        select(Candidate, Score)
        .join(Score, Score.candidate_id == Candidate.id)
        .where(Candidate.job_id == job_id, Candidate.owner_id == owner,
               Candidate.status == "scored")
        .order_by(Score.total_score.desc(), Candidate.original_filename)
    )
    rows = db.execute(stmt).all()
    criteria = sorted({
        item.get("criterion", "")
        for _, score in rows
        for item in (score.criterion_scores or [])
    })
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    def safe_cell(value):
        value = "" if value is None else str(value)
        if value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    writer.writerow(
        ["rank", "candidate_id", "filename", "model_score", "summary"]
        + [safe_cell(c) for c in criteria]
    )

    for rank, (candidate, score) in enumerate(rows, start=1):
        by_criterion = {item.get("criterion"): item for item in (score.criterion_scores or [])}
        writer.writerow([
            rank, str(candidate.id), safe_cell(candidate.original_filename),
            float(score.total_score),
            safe_cell(score.rationale),
            *[
                safe_cell(
                    f"{by_criterion[name].get('score', '')}/"
                    f"{by_criterion[name].get('max', '')}: {by_criterion[name].get('rationale', '')}"
                ) if name in by_criterion else ""
                for name in criteria
            ],
        ])
    content = "\ufeff" + buffer.getvalue()
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="ranking-{job_id}.csv"'},
    )
