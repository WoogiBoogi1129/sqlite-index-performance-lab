from __future__ import annotations

import platform
import sqlite3
import sys
from dataclasses import asdict

from fastapi import FastAPI

from app.schemas import BenchmarkRequest, ExplainRequest
from src.benchmark import run_benchmark
from src.index_strategies import STRATEGIES
from src.queries import QUERIES

app = FastAPI(
    title="SQLite Index Performance Lab",
    version="1.0.0",
    description="Run reproducible SQLite index benchmarks without saving result files.",
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "SQLite Index Performance Lab",
        "description": "Compare SQLite index strategies with query plans, lookup time, insert cost, and storage.",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "executable": sys.implementation.name,
    }


@app.get("/strategies")
def strategies() -> list[dict[str, object]]:
    return [
        {
            "name": strategy.name,
            "description": strategy.description,
            "index_count": len(strategy.statements),
            "statements": list(strategy.statements),
        }
        for strategy in STRATEGIES.values()
    ]


@app.get("/queries")
def queries() -> list[dict[str, str]]:
    return [
        {"name": query.name, "sql": query.sql, "purpose": query.purpose}
        for query in QUERIES.values()
    ]


@app.post("/benchmark")
def benchmark(request: BenchmarkRequest) -> dict[str, object]:
    results = run_benchmark(
        row_count=request.row_count,
        repeats=request.repeats,
        warmups=request.warmups,
        strategies=(request.strategy,),
        query_names=(request.query_name,),
        cleanup=True,
    )
    return asdict(results[0])


@app.post("/explain")
def explain(request: ExplainRequest) -> dict[str, object]:
    results = run_benchmark(
        row_count=request.row_count,
        repeats=1,
        warmups=0,
        strategies=(request.strategy,),
        query_names=(request.query_name,),
        cleanup=True,
        insert_count=1_000,
    )
    result = results[0]
    return {
        "strategy": result.strategy,
        "query_name": result.query_name,
        "row_count": result.row_count,
        "query_plan_raw": result.query_plan_raw,
        "query_plan_summary": result.query_plan_summary,
        "uses_scan": result.uses_scan,
        "uses_search": result.uses_search,
        "uses_covering_index": result.uses_covering_index,
        "uses_temp_btree": result.uses_temp_btree,
        "used_indexes": result.used_indexes,
    }
