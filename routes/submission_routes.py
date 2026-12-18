from flask import Blueprint, render_template, request, jsonify, abort, current_app
from flask_login import login_required, current_user
from extensions import db
from models import Problem, TestCase, Submission, JudgeJob, Progress
from routes.rbac import student_required
from services.code_analyzer import analyze_python
from services.judge_service import execute_against_cases, enqueue_submission
from services.language_config import SUPPORTED_LANGUAGE_IDS
from services.progress_service import refresh_progress

submission_bp = Blueprint("submissions", __name__)


def _validate_submission_payload():
    data = request.get_json(silent=True) or {}
    problem = Problem.query.filter_by(id=data.get("problem_id"), is_published=True).first()
    code = data.get("code", "")
    language = str(data.get("language", "python")).lower()
    if not problem:
        return None, None, None, (jsonify(error="Problem not found."), 404)
    prog = Progress.query.filter_by(user_id=current_user.id, problem_id=problem.id).first()
    if prog and prog.is_locked:
        return None, None, None, (jsonify(error="Access to this problem is permanently locked due to 5 proctoring violations."), 403)
    if language not in SUPPORTED_LANGUAGE_IDS:
        return None, None, None, (jsonify(error=f"Unsupported language '{language}'."), 400)
    if not isinstance(code, str) or not code.strip() or len(code) > 50000:
        return None, None, None, (jsonify(error="Code is empty or exceeds size limit."), 400)
    return problem, code, language, None


@submission_bp.get("/submission/<int:submission_id>")
@login_required
def submission_detail(submission_id):
    sub = Submission.query.get_or_404(submission_id)
    if sub.user_id != current_user.id and current_user.role != "admin":
        abort(403)
    history = (
        Submission.query.filter_by(user_id=sub.user_id, problem_id=sub.problem_id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(10)
        .all()
    )
    return render_template("submission.html", submission=sub, history=history)


@submission_bp.post("/api/submissions/run")
@login_required
@student_required
def api_run_samples():
    """Run code against visible sample test cases only without recording a full submission."""
    problem, code, language, err = _validate_submission_payload()
    if err:
        return err

    analysis = analyze_python(code) if language == "python" else {"has_error": False, "warnings": []} if language == "python" else {"has_error": False, "warnings": []}
    if analysis.get("has_error"):
        return jsonify(
            verdict="Syntax Error",
            output=analysis["simple"],
            diagnostic=analysis["message"],
            line=analysis.get("line", 1),
            tests_passed=0,
            tests_total=0,
            cases=[],
            status="finished",
        )

    sample_cases = TestCase.query.filter_by(problem_id=problem.id, is_hidden=False).all()
    result = execute_against_cases(code, sample_cases, expose_details=True, language=language)
    return jsonify(
        verdict=result["verdict"],
        output=result["output"],
        runtime_ms=result["runtime_ms"],
        tests_passed=result["tests_passed"],
        tests_total=result["tests_total"],
        cases=result["cases"],
        warnings=analysis.get("warnings", []),
        mode=result.get("mode"),
        status="finished",
    )


@submission_bp.post("/api/submissions/submit")
@submission_bp.post("/api/run")
@login_required
@student_required
def api_submit():
    """Evaluate code against all sample and hidden test cases and record submission/progress."""
    problem, code, language, err = _validate_submission_payload()
    if err:
        return err

    analysis = analyze_python(code) if language == "python" else {"has_error": False, "warnings": []}
    if analysis.get("has_error"):
        sub = Submission(
            user_id=current_user.id,
            problem_id=problem.id,
            language=language,
            source_code=code,
            verdict="Syntax Error",
            diagnostic=analysis["simple"],
            output_text=analysis["simple"],
            tests_passed=0,
            tests_total=TestCase.query.filter_by(problem_id=problem.id).count(),
            is_run_only=False,
        )
        db.session.add(sub)
        db.session.commit()
        refresh_progress(current_user.id, problem.id, "Syntax Error")
        return jsonify(
            submission_id=sub.id,
            verdict="Syntax Error",
            output=analysis["simple"],
            tests_passed=0,
            tests_total=sub.tests_total,
            status="finished",
        )

    all_cases = TestCase.query.filter_by(problem_id=problem.id).all()
    judge_mode = current_app.config.get("JUDGE_MODE", "auto")

    if judge_mode == "worker":
        sub = Submission(
            user_id=current_user.id,
            problem_id=problem.id,
            language=language,
            source_code=code,
            verdict="Pending",
            tests_total=len(all_cases),
        )
        db.session.add(sub)
        db.session.flush()
        job = JudgeJob(submission_id=sub.id, status="Queued")
        enqueue_submission(job)
        db.session.add(job)
        db.session.commit()
        return jsonify(
            submission_id=sub.id,
            verdict="Pending",
            status="queued",
            message="Submission queued for isolated Docker worker.",
        ), 202

    result = execute_against_cases(code, all_cases, expose_details=False, language=language)
    sub = Submission(
        user_id=current_user.id,
        problem_id=problem.id,
        language=language,
        source_code=code,
        verdict=result["verdict"],
        diagnostic=result["output"],
        output_text=result["output"],
        tests_passed=result["tests_passed"],
        tests_total=result["tests_total"],
        runtime_ms=result["runtime_ms"],
        is_run_only=False,
    )
    db.session.add(sub)
    db.session.commit()
    refresh_progress(current_user.id, problem.id, result["verdict"])

    return jsonify(
        submission_id=sub.id,
        verdict=sub.verdict,
        output=sub.output_text,
        runtime_ms=sub.runtime_ms,
        tests_passed=sub.tests_passed,
        tests_total=sub.tests_total,
        warnings=analysis.get("warnings", []),
        mode=result.get("mode"),
        status="finished",
    )


@submission_bp.get("/api/submissions")
@login_required
def api_list_submissions():
    subs = (
        Submission.query.filter_by(user_id=current_user.id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(50)
        .all()
    )
    return jsonify(
        submissions=[
            {
                "id": s.id,
                "problem_id": s.problem_id,
                "problem_title": s.problem.title if s.problem else "",
                "verdict": s.verdict,
                "runtime_ms": s.runtime_ms,
                "tests_passed": s.tests_passed,
                "tests_total": s.tests_total,
                "submitted_at": s.submitted_at.isoformat(),
            }
            for s in subs
        ]
    )


@submission_bp.get("/api/submissions/<int:submission_id>")
@login_required
def api_get_submission(submission_id):
    sub = Submission.query.get_or_404(submission_id)
    if sub.user_id != current_user.id and current_user.role != "admin":
        abort(403)
    return jsonify(
        id=sub.id,
        problem_id=sub.problem_id,
        verdict=sub.verdict,
        output=sub.output_text or sub.diagnostic or "",
        runtime_ms=sub.runtime_ms,
        memory_kb=sub.memory_kb,
        tests_passed=sub.tests_passed,
        tests_total=sub.tests_total,
        submitted_at=sub.submitted_at.isoformat(),
    )
