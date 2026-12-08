
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Diagnostics API
# Date: December 8, 2026

from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from services.pipeline_service import (
    get_latest_pipeline_run
)


pipeline_api = Blueprint(
    "pipeline_api",
    __name__,
    url_prefix="/api"
)


@pipeline_api.after_request
def prevent_caching(response):
    """Prevent caching of private pipeline information."""

    response.headers["Cache-Control"] = "no-store"

    return response


@pipeline_api.get("/pipeline/runs/latest")
@login_required
def latest_pipeline_run():
    """Retrieve the latest authorized pipeline execution."""

    result = get_latest_pipeline_run(current_user)

    return jsonify(result), 200
