from datetime import datetime, timedelta
from models import Progress, User, Problem, Achievement, Contest, ContestEntry, ActivityLog
from extensions import db

DIFFICULTY_POINTS = {"Easy": 10, "Medium": 25, "Hard": 50}


def _award_achievement(user_id: int, title: str, description: str, icon: str = "award"):
    exists = Achievement.query.filter_by(user_id=user_id, title=title).first()
    if not exists:
        db.session.add(
            Achievement(user_id=user_id, title=title, description=description, badge_icon=icon)
        )


def refresh_progress(user_id: int, problem_id: int, verdict: str):
    """Update per-problem progress, user streak, points, achievements, and active contest scores."""
    row = Progress.query.filter_by(user_id=user_id, problem_id=problem_id).first()
    was_already_solved = row is not None and row.status == "Solved"

    if not row:
        row = Progress(user_id=user_id, problem_id=problem_id, attempts=0)
        db.session.add(row)

    row.attempts += 1
    row.last_attempt_at = datetime.utcnow()

    user = db.session.get(User, user_id)
    today = datetime.utcnow().date()

    if user:
        if user.last_active_date is None:
            user.streak_days = 1
        elif user.last_active_date == today - timedelta(days=1):
            user.streak_days += 1
        elif user.last_active_date < today - timedelta(days=1):
            user.streak_days = 1
        user.last_active_date = today

    if verdict == "Accepted":
        row.status = "Solved"
        problem = db.session.get(Problem, problem_id)
        db.session.add(ActivityLog(
            user_id=user_id,
            action="Solved Problem",
            details=f"Accepted solution for '{problem.title if problem else problem_id}'",
        ))
        if not was_already_solved and user:
            pts = DIFFICULTY_POINTS.get(problem.difficulty if problem else "Easy", 10)
            user.points += pts

            # Update any active contest entry containing this problem
            active_contests = Contest.query.filter_by(status="Active").all()
            for c in active_contests:
                p_ids = [x.strip() for x in (c.problem_ids or "").split(",") if x.strip()]
                if str(problem_id) in p_ids:
                    entry = ContestEntry.query.filter_by(contest_id=c.id, user_id=user_id).first()
                    if entry:
                        entry.score += pts

        db.session.flush()
        solved_count = Progress.query.filter_by(user_id=user_id, status="Solved").count()
        if solved_count >= 1:
            _award_achievement(user_id, "First Solve", "Solved your first Python challenge.", "trophy")
        if solved_count >= 5:
            _award_achievement(user_id, "Problem Solver", "Solved 5 Python challenges.", "star")
        if solved_count >= 10:
            _award_achievement(user_id, "Code Mentor Pro", "Solved 10 Python challenges.", "medal")
        if user and user.streak_days >= 3:
            _award_achievement(user_id, "3-Day Streak", "Practiced coding 3 days in a row.", "flame")
    elif row.status != "Solved":
        row.status = "Attempted"

    db.session.commit()
