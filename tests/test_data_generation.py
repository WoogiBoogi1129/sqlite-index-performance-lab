from src.generate_data import make_rows


def test_generates_requested_rows_and_columns() -> None:
    rows = make_rows(1_000, seed=42)

    assert len(rows) == 1_000
    assert all(len(row) == 8 for row in rows)
    assert rows[0][0] == 1


def test_same_seed_is_reproducible() -> None:
    assert make_rows(20, seed=42) == make_rows(20, seed=42)
    assert make_rows(20, seed=42) != make_rows(20, seed=43)


def test_answered_ratio_is_realistic() -> None:
    rows = make_rows(2_000, seed=42)
    statuses = [row[5] for row in rows]

    answered_ratio = statuses.count("answered") / len(statuses)
    assert 0.60 <= answered_ratio <= 0.70
