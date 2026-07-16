from pathlib import Path


def test_gitignore_blocks_generated_and_secret_files() -> None:
    text = Path(".gitignore").read_text(encoding="utf-8")

    for pattern in [
        ".runtime/",
        "*.db",
        "*.db-wal",
        "*.db-shm",
        ".env",
        ".env.*",
        "*.pem",
        "*.key",
        "results/",
        "data/",
    ]:
        assert pattern in text


def test_no_result_directory_is_part_of_source_tree() -> None:
    tracked_source_dirs = {path.name for path in Path(".").iterdir() if path.is_dir()}

    assert "results" not in tracked_source_dirs
    assert "data" not in tracked_source_dirs
