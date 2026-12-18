import json
import os
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from extensions import db
from models import User, Problem, TestCase, Submission, Contest, Progress, ProblemDraft, ActivityLog, LockChatMessage, Achievement
from routes.rbac import admin_required
from services.grok_mentor import GrokMentor

admin_bp = Blueprint("admin", __name__)


def _student_monitoring_rows(search: str = "", locked_problem_id: int = None):
    q = User.query.filter_by(role="student")
    if search:
        q = q.filter((User.name.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%")))
    students = q.order_by(User.points.desc(), User.created_at.desc()).limit(100).all()

    rows = []
    for s in students:
        unique_solved = Progress.query.filter_by(user_id=s.id, status="Solved").count()
        total_subs = Submission.query.filter_by(user_id=s.id, is_run_only=False).count()
        acc_subs = Submission.query.filter_by(user_id=s.id, is_run_only=False, verdict="Accepted").count()
        accuracy = round((acc_subs / total_subs) * 100, 1) if total_subs else 0.0
        locked_q = (
            db.session.query(Progress, Problem)
            .join(Problem, Problem.id == Progress.problem_id)
            .filter(Progress.user_id == s.id, Progress.is_locked.is_(True))
        )
        if locked_problem_id:
            locked_q = locked_q.filter(Problem.id == locked_problem_id)
        locked_items = locked_q.all()
        if locked_problem_id and not locked_items:
            continue
        rows.append({
            "user": s,
            "unique_solved": unique_solved,
            "total_subs": total_subs,
            "acc_subs": acc_subs,
            "accuracy": accuracy,
            "locked_items": locked_items,
        })
    return rows


@admin_bp.get("/admin")
@login_required
@admin_required
def admin_dashboard():
    student_search = request.args.get("student_q", "").strip()
    locked_problem_id = request.args.get("locked_problem_id", type=int)
    total_students = User.query.filter_by(role="student").count()
    published_problems = Problem.query.filter_by(is_published=True).count()
    total_unique_solved = Progress.query.filter_by(status="Solved").count()
    total_submissions = Submission.query.filter_by(is_run_only=False).count()
    accepted_submissions = Submission.query.filter_by(is_run_only=False, verdict="Accepted").count()
    since_7d = datetime.utcnow().date() - timedelta(days=7)
    active_students = User.query.filter(User.role == "student", User.last_active_date >= since_7d).count()
    total_locked = Progress.query.filter_by(is_locked=True).count()

    locked_problem_options = (
        db.session.query(Problem.id, Problem.title)
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.is_locked.is_(True))
        .distinct()
        .order_by(Problem.id.asc())
        .all()
    )

    student_rows = _student_monitoring_rows(student_search, locked_problem_id=locked_problem_id)
    locked_records = (
        db.session.query(Progress, User, Problem)
        .join(User, User.id == Progress.user_id)
        .join(Problem, Problem.id == Progress.problem_id)
        .filter(Progress.is_locked.is_(True))
        .order_by(Progress.last_attempt_at.desc())
        .all()
    )
    is_ephemeral_db = bool(os.getenv("VERCEL") and not os.getenv("DATABASE_URL"))
    recent_activity = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(12).all()
    recent_submissions = (
        Submission.query.filter_by(is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(20)
        .all()
    )
    drafts = ProblemDraft.query.order_by(ProblemDraft.created_at.desc()).limit(20).all()

    return render_template(
        "admin.html",
        total_students=total_students,
        published_problems=published_problems,
        total_unique_solved=total_unique_solved,
        total_submissions=total_submissions,
        accepted_submissions=accepted_submissions,
        active_students=active_students,
        total_locked=total_locked,
        locked_records=locked_records,
        is_ephemeral_db=is_ephemeral_db,
        locked_problem_options=locked_problem_options,
        selected_locked_pid=locked_problem_id,
        student_rows=student_rows,
        student_search=student_search,
        recent_activity=recent_activity,
        recent_submissions=recent_submissions,
        drafts=drafts,
        problem_list=Problem.query.order_by(Problem.id.desc()).limit(50).all(),
        user_list=User.query.order_by(User.created_at.desc()).limit(50).all(),
        contest_list=Contest.query.order_by(Contest.start_time.desc()).all(),
    )


@admin_bp.post("/admin/problems")
@login_required
@admin_required
def admin_add_problem():
    title = request.form.get("title", "").strip()
    statement = request.form.get("statement", "").strip()
    difficulty = request.form.get("difficulty", "Easy")
    topic = request.form.get("topic", "Python Basics").strip()
    constraints = request.form.get("constraints", "").strip()
    starter_code = request.form.get("starter_code", "# Write your solution here\n")
    slug = "-".join(title.lower().split())
    if not title or not statement:
        flash("Title and problem statement are required.", "error")
    elif Problem.query.filter_by(slug=slug).first():
        flash("A problem with that title already exists.", "error")
    else:
        p = Problem(
            title=title,
            slug=slug,
            statement=statement,
            difficulty=difficulty if difficulty in ("Easy", "Medium", "Hard") else "Easy",
            topic=topic,
            constraints=constraints,
            starter_code=starter_code,
        )
        db.session.add(p)
        db.session.commit()
        flash("Problem added successfully.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/problems/<int:problem_id>/update")
@login_required
@admin_required
def admin_update_problem(problem_id):
    problem = Problem.query.get_or_404(problem_id)
    problem.title = request.form.get("title", problem.title).strip()
    problem.statement = request.form.get("statement", problem.statement).strip()
    problem.topic = request.form.get("topic", problem.topic).strip()
    problem.constraints = request.form.get("constraints", problem.constraints).strip()
    difficulty = request.form.get("difficulty", problem.difficulty)
    if difficulty in ("Easy", "Medium", "Hard"):
        problem.difficulty = difficulty
    problem.is_published = bool(request.form.get("is_published"))
    db.session.commit()
    flash("Problem updated.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/problems/<int:problem_id>/tests")
@login_required
@admin_required
def admin_add_test(problem_id):
    problem = Problem.query.get_or_404(problem_id)
    input_data = request.form.get("input_data", "")
    expected = request.form.get("expected_output", "")
    if not input_data and not expected:
        flash("Enter test input and expected output.", "error")
    else:
        db.session.add(
            TestCase(
                problem_id=problem.id,
                input_data=input_data,
                expected_output=expected,
                is_hidden=bool(request.form.get("is_hidden")),
            )
        )
        db.session.commit()
        flash("Test case added.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/problems/<int:problem_id>/archive")
@login_required
@admin_required
def admin_archive_problem(problem_id):
    problem = Problem.query.get_or_404(problem_id)
    problem.is_published = False
    db.session.commit()
    flash("Problem archived; historical submissions are preserved.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/drafts/<int:draft_id>/publish")
@login_required
@admin_required
def admin_publish_draft(draft_id):
    draft = ProblemDraft.query.get_or_404(draft_id)
    title = request.form.get("title", draft.title).strip()
    statement = request.form.get("statement", draft.statement).strip()
    difficulty = request.form.get("difficulty", draft.difficulty)
    topic = request.form.get("topic", draft.topic).strip()
    constraints = request.form.get("constraints", draft.constraints).strip()
    sample_input = request.form.get("sample_input", draft.sample_input)
    sample_output = request.form.get("sample_output", draft.sample_output)
    hidden_tests_raw = request.form.get("hidden_tests_json", draft.hidden_tests_json)

    base_slug = "-".join(title.lower().split()) or f"ai-problem-{draft.id}"
    slug = base_slug
    if Problem.query.filter_by(slug=slug).first():
        slug = f"{base_slug}-{draft.id}"

    p = Problem(
        title=title,
        slug=slug,
        statement=statement,
        difficulty=difficulty if difficulty in ("Easy", "Medium", "Hard") else "Easy",
        topic=topic,
        input_description=draft.input_description,
        output_description=draft.output_description,
        explanation=draft.explanation,
        tags=draft.tags,
        constraints=constraints,
        starter_code="# Write your Python solution here\n",
        is_published=True,
    )
    db.session.add(p)
    db.session.flush()

    if sample_input or sample_output:
        db.session.add(TestCase(problem_id=p.id, input_data=sample_input, expected_output=sample_output, is_hidden=False))

    try:
        hidden_list = json.loads(hidden_tests_raw or "[]")
        for hc in hidden_list:
            if isinstance(hc, dict) and ("input" in hc or "expected_output" in hc):
                db.session.add(
                    TestCase(
                        problem_id=p.id,
                        input_data=str(hc.get("input", "")),
                        expected_output=str(hc.get("expected_output", "")),
                        is_hidden=True,
                    )
                )
    except Exception:
        pass

    draft.status = "Published"
    draft.published_problem_id = p.id
    db.session.add(ActivityLog(user_id=current_user.id, action="Published AI Problem", details=f"Published '{p.title}'"))
    db.session.commit()
    flash(f"Draft '{p.title}' approved and published to the student catalogue!", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/drafts/<int:draft_id>/archive")
@login_required
@admin_required
def admin_archive_draft(draft_id):
    draft = ProblemDraft.query.get_or_404(draft_id)
    draft.status = "Archived"
    db.session.commit()
    flash("Draft archived.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.get("/admin/students/<int:user_id>")
@login_required
@admin_required
def admin_student_detail(user_id):
    student = User.query.filter_by(id=user_id, role="student").first_or_404()
    progress_rows = (
        db.session.query(Progress, Problem)
        .join(Problem, Problem.id == Progress.problem_id)
        .filter(Progress.user_id == student.id)
        .order_by(Progress.last_attempt_at.desc())
        .all()
    )
    locked_items = [(prog, prob) for prog, prob in progress_rows if prog.is_locked]
    solved_count = sum(1 for prog, _ in progress_rows if prog.status == "Solved")
    submissions = (
        Submission.query.filter_by(user_id=student.id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .all()
    )
    accepted_count = sum(1 for s in submissions if s.verdict == "Accepted")
    accuracy = round((accepted_count / len(submissions)) * 100, 1) if submissions else 0.0
    achievements = Achievement.query.filter_by(user_id=student.id).order_by(Achievement.earned_at.desc()).all()

    return render_template(
        "admin_student_detail.html",
        student=student,
        progress_rows=progress_rows,
        locked_items=locked_items,
        solved_count=solved_count,
        submissions=submissions,
        accepted_count=accepted_count,
        accuracy=accuracy,
        achievements=achievements,
    )


@admin_bp.post("/admin/unlock/<int:progress_id>")
@login_required
@admin_required
def admin_unlock_problem(progress_id):
    prog = Progress.query.get_or_404(progress_id)
    prog.is_locked = False
    prog.violations = 0
    student = db.session.get(User, prog.user_id)
    problem = db.session.get(Problem, prog.problem_id)
    db.session.add(ActivityLog(
        user_id=current_user.id,
        action="Unlocked Problem",
        details=f"Unlocked '{problem.title if problem else prog.problem_id}' for {student.name if student else prog.user_id}",
    ))
    db.session.add(LockChatMessage(
        progress_id=prog.id,
        sender_id=current_user.id,
        sender_role="admin",
        message=f"Good news {student.name if student else ''}! '{problem.title if problem else 'Your problem'}' has been unlocked by the Admin. Happy coding!",
        is_unlock_event=True,
        seen_by_student=False,
    ))
    db.session.commit()
    flash(f"Unlocked '{problem.title if problem else 'Problem'}' for {student.name if student else 'student'}.", "success")
    return redirect(url_for("admin.admin_dashboard") + "#student-monitoring")


@admin_bp.post("/api/admin/lock-chat/<int:progress_id>/ai-reply")
@login_required
@admin_required
def api_admin_ai_unlock_reply(progress_id):
    prog = Progress.query.get_or_404(progress_id)
    student = db.session.get(User, prog.user_id)
    problem = db.session.get(Problem, prog.problem_id)
    last_student_msg = (
        LockChatMessage.query.filter_by(progress_id=prog.id, sender_role="student")
        .order_by(LockChatMessage.created_at.desc())
        .first()
    )
    reply = GrokMentor().draft_unlock_reply(
        student_name=student.name if student else "Student",
        problem_title=problem.title if problem else "Coding Challenge",
        student_message=last_student_msg.message if last_student_msg else "",
    )
    return jsonify(reply=reply)


@admin_bp.post("/admin/users/<int:user_id>/role")
@login_required
@admin_required
def admin_update_user_role(user_id):
    user = User.query.get_or_404(user_id)
    role = request.form.get("role")
    if role in ("student", "admin") and user.id != current_user.id:
        user.role = role
        db.session.commit()
        flash("User role updated.", "success")
    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.post("/admin/contests")
@login_required
@admin_required
def admin_add_contest():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    start_str = request.form.get("start_time", "")
    end_str = request.form.get("end_time", "")
    status = request.form.get("status", "Scheduled")
    problem_ids = request.form.get("problem_ids", "1,2,3").strip()
    try:
        start_time = datetime.fromisoformat(start_str)
        end_time = datetime.fromisoformat(end_str)
    except ValueError:
        flash("Invalid contest date/time format.", "error")
        return redirect(url_for("admin.admin_dashboard"))
    if not title:
        flash("Contest title is required.", "error")
        return redirect(url_for("admin.admin_dashboard"))
    c = Contest(
        title=title,
        description=description,
        start_time=start_time,
        end_time=end_time,
        status=status if status in ("Scheduled", "Active", "Ended") else "Scheduled",
        problem_ids=problem_ids,
    )
    db.session.add(c)
    db.session.commit()
    flash("Contest created.", "success")
    return redirect(url_for("admin.admin_dashboard"))


# --- REST API Endpoints ---

@admin_bp.post("/api/admin/ai-generate")
@login_required
@admin_required
def api_admin_ai_generate():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "Python Basics")).strip()
    idea = str(data.get("idea", "Sum of positive numbers")).strip()
    difficulty = str(data.get("difficulty", "Easy")).strip()

    generated = GrokMentor().generate_problem_draft(topic=topic, idea=idea, difficulty=difficulty)
    draft = ProblemDraft(
        title=str(generated.get("title", "AI Challenge"))[:180],
        statement=str(generated.get("statement", "")),
        difficulty=generated.get("difficulty", "Easy") if generated.get("difficulty") in ("Easy", "Medium", "Hard") else "Easy",
        topic=str(generated.get("topic", topic))[:80],
        input_description=str(generated.get("input_description", "")),
        output_description=str(generated.get("output_description", "")),
        constraints=str(generated.get("constraints", "")),
        sample_input=str(generated.get("sample_input", "")),
        sample_output=str(generated.get("sample_output", "")),
        explanation=str(generated.get("explanation", "")),
        hints_json=json.dumps(generated.get("hints", [])),
        suggested_solution=str(generated.get("suggested_solution", "")),
        hidden_tests_json=json.dumps(generated.get("hidden_tests", [])),
        tags=str(generated.get("tags", ""))[:200],
        status="Draft",
        created_by=current_user.id,
    )
    db.session.add(draft)
    db.session.commit()

    return jsonify(
        draft_id=draft.id,
        status=draft.status,
        title=draft.title,
        statement=draft.statement,
        difficulty=draft.difficulty,
        topic=draft.topic,
        constraints=draft.constraints,
        sample_input=draft.sample_input,
        sample_output=draft.sample_output,
        explanation=draft.explanation,
        suggested_solution=draft.suggested_solution,
    ), 201


@admin_bp.get("/api/admin/stats")
@login_required
@admin_required
def api_admin_stats():
    return jsonify(
        students=User.query.filter_by(role="student").count(),
        published_problems=Problem.query.filter_by(is_published=True).count(),
        unique_solved=Progress.query.filter_by(status="Solved").count(),
        submissions=Submission.query.filter_by(is_run_only=False).count(),
        accepted_submissions=Submission.query.filter_by(is_run_only=False, verdict="Accepted").count(),
    )


@admin_bp.get("/api/admin/analytics")
@login_required
@admin_required
def api_admin_analytics():
    verdict_rows = (
        db.session.query(Submission.verdict, func.count(Submission.id))
        .filter_by(is_run_only=False)
        .group_by(Submission.verdict)
        .all()
    )
    diff_rows = (
        db.session.query(Problem.difficulty, func.count(Problem.id))
        .filter_by(is_published=True)
        .group_by(Problem.difficulty)
        .all()
    )
    locked_rows = (
        db.session.query(Problem.title, func.count(Progress.id))
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.is_locked.is_(True))
        .group_by(Problem.title)
        .all()
    )
    return jsonify(
        verdicts={"labels": [r[0] for r in verdict_rows], "counts": [r[1] for r in verdict_rows]},
        difficulties={"labels": [r[0] for r in diff_rows], "counts": [r[1] for r in diff_rows]},
        locked_by_problem={"labels": [r[0] for r in locked_rows], "counts": [r[1] for r in locked_rows]},
    )


@admin_bp.get("/api/admin/users")
@login_required
@admin_required
def api_admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify(
        users=[
            {"id": u.id, "name": u.name, "email": u.email, "role": u.role, "points": u.points}
            for u in users
        ]
    )


@admin_bp.post("/api/admin/problems")
@login_required
@admin_required
def api_admin_create_problem():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    statement = str(data.get("statement", "")).strip()
    difficulty = str(data.get("difficulty", "Easy"))
    topic = str(data.get("topic", "Python Basics")).strip()
    if not title or not statement:
        return jsonify(error="Title and statement are required."), 400
    slug = "-".join(title.lower().split())
    if Problem.query.filter_by(slug=slug).first():
        return jsonify(error="Problem with this title already exists."), 409
    p = Problem(title=title, slug=slug, statement=statement, difficulty=difficulty, topic=topic)
    db.session.add(p)
    db.session.commit()
    return jsonify(id=p.id, title=p.title, slug=p.slug), 201


@admin_bp.put("/api/admin/problems/<int:problem_id>")
@login_required
@admin_required
def api_admin_update_problem(problem_id):
    p = Problem.query.get_or_404(problem_id)
    data = request.get_json(silent=True) or {}
    if "title" in data:
        p.title = str(data["title"]).strip()
    if "statement" in data:
        p.statement = str(data["statement"]).strip()
    if "difficulty" in data and data["difficulty"] in ("Easy", "Medium", "Hard"):
        p.difficulty = data["difficulty"]
    if "topic" in data:
        p.topic = str(data["topic"]).strip()
    if "is_published" in data:
        p.is_published = bool(data["is_published"])
    db.session.commit()
    return jsonify(id=p.id, title=p.title, is_published=p.is_published)


@admin_bp.delete("/api/admin/problems/<int:problem_id>")
@login_required
@admin_required
def api_admin_delete_problem(problem_id):
    p = Problem.query.get_or_404(problem_id)
    db.session.delete(p)
    db.session.commit()
    return jsonify(message="Problem deleted")
