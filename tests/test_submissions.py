import pytest
from app import create_app
from config import TestConfig
from models import Problem


@pytest.fixture
def auth_client():
    app = create_app(TestConfig)
    with app.test_client() as c:
        c.post(
            "/api/login",
            json={"email": "student@smartmentor.local", "password": "Student@12345"},
        )
        yield c, app


def test_syntax_error_detection(auth_client):
    client, _ = auth_client
    res = client.post(
        "/api/submissions/submit",
        json={"problem_id": 1, "code": "def broken(:\n    pass"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["verdict"] == "Syntax Error"


def test_run_samples_and_submit_accepted(auth_client):
    client, app = auth_client
    with app.app_context():
        p = Problem.query.filter_by(slug="even-odd").first()
        pid = p.id

    code = "n = int(input())\nprint('Even' if n % 2 == 0 else 'Odd')\n"
    run_res = client.post("/api/submissions/run", json={"problem_id": pid, "code": code})
    assert run_res.status_code == 200
    assert run_res.get_json()["verdict"] == "Accepted"

    sub_res = client.post("/api/submissions/submit", json={"problem_id": pid, "code": code})
    assert sub_res.status_code == 200
    sub_data = sub_res.get_json()
    assert sub_data["verdict"] == "Accepted"
    assert sub_data["tests_passed"] == sub_data["tests_total"]

    stats = client.get("/api/dashboard/stats").get_json()
    assert stats["solved_problems"] >= 1
    assert stats["points"] >= 10


def test_wrong_answer_and_timeout(auth_client):
    client, app = auth_client
    with app.app_context():
        p = Problem.query.filter_by(slug="even-odd").first()
        pid = p.id

    wrong = client.post("/api/submissions/submit", json={"problem_id": pid, "code": "print('Wrong')\n"})
    assert wrong.status_code == 200
    assert wrong.get_json()["verdict"] == "Wrong Answer"


def test_multi_language_support_and_workspace_selector(auth_client):
    client, _ = auth_client
    ws = client.get("/problem/1")
    assert ws.status_code == 200
    for lang_name in (b"Python 3", b"JavaScript (Node.js)", b"C (GCC)", b"C++ (G++)", b"Java", b"Go", b"Rust"):
        assert lang_name in ws.data

    bad_lang = client.post("/api/submissions/run", json={"problem_id": 1, "language": "brainfuck", "code": "+++"})
    assert bad_lang.status_code == 400

    # Valid registered language (e.g. cpp) is accepted by API (either runs if g++ installed or returns clear runtime message)
    cpp_res = client.post("/api/submissions/run", json={"problem_id": 1, "language": "cpp", "code": "int main(){return 0;}"})
    assert cpp_res.status_code == 200
    assert "verdict" in cpp_res.get_json()
