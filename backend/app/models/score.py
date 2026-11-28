import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Score(Base):
    """Kriter bazlı puanlar LLM'den gelir, toplam puanı kod hesaplar."""

    __tablename__ = "scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), unique=True
    )
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    # [{"criterion": "Python", "score": 4, "max": 5, "rationale": "..."}]
    criterion_scores: Mapped[list] = mapped_column(JSONB)
    total_score: Mapped[float] = mapped_column(Numeric(5, 2), index=True)
    rationale: Mapped[str | None] = mapped_column(Text)  # genel özet gerekçe
    model: Mapped[str | None] = mapped_column(Text)  # hangi Claude modeli puanladı
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
