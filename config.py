import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me-in-production")
    _default_db = "sqlite:////tmp/smart_mentor.db" if os.getenv("VERCEL") else "sqlite:///smart_mentor.db"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", _default_db)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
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
