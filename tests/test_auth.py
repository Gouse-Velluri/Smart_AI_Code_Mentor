import pytest
from app import create_app
from config import TestConfig


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c


def test_landing_page(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Practice Coding" in res.data


def test_register_login_and_duplicate_email(client):
    res = client.post(
        "/api/register",
        json={"name": "Test Learner", "email": "learner@example.com", "password": "Password123"},
    )
    assert res.status_code == 201

    dup = client.post(
        "/api/register",
        json={"name": "Dup", "email": "learner@example.com", "password": "Password123"},
    )
    assert dup.status_code == 409

    client.post("/api/logout")
    bad = client.post(
        "/api/login",
        json={"email": "learner@example.com", "password": "wrongpassword"},
    )
    assert bad.status_code == 401

    ok = client.post(
        "/api/login",
        json={"email": "learner@example.com", "password": "Password123"},
    )
    assert ok.status_code == 200


def test_student_cannot_access_admin(client):
    client.post(
        "/api/login",
        json={"email": "student@smartmentor.local", "password": "Student@12345"},
    )
    res = client.get("/admin")
    assert res.status_code == 403
    api_res = client.get("/api/admin/stats")
    assert api_res.status_code == 403
