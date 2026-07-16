"""Benchmark orchestration for query timing, insert cost, and storage size."""

from __future__ import annotations

import random
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from src.config import DEFAULT_SEED, INSERT_ROW_COUNT, RUNTIME_DIR, STRATEGY_NAMES
from src.database import (
    cleanup_files,
    connect_database,
    create_database,
    database_size_bytes,
    insert_question_rows,
    row_count as count_rows,
)
from src.explain import QueryPlan, explain_query_plan
from src.generate_data import make_rows
from src.index_strategies import apply_strategy
from src.queries import QUERIES, QuerySpec, ensure_query_name, select_query_parameters
from src.statistics import TimingSummary, summarize

INSERT_BATCH_SIZE = 2_000


@dataclass(frozen=True)
class BenchmarkResult:
    strategy: str
    query_name: str
    row_count: int
    warmups: int
    repeats: int
    mean_ms: float
    median_ms: float
    p95_ms: float
    min_ms: float
    max_ms: float
    result_count: int
    index_creation_ms: float
    insert_ms: float
    insert_total_ms: float
    insert_mean_ms: float
    insert_median_ms: float
    insert_p95_ms: float
    insert_min_ms: float
    insert_max_ms: float
    insert_batch_count: int
    inserted_row_count: int
    database_bytes: int
    database_mb: float
    size_increase_bytes: int
    size_increase_percent: float
    query_plan_raw: list[str]
    query_plan_summary: str
    uses_scan: bool
    uses_search: bool
    uses_covering_index: bool
    uses_temp_btree: bool
    used_indexes: list[str]


@dataclass(frozen=True)
class InsertMeasurement:
    summary: TimingSummary
    total_ms: float
    batch_count: int
    inserted_row_count: int


def _time_query(
    connection,
    query: QuerySpec,
    parameters: tuple[object, ...],
    repeats: int,
    warmups: int,
) -> tuple[TimingSummary, int]:
    result_count = 0
    for _ in range(warmups):
        connection.execute(query.sql, parameters).fetchall()

    raw_ms: list[float] = []
    for _ in range(repeats):
        started = time.perf_counter_ns()
        rows = connection.execute(query.sql, parameters).fetchall()
        raw_ms.append((time.perf_counter_ns() - started) / 1_000_000)
        result_count = len(rows)
    return summarize(raw_ms), result_count


def measure_insert_cost(
    connection,
    row_count: int,
    insert_count: int = INSERT_ROW_COUNT,
    *,
    seed: int = DEFAULT_SEED,
    batch_size: int = INSERT_BATCH_SIZE,
) -> InsertMeasurement:
    """Insert identical generated rows in measured transaction batches."""

    if insert_count < 1:
        raise ValueError("insert_count must be positive")
    if batch_size < 1:
        raise ValueError("batch_size must be positive")

    new_rows = make_rows(insert_count, seed=seed + 10_000, start_id=row_count + 1)
    batch_times_ms: list[float] = []
    for start in range(0, insert_count, batch_size):
        batch = new_rows[start : start + batch_size]
        started = time.perf_counter_ns()
        insert_question_rows(connection, batch)
        batch_times_ms.append((time.perf_counter_ns() - started) / 1_000_000)

    expected = row_count + insert_count
    actual = count_rows(connection)
    if actual != expected:
        raise AssertionError(f"Expected {expected} rows after insert, got {actual}")
    summary = summarize(batch_times_ms)
    return InsertMeasurement(
        summary=summary,
        total_ms=sum(batch_times_ms),
        batch_count=len(batch_times_ms),
        inserted_row_count=actual - row_count,
    )


def rows_for_comparison(query: QuerySpec, rows: list[tuple[object, ...]]) -> list[tuple[object, ...]]:
    if query.order_sensitive:
        return rows
    return sorted(rows, key=lambda row: row[0])


def assert_query_rows_match(
    query: QuerySpec,
    baseline_rows: list[tuple[object, ...]],
    candidate_rows: list[tuple[object, ...]],
    strategy: str,
) -> None:
    if rows_for_comparison(query, candidate_rows) != rows_for_comparison(query, baseline_rows):
        raise AssertionError(f"{query.name} returned different rows for {strategy}")


def compare_query_results(database_paths: dict[str, Path], query_name: str) -> None:
    baseline_rows: list[tuple[object, ...]] | None = None
    query = ensure_query_name(query_name)
    for strategy in STRATEGY_NAMES:
        with connect_database(database_paths[strategy]) as connection:
            parameters = select_query_parameters(connection)[query_name]
            rows = [tuple(row) for row in connection.execute(query.sql, parameters).fetchall()]
        if baseline_rows is None:
            baseline_rows = rows
        else:
            assert_query_rows_match(query, baseline_rows, rows, strategy)


