# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Attempt API
# Date: December 8, 2026

from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from routes.auth import require_json
from services.attempt_service import start_attempt


attempt_api = Blueprint(
    "attempt_api",
    __name__,
    url_prefix="/api"
)


@attempt_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@attempt_api.post("/attempts")
@login_required
def post_attempt():
    result = start_attempt(
        current_user,
        require_json()
    )

    return jsonify(result), 201
