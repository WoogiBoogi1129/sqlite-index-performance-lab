from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

StrategyName = Literal["no_index", "single_index", "composite_index", "over_indexed"]
QueryName = Literal[
    "author_lookup",
    "status_lookup",
    "date_range",
    "subject_date_range",
    "recent_subject_questions",
]


class BenchmarkRequest(BaseModel):
    row_count: int = Field(default=10_000, ge=1_000, le=500_000)
    repeats: int = Field(default=10, ge=1, le=50)
    warmups: int = Field(default=5, ge=0, le=20)
    strategy: StrategyName
    query_name: QueryName


class ExplainRequest(BaseModel):
    row_count: int = Field(default=10_000, ge=1_000, le=500_000)
    strategy: StrategyName
    query_name: QueryName


class CompareRequest(BaseModel):
    row_count: int = Field(default=10_000, ge=1_000, le=100_000)
    repeats: int = Field(default=5, ge=1, le=20)
    warmups: int = Field(default=2, ge=0, le=10)
    query_name: QueryName = "subject_date_range"