def build_strategy_databases(
    row_count: int,
    runtime_dir: Path = RUNTIME_DIR,
    seed: int = DEFAULT_SEED,
) -> tuple[dict[str, Path], dict[str, float], list[Path]]:
    runtime_dir.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex[:12]
    paths: dict[str, Path] = {}
    index_times: dict[str, float] = {}
    created: list[Path] = []
    order = list(STRATEGY_NAMES)
    random.Random(seed).shuffle(order)
    for strategy in order:
        path = runtime_dir / f"lab-{run_id}-{strategy}.db"
        create_database(path, row_count=row_count, seed=seed)
        with connect_database(path) as connection:
            index_times[strategy] = apply_strategy(connection, strategy)
        paths[strategy] = path
        created.append(path)
    return paths, index_times, created


def run_benchmark(
    *,
    row_count: int,
    repeats: int,
    warmups: int,
    strategies: tuple[str, ...] = STRATEGY_NAMES,
    query_names: tuple[str, ...] = tuple(QUERIES),
    runtime_dir: Path = RUNTIME_DIR,
    seed: int = DEFAULT_SEED,
    cleanup: bool = False,
    insert_count: int = INSERT_ROW_COUNT,
) -> list[BenchmarkResult]:
    """Run the lab and return in-memory result models only."""

    database_paths, index_times, created_files = build_strategy_databases(row_count, runtime_dir, seed)
    try:
        for query_name in query_names:
            compare_query_results(database_paths, query_name)

        sizes: dict[str, int] = {}
        insert_measurements: dict[str, InsertMeasurement] = {}
        plans: dict[tuple[str, str], QueryPlan] = {}
        timings: dict[tuple[str, str], tuple[TimingSummary, int]] = {}
        measurement_strategies = [strategy for strategy in STRATEGY_NAMES if strategy in strategies]
        measurement_queries = [query_name for query_name in QUERIES if query_name in query_names]
        rng = random.Random(seed + 20_000)
        rng.shuffle(measurement_strategies)
        rng.shuffle(measurement_queries)

        for strategy in measurement_strategies:
            with connect_database(database_paths[strategy]) as connection:
                parameters_by_query = select_query_parameters(connection)
                for query_name in measurement_queries:
                    query = ensure_query_name(query_name)
                    parameters = parameters_by_query[query_name]
                    plans[(strategy, query_name)] = explain_query_plan(connection, query, parameters)
                    timings[(strategy, query_name)] = _time_query(
                        connection, query, parameters, repeats, warmups
                    )
                sizes[strategy] = database_size_bytes(connection)
                insert_measurements[strategy] = measure_insert_cost(
                    connection,
                    row_count,
                    insert_count,
                    seed=seed,
                )

        inserted_counts = {item.inserted_row_count for item in insert_measurements.values()}
        if len(inserted_counts) != 1:
            raise AssertionError(f"Strategies inserted different row counts: {inserted_counts}")

        if "no_index" not in sizes:
            with connect_database(database_paths["no_index"]) as connection:
                sizes["no_index"] = database_size_bytes(connection)
        no_index_size = sizes["no_index"]
        results: list[BenchmarkResult] = []
        output_queries = [query_name for query_name in QUERIES if query_name in query_names]
        output_strategies = [strategy for strategy in STRATEGY_NAMES if strategy in strategies]
        for query_name in output_queries:
            for strategy in output_strategies:
                summary, result_count = timings[(strategy, query_name)]
                plan = plans[(strategy, query_name)]
                insert = insert_measurements[strategy]
                size_bytes = sizes[strategy]
                increase_bytes = size_bytes - no_index_size
                increase_percent = 0.0 if no_index_size == 0 else increase_bytes / no_index_size * 100
                results.append(
                    BenchmarkResult(
                        strategy=strategy,
                        query_name=query_name,
                        row_count=row_count,
                        warmups=warmups,
                        repeats=repeats,
                        mean_ms=summary.mean_ms,
                        median_ms=summary.median_ms,
                        p95_ms=summary.p95_ms,
                        min_ms=summary.min_ms,
                        max_ms=summary.max_ms,
                        result_count=result_count,
                        index_creation_ms=index_times[strategy],
                        insert_ms=insert.summary.median_ms,
                        insert_total_ms=insert.total_ms,
                        insert_mean_ms=insert.summary.mean_ms,
                        insert_median_ms=insert.summary.median_ms,
                        insert_p95_ms=insert.summary.p95_ms,
                        insert_min_ms=insert.summary.min_ms,
                        insert_max_ms=insert.summary.max_ms,
                        insert_batch_count=insert.batch_count,
                        inserted_row_count=insert.inserted_row_count,
                        database_bytes=size_bytes,
                        database_mb=size_bytes / (1024 * 1024),
                        size_increase_bytes=increase_bytes,
                        size_increase_percent=increase_percent,
                        query_plan_raw=plan.raw,
                        query_plan_summary=plan.summary,
                        uses_scan=plan.uses_scan,
                        uses_search=plan.uses_search,
                        uses_covering_index=plan.uses_covering_index,
                        uses_temp_btree=plan.uses_temp_btree,
                        used_indexes=plan.used_indexes,
                    )
                )
        return results
    finally:
        if cleanup:
            cleanup_files(created_files, runtime_dir)
