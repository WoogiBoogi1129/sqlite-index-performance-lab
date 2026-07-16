from __future__ import annotations

import platform
import sqlite3
import sys
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import BenchmarkRequest, CompareRequest, ExplainRequest
from src.benchmark import run_benchmark
from src.config import STRATEGY_NAMES
from src.index_strategies import STRATEGIES
from src.queries import QUERIES

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

app = FastAPI(
    title="SQLite Index Performance Lab",
    version="1.0.0",
    description="Run reproducible SQLite index benchmarks without saving result files.",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


EXPERIMENT_GUIDES: dict[str, dict[str, str]] = {
    "author_lookup": {
        "title": "작성자 검색: 결과가 적을 때 인덱스가 빛나는가",
        "question": "특정 작성자의 질문처럼 결과가 적은 조건에서 단일 인덱스가 조회 시간을 줄이는지 확인합니다.",
        "expected": "single_index와 over_indexed는 idx_questions_author를 사용해 SEARCH가 나올 가능성이 큽니다.",
    },
    "status_lookup": {
        "title": "답변 완료 검색: 결과가 많을 때도 인덱스가 유리한가",
        "question": "answered처럼 많은 행이 matching되는 낮은 선택도 조건에서 인덱스 효과가 제한되는지 확인합니다.",
        "expected": "over_indexed는 status 인덱스를 사용할 수 있지만, 결과 행이 많아 조회 시간 차이가 작을 수 있습니다.",
    },
    "date_range": {
        "title": "날짜 범위 검색: 범위 조건은 어떤 인덱스를 쓰는가",
        "question": "created_at 범위 검색에서 날짜 관련 인덱스가 있는 전략과 없는 전략을 비교합니다.",
        "expected": "over_indexed는 created_at 인덱스를 사용하고, composite_index는 상황에 따라 복합 인덱스를 스캔할 수 있습니다.",
    },
    "subject_date_range": {
        "title": "과목+날짜 검색: 복합 인덱스가 필요한 순간",
        "question": "subject와 created_at을 함께 쓰는 쿼리에서 (subject, created_at) 복합 인덱스의 효과를 봅니다.",
        "expected": "composite_index와 over_indexed가 idx_questions_subject_created를 사용해 SEARCH가 나올 가능성이 큽니다.",
    },
    "recent_subject_questions": {
        "title": "최근 질문 정렬: 필터링과 정렬을 함께 볼 때",
        "question": "특정 과목의 최근 질문 50개를 찾을 때 복합 인덱스가 정렬 비용에도 도움을 주는지 확인합니다.",
        "expected": "복합 인덱스가 subject 필터와 created_at 정렬에 함께 영향을 줄 수 있습니다.",
    },
}


def build_interpretation(results: list[dict[str, object]], query_name: str) -> dict[str, object]:
    guide = EXPERIMENT_GUIDES[query_name]
    fastest = min(results, key=lambda row: float(row["median_ms"]))
    smallest = min(results, key=lambda row: int(row["database_bytes"]))
    highest_insert = max(results, key=lambda row: float(row["insert_ms"]))
    search_strategies = [row["strategy"] for row in results if row["uses_search"]]
    scan_strategies = [row["strategy"] for row in results if row["uses_scan"] and not row["uses_search"]]
    return {
        **guide,
        "fastest_strategy": fastest["strategy"],
        "smallest_database_strategy": smallest["strategy"],
        "highest_insert_cost_strategy": highest_insert["strategy"],
        "search_strategies": search_strategies,
        "scan_strategies": scan_strategies,
        "takeaway": (
            "인덱스가 사용되었는지와 실제 시간이 항상 같은 방향으로만 움직이지는 않습니다. "
            "조회 시간, 결과 행 수, 삽입 시간, 저장 공간을 함께 비교하세요."
        ),
    }


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "SQLite Index Performance Lab",
        "description": "Compare SQLite index strategies with query plans, lookup time, insert cost, and storage.",
        "lab": "/lab",
        "docs": "/docs",
    }


@app.get("/lab", include_in_schema=False)
def lab() -> FileResponse:
    return FileResponse(STATIC_DIR / "lab.html")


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


@app.post("/benchmark/compare")
def compare_benchmark(request: CompareRequest) -> dict[str, object]:
    results = run_benchmark(
        row_count=request.row_count,
        repeats=request.repeats,
        warmups=request.warmups,
        strategies=STRATEGY_NAMES,
        query_names=(request.query_name,),
        cleanup=True,
    )
    result_dicts = [asdict(result) for result in results]
    return {
        "experiment": EXPERIMENT_GUIDES[request.query_name],
        "request": request.model_dump(),
        "strategies": list(STRATEGY_NAMES),
        "results": result_dicts,
        "interpretation": build_interpretation(result_dicts, request.query_name),
    }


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
