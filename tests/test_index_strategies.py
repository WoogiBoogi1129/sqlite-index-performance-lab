from pathlib import Path

from src.database import connect_database, create_database
from src.index_strategies import apply_strategy, list_indexes


def make_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "lab.db"
    create_database(db_path, row_count=1_000, seed=42)
    return db_path


def test_strategy_creates_expected_indexes(tmp_path: Path) -> None:
    db_path = make_db(tmp_path)

    with connect_database(db_path) as connection:
        apply_strategy(connection, "single_index")
        assert list_indexes(connection) == ["idx_questions_author"]

        apply_strategy(connection, "composite_index")
        assert list_indexes(connection) == ["idx_questions_subject_created"]

        apply_strategy(connection, "over_indexed")
        assert set(list_indexes(connection)) == {
            "idx_questions_author",
            "idx_questions_status",
            "idx_questions_category",
            "idx_questions_created",
            "idx_questions_subject_created",
        }


def test_no_index_removes_existing_indexes(tmp_path: Path) -> None:
    db_path = make_db(tmp_path)

    with connect_database(db_path) as connection:
        apply_strategy(connection, "over_indexed")
        assert list_indexes(connection)
        apply_strategy(connection, "no_index")
        assert list_indexes(connection) == []
