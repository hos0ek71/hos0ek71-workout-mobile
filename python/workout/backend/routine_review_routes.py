"""Strict input schemas for the routine review contract."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


RoutineId = Annotated[str, Field(min_length=1, max_length=30)]
CandidateId = Annotated[str, Field(min_length=1, max_length=64)]


class ReviewRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')


class Profile(ReviewRequest):
    goal: Literal['strength', 'hypertrophy', 'maintenance']
    priority: Literal['balanced', 'chest', 'shoulders', 'back', 'legs', 'arms', 'core']
    weekly_plan: list[RoutineId] = Field(default_factory=list, max_length=7)


class Analyze(ReviewRequest):
    routine: RoutineId
    profile: Profile


class Selection(ReviewRequest):
    analysis_id: str = Field(pattern=r'^[a-f0-9]{32}$')
    selection_revision: int = Field(ge=0, le=2**31-1)


class Preview(Selection):
    selected_ids: list[CandidateId] = Field(max_length=64)
