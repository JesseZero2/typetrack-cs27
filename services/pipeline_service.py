
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Diagnostics Service
# Date: December 8, 2026
# Batch 4 activity: Codex, for Jesse - safe run timestamps/errors and stage order

from sqlalchemy import or_

from exceptions import ApiError
from extensions import db

from models import (
    Classroom,
    TypingAttempt,
    PipelineRun
)

from services.authorization import require_role
from services.attempt_service import utc_string


def serialize_pipeline_run(run):
    """Convert an authorized pipeline run into safe JSON."""

    return {
        "id": run.id,
        "status": run.status,
        "origin": run.origin,
        "started_at": utc_string(run.started_at),
        "finished_at": utc_string(run.finished_at) if run.finished_at else None,
        "error_code": run.error_code,
        "error_message": run.error_message,
        "stages": [
            {
                "stage": log.stage,
                "ordinal": log.ordinal,
                "status": log.status,
                "records_in": log.records_in,
                "records_out": log.records_out,
                "error_count": log.error_count,
                "runtime_ms": log.runtime_ms,
                "message": log.message
            }
            for log in run.stage_logs
        ]
    }


def get_latest_pipeline_run(user):
    """Retrieve the latest run visible to the current user."""

    require_role(user, "student", "instructor")

    statement = db.select(PipelineRun)

    if user.role == "student":

        # Students can view their own pipeline executions.
        statement = statement.where(
            PipelineRun.actor_id == user.id
        )

    else:

        # Instructors can view completed attempt runs
        # belonging to classrooms they manage.
        class_attempts = (
            db.select(TypingAttempt.id)
            .join(
                Classroom,
                Classroom.id == TypingAttempt.class_id
            )
            .where(
                Classroom.instructor_id == user.id,
                TypingAttempt.status == "completed"
            )
        )

        statement = statement.where(
            or_(
                PipelineRun.actor_id == user.id,
                PipelineRun.attempt_id.in_(
                    class_attempts
                )
            )
        )

    statement = (
        statement
        .order_by(
            PipelineRun.started_at.desc(),
            PipelineRun.id.desc()
        )
        .limit(1)
    )

    run = db.session.scalar(statement)

    if run is None:
        raise ApiError(
            "No pipeline execution is available.",
            "pipeline_run_not_found",
            404
        )

    return serialize_pipeline_run(run)
