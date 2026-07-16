"""Scale-study helpers for comparing index effects across data sizes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.benchmark import run_benchmark
from src.config import (
    DEFAULT_SEED,
    DEFAULT_WARMUPS,
    INSERT_ROW_COUNT,
    RUNTIME_DIR,
    STRATEGY_NAMES,
)
from src.queries import QUERIES

DEFAULT_SCALE_ROWS = (10_000, 50_000, 100_000)


@dataclass(frozen=True)
class ScaleStudyResult:
    row_count: int
    query_name: str
    strategy: str
    median_ms: float
    p95_ms: float
    speedup: float | None
    query_plan_summary: str
    used_indexes: list[str]
    result_count: int


def calculate_speedup(no_index_median_ms: float, strategy_median_ms: float) -> float | None:
    """Return baseline-relative speedup, avoiding invalid zero divisions."""

    if no_index_median_ms <= 0 or strategy_median_ms <= 0:
        return None
    return no_index_median_ms / strategy_median_ms


def run_scale_study(
    *,
    row_counts: tuple[int, ...] = DEFAULT_SCALE_ROWS,
    repeats: int,
    warmups: int = DEFAULT_WARMUPS,
    seed: int = DEFAULT_SEED,
    strategies: tuple[str, ...] = STRATEGY_NAMES,
    query_names: tuple[str, ...] = tuple(QUERIES),
    runtime_dir: Path = RUNTIME_DIR,
    cleanup: bool = False,
    insert_count: int = INSERT_ROW_COUNT,
) -> list[ScaleStudyResult]:
    """Run each requested row count and return normalized comparison rows."""

    if not row_counts:
        raise ValueError("row_counts must not be empty")
    if any(row_count < 1 for row_count in row_counts):
        raise ValueError("row_counts must be positive")

    scale_results: list[ScaleStudyResult] = []
    for row_count in row_counts:
        benchmark_results = run_benchmark(
            row_count=row_count,
            repeats=repeats,
            warmups=warmups,
            strategies=strategies,
            query_names=query_names,
            runtime_dir=runtime_dir,
            seed=seed,
            cleanup=cleanup,
            insert_count=insert_count,
        )
        baselines = {
            result.query_name: result.median_ms
            for result in benchmark_results
            if result.strategy == "no_index"
        }
        for result in benchmark_results:
            scale_results.append(
                ScaleStudyResult(
                    row_count=result.row_count,
                    query_name=result.query_name,
                    strategy=result.strategy,
                    median_ms=result.median_ms,
                    p95_ms=result.p95_ms,
                    speedup=calculate_speedup(
                        baselines.get(result.query_name, 0.0),
                        result.median_ms,
                    ),
                    query_plan_summary=result.query_plan_summary,
                    used_indexes=result.used_indexes,
                    result_count=result.result_count,
                )
            )
    return scale_results
