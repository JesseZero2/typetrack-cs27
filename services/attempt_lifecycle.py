
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Attempt Lifecycle Service
# Date: December 8, 2026

from exceptions import ApiError
from extensions import db
from models import Classroom, TypingAttempt

from services.authorization import require_role
from services.attempt_service import validate_id
from pipeline.serve import serialize_result


def get_attempt_result(user, attempt_id):
    """Retrieve an authorized attempt and its saved result."""

    require_role(user, "student", "instructor")

    validate_id(attempt_id)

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

    # Students can only access their own attempts.
    if user.role == "student":

        if attempt.student_id != user.id:
            raise ApiError(
                "Typing attempt not found.",
                "attempt_not_found",
                404
            )

    # Instructors can only access completed attempts
    # belonging to classrooms they manage.
    elif user.role == "instructor":

        classroom = None

        if attempt.class_id is not None:
            classroom = db.session.get(
                Classroom,
                attempt.class_id
            )

        if (
            attempt.status != "completed"
            or classroom is None
            or classroom.instructor_id != user.id
        ):
            raise ApiError(
                "Typing attempt not found.",
                "attempt_not_found",
                404
            )

    # Reuse the existing safe result serializer.
    if attempt.status == "completed":
        return serialize_result(attempt)

    # Unfinished attempts do not have calculated scores.
    return {
        "id": attempt.id,
        "status": attempt.status,
        "mode": attempt.mode,
        "duration_seconds": attempt.duration_seconds,
        "elapsed_ms": None,
        "wpm": None,
        "accuracy": None,
        "total_keystrokes": None,
        "correct_keystrokes": None,
        "incorrect_chars": None,
        "correct_final_chars": None,
        "rank_eligible": False,
        "errors": []
    }
