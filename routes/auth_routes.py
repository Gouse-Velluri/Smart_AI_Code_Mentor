from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from models import User, Problem

auth_bp = Blueprint("auth", __name__)


def _establish_session(user, remember=True):
    """Unified single-login session establishment across HTML & API routes."""
    login_user(user, remember=remember)
    session.permanent = True
    session["auth_user"] = {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "pw_hash": user.password_hash,
    }


@auth_bp.get("/")
def home():
    problem_count = Problem.query.filter_by(is_published=True).count()
    user_count = User.query.count()
    return render_template("index.html", problem_count=problem_count, user_count=user_count)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("admin.admin_dashboard") if current_user.role == "admin" else url_for("dashboard.dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or "@" not in email or len(password) < 8 or password != confirm:
            flash("Please check your details. Passwords must match and contain at least 8 characters.", "error")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("This email is already registered.", "error")
            return render_template("register.html")
        user = User(name=name, email=email, password_hash=generate_password_hash(password), role="student")
        db.session.add(user)
        db.session.commit()
        _establish_session(user, remember=True)
        flash("Account created successfully! Welcome to Smart AI Code Mentor.", "success")
        return redirect(url_for("dashboard.dashboard"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.admin_dashboard") if current_user.role == "admin" else url_for("dashboard.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            _establish_session(user, remember=bool(request.form.get("remember")) or True)
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("admin.admin_dashboard") if user.role == "admin" else url_for("dashboard.dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("login.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        new_pw = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if not email or len(new_pw) < 8 or new_pw != confirm:
            flash("Enter a valid email and matching passwords (min 8 chars).", "error")
            return render_template("forgot_password.html")
        user = User.query.filter_by(email=email).first()
        if user:
            user.password_hash = generate_password_hash(new_pw)
            db.session.commit()
        flash("If that email exists, your password has been updated. You can now log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("forgot_password.html")


@auth_bp.get("/logout")
@login_required
def logout():
    session.pop("auth_user", None)
    logout_user()
    return render_template("logout_anim.html")


# --- REST API Endpoints ---

@auth_bp.post("/api/register")
def api_register():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not name or "@" not in email or len(password) < 8:
        return jsonify(error="Invalid registration data. Password must be at least 8 characters."), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="Email already registered."), 409
    user = User(name=name, email=email, password_hash=generate_password_hash(password), role="student")
    db.session.add(user)
    db.session.commit()
    _establish_session(user, remember=True)
    return jsonify(id=user.id, name=user.name, email=user.email, role=user.role), 201


@auth_bp.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify(error="Invalid email or password."), 401
    _establish_session(user, remember=bool(data.get("remember")) or True)
    return jsonify(id=user.id, name=user.name, email=user.email, role=user.role)


@auth_bp.post("/api/logout")
@login_required
def api_logout():
    session.pop("auth_user", None)
    logout_user()
    return jsonify(message="Logged out")


@auth_bp.get("/api/me")
@login_required
def api_me():
    return jsonify(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        points=current_user.points,
        streak_days=current_user.streak_days,
    )
