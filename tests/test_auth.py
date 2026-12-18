import pytest
from app import create_app
from config import TestConfig
from extensions import db
from models import User, Problem


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c


@pytest.fixture
def client_and_app():
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c, app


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


def test_single_login_and_persistent_session_across_all_student_pages(client_and_app):
    client, app = client_and_app

    # 1. Register a real user and verify automatic single-login session
    reg = client.post(
        "/register",
        data={
            "name": "Real Student",
            "email": "realstudent@example.com",
            "password": "RealPassword123",
            "confirm_password": "RealPassword123",
        },
        follow_redirects=False,
    )
    assert reg.status_code == 302
    assert "/dashboard" in reg.headers["Location"]

    # 2. Navigate across all student pages without re-login
    for path in ("/dashboard", "/problems", "/leaderboard", "/contests", "/profile", "/mentor"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 200, f"Expected 200 on {path}, got {r.status_code}"

    # 3. Open problem workspace, run & submit code under same session
    with app.app_context():
        p = Problem.query.filter_by(slug="even-odd").first()
        pid = p.id

    assert client.get(f"/problem/{pid}", follow_redirects=False).status_code == 200
    run_r = client.post(
        "/api/submissions/run",
        json={"problem_id": pid, "language": "python", "code": "n=int(input())\nprint('Even' if n%2==0 else 'Odd')"},
    )
    assert run_r.status_code == 200
    assert run_r.get_json()["verdict"] == "Accepted"

    sub_r = client.post(
        "/api/submissions/submit",
        json={"problem_id": pid, "language": "python", "code": "n=int(input())\nprint('Even' if n%2==0 else 'Odd')"},
    )
    assert sub_r.status_code == 200
    sub_id = sub_r.get_json()["submission_id"]
    assert client.get(f"/submission/{sub_id}", follow_redirects=False).status_code == 200

    # 4. Simulate ephemeral serverless container cold-start (user missing from local /tmp DB)
    with app.app_context():
        u = User.query.filter_by(email="realstudent@example.com").first()
        uid = u.id
        db.session.delete(u)
        db.session.commit()

    # Session remains active and self-hydrates without prompting for login again!
    ws_after_cold = client.get(f"/problem/{pid}", follow_redirects=False)
    assert ws_after_cold.status_code == 200

    with app.app_context():
        assert User.query.filter_by(id=uid).first() is not None

    # 5. Explicit logout clears session
    out = client.get("/logout", follow_redirects=False)
    assert out.status_code == 200
    after_out = client.get("/dashboard", follow_redirects=False)
    assert after_out.status_code == 302
    assert "/login" in after_out.headers["Location"]
