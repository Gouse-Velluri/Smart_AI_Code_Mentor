# Smart AI Code Mentor

Enterprise-level AI-powered Python coding practice and guided learning platform built with **Flask, SQLAlchemy, CodeMirror, Chart.js, Docker Judge, and Grok AI (xAI)**.

## Features Implemented (All 13 Report Pages Covered)
- **Landing Page**: Parallax hero, platform stats, feature cards, how-it-works, supported technologies, dark/light theme toggle.
- **Authentication**: Registration with duplicate-email prevention, login with Remember Me, password visibility toggle, forgot-password reset, role-based access (`student`, `admin`), CSRF protection.
- **Student Dashboard**: Solved count, submissions, acceptance rate, learning streak, Chart.js 7-day activity & topic-wise performance charts, difficulty progress bars, recommended problems, achievements.
- **Problem Catalogue**: 26 original Python problems across 15 topics (`Easy`, `Medium`, `Hard`), search, difficulty/topic/status filters, acceptance rate, pagination.
- **3-Panel Coding Workspace**: Resizable left/center/right panels, CodeMirror 5 Python editor with draft persistence, **Run Sample Tests**, **Submit Solution** (sample + hidden tests), and **AI Mentor Chat**.
- **Grok AI Mentor (`services/grok_mentor.py`)**: Progressive 3-level hints (Concept → Approach → Pseudocode), error explanation, concept explanation, code review, optimization suggestions, and graceful offline fallback.
- **Isolated Judge (`judge/Dockerfile`, `judge/worker.py`, `services/judge_service.py`)**: Docker-isolated execution with non-root user, no network, CPU/memory/PID/time limits, plus a clearly marked local-only prototype runner for dev when Docker is unavailable.
- **Leaderboard, Contests, Profile & Admin Dashboard**: Global/Weekly/Monthly rankings, timed contests, initials avatar & badges, full Admin CRUD for problems, test cases, contests, and user roles.

## Quick Start (Windows)
1. Install dependencies (already satisfied if using the workspace Python):
   ```powershell
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set `SECRET_KEY`, `XAI_API_KEY`, and `XAI_MODEL`:
   ```powershell
   Copy-Item .env.example .env
   ```
3. Run the Flask application:
   ```powershell
   python app.py
   ```
4. Open `http://127.0.0.1:5000` in your browser.

### Default Seeded Accounts (Development)
- **Admin**: `admin@smartmentor.local` / `Admin@12345`
- **Demo Student**: `student@smartmentor.local` / `Student@12345`

## Running Tests
```powershell
pytest -v
```

## Production Docker Judge Setup
For public or multi-user deployments, never rely on the local prototype runner. Build and run the isolated Docker judge:
```powershell
docker build -t smart-mentor-python-runner:latest -f judge/Dockerfile judge
$env:JUDGE_MODE="worker"
python judge/worker.py
```
