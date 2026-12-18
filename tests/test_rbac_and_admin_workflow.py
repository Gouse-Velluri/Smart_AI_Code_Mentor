import pytest
from app import create_app
from config import TestConfig
from models import Problem, ProblemDraft, Progress, User


@pytest.fixture
def app_client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        yield c, app


def test_admin_cannot_solve_problems_or_join_contests(app_client):
    client, _ = app_client
    res = client.post(
        "/api/login",
        json={"email": "admin@smartmentor.local", "password": "Admin@12345"},
    )
    assert res.status_code == 200

    # Admin visiting /dashboard redirects to /admin
    dash = client.get("/dashboard", follow_redirects=False)
    assert dash.status_code == 302
    assert "/admin" in dash.headers["Location"]

    # Admin blocked from student coding workspace, run/submit, and contest join
    assert client.get("/problem/1").status_code == 403
    assert client.post("/api/submissions/run", json={"problem_id": 1, "code": "print(1)"}).status_code == 403
    assert client.post("/api/submissions/submit", json={"problem_id": 1, "code": "print(1)"}).status_code == 403
    assert client.post("/contests/1/join").status_code == 403

    # Admin does not appear on student leaderboard
    lb = client.get("/api/leaderboard").get_json()
    assert all(r["name"] != "Platform Admin" for r in lb["rankings"])


def test_ai_problem_generator_draft_to_publish_and_student_solve(app_client):
    client, app = app_client

    # 1. Admin generates an AI problem draft
    client.post("/api/login", json={"email": "admin@smartmentor.local", "password": "Admin@12345"})
    gen = client.post(
        "/api/admin/ai-generate",
        json={"topic": "Math", "difficulty": "Easy", "idea": "Double an integer"},
    )
    assert gen.status_code == 201
    draft_data = gen.get_json()
    assert draft_data["status"] == "Draft"
    draft_id = draft_data["draft_id"]

    # 2. Verify draft is NOT visible to students before publishing
    with app.app_context():
        assert Problem.query.filter_by(title=draft_data["title"]).first() is None

    # 3. Admin approves and publishes the draft
    pub = client.post(
        f"/admin/drafts/{draft_id}/publish",
        data={
            "title": "Double Integer Challenge",
            "statement": "Read integer n and print 2 * n.",
            "difficulty": "Easy",
            "topic": "Math",
            "constraints": "1 <= n <= 100",
            "sample_input": "5\n",
            "sample_output": "10",
            "hidden_tests_json": '[{"input": "7\\n", "expected_output": "14"}]',
        },
        follow_redirects=False,
    )
    assert pub.status_code == 302

    with app.app_context():
        draft = ProblemDraft.query.get(draft_id)
        assert draft.status == "Published"
        published_id = draft.published_problem_id
        assert published_id is not None

    # 4. Student logs in, sees the published problem, and solves it
    client.post("/api/logout")
    client.post("/api/login", json={"email": "student@smartmentor.local", "password": "Student@12345"})
    prob_list = client.get("/api/problems").get_json()["problems"]
    assert any(p["id"] == published_id for p in prob_list)

    sub = client.post(
        "/api/submissions/submit",
        json={"problem_id": published_id, "code": "n = int(input())\nprint(n * 2)\n"},
    )
    assert sub.status_code == 200
    assert sub.get_json()["verdict"] == "Accepted"

    # 5. Admin monitoring stats reflect the real DB update
    client.post("/api/logout")
    client.post("/api/login", json={"email": "admin@smartmentor.local", "password": "Admin@12345"})
    stats = client.get("/api/admin/stats").get_json()
    assert stats["unique_solved"] >= 1
    assert stats["accepted_submissions"] >= 1


def test_admin_can_unlock_student_locked_problem(app_client):
    client, app = app_client

    # Student triggers 5 violations on Problem 1
    client.post("/api/login", json={"email": "student@smartmentor.local", "password": "Student@12345"})
    for _ in range(5):
        client.post("/api/problems/1/violation", json={"reason": "Tab switch"})
    assert client.get("/problem/1").status_code == 403

    with app.app_context():
        student = User.query.filter_by(email="student@smartmentor.local").first()
        prog = Progress.query.filter_by(user_id=student.id, problem_id=1).first()
        assert prog.is_locked is True
        prog_id = prog.id

    # Student sends an appeal message in the lock chat
    msg_res = client.post(f"/api/lock-chat/{prog_id}", json={"message": "Please unlock, browser lost focus."})
    assert msg_res.status_code == 201

    # Admin logs in, sees locked problem on /admin, uses AI draft reply, replies, and unlocks it
    client.post("/api/logout")
    client.post("/api/login", json={"email": "admin@smartmentor.local", "password": "Admin@12345"})
    admin_page = client.get("/admin")
    assert admin_page.status_code == 200
    assert b"Unlock" in admin_page.data

    ai_draft = client.post(f"/api/admin/lock-chat/{prog_id}/ai-reply")
    assert ai_draft.status_code == 200
    assert len(ai_draft.get_json()["reply"]) > 10

    admin_msg = client.post(f"/api/lock-chat/{prog_id}", json={"message": "Unlocking now, stay in the sandbox."})
    assert admin_msg.status_code == 201

    unlock = client.post(f"/admin/unlock/{prog_id}", follow_redirects=False)
    assert unlock.status_code == 302

    # Student sees Happy Mode unlock notification on dashboard and can access Problem 1 again
    client.post("/api/logout")
    client.post("/api/login", json={"email": "student@smartmentor.local", "password": "Student@12345"})
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"Happy Coding! Problems Unlocked" in dash.data
    assert client.get("/problem/1").status_code == 200
