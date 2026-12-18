import os
from flask import Flask, render_template, jsonify, request, session
from flask_wtf.csrf import generate_csrf
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash
from config import Config
from extensions import db, login_manager, csrf
from models import User
from seed import seed_data
from routes.auth_routes import auth_bp
from routes.problem_routes import problem_bp
from routes.submission_routes import submission_bp
from routes.mentor_routes import mentor_bp
from routes.dashboard_routes import dashboard_bp
from routes.admin_routes import admin_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.session_protection = "basic"

    @login_manager.user_loader
    def load_user(user_id):
        try:
            uid = int(user_id)
        except (TypeError, ValueError):
            return None
        user = db.session.get(User, uid)
        if user:
            return user
        # Hydrate user from signed session on ephemeral serverless containers (e.g. Vercel /tmp SQLite)
        auth_data = session.get("auth_user")
        if auth_data and str(auth_data.get("id")) == str(uid) and auth_data.get("email"):
            existing = User.query.filter_by(email=auth_data["email"]).first()
            if existing:
                return existing
            hydrated = User(
                id=uid,
                name=auth_data.get("name", "Student"),
                email=auth_data["email"],
                password_hash=auth_data.get("pw_hash") or generate_password_hash("session-hydrated"),
                role=auth_data.get("role", "student"),
            )
            db.session.add(hydrated)
            db.session.commit()
            return hydrated
        return None

    @app.context_processor
    def inject_csrf():
        return {"csrf_token": generate_csrf}

    app.register_blueprint(auth_bp)
    app.register_blueprint(problem_bp)
    app.register_blueprint(submission_bp)
    app.register_blueprint(mentor_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()
        if db.engine.dialect.name == "sqlite":
            migrations = {
                "problem": [
                    ("input_description", "TEXT DEFAULT ''"),
                    ("output_description", "TEXT DEFAULT ''"),
                    ("explanation", "TEXT DEFAULT ''"),
                    ("tags", "VARCHAR(200) DEFAULT ''"),
                ],
                "user": [
                    ("points", "INTEGER DEFAULT 0 NOT NULL"),
                    ("streak_days", "INTEGER DEFAULT 0 NOT NULL"),
                    ("last_active_date", "DATE"),
                ],
                "submission": [
                    ("tests_passed", "INTEGER DEFAULT 0"),
                    ("tests_total", "INTEGER DEFAULT 0"),
                    ("is_run_only", "BOOLEAN DEFAULT 0 NOT NULL"),
                ],
                "progress": [
                    ("violations", "INTEGER DEFAULT 0 NOT NULL"),
                    ("is_locked", "BOOLEAN DEFAULT 0 NOT NULL"),
                ],
                "lock_chat_message": [
                    ("cleared_by_student", "BOOLEAN DEFAULT 0 NOT NULL"),
                ],
            }
            for tbl, col_list in migrations.items():
                cols = {row[1] for row in db.session.execute(text(f"PRAGMA table_info({tbl})")).fetchall()}
                for col_name, col_def in col_list:
                    if col_name not in cols:
                        db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {col_name} {col_def}"))
            db.session.commit()
        seed_data()

    @app.errorhandler(403)
    def forbidden(_):
        if request.path.startswith("/api/"):
            return jsonify(error="Forbidden: insufficient permissions."), 403
        return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

    @app.errorhandler(404)
    def not_found(_):
        if request.path.startswith("/api/"):
            return jsonify(error="Resource not found."), 404
        return render_template("error.html", code=404, message="The page or resource was not found."), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
