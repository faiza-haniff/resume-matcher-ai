
from fastapi.testclient import TestClient

from src.matcher.api.main import app


def test_health_check():
    with TestClient(app) as client:
        response = client.get("/healthz")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_valid_resume_match():
    payload = {
        "candidate_resume": (
            "Python developer with Python, SQL, "
            "FastAPI and machine learning experience."
        ),
        "candidate_years_exp": 1.5,
        "job_title": "Junior Python Developer",
        "required_skills": [
            "Python",
            "SQL",
            "FastAPI"
        ],
        "preferred_skills": [
            "Git",
            "pandas"
        ]
    }

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/match",
            json=payload
        )

        assert response.status_code == 200

        data = response.json()

        assert 0 <= data["score"] <= 100
        assert "python" in data["matched_required"]
        assert data["model_version"] == "hybrid-v1.0"
        assert data["request_id"].startswith("req_")
        assert data["latency_ms"] >= 0


def test_invalid_request():
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/match",
            json={}
        )

        assert response.status_code == 422
