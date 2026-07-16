from pathlib import Path

from src.benchmark import run_benchmark
from src.statistics import summarize


def test_statistics_include_p95_for_short_lists() -> None:
    summary = summarize([3.0, 1.0])

    assert summary.mean_ms == 2.0
    assert summary.median_ms == 2.0
    assert summary.p95_ms == 3.0


def test_benchmark_returns_memory_results_and_cleans_db_files(tmp_path: Path) -> None:
    results = run_benchmark(
        row_count=1_000,
        repeats=1,
        warmups=0,
        strategies=("no_index", "composite_index"),
        query_names=("subject_date_range",),
        runtime_dir=tmp_path,
        cleanup=True,
        insert_count=100,
    )

    assert len(results) == 2
    assert all(result.result_count > 0 for result in results)
    assert all(result.database_bytes > 0 for result in results)
    assert not list(tmp_path.glob("*.db"))
    assert not list(tmp_path.glob("*.csv"))
    assert not list(tmp_path.glob("*.json"))
    assert not list(tmp_path.glob("*.png"))
