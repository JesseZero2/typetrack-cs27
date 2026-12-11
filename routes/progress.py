# TypeTrack - CS-27
# Student progress REST API
# ELEC4 Python Case Study Project

from flask import Blueprint, Response, jsonify, request
from flask_login import current_user, login_required

from services.authorization import require_role
from services.analytics_filters import get_progress_parameters, get_chart_parameters
from services.analytics_service import get_student_progress
from services.chart_service import get_student_chart


progress_api = Blueprint(
    "progress_api",
    __name__,
    url_prefix="/api"
)


@progress_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@progress_api.get("/me/progress")
@login_required
def get_progress():
    """Return the current student's filtered progress and history."""

    require_role(current_user, "student")

    result = get_student_progress(
        current_user,
        **get_progress_parameters(request.args)
    )

    return jsonify(result), 200


@progress_api.get("/me/charts/wpm.png", defaults={"kind": "wpm"})
@progress_api.get("/me/charts/accuracy.png", defaults={"kind": "accuracy"})
@progress_api.get("/me/charts/errors.png", defaults={"kind": "errors"})
@login_required
def get_chart(kind):
    """Serve a private chart using the same student filters as progress."""

    require_role(current_user, "student")
    image = get_student_chart(
        current_user, kind, **get_chart_parameters(request.args)
    )
    return Response(image, mimetype="image/png")
