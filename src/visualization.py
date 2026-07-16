"""Matplotlib visualizations shown only when requested."""

from __future__ import annotations

from collections import defaultdict

from src.benchmark import BenchmarkResult


def show_plots(results: list[BenchmarkResult]) -> None:
    """Display charts without saving image files."""

    try:
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover - depends on optional GUI stack
        print(f"Skipping plots: matplotlib is unavailable ({exc})")
        return

    try:
        by_query: dict[str, list[BenchmarkResult]] = defaultdict(list)
        for result in results:
            by_query[result.query_name].append(result)

        first_query = "subject_date_range" if "subject_date_range" in by_query else next(iter(by_query))
        rows = by_query[first_query]
        labels = [row.strategy for row in rows]

        figure, axes = plt.subplots(2, 2, figsize=(12, 8))
        axes[0, 0].bar(labels, [row.median_ms for row in rows])
        axes[0, 0].set_title(f"Lookup time: {first_query}")
        axes[0, 0].set_ylabel("Median ms")

        axes[0, 1].bar(labels, [row.insert_median_ms for row in rows])
        axes[0, 1].set_title("Insert cost")
        axes[0, 1].set_ylabel("Median ms")

        axes[1, 0].bar(labels, [row.database_mb for row in rows])
        axes[1, 0].set_title("Database size")
        axes[1, 0].set_ylabel("MB")

        baseline = next(row.median_ms for row in rows if row.strategy == "no_index")
        speedups = [baseline / row.median_ms if row.median_ms else 0 for row in rows]
        axes[1, 1].bar(labels, speedups)
        axes[1, 1].set_title("Speedup vs no_index")
        axes[1, 1].set_ylabel("x")

        for axis in axes.flat:
            axis.tick_params(axis="x", labelrotation=20)
        figure.tight_layout()
        plt.show()
    except Exception as exc:  # pragma: no cover - GUI/backend dependent
        print(f"Skipping plots: display failed ({exc})")
