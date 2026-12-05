from flask import Blueprint, g, jsonify, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from exceptions import ApiError
from extensions import db
from models import PipelineRun, TypingAttempt
from pipeline.base import now
from pipeline.run import recover_stale_runs, run_data, run_pipeline
from pipeline.serve import attempt_result
from routes.auth import require_json
from services.attempt_service import cancel_attempt, get_attempt, start_attempt

attempt_api = Blueprint("attempt_api", __name__, url_prefix="/api")


@attempt_api.before_request
def capture_received_time():
    g.typing_received_at = now()


@attempt_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@attempt_api.post("/attempts")
@login_required
def create():
    attempt = start_attempt(current_user, require_json())
    result = attempt_result(attempt)
    result["target_text"] = attempt.target_text_snapshot
    return jsonify(result), 201, {"Location": url_for("attempt_api.details", attempt_id=attempt.id)}


@attempt_api.put("/attempts/<int:attempt_id>")
@login_required
def submit(attempt_id):

    if current_user.role != "student":
        raise ApiError("Student access required.", "forbidden", 403)
    attempt = db.session.get(TypingAttempt, attempt_id) if attempt_id <= 2147483647 else None
    if attempt is None or attempt.student_id != current_user.id:
        raise ApiError("Attempt not found.", "attempt_not_found", 404)
    # Store an auditable validation failure for malformed submissions.
    try:
        payload = require_json()
    except ApiError as error:
        payload = error
    return jsonify(run_pipeline(attempt, current_user.id, payload, g.typing_received_at))


@attempt_api.delete("/attempts/<int:attempt_id>")
@login_required
def cancel(attempt_id):
    if request.get_data():
        raise ApiError("DELETE does not accept a body.", "invalid_fields")
    cancel_attempt(current_user, attempt_id)
    return "", 204


@attempt_api.get("/attempts/<int:attempt_id>")
@login_required
def details(attempt_id):
    return jsonify(get_attempt(current_user, attempt_id))


@attempt_api.get("/pipeline/runs/latest")
@login_required
def latest_run():
    recover_stale_runs(current_user.id)
    run = db.session.scalar(select(PipelineRun).filter_by(actor_id=current_user.id)
                           .order_by(PipelineRun.id.desc()).limit(1))
    if run is None:
        raise ApiError("No pipeline runs found.", "run_not_found", 404)
    return jsonify(run_data(run))
