
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Attempt API
# Date: December 8, 2026

from datetime import datetime, timezone

from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from routes.auth import require_json
from services.attempt_service import start_attempt

from services.attempt_lifecycle import (
    get_attempt_result,
    cancel_attempt
)

from pipeline.run import run_submission


attempt_api = Blueprint(
    "attempt_api",
    __name__,
    url_prefix="/api"
)


@attempt_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def submission_received_at():
    """Capture request time using the server clock."""

    return datetime.now(timezone.utc)


@attempt_api.post("/attempts")
@login_required
def post_attempt():
    """Initialize a new typing attempt."""

    result = start_attempt(
        current_user,
        require_json()
    )

    return jsonify(result), 201


@attempt_api.put("/attempts/<int:attempt_id>")
@login_required
def put_attempt(attempt_id):
    """Submit a typing attempt for official processing."""

    received_at = submission_received_at()

    context = run_submission(
        actor=current_user,
        attempt_id=attempt_id,
        load_data=require_json,
        received_at=received_at
    )

    return jsonify(context["result"]), 200


@attempt_api.get("/attempts/<int:attempt_id>")
@login_required
def get_attempt(attempt_id):
    """Retrieve an authorized typing attempt result."""

    result = get_attempt_result(
        current_user,
        attempt_id,
        now=submission_received_at()
    )

    return jsonify(result), 200


@attempt_api.delete("/attempts/<int:attempt_id>")
@login_required
def delete_attempt(attempt_id):
    """Cancel an unfinished typing attempt."""

    cancel_attempt(
        current_user,
        attempt_id,
        now=submission_received_at()
    )

    return "", 204
