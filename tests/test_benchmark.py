from pathlib import Path

import pytest

from src.benchmark import assert_query_rows_match, measure_insert_cost, run_benchmark
from src.database import connect_database, create_database
from src.queries import QuerySpec, ensure_query_name, select_query_parameters
from src.scale_study import calculate_speedup, run_scale_study
from src.statistics import summarize


def test_statistics_include_p95_for_short_lists() -> None:
    summary = summarize([3.0, 1.0])

    assert summary.mean_ms == 2.0
    assert summary.median_ms == 2.0
    assert summary.p95_ms == 3.0


def test_statistics_for_insert_batches_are_calculated_from_all_values() -> None:
    summary = summarize([5.0, 1.0, 3.0, 2.0, 4.0])

    assert summary.mean_ms == 3.0
    assert summary.median_ms == 3.0
    assert summary.p95_ms == 5.0
    assert summary.min_ms == 1.0
    assert summary.max_ms == 5.0


def test_insert_measurement_uses_requested_batches(tmp_path: Path) -> None:
    db_path = tmp_path / "lab.db"
    create_database(db_path, row_count=1_000, seed=42)

    with connect_database(db_path) as connection:
        measurement = measure_insert_cost(
            connection,
            row_count=1_000,
            insert_count=4_000,
            seed=42,
            batch_size=1_000,
        )

    assert measurement.batch_count == 4
    assert measurement.inserted_row_count == 4_000
    assert measurement.total_ms >= measurement.summary.max_ms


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


def test_insert_stats_are_returned_for_each_strategy(tmp_path: Path) -> None:
    results = run_benchmark(
        row_count=1_000,
        repeats=1,
        warmups=0,
        runtime_dir=tmp_path,
        cleanup=True,
        insert_count=4_000,
        query_names=("author_lookup",),
    )

    assert {result.inserted_row_count for result in results} == {4_000}
    assert {result.insert_batch_count for result in results} == {2}
    assert all(result.insert_ms == result.insert_median_ms for result in results)
    assert all(result.insert_min_ms <= result.insert_median_ms <= result.insert_max_ms for result in results)


def test_scale_study_runs_all_requested_rows_and_cleans_up(tmp_path: Path) -> None:
    results = run_scale_study(
        row_counts=(1_000, 2_000),
        repeats=1,
        warmups=0,
        query_names=("author_lookup",),
        runtime_dir=tmp_path,
        cleanup=True,
        insert_count=100,
    )

    assert {result.row_count for result in results} == {1_000, 2_000}
    assert {result.query_name for result in results} == {"author_lookup"}
    assert all(result.speedup is None or result.speedup > 0 for result in results)
    assert calculate_speedup(10.0, 2.0) == 5.0
    assert calculate_speedup(0.0, 2.0) is None
    assert not list(tmp_path.glob("*.db"))
    assert not list(tmp_path.glob("*.csv"))
    assert not list(tmp_path.glob("*.json"))
    assert not list(tmp_path.glob("*.png"))


def test_recent_subject_questions_order_is_deterministic(tmp_path: Path) -> None:
    db_path = tmp_path / "lab.db"
    create_database(db_path, row_count=2_000, seed=42)
    query = ensure_query_name("recent_subject_questions")

    with connect_database(db_path) as connection:
        params = select_query_parameters(connection)[query.name]
        rows = [tuple(row) for row in connection.execute(query.sql, params).fetchall()]

    assert query.order_sensitive is True
    assert rows == sorted(rows, key=lambda row: (row[4], row[0]), reverse=True)


def test_order_sensitive_comparison_detects_reordered_rows() -> None:
    query = QuerySpec(
        name="recent_subject_questions",
        sql="SELECT * FROM questions ORDER BY created_at DESC, id DESC",
        purpose="test",
        order_sensitive=True,
    )
    baseline = [(2, "2024-01-02"), (1, "2024-01-01")]
    candidate = list(reversed(baseline))

    with pytest.raises(AssertionError):
        assert_query_rows_match(query, baseline, candidate, "single_index")


def test_order_insensitive_comparison_allows_same_row_set() -> None:
    query = QuerySpec(
        name="author_lookup",
        sql="SELECT * FROM questions WHERE author_id = ?",
        purpose="test",
    )
    baseline = [(2, "b"), (1, "a")]
    candidate = [(1, "a"), (2, "b")]

    assert_query_rows_match(query, baseline, candidate, "single_index")
