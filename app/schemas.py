from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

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


class ScaleRequest(BaseModel):
    row_counts: list[int] = Field(default_factory=lambda: [10_000, 50_000, 100_000], min_length=1, max_length=3)
    repeats: int = Field(default=3, ge=1, le=10)
    warmups: int = Field(default=1, ge=0, le=5)
    query_name: QueryName = "subject_date_range"

    @model_validator(mode="after")
    def validate_row_counts(self) -> "ScaleRequest":
        if any(row_count < 1_000 or row_count > 100_000 for row_count in self.row_counts):
            raise ValueError("row_counts must be between 1,000 and 100,000")
        if sum(self.row_counts) > 160_000:
            raise ValueError("row_counts total must be 160,000 or less")
        return self
