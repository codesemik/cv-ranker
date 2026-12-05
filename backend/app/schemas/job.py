import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


class Criterion(BaseModel):
    name: str = Field(min_length=1)
    description: str = ""
    weight: int = Field(default=3, ge=1, le=5)
    required: bool = False  # True ise sert filtre (Aşama 2)


def _unique_names(criteria: list[Criterion]) -> list[Criterion]:
    names = [c.name.strip().lower() for c in criteria]
    if len(names) != len(set(names)):
        raise ValueError("Kriter adları benzersiz olmalı")
    return criteria


# Puanlama kriter adıyla eşleştirme yaptığı için aynı ad iki kez olamaz.
CriteriaList = Annotated[list[Criterion], AfterValidator(_unique_names)]


class JobCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    criteria: CriteriaList = []


class JobOut(JobCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
