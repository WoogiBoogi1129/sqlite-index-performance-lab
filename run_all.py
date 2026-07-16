from __future__ import annotations

import argparse
import sqlite3
import sys

from src.benchmark import BenchmarkResult, run_benchmark
from src.config import (
    DEFAULT_REPEATS,
    DEFAULT_ROW_COUNT,
    DEFAULT_SEED,
    DEFAULT_WARMUPS,
    FAST_REPEATS,
    FAST_ROW_COUNT,
    FULL_ROW_COUNT,
    INSERT_ROW_COUNT,
)
from src.scale_study import DEFAULT_SCALE_ROWS, ScaleStudyResult, run_scale_study
from src.visualization import show_plots


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the SQLite index performance lab.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fast", action="store_true", help="Run 10,000-row quick experiment.")
    mode.add_argument("--full", action="store_true", help="Run 500,000-row full experiment.")
    mode.add_argument("--scale-study", action="store_true", help="Compare default or selected row scales.")
    parser.add_argument("--rows", type=int, help="Override row count, useful for CI smoke tests.")
    parser.add_argument(
        "--scale-rows",
        type=int,
        nargs="+",
        default=list(DEFAULT_SCALE_ROWS),
        help="Row counts for --scale-study, for example: --scale-rows 10000 50000 100000.",
    )
    parser.add_argument("--repeats", type=int, help="Measured repeats per query.")
    parser.add_argument("--warmups", type=int, help="Warm-cache executions before measurement.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Random seed.")
    parser.add_argument("--insert-count", type=int, default=INSERT_ROW_COUNT, help="Rows for insert test.")
    parser.add_argument("--show-plots", action="store_true", help="Display matplotlib charts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove DBs created by this run.")
    return parser.parse_args()


def choose_row_count(args: argparse.Namespace) -> int:
    if args.rows is not None:
        return args.rows
    if args.fast:
        return FAST_ROW_COUNT
    if args.full:
        return FULL_ROW_COUNT
    return DEFAULT_ROW_COUNT


def choose_repeats(args: argparse.Namespace) -> int:
    if args.repeats is not None:
        return args.repeats
    if args.fast:
        return FAST_REPEATS
    return DEFAULT_REPEATS


def print_query_table(query_name: str, rows: list[BenchmarkResult]) -> None:
    print()
    print(f"Query: {query_name}")
    print(
        "Strategy          Median(ms)  P95(ms)  Insert Median  Insert P95  "
        "Size(MB)  Plan                         Used indexes"
    )
    print("-" * 126)
    for result in rows:
        used_indexes = ", ".join(result.used_indexes) if result.used_indexes else "-"
        print(
            f"{result.strategy:<18}"
            f"{result.median_ms:>10.3f}"
            f"{result.p95_ms:>9.3f}"
            f"{result.insert_median_ms:>15.3f}"
            f"{result.insert_p95_ms:>12.3f}"
            f"{result.database_mb:>10.2f}  "
            f"{result.query_plan_summary:<28}  "
            f"{used_indexes}"
        )


def print_summary(results: list[BenchmarkResult]) -> None:
    by_query: dict[str, list[BenchmarkResult]] = {}
    for result in results:
        by_query.setdefault(result.query_name, []).append(result)
    for query_name, rows in by_query.items():
        print_query_table(query_name, rows)


def format_speedup(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}x"


def print_scale_table(results: list[ScaleStudyResult]) -> None:
    print()
    print("Scale study")
    print(
        "Rows      Query                     Strategy          Median(ms)  P95(ms)  "
        "Speedup  Plan                         Used indexes                 Result rows"
    )
    print("-" * 150)
    for result in results:
        used_indexes = ", ".join(result.used_indexes) if result.used_indexes else "-"
        print(
            f"{result.row_count:>8,}  "
            f"{result.query_name:<24}  "
            f"{result.strategy:<18}"
            f"{result.median_ms:>10.3f}"
            f"{result.p95_ms:>9.3f}  "
            f"{format_speedup(result.speedup):>7}  "
            f"{result.query_plan_summary:<28}  "
            f"{used_indexes:<29}"
            f"{result.result_count:>11,}"
        )


def run() -> None:
    args = parse_args()
    row_count = choose_row_count(args)
    repeats = choose_repeats(args)
    warmups = DEFAULT_WARMUPS if args.warmups is None else args.warmups
    if row_count < 1:
        raise ValueError("row count must be positive")
    if repeats < 1:
        raise ValueError("repeats must be positive")
    if warmups < 0:
        raise ValueError("warmups cannot be negative")
    if any(row_count < 1 for row_count in args.scale_rows):
        raise ValueError("scale row counts must be positive")

    print("SQLite Index Performance Lab")
    if args.scale_study:
        print(f"Scale rows: {', '.join(f'{value:,}' for value in args.scale_rows)}")
    else:
        print(f"Rows: {row_count:,}")
    print(f"Warmups: {warmups}, repeats: {repeats}, seed: {args.seed}")
    print("Insert timing: repeated batches of up to 2,000 rows (default 10,000 rows = 5 batches).")
    print(f"SQLite: {sqlite3.sqlite_version}")
    print("Results are printed only; CSV, JSON, PNG, and DB files are not saved to Git.")

    if args.scale_study:
        scale_results = run_scale_study(
            row_counts=tuple(args.scale_rows),
            repeats=repeats,
            warmups=warmups,
            seed=args.seed,
            cleanup=args.cleanup,
            insert_count=args.insert_count,
        )
        print_scale_table(scale_results)
        return

    results = run_benchmark(
        row_count=row_count,
        repeats=repeats,
        warmups=warmups,
        seed=args.seed,
        cleanup=args.cleanup,
        insert_count=args.insert_count,
    )
    print_summary(results)
    if args.show_plots:
        show_plots(results)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("Interrupted by user.", file=sys.stderr)
        raise
