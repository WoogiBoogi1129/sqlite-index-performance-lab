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


def measure_insert_cost(connection, row_count: int, insert_count: int = INSERT_ROW_COUNT) -> float:
    new_rows = make_rows(insert_count, seed=DEFAULT_SEED + 10_000, start_id=row_count + 1)
    started = time.perf_counter_ns()
    insert_question_rows(connection, new_rows)
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
    expected = row_count + insert_count
    actual = count_rows(connection)
    if actual != expected:
        raise AssertionError(f"Expected {expected} rows after insert, got {actual}")
    return elapsed_ms


def compare_query_results(database_paths: dict[str, Path], query_name: str) -> None:
    baseline_rows: list[tuple[object, ...]] | None = None
    for strategy in STRATEGY_NAMES:
        with connect_database(database_paths[strategy]) as connection:
            parameters = select_query_parameters(connection)[query_name]
            query = ensure_query_name(query_name)
            rows = sorted(
                [tuple(row) for row in connection.execute(query.sql, parameters).fetchall()],
                key=lambda row: row[0],
            )
        if baseline_rows is None:
            baseline_rows = rows
        elif rows != baseline_rows:
            raise AssertionError(f"{query_name} returned different rows for {strategy}")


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
        insert_times: dict[str, float] = {}
        plans: dict[tuple[str, str], QueryPlan] = {}
        timings: dict[tuple[str, str], tuple[TimingSummary, int]] = {}

        for strategy in strategies:
            with connect_database(database_paths[strategy]) as connection:
                parameters_by_query = select_query_parameters(connection)
                for query_name in query_names:
                    query = ensure_query_name(query_name)
                    parameters = parameters_by_query[query_name]
                    plans[(strategy, query_name)] = explain_query_plan(connection, query, parameters)
                    timings[(strategy, query_name)] = _time_query(
                        connection, query, parameters, repeats, warmups
                    )
                sizes[strategy] = database_size_bytes(connection)
                insert_times[strategy] = measure_insert_cost(connection, row_count, insert_count)

        if "no_index" not in sizes:
            with connect_database(database_paths["no_index"]) as connection:
                sizes["no_index"] = database_size_bytes(connection)
        no_index_size = sizes["no_index"]
        results: list[BenchmarkResult] = []
        for query_name in query_names:
            for strategy in strategies:
                summary, result_count = timings[(strategy, query_name)]
                plan = plans[(strategy, query_name)]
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
                        insert_ms=insert_times[strategy],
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
