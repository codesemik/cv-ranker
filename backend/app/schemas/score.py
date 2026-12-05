import uuid

from pydantic import BaseModel


class CriterionScoreOut(BaseModel):
    criterion: str
    score: int
    max: int
    weight: int
    rationale: str


class RankedCandidate(BaseModel):
    rank: int
    candidate_id: uuid.UUID
    original_filename: str
    total_score: float
    summary: str | None
    criterion_scores: list[CriterionScoreOut]


class ScoreOutcome(BaseModel):
    candidate_id: uuid.UUID
    original_filename: str
    ok: bool
    total_score: float | None = None
    error: str | None = None


class ScoreRunResult(BaseModel):
    scored: int
    failed: int
    remaining: int  # bu istekte sıra gelmeyen, hâlâ puanlanmamış aday sayısı
    outcomes: list[ScoreOutcome]
