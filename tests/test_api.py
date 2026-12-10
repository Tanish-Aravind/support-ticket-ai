
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.main import app
from backend.services.llm_service import LLMServiceError

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_summary_endpoint():
    response = client.get("/summary")

    assert response.status_code == 200
    assert response.json()["total_tickets"] == 500


def test_anomalies_endpoint():
    response = client.get("/anomalies")

    assert response.status_code == 200
    assert response.json()["total_anomalies"] == 101


def test_query_endpoint():
    with patch(
        "backend.main.answer_question",
        return_value={
            "question": "How many tickets are currently open?",
            "intent": {"intent": "count_by_status", "status": "Open"},
            "result": {"count": 111}
        }
    ):
        response = client.post(
            "/query",
            json={"question": "How many tickets are currently open?"}
        )

    assert response.status_code == 200
    assert response.json()["result"]["count"] == 111


def test_query_validation():
    response = client.post(
        "/query",
        json={"question": "Hi"}
    )

    assert response.status_code == 422


def test_query_returns_503_when_ai_service_fails():
    with patch(
        "backend.main.answer_question",
        side_effect=LLMServiceError(
            "The AI service is temporarily unavailable. Please try again."
        )
    ):
        response = client.post(
            "/query",
            json={"question": "How many tickets are open?"}
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "The AI service is temporarily unavailable. Please try again."
    )
