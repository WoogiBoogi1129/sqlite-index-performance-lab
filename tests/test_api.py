from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_basic_api_endpoints() -> None:
    assert client.get("/").status_code == 200
    lab_response = client.get("/lab")
    assert lab_response.status_code == 200
    assert "인덱스 실험실" in lab_response.text
    assert client.get("/static/lab.js").status_code == 200
    assert client.get("/health").json()["status"] == "ok"
    assert len(client.get("/strategies").json()) == 4
    assert len(client.get("/queries").json()) == 5


def test_benchmark_and_explain_requests() -> None:
    payload = {
        "row_count": 1000,
        "repeats": 1,
        "warmups": 0,
        "strategy": "composite_index",
        "query_name": "subject_date_range",
    }
    response = client.post("/benchmark", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["strategy"] == "composite_index"
    assert body["result_count"] > 0
    assert body["uses_search"] is True
    assert body["insert_ms"] == body["insert_median_ms"]
    assert body["insert_batch_count"] >= 1
    assert "idx_questions_subject_created" in body["query_plan_summary"]

    explain_response = client.post(
        "/explain",
        json={
            "row_count": 1000,
            "strategy": "composite_index",
            "query_name": "subject_date_range",
        },
    )
    assert explain_response.status_code == 200
    assert "idx_questions_subject_created" in explain_response.json()["used_indexes"]


def test_compare_benchmark_returns_all_strategies() -> None:
    response = client.post(
        "/benchmark/compare",
        json={
            "row_count": 1000,
            "repeats": 1,
            "warmups": 0,
            "query_name": "subject_date_range",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["request"]["query_name"] == "subject_date_range"
    assert [row["strategy"] for row in body["results"]] == [
        "no_index",
        "single_index",
        "composite_index",
        "over_indexed",
    ]
    assert body["interpretation"]["fastest_strategy"] in body["strategies"]
    assert body["interpretation"]["search_strategies"]


def test_scale_benchmark_endpoint() -> None:
    response = client.post(
        "/benchmark/scale",
        json={
            "row_counts": [1000, 2000],
            "repeats": 1,
            "warmups": 0,
            "query_name": "subject_date_range",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["request"]["row_counts"] == [1000, 2000]
    assert {row["row_count"] for row in body["results"]} == {1000, 2000}
    assert [row["strategy"] for row in body["results"][:4]] == [
        "no_index",
        "single_index",
        "composite_index",
        "over_indexed",
    ]
    assert all("query_plan_summary" in row for row in body["results"])


def test_scale_benchmark_rejects_too_many_rows() -> None:
    response = client.post(
        "/benchmark/scale",
        json={
            "row_counts": [1000, 2000, 3000, 4000],
            "repeats": 1,
            "warmups": 0,
            "query_name": "subject_date_range",
        },
    )

    assert response.status_code == 422


def test_invalid_input_is_rejected() -> None:
    response = client.post(
        "/benchmark",
        json={
            "row_count": 999,
            "repeats": 1,
            "warmups": 0,
            "strategy": "missing",
            "query_name": "subject_date_range",
        },
    )

    assert response.status_code == 422

    compare_response = client.post(
        "/benchmark/compare",
        json={"row_count": 1000, "repeats": 1, "warmups": 0, "query_name": "missing"},
    )
    assert compare_response.status_code == 422
