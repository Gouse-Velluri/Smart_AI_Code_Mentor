import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _resolve_database_uri():
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        return "sqlite:////tmp/smart_mentor.db" if os.getenv("VERCEL") else "sqlite:///smart_mentor.db"
    if url.startswith("postgres://"):
        url = "postgresql+pg8000://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+pg8000://" + url[len("postgresql://"):]
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me-in-production")
    SQLALCHEMY_DATABASE_URI = _resolve_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1" if os.getenv("VERCEL") else "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    MAX_CONTENT_LENGTH = 256 * 1024
    WTF_CSRF_TIME_LIMIT = 7200

    # Grok / xAI configuration (server-side only)
    XAI_API_KEY = os.getenv("XAI_API_KEY", "")
    XAI_MODEL = os.getenv("XAI_MODEL", "grok-2-latest")
    XAI_BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1")

    # Judge configuration: 'docker' or 'local_prototype' (auto-falls back if docker unavailable in dev)
    JUDGE_MODE = os.getenv("JUDGE_MODE", "auto")
    JUDGE_IMAGE = os.getenv("JUDGE_IMAGE", "smart-mentor-python-runner:latest")
    JUDGE_TIME_LIMIT = int(os.getenv("JUDGE_TIME_LIMIT", "3"))


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    JUDGE_MODE = "local_prototype"
