from pathlib import Path

from src.database import connect_database, create_database
from src.explain import explain_query_plan
from src.index_strategies import apply_strategy
from src.queries import ensure_query_name, select_query_parameters


def test_composite_query_uses_composite_index(tmp_path: Path) -> None:
    db_path = tmp_path / "lab.db"
    create_database(db_path, row_count=2_000, seed=42)

    with connect_database(db_path) as connection:
        apply_strategy(connection, "composite_index")
        query = ensure_query_name("subject_date_range")
        params = select_query_parameters(connection)[query.name]
        plan = explain_query_plan(connection, query, params)

    assert plan.uses_search
    assert "idx_questions_subject_created" in plan.used_indexes
    assert "idx_questions_subject_created" in plan.summary


def test_scan_and_search_are_distinguished(tmp_path: Path) -> None:
    db_path = tmp_path / "lab.db"
    create_database(db_path, row_count=1_000, seed=42)

    with connect_database(db_path) as connection:
        query = ensure_query_name("author_lookup")
        params = select_query_parameters(connection)[query.name]
        no_index_plan = explain_query_plan(connection, query, params)
        apply_strategy(connection, "single_index")
        indexed_plan = explain_query_plan(connection, query, params)

    assert no_index_plan.uses_scan
    assert indexed_plan.uses_search
