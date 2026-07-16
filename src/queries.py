"""Allowlisted benchmark queries and deterministic parameter selection."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any


@dataclass(frozen=True)
class QuerySpec:
    name: str
    sql: str
    purpose: str
    order_sensitive: bool = False


QUERIES: dict[str, QuerySpec] = {
    "author_lookup": QuerySpec(
        name="author_lookup",
        sql="SELECT * FROM questions WHERE author_id = ?",
        purpose="High-selectivity lookup that should benefit from a single author index.",
    ),
    "status_lookup": QuerySpec(
        name="status_lookup",
        sql="SELECT * FROM questions WHERE status = 'answered'",
        purpose="Low-selectivity lookup where an index may help less because many rows match.",
    ),
    "date_range": QuerySpec(
        name="date_range",
        sql="SELECT * FROM questions WHERE created_at BETWEEN ? AND ?",
        purpose="Range lookup by created_at.",
    ),
    "subject_date_range": QuerySpec(
        name="subject_date_range",
        sql=("SELECT * FROM questions WHERE subject = ? AND created_at BETWEEN ? AND ?"),
        purpose="Core composite-index comparison query.",
    ),
    "recent_subject_questions": QuerySpec(
        name="recent_subject_questions",
        sql=(
            "SELECT * FROM questions "
            "WHERE subject = ? "
            "ORDER BY created_at DESC, id DESC "
            "LIMIT 50"
        ),
        purpose="Checks filtering plus ordering behavior for the composite index.",
        order_sensitive=True,
    ),
}


def ensure_query_name(query_name: str) -> QuerySpec:
    try:
        return QUERIES[query_name]
    except KeyError as exc:
        raise ValueError(f"Unknown query name: {query_name}") from exc


def select_query_parameters(connection: sqlite3.Connection) -> dict[str, tuple[Any, ...]]:
    """Choose parameters from generated data so benchmark queries return rows."""

    author_id = connection.execute(
        """
        SELECT author_id
        FROM questions
        GROUP BY author_id
        ORDER BY COUNT(*) ASC, author_id ASC
        LIMIT 1
        """
    ).fetchone()[0]
    subject = connection.execute(
        """
        SELECT subject
        FROM questions
        GROUP BY subject
        ORDER BY COUNT(*) DESC, subject ASC
        LIMIT 1
        """
    ).fetchone()[0]
    middle_created = connection.execute(
        "SELECT created_at FROM questions ORDER BY created_at LIMIT 1 OFFSET "
        "(SELECT COUNT(*) / 2 FROM questions)"
    ).fetchone()[0]
    middle_date = datetime.fromisoformat(middle_created)
    start = (middle_date - timedelta(days=45)).isoformat(timespec="seconds")
    end = (middle_date + timedelta(days=45)).isoformat(timespec="seconds")

    subject_middle = connection.execute(
        """
        SELECT created_at
        FROM questions
        WHERE subject = ?
        ORDER BY created_at
        LIMIT 1 OFFSET (
            SELECT COUNT(*) / 2 FROM questions WHERE subject = ?
        )
        """,
        (subject, subject),
    ).fetchone()[0]
    subject_date = datetime.fromisoformat(subject_middle)
    subject_start = (subject_date - timedelta(days=60)).isoformat(timespec="seconds")
    subject_end = (subject_date + timedelta(days=60)).isoformat(timespec="seconds")

    return {
        "author_lookup": (author_id,),
        "status_lookup": (),
        "date_range": (start, end),
        "subject_date_range": (subject, subject_start, subject_end),
        "recent_subject_questions": (subject,),
    }
