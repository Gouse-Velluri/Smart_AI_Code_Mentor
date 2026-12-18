from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
from extensions import db
from models import User, Problem, Submission, Progress, Achievement, Contest, ContestEntry, ActivityLog, LockChatMessage
from routes.rbac import student_required

dashboard_bp = Blueprint("dashboard", __name__)


def _difficulty_breakdown(user_id: int):
    totals = dict(
        db.session.query(Problem.difficulty, func.count(Problem.id))
        .filter_by(is_published=True)
        .group_by(Problem.difficulty)
        .all()
    )
    solved = dict(
        db.session.query(Problem.difficulty, func.count(Progress.id))
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.user_id == user_id, Progress.status == "Solved")
        .group_by(Problem.difficulty)
        .all()
    )
    return {
        "Easy": {"solved": solved.get("Easy", 0), "total": totals.get("Easy", 0)},
        "Medium": {"solved": solved.get("Medium", 0), "total": totals.get("Medium", 0)},
        "Hard": {"solved": solved.get("Hard", 0), "total": totals.get("Hard", 0)},
    }


@dashboard_bp.get("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin.admin_dashboard"))
    total = Submission.query.filter_by(user_id=current_user.id, is_run_only=False).count()
    accepted = Submission.query.filter_by(user_id=current_user.id, is_run_only=False, verdict="Accepted").count()
    solved = Progress.query.filter_by(user_id=current_user.id, status="Solved").count()
    rate = round((accepted / total) * 100, 1) if total else 0.0

    recent = (
        Submission.query.filter_by(user_id=current_user.id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(6)
        .all()
    )
    topics = (
        db.session.query(Problem.topic, func.count(Progress.id))
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.user_id == current_user.id, Progress.status == "Solved")
        .group_by(Problem.topic)
        .all()
    )
    solved_ids = {p.problem_id for p in Progress.query.filter_by(user_id=current_user.id, status="Solved").all()}
    locked_rows = (
        db.session.query(Progress, Problem)
        .join(Problem, Problem.id == Progress.problem_id)
        .filter(Progress.user_id == current_user.id, Progress.is_locked.is_(True))
        .order_by(Progress.last_attempt_at.desc())
        .all()
    )
    locked_ids = {prob.id for _, prob in locked_rows}
    excluded_ids = solved_ids | locked_ids
    recommended = (
        Problem.query.filter(Problem.is_published.is_(True), ~Problem.id.in_(excluded_ids) if excluded_ids else True)
        .order_by(Problem.id.asc())
        .limit(4)
        .all()
    )
    achievements = (
        Achievement.query.filter_by(user_id=current_user.id)
        .order_by(Achievement.earned_at.desc())
        .limit(6)
        .all()
    )
    breakdown = _difficulty_breakdown(current_user.id)

    unseen_unlocks = (
        db.session.query(LockChatMessage, Progress, Problem)
        .join(Progress, Progress.id == LockChatMessage.progress_id)
        .join(Problem, Problem.id == Progress.problem_id)
        .filter(
            Progress.user_id == current_user.id,
            LockChatMessage.is_unlock_event.is_(True),
            LockChatMessage.seen_by_student.is_(False),
        )
        .all()
    )
    unlock_notifications = [{"problem_id": prob.id, "title": prob.title, "message": msg.message} for msg, _, prob in unseen_unlocks]
    for msg, _, _ in unseen_unlocks:
        msg.seen_by_student = True
    if unseen_unlocks:
        db.session.commit()

    today = datetime.utcnow().date()
    act_labels, act_counts = [], []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        start_dt = datetime.combine(d, datetime.min.time())
        end_dt = datetime.combine(d, datetime.max.time())
        cnt = Submission.query.filter(
            Submission.user_id == current_user.id,
            Submission.is_run_only.is_(False),
            Submission.submitted_at >= start_dt,
            Submission.submitted_at <= end_dt,
        ).count()
        act_labels.append(d.strftime("%b %d"))
        act_counts.append(cnt)

    chart_data = {
        "activity": {"labels": act_labels, "counts": act_counts},
        "topics": {"labels": [t[0] for t in topics], "counts": [t[1] for t in topics]},
    }

    return render_template(
        "dashboard.html",
        total=total,
        accepted=accepted,
        solved=solved,
        rate=rate,
        recent=recent,
        topics=topics,
        recommended=recommended,
        locked_rows=locked_rows,
        achievements=achievements,
        breakdown=breakdown,
        chart_data=chart_data,
        unlock_notifications=unlock_notifications,
    )


