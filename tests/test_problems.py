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


def test_26_problems_seeded_and_filterable(auth_client):
    res = auth_client.get("/api/problems")
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["problems"]) >= 25

    easy = auth_client.get("/api/problems?difficulty=Easy").get_json()
    med = auth_client.get("/api/problems?difficulty=Medium").get_json()
    hard = auth_client.get("/api/problems?difficulty=Hard").get_json()
    assert len(easy["problems"]) >= 100
    assert len(med["problems"]) >= 100
    assert len(hard["problems"]) >= 100
    assert all(p["difficulty"] == "Easy" for p in easy["problems"])


def test_problem_detail_hides_hidden_tests(auth_client):
    res = auth_client.get("/api/problems/1")
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["sample_tests"]) >= 1
    assert "hidden" not in str(data).lower()


def test_five_violations_permanently_locks_problem(auth_client):
    # Problem 1 accessible initially
    assert auth_client.get("/problem/1").status_code == 200

    for i in range(1, 5):
        v = auth_client.post("/api/problems/1/violation", json={"reason": "Tab switch"})
        assert v.status_code == 200
        assert v.get_json()["is_locked"] is False
        assert v.get_json()["violations"] == i

    # 5th violation permanently locks problem 1
    v5 = auth_client.post("/api/problems/1/violation", json={"reason": "Tab switch"})
    assert v5.status_code == 200
    assert v5.get_json()["is_locked"] is True
    assert v5.get_json()["violations"] == 5

    # Problem 1 workspace & submissions are now permanently blocked (403)
    locked_page = auth_client.get("/problem/1")
    assert locked_page.status_code == 403
    assert b"Access Permanently Locked" in locked_page.data
    assert auth_client.post("/api/submissions/run", json={"problem_id": 1, "code": "print(1)"}).status_code == 403
    assert auth_client.post("/api/submissions/submit", json={"problem_id": 1, "code": "print(1)"}).status_code == 403

    # Other problems (e.g. Problem 2) remain accessible
    p2 = auth_client.get("/problem/2")
    assert p2.status_code == 200
    assert b"3 Progressive Hints" in p2.data
    assert b"Hint 1 (Theoretical Concept)" in p2.data
    assert b"Hint 2 (Visual Trace &amp; Approach)" in p2.data
    assert b"Hint 3 (Algorithm Pseudocode &amp; Complexity)" in p2.data
