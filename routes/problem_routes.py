from flask import Blueprint, render_template, request, jsonify, abort
from flask_login import login_required, current_user
from extensions import db
from models import Problem, TestCase, Progress, Submission, ActivityLog, LockChatMessage
from routes.rbac import student_required
from services.language_config import LANGUAGES
from services.hint_service import build_problem_hints

problem_bp = Blueprint("problems", __name__)


@problem_bp.get("/problems")
@login_required
def catalogue():
    query = Problem.query.filter_by(is_published=True)
    difficulty = request.args.get("difficulty", "").strip()
    topic = request.args.get("topic", "").strip()
    status_filter = request.args.get("status", "").strip()
    search = request.args.get("q", "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 20

    if difficulty in ("Easy", "Medium", "Hard"):
        query = query.filter_by(difficulty=difficulty)
    if topic:
        query = query.filter_by(topic=topic)
    if search:
        query = query.filter(
            (Problem.title.ilike(f"%{search}%")) | (Problem.topic.ilike(f"%{search}%"))
        )

    all_items = query.order_by(Problem.id.asc()).all()
    progress_rows = Progress.query.filter_by(user_id=current_user.id).all()
    progress_map = {p.problem_id: p.status for p in progress_rows}
    locked_ids = {p.problem_id for p in progress_rows if p.is_locked}

    if status_filter == "Solved":
        all_items = [p for p in all_items if progress_map.get(p.id) == "Solved"]
    elif status_filter == "Attempted":
        all_items = [p for p in all_items if progress_map.get(p.id) == "Attempted"]
    elif status_filter == "Unsolved":
        all_items = [p for p in all_items if p.id not in progress_map]
    elif status_filter == "Locked":
        all_items = [p for p in all_items if p.id in locked_ids]

    total_items = len(all_items)
    total_pages = max(1, (total_items + per_page - 1) // per_page)
    page = min(page, total_pages)
    start = (page - 1) * per_page
    items = all_items[start : start + per_page]

    topics = sorted([x[0] for x in db.session.query(Problem.topic).filter_by(is_published=True).distinct().all()])

    return render_template(
        "problems.html",
        problems=items,
        progress_map=progress_map,
        locked_ids=locked_ids,
        topics=topics,
        page=page,
        total_pages=total_pages,
        total_items=total_items,
    )


@problem_bp.get("/problem/<int:problem_id>")
@login_required
@student_required
def workspace(problem_id):
    problem = Problem.query.filter_by(id=problem_id, is_published=True).first_or_404()
    prog = Progress.query.filter_by(user_id=current_user.id, problem_id=problem.id).first()
    if prog and prog.is_locked:
        return render_template("problem_locked.html", problem=problem, violations=prog.violations, progress_id=prog.id), 403

    sample_tests = TestCase.query.filter_by(problem_id=problem.id, is_hidden=False).all()
    recent_subs = (
        Submission.query.filter_by(user_id=current_user.id, problem_id=problem.id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(10)
        .all()
    )
    unlock_msg = None
    if prog:
        unlock_msg = (
            LockChatMessage.query.filter_by(progress_id=prog.id, is_unlock_event=True)
            .order_by(LockChatMessage.created_at.desc())
            .first()
        )

    all_problems = (
        db.session.query(Problem.id, Problem.title, Problem.difficulty, Problem.topic)
        .filter_by(is_published=True)
        .order_by(Problem.id.asc())
        .all()
    )
    user_progress = Progress.query.filter_by(user_id=current_user.id).all()
    progress_map = {p.problem_id: p.status for p in user_progress}
    locked_ids = {p.problem_id for p in user_progress if p.is_locked}

    return render_template(
        "workspace.html",
        problem=problem,
        tests=sample_tests,
        recent_subs=recent_subs,
        languages=LANGUAGES,
        violations=prog.violations if prog else 0,
        unlock_msg=unlock_msg,
        hints=build_problem_hints(problem, sample_tests),
        all_problems=all_problems,
        progress_map=progress_map,
        locked_ids=locked_ids,
    )


@problem_bp.post("/api/problems/<int:problem_id>/violation")
@login_required
@student_required
def api_record_violation(problem_id):
    problem = Problem.query.filter_by(id=problem_id, is_published=True).first_or_404()
    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason", "Proctoring violation"))[:120]

    prog = Progress.query.filter_by(user_id=current_user.id, problem_id=problem.id).first()
    if not prog:
        prog = Progress(user_id=current_user.id, problem_id=problem.id, status="Attempted", attempts=0, violations=0, is_locked=False)
        db.session.add(prog)

    if not prog.is_locked:
        prog.violations += 1
        if prog.violations >= 5:
            prog.is_locked = True
            db.session.add(ActivityLog(
                user_id=current_user.id,
                action="Problem Locked",
                details=f"Permanently locked out of '{problem.title}' after 5 violations ({reason})",
            ))
        db.session.commit()

    return jsonify(violations=prog.violations, is_locked=prog.is_locked, max_violations=5)


@problem_bp.get("/api/lock-chat/<int:progress_id>")
@login_required
def api_get_lock_chat(progress_id):
    prog = Progress.query.get_or_404(progress_id)
    if current_user.role != "admin" and prog.user_id != current_user.id:
        abort(403)
    problem = db.session.get(Problem, prog.problem_id)
    msgs = LockChatMessage.query.filter_by(progress_id=prog.id).order_by(LockChatMessage.created_at.asc()).all()
    if current_user.role == "student":
        for m in msgs:
            if m.is_unlock_event and not m.seen_by_student:
                m.seen_by_student = True
        db.session.commit()
    return jsonify(
        progress_id=prog.id,
        problem_id=prog.problem_id,
        problem_title=problem.title if problem else "",
        is_locked=prog.is_locked,
        violations=prog.violations,
        messages=[
            {
                "id": m.id,
                "sender_role": m.sender_role,
                "sender_name": m.sender.name if m.sender else m.sender_role,
                "message": m.message,
                "is_unlock_event": m.is_unlock_event,
                "created_at": m.created_at.strftime("%d %b %Y, %H:%M"),
            }
            for m in msgs
        ],
    )


@problem_bp.post("/api/lock-chat/<int:progress_id>")
@login_required
def api_post_lock_chat(progress_id):
    prog = Progress.query.get_or_404(progress_id)
    if current_user.role != "admin" and prog.user_id != current_user.id:
        abort(403)
    if current_user.role == "student" and not prog.is_locked:
        return jsonify(error="Lock chat is only available for locked problems."), 400
    data = request.get_json(silent=True) or {}
    text = str(data.get("message", "")).strip()[:1000]
    if not text:
        return jsonify(error="Message cannot be empty."), 400
    msg = LockChatMessage(
        progress_id=prog.id,
        sender_id=current_user.id,
        sender_role=current_user.role,
        message=text,
    )
    db.session.add(msg)
    db.session.commit()
    return jsonify(id=msg.id, sender_role=msg.sender_role, message=msg.message, created_at=msg.created_at.strftime("%d %b %Y, %H:%M")), 201


# --- REST API Endpoints ---

@problem_bp.get("/api/problems")
@login_required
def api_list_problems():
    query = Problem.query.filter_by(is_published=True)
    difficulty = request.args.get("difficulty", "").strip()
    topic = request.args.get("topic", "").strip()
    search = request.args.get("q", "").strip()
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if topic:
        query = query.filter_by(topic=topic)
    if search:
        query = query.filter(
            (Problem.title.ilike(f"%{search}%")) | (Problem.topic.ilike(f"%{search}%"))
        )

    items = query.order_by(Problem.id.asc()).all()
    return jsonify(
        problems=[
            {
                "id": p.id,
                "title": p.title,
                "slug": p.slug,
                "difficulty": p.difficulty,
                "topic": p.topic,
                "acceptance_rate": p.acceptance_rate,
            }
            for p in items
        ]
    )


@problem_bp.get("/api/problems/<int:problem_id>")
@login_required
def api_get_problem(problem_id):
    p = Problem.query.filter_by(id=problem_id, is_published=True).first_or_404()
    sample_tests = TestCase.query.filter_by(problem_id=p.id, is_hidden=False).all()
    return jsonify(
        id=p.id,
        title=p.title,
        slug=p.slug,
        statement=p.statement,
        difficulty=p.difficulty,
        topic=p.topic,
        constraints=p.constraints,
        starter_code=p.starter_code,
        sample_tests=[{"input": t.input_data, "expected_output": t.expected_output} for t in sample_tests],
    )