@dashboard_bp.get("/profile")
@login_required
def profile():
    submissions = (
        Submission.query.filter_by(user_id=current_user.id, is_run_only=False)
        .order_by(Submission.submitted_at.desc())
        .limit(20)
        .all()
    )
    solved = Progress.query.filter_by(user_id=current_user.id, status="Solved").count()
    achievements = Achievement.query.filter_by(user_id=current_user.id).order_by(Achievement.earned_at.desc()).all()
    topics = (
        db.session.query(Problem.topic, func.count(Progress.id))
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.user_id == current_user.id, Progress.status == "Solved")
        .group_by(Problem.topic)
        .all()
    )
    return render_template(
        "profile.html",
        submissions=submissions,
        solved=solved,
        achievements=achievements,
        topics=topics,
    )


def _get_leaderboard_rows(period: str = "global"):
    if period == "weekly":
        since = datetime.utcnow() - timedelta(days=7)
        rows = (
            db.session.query(User, func.count(func.distinct(Submission.problem_id)).label("solved"))
            .outerjoin(
                Submission,
                (Submission.user_id == User.id)
                & (Submission.verdict == "Accepted")
                & (Submission.submitted_at >= since),
            )
            .filter(User.role == "student")
            .group_by(User.id)
            .order_by(func.count(func.distinct(Submission.problem_id)).desc(), User.points.desc(), User.name.asc())
            .limit(50)
            .all()
        )
    elif period == "monthly":
        since = datetime.utcnow() - timedelta(days=30)
        rows = (
            db.session.query(User, func.count(func.distinct(Submission.problem_id)).label("solved"))
            .outerjoin(
                Submission,
                (Submission.user_id == User.id)
                & (Submission.verdict == "Accepted")
                & (Submission.submitted_at >= since),
            )
            .filter(User.role == "student")
            .group_by(User.id)
            .order_by(func.count(func.distinct(Submission.problem_id)).desc(), User.points.desc(), User.name.asc())
            .limit(50)
            .all()
        )
    else:
        rows = (
            db.session.query(User, func.count(Progress.id).label("solved"))
            .outerjoin(Progress, (Progress.user_id == User.id) & (Progress.status == "Solved"))
            .filter(User.role == "student")
            .group_by(User.id)
            .order_by(User.points.desc(), func.count(Progress.id).desc(), User.name.asc())
            .limit(50)
            .all()
        )
    return rows


@dashboard_bp.get("/leaderboard")
@login_required
def leaderboard():
    period = request.args.get("period", "global")
    if period not in ("global", "weekly", "monthly"):
        period = "global"
    rows = _get_leaderboard_rows(period)
    return render_template("leaderboard.html", rows=rows, period=period)


@dashboard_bp.get("/contests")
@login_required
def contests():
    contest_list = Contest.query.order_by(Contest.start_time.desc()).all()
    joined_ids = {
        e.contest_id for e in ContestEntry.query.filter_by(user_id=current_user.id).all()
    }
    return render_template("contests.html", contests=contest_list, joined_ids=joined_ids)


@dashboard_bp.post("/contests/<int:contest_id>/join")
@login_required
@student_required
def join_contest(contest_id):
    contest = Contest.query.get_or_404(contest_id)
    existing = ContestEntry.query.filter_by(contest_id=contest.id, user_id=current_user.id).first()
    if not existing:
        db.session.add(ContestEntry(contest_id=contest.id, user_id=current_user.id, score=0))
        db.session.add(ActivityLog(user_id=current_user.id, action="Joined Contest", details=f"Joined '{contest.title}'"))
        db.session.commit()
        flash(f"Joined '{contest.title}'!", "success")
    return redirect(url_for("dashboard.contests"))


# --- REST API Endpoints ---

@dashboard_bp.get("/api/dashboard/stats")
@login_required
def api_stats():
    total = Submission.query.filter_by(user_id=current_user.id, is_run_only=False).count()
    accepted = Submission.query.filter_by(user_id=current_user.id, is_run_only=False, verdict="Accepted").count()
    solved = Progress.query.filter_by(user_id=current_user.id, status="Solved").count()
    return jsonify(
        total_submissions=total,
        accepted_submissions=accepted,
        solved_problems=solved,
        accuracy=round(accepted / total * 100, 1) if total else 0.0,
        points=current_user.points,
        streak_days=current_user.streak_days,
        breakdown=_difficulty_breakdown(current_user.id),
    )


@dashboard_bp.get("/api/dashboard/activity")
@login_required
def api_activity():
    days = []
    counts = []
    today = datetime.utcnow().date()
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        start_dt = datetime.combine(d, datetime.min.time())
        end_dt = datetime.combine(d, datetime.max.time())
        cnt = Submission.query.filter(
            Submission.user_id == current_user.id,
            Submission.is_run_only.is_(False),
            Submission.submitted_at >= start_dt,
            Submission.submitted_at <= end_dt,
        ).count()
        days.append(d.strftime("%b %d"))
        counts.append(cnt)
    return jsonify(labels=days, counts=counts)


