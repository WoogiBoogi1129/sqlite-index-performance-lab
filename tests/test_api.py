from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_basic_api_endpoints() -> None:
    assert client.get("/").status_code == 200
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
