"""Deterministic fake question-board data generation."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Iterable, Iterator

from src.config import CATEGORIES, STATUSES, STATUS_WEIGHTS, SUBJECTS

QuestionRow = tuple[int, int, str, str, str, str, int, int]


def iter_questions(
    row_count: int,
    seed: int = 42,
    *,
    start_id: int = 1,
) -> Iterator[QuestionRow]:
    """Yield reproducible rows without keeping the whole dataset in memory."""

    rng = random.Random(seed)
    base_date = datetime(2024, 1, 1)
    author_count = max(250, row_count // 4)

    for offset in range(row_count):
        question_id = start_id + offset
        author_id = rng.randint(1, author_count)
        subject = SUBJECTS[(rng.randrange(len(SUBJECTS)) + question_id) % len(SUBJECTS)]
        category = CATEGORIES[rng.randrange(len(CATEGORIES))]
        status = rng.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]
        created = base_date + timedelta(
            days=rng.randint(0, 729),
            seconds=rng.randint(0, 86_399),
        )
        view_count = max(1, int(rng.lognormvariate(4.0, 0.65)))
        content_length = rng.randint(80, 2_500)
        yield (
            question_id,
            author_id,
            subject,
            category,
            created.isoformat(timespec="seconds"),
            status,
            view_count,
            content_length,
        )


def iter_batches(rows: Iterable[QuestionRow], batch_size: int = 5_000) -> Iterator[list[QuestionRow]]:
    """Group generated rows into bounded batches for executemany."""

    batch: list[QuestionRow] = []
    for row in rows:
        batch.append(row)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def make_rows(row_count: int, seed: int = 42, *, start_id: int = 1) -> list[QuestionRow]:
    """Create a small in-memory row list for tests and insert comparisons."""

    return list(iter_questions(row_count, seed=seed, start_id=start_id))
