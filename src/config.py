"""Central configuration for the SQLite index lab."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DIR = PROJECT_ROOT / ".runtime"

DEFAULT_SEED = 42
FAST_ROW_COUNT = 10_000
DEFAULT_ROW_COUNT = 100_000
FULL_ROW_COUNT = 500_000
DEFAULT_WARMUPS = 5
DEFAULT_REPEATS = 30
FAST_REPEATS = 10
INSERT_ROW_COUNT = 10_000

SUBJECTS = [
    "korean",
    "math",
    "english",
    "science",
    "social_studies",
    "history",
    "coding",
    "art",
    "music",
    "career",
]
CATEGORIES = ["concept", "homework", "exam", "project", "discussion"]
STATUSES = ["answered", "waiting", "closed"]
STATUS_WEIGHTS = [0.66, 0.24, 0.10]

STRATEGY_NAMES = ("no_index", "single_index", "composite_index", "over_indexed")
QUERY_NAMES = (
    "author_lookup",
    "status_lookup",
    "date_range",
    "subject_date_range",
    "recent_subject_questions",
)

SQLITE_PRAGMAS = (
    ("journal_mode", "WAL"),
    ("synchronous", "NORMAL"),
    ("temp_store", "MEMORY"),
    ("cache_size", "-20000"),
)
