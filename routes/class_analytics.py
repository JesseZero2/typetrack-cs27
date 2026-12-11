# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Classroom analytics and CSV REST resources

from flask import Blueprint, Response, jsonify, request, stream_with_context
from flask_login import current_user, login_required

from services.analytics_filters import get_class_parameters
from services.class_analytics_service import (
    authorize_class, get_class_leaderboard, get_class_statistics,
    get_class_attempts, get_report_rows
)
from services.report_service import iter_report_csv


class_analytics_api = Blueprint("class_analytics_api", __name__, url_prefix="/api")


@class_analytics_api.after_request
def prevent_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@class_analytics_api.get("/classes/<int:class_id>/leaderboard")
@login_required
def leaderboard(class_id):
    authorize_class(current_user, class_id)
    return jsonify(get_class_leaderboard(
        current_user, class_id,
        **get_class_parameters(request.args, leaderboard=True)
    ))


@class_analytics_api.get("/classes/<int:class_id>/statistics")
@login_required
def statistics(class_id):
    authorize_class(current_user, class_id, owner=True)
    return jsonify(get_class_statistics(
        current_user, class_id,
        **get_class_parameters(request.args, statistics=True)
    ))


@class_analytics_api.get("/classes/<int:class_id>/attempts")
@login_required
def attempts(class_id):
    authorize_class(current_user, class_id, owner=True)
    return jsonify(get_class_attempts(
        current_user, class_id, **get_class_parameters(request.args)
    ))


@class_analytics_api.get("/classes/<int:class_id>/report.csv")
@login_required
def report(class_id):
    authorize_class(current_user, class_id, owner=True)
    records = get_report_rows(
        current_user, class_id,
        **get_class_parameters(request.args, report=True)
    )
    return Response(
        stream_with_context(iter_report_csv(records)),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="class-{class_id}-report.csv"'
        }
    )
