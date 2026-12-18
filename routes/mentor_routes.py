from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import Submission, Hint
from services.grok_mentor import GrokMentor

mentor_bp = Blueprint("mentor", __name__)


def _save_hint_if_applicable(submission_id, level, text):
    if submission_id:
        sub = Submission.query.filter_by(id=submission_id, user_id=current_user.id).first()
        if sub:
            db.session.add(Hint(submission_id=sub.id, level=level, hint_text=text))
            db.session.commit()


@mentor_bp.get("/mentor")
@login_required
def mentor_page():
    return render_template("mentor.html")


@mentor_bp.post("/api/mentor/hint")
@login_required
def api_hint():
    data = request.get_json(silent=True) or {}
    try:
        level = int(data.get("level", 1))
    except (ValueError, TypeError):
        return jsonify(error="Hint level must be 1, 2 or 3."), 400
    if level not in (1, 2, 3):
        return jsonify(error="Hint level must be 1, 2 or 3."), 400

    answer = GrokMentor().generate_hint(
        problem=str(data.get("problem", ""))[:4000],
        code=str(data.get("code", ""))[:12000],
        diagnostic=str(data.get("diagnostic", ""))[:2000],
        level=level,
    )
    _save_hint_if_applicable(data.get("submission_id"), level, answer)
    return jsonify(answer=answer, level=level)


@mentor_bp.post("/api/mentor/explain-error")
@login_required
def api_explain_error():
    data = request.get_json(silent=True) or {}
    answer = GrokMentor().explain_error(
        code=str(data.get("code", ""))[:12000],
        problem=str(data.get("problem", ""))[:4000],
        diagnostic=str(data.get("diagnostic", ""))[:2000],
    )
    _save_hint_if_applicable(data.get("submission_id"), 1, answer)
    return jsonify(answer=answer)


@mentor_bp.post("/api/mentor/explain-concept")
@login_required
def api_explain_concept():
    data = request.get_json(silent=True) or {}
    concept = str(data.get("concept", data.get("question", "Python basics")))[:2000]
    answer = GrokMentor().explain_concept(
        concept=concept,
        problem=str(data.get("problem", ""))[:2000],
    )
    return jsonify(answer=answer)


@mentor_bp.post("/api/mentor/review-code")
@login_required
def api_review_code():
    data = request.get_json(silent=True) or {}
    answer = GrokMentor().review_code(
        code=str(data.get("code", ""))[:12000],
        problem=str(data.get("problem", ""))[:4000],
        verdict=str(data.get("verdict", ""))[:100],
    )
    return jsonify(answer=answer)


@mentor_bp.post("/api/mentor/optimize")
@login_required
def api_optimize():
    data = request.get_json(silent=True) or {}
    answer = GrokMentor().suggest_optimization(
        code=str(data.get("code", ""))[:12000],
        problem=str(data.get("problem", ""))[:4000],
    )
    return jsonify(answer=answer)


@mentor_bp.post("/api/mentor")
@login_required
def api_mentor_unified():
    data = request.get_json(silent=True) or {}
    try:
        level = int(data.get("level", 1))
    except (ValueError, TypeError):
        return jsonify(error="Hint level must be 1, 2 or 3."), 400
    if level not in (1, 2, 3):
        return jsonify(error="Hint level must be 1, 2 or 3."), 400

    answer = GrokMentor().respond(
        question=str(data.get("question", ""))[:3000],
        code=str(data.get("code", ""))[:12000],
        problem=str(data.get("problem", ""))[:4000],
        diagnostic=str(data.get("diagnostic", ""))[:2000],
        level=level,
    )
    _save_hint_if_applicable(data.get("submission_id"), level, answer)
    return jsonify(answer=answer, level=level)
