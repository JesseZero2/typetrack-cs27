
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Acquire Stage
# Date: December 8, 2026

from exceptions import ApiError, AccessDenied
from extensions import db
from models import TypingAttempt
from pipeline.base import PipelineStage
from services.authorization import require_role
from services.attempt_service import validate_id


class AcquireStage(PipelineStage):
    """Acquire an authorized attempt and submission data."""

    def __init__(self):
        super().__init__("acquire")

    def run(self, context):

        actor = context["actor"]

        try:
            require_role(actor, "student")

        except ApiError as error:

            if error.status == 403:

                raise AccessDenied(
                    error.message,
                    error.code,
                    error.status
                ) from error

            raise

        attempt_id = validate_id(
            context["requested_id"]
        )

        attempt = db.session.get(
            TypingAttempt,
            attempt_id
        )

        if attempt is None:

            raise ApiError(
                "Typing attempt not found.",
                "attempt_not_found",
                404
            )

        if attempt.student_id != actor.id:

            raise AccessDenied(
                "Typing attempt not found.",
                "attempt_not_found",
                404
            )

        # Attach only an authorized attempt to the run.
        context["attempt"] = attempt
        context["attempt_id"] = attempt.id

        context["data"] = context["load_data"]()

        return context
