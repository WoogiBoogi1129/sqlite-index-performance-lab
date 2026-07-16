"""SQLite database creation, insertion, sizing, and cleanup helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.config import SQLITE_PRAGMAS
from src.generate_data import QuestionRow, iter_batches, iter_questions

SCHEMA_SQL = """
CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    author_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL,
    view_count INTEGER NOT NULL,
    content_length INTEGER NOT NULL
);
"""

INSERT_SQL = """
INSERT INTO questions (
    id, author_id, subject, category, created_at, status, view_count, content_length
) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
"""


@contextmanager
def connect_database(path: Path) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection and always close it."""

    connection = sqlite3.connect(path)
    try:
        connection.row_factory = sqlite3.Row
        apply_pragmas(connection)
        yield connection
    finally:
        connection.close()


def apply_pragmas(connection: sqlite3.Connection) -> None:
    """Apply the same SQLite settings to every experiment database."""

    for key, value in SQLITE_PRAGMAS:
        connection.execute(f"PRAGMA {key}={value}")


def create_questions_table(connection: sqlite3.Connection) -> None:
    connection.execute("DROP TABLE IF EXISTS questions")
    connection.execute(SCHEMA_SQL)
    connection.commit()


def insert_question_rows(connection: sqlite3.Connection, rows: list[QuestionRow]) -> None:
    """Insert rows in one transaction with executemany."""

    with connection:
        connection.executemany(INSERT_SQL, rows)


def create_database(path: Path, row_count: int, seed: int = 42) -> None:
    """Create a reproducible database at path."""

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    with connect_database(path) as connection:
        create_questions_table(connection)
        with connection:
            for batch in iter_batches(iter_questions(row_count, seed=seed)):
                connection.executemany(INSERT_SQL, batch)


def database_size_bytes(connection: sqlite3.Connection) -> int:
    page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
    page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
    return page_count * page_size


def row_count(connection: sqlite3.Connection) -> int:
    return int(connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0])


def cleanup_files(paths: list[Path], runtime_dir: Path) -> None:
    """Delete only explicit files below .runtime."""

    runtime_root = runtime_dir.resolve()
    for path in paths:
        resolved = path.resolve()
        if runtime_root not in resolved.parents:
            raise ValueError(f"Refusing to delete outside runtime directory: {resolved}")
        if resolved.exists() and resolved.is_file():
            resolved.unlink()
        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(resolved) + suffix)
            if sidecar.exists() and sidecar.is_file():
                sidecar.unlink()
