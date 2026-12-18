from datetime import datetime
from flask_login import UserMixin
from extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "user"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student", nullable=False)
    points = db.Column(db.Integer, default=0, nullable=False)
    streak_days = db.Column(db.Integer, default=0, nullable=False)
    last_active_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    submissions = db.relationship("Submission", backref="user", lazy=True, cascade="all, delete-orphan")
    progress_records = db.relationship("Progress", backref="user", lazy=True, cascade="all, delete-orphan")
    achievements = db.relationship("Achievement", backref="user", lazy=True, cascade="all, delete-orphan")
    contest_entries = db.relationship("ContestEntry", backref="user", lazy=True, cascade="all, delete-orphan")

    @property
    def initials(self):
        parts = [p for p in self.name.strip().split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return self.name[:2].upper() if self.name else "U"


class Problem(db.Model):
    __tablename__ = "problem"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    statement = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), nullable=False, index=True)
    topic = db.Column(db.String(80), nullable=False, index=True)
    input_description = db.Column(db.Text, default="")
    output_description = db.Column(db.Text, default="")
    explanation = db.Column(db.Text, default="")
    tags = db.Column(db.String(200), default="")
    constraints = db.Column(db.Text, default="")
    starter_code = db.Column(db.Text, default="# Write your solution here\n")
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tests = db.relationship("TestCase", backref="problem", lazy=True, cascade="all, delete-orphan")
    submissions = db.relationship("Submission", backref="problem", lazy=True, cascade="all, delete-orphan")
    progress_records = db.relationship("Progress", backref="problem", lazy=True, cascade="all, delete-orphan")

    @property
    def acceptance_rate(self):
        total = Submission.query.filter_by(problem_id=self.id, is_run_only=False).count()
        if not total:
            return 0.0
        acc = Submission.query.filter_by(problem_id=self.id, is_run_only=False, verdict="Accepted").count()
        return round((acc / total) * 100, 1)


class TestCase(db.Model):
    __tablename__ = "test_case"
    id = db.Column(db.Integer, primary_key=True)
    problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=False, index=True)
    input_data = db.Column(db.Text, nullable=False)
    expected_output = db.Column(db.Text, nullable=False)
    is_hidden = db.Column(db.Boolean, default=False, nullable=False)


class Submission(db.Model):
    __tablename__ = "submission"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=False, index=True)
    language = db.Column(db.String(30), default="python", nullable=False)
    source_code = db.Column(db.Text, nullable=False)
    verdict = db.Column(db.String(40), default="Pending", nullable=False, index=True)
    diagnostic = db.Column(db.Text, default="")
    output_text = db.Column(db.Text, default="")
    tests_passed = db.Column(db.Integer, default=0)
    tests_total = db.Column(db.Integer, default=0)
    runtime_ms = db.Column(db.Integer, nullable=True)
    memory_kb = db.Column(db.Integer, nullable=True)
    is_run_only = db.Column(db.Boolean, default=False, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    hints = db.relationship("Hint", backref="submission", lazy=True, cascade="all, delete-orphan")


class Hint(db.Model):
    __tablename__ = "hint"
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submission.id"), nullable=False, index=True)
    level = db.Column(db.Integer, nullable=False)
    hint_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Progress(db.Model):
    __tablename__ = "progress"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=False, index=True)
    status = db.Column(db.String(20), default="Attempted", nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)
    violations = db.Column(db.Integer, default=0, nullable=False)
    is_locked = db.Column(db.Boolean, default=False, nullable=False)
    last_attempt_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "problem_id", name="uq_user_problem_progress"),)


class Achievement(db.Model):
    __tablename__ = "achievement"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), default="")
    badge_icon = db.Column(db.String(40), default="award")
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)


class Contest(db.Model):
    __tablename__ = "contest"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default="")
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default="Scheduled", nullable=False)
    problem_ids = db.Column(db.String(255), default="1,2,3")

    entries = db.relationship("ContestEntry", backref="contest", lazy=True, cascade="all, delete-orphan")


class ContestEntry(db.Model):
    __tablename__ = "contest_entry"
    id = db.Column(db.Integer, primary_key=True)
    contest_id = db.Column(db.Integer, db.ForeignKey("contest.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    score = db.Column(db.Integer, default=0, nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("contest_id", "user_id", name="uq_contest_user"),)


class JudgeJob(db.Model):
    __tablename__ = "judge_job"
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("submission.id"), nullable=False, unique=True)
    status = db.Column(db.String(20), default="Queued", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ProblemDraft(db.Model):
    __tablename__ = "problem_draft"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    statement = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), default="Easy", nullable=False)
    topic = db.Column(db.String(80), default="Python Basics", nullable=False)
    input_description = db.Column(db.Text, default="")
    output_description = db.Column(db.Text, default="")
    constraints = db.Column(db.Text, default="")
    sample_input = db.Column(db.Text, default="")
    sample_output = db.Column(db.Text, default="")
    explanation = db.Column(db.Text, default="")
    hints_json = db.Column(db.Text, default="[]")
    suggested_solution = db.Column(db.Text, default="")
    hidden_tests_json = db.Column(db.Text, default="[]")
    tags = db.Column(db.String(200), default="")
    status = db.Column(db.String(20), default="Draft", nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    published_problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ActivityLog(db.Model):
    __tablename__ = "activity_log"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    action = db.Column(db.String(80), nullable=False)
    details = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    user = db.relationship("User")


class LockChatMessage(db.Model):
    __tablename__ = "lock_chat_message"
    id = db.Column(db.Integer, primary_key=True)
    progress_id = db.Column(db.Integer, db.ForeignKey("progress.id"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    sender_role = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_unlock_event = db.Column(db.Boolean, default=False, nullable=False)
    seen_by_student = db.Column(db.Boolean, default=False, nullable=False)
    cleared_by_student = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sender = db.relationship("User")
