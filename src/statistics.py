"""Small statistics helpers for benchmark timings."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass


@dataclass(frozen=True)
class TimingSummary:
    mean_ms: float
    median_ms: float
    p95_ms: float
    min_ms: float
    max_ms: float


def summarize(values: list[float]) -> TimingSummary:
    """Compute stable timing statistics, including p95 for short lists."""

    if not values:
        raise ValueError("Cannot summarize an empty timing list")
    ordered = sorted(values)
    index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return TimingSummary(
        mean_ms=statistics.fmean(ordered),
        median_ms=statistics.median(ordered),
        p95_ms=ordered[index],
        min_ms=ordered[0],
        max_ms=ordered[-1],
    )