@dashboard_bp.get("/api/dashboard/topic-performance")
@login_required
def api_topic_performance():
    rows = (
        db.session.query(Problem.topic, func.count(Progress.id))
        .join(Progress, Progress.problem_id == Problem.id)
        .filter(Progress.user_id == current_user.id, Progress.status == "Solved")
        .group_by(Problem.topic)
        .all()
    )
    return jsonify(labels=[r[0] for r in rows], counts=[r[1] for r in rows])


@dashboard_bp.get("/api/leaderboard")
@login_required
def api_leaderboard():
    period = request.args.get("period", "global")
    rows = _get_leaderboard_rows(period)
    return jsonify(
        period=period,
        rankings=[
            {
                "rank": idx,
                "user_id": u.id,
                "name": u.name,
                "points": u.points,
                "solved": solved,
                "badges": len(u.achievements),
            }
            for idx, (u, solved) in enumerate(rows, start=1)
        ],
    )


@dashboard_bp.get("/api/notifications")
@login_required
def api_notifications():
    if current_user.role == "admin":
        locked_rows = (
            db.session.query(Progress, User, Problem)
            .join(User, User.id == Progress.user_id)
            .join(Problem, Problem.id == Progress.problem_id)
            .filter(Progress.is_locked.is_(True))
            .order_by(Progress.last_attempt_at.desc())
            .all()
        )
        items = []
        for prog, student, prob in locked_rows:
            last_msg = (
                LockChatMessage.query.filter_by(progress_id=prog.id)
                .order_by(LockChatMessage.created_at.desc())
                .first()
            )
            ts = last_msg.created_at if last_msg else prog.last_attempt_at
            items.append({
                "id": last_msg.id if last_msg else prog.id,
                "progress_id": prog.id,
                "problem_id": prob.id,
                "problem_title": prob.title,
                "student_name": student.name,
                "violations": prog.violations,
                "is_locked": True,
                "last_message": last_msg.message if last_msg else "Locked due to 5 proctoring violations.",
                "last_sender": last_msg.sender_role if last_msg else "",
                "created_at": ts.strftime("%d %b %Y, %H:%M") if ts else "",
                "created_at_iso": (ts.isoformat() + "Z") if ts else "",
            })
        return jsonify(role="admin", count=len(items), items=items)

    # Student notifications: Admin messages/unlocks (excluding cleared)
    msgs = (
        db.session.query(LockChatMessage, Progress, Problem)
        .join(Progress, Progress.id == LockChatMessage.progress_id)
        .join(Problem, Problem.id == Progress.problem_id)
        .filter(
            Progress.user_id == current_user.id,
            LockChatMessage.sender_role == "admin",
            LockChatMessage.cleared_by_student.is_(False),
        )
        .order_by(LockChatMessage.created_at.desc())
        .limit(15)
        .all()
    )
    items = [
        {
            "id": m.id,
            "progress_id": prog.id,
            "problem_id": prob.id,
            "problem_title": prob.title,
            "is_locked": prog.is_locked,
            "is_unlock_event": m.is_unlock_event,
            "message": m.message,
            "created_at": m.created_at.strftime("%d %b %Y, %H:%M"),
            "created_at_iso": m.created_at.isoformat() + "Z",
        }
        for m, prog, prob in msgs
    ]
    return jsonify(role="student", count=len(items), items=items)


@dashboard_bp.post("/api/notifications/mark-read")
@login_required
def api_notifications_mark_read():
    if current_user.role == "student":
        rows = (
            db.session.query(LockChatMessage)
            .join(Progress, Progress.id == LockChatMessage.progress_id)
            .filter(Progress.user_id == current_user.id, LockChatMessage.seen_by_student.is_(False))
            .all()
        )
        for m in rows:
            m.seen_by_student = True
        if rows:
            db.session.commit()
    return jsonify(ok=True)


@dashboard_bp.post("/api/notifications/clear")
@login_required
def api_notifications_clear():
    if current_user.role == "student":
        rows = (
            db.session.query(LockChatMessage)
            .join(Progress, Progress.id == LockChatMessage.progress_id)
            .filter(Progress.user_id == current_user.id, LockChatMessage.cleared_by_student.is_(False))
            .all()
        )
        for m in rows:
            m.cleared_by_student = True
            m.seen_by_student = True
        if rows:
            db.session.commit()
    return jsonify(ok=True)
