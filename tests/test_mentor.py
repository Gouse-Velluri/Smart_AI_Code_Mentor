import pytest
from app import create_app
from config import TestConfig


@pytest.fixture
def auth_client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        c.post(
            "/api/login",
            json={"email": "student@smartmentor.local", "password": "Student@12345"},
        )
        yield c


def test_progressive_hints_and_fallback(auth_client):
    for lvl in (1, 2, 3):
        res = auth_client.post(
            "/api/mentor/hint",
            json={"problem": "Sum list", "code": "print(0)", "level": lvl},
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["level"] == lvl
        assert len(data["answer"]) > 10

    bad = auth_client.post("/api/mentor/hint", json={"level": 5})
    assert bad.status_code == 400


def test_explain_error_concept_review_optimize(auth_client):
    for ep in ("/api/mentor/explain-error", "/api/mentor/explain-concept", "/api/mentor/review-code", "/api/mentor/optimize"):
        res = auth_client.post(ep, json={"code": "x = [1,2]\nprint(x[5])", "diagnostic": "IndexError", "concept": "Lists"})
        assert res.status_code == 200
        assert "answer" in res.get_json()
