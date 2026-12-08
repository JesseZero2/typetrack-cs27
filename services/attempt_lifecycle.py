
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Attempt Lifecycle Service
# Date: December 8, 2026

from datetime import datetime, timedelta, timezone

from sqlalchemy import update

from exceptions import ApiError
from extensions import db
from models import Classroom, TypingAttempt

from services.authorization import require_role
from services.attempt_service import validate_id
from pipeline.serve import serialize_result
from pipeline.validate import as_utc, AttemptConflict


GRACE_PERIOD_SECONDS = 5


def attempt_not_found():
    """Return a controlled resource-not-found error."""

    return ApiError(
        "Typing attempt not found.",
        "attempt_not_found",
        404
    )


def expire_abandoned_attempts(
    now=None,
    student_id=None,
    attempt_id=None
):
    """Expire overdue started attempts without creating scores."""

    if now is None:
        now = datetime.now(timezone.utc)

    cutoff = as_utc(now) - timedelta(
        seconds=GRACE_PERIOD_SECONDS
    )

    conditions = [
        TypingAttempt.status == "started",
        TypingAttempt.deadline_at < cutoff
    ]

    if student_id is not None:
        validate_id(student_id)

        conditions.append(
            TypingAttempt.student_id == student_id
        )

    if attempt_id is not None:
        validate_id(attempt_id)

        conditions.append(
            TypingAttempt.id == attempt_id
        )

    statement = (
        update(TypingAttempt)
        .where(*conditions)
        .values(
            status="expired",
            rank_eligible=False
        )
        .execution_options(
            synchronize_session=False
        )
    )

    try:
        result = db.session.execute(statement)

        count = result.rowcount

        db.session.commit()

        return count

    except Exception:
        db.session.rollback()
        raise


def get_attempt_result(user, attempt_id, now=None):
    """Retrieve an authorized attempt and its saved result."""

    require_role(user, "student", "instructor")

    validate_id(attempt_id)

    attempt = db.session.get(
        TypingAttempt,
        attempt_id
    )

    if attempt is None:
        raise attempt_not_found()

    # Students can only access their own attempts.
    if user.role == "student":

        if attempt.student_id != user.id:
            raise attempt_not_found()

        if now is None:
            now = datetime.now(timezone.utc)

        # Reconcile an overdue session when its owner
        # requests the current status.
        grace_deadline = as_utc(
            attempt.deadline_at
        ) + timedelta(
            seconds=GRACE_PERIOD_SECONDS
        )

        if (
            attempt.status == "started"
            and as_utc(now) > grace_deadline
        ):
            expire_abandoned_attempts(
                now=now,
                student_id=user.id,
                attempt_id=attempt_id
            )

            attempt = db.session.get(
                TypingAttempt,
                attempt_id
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
            raise attempt_not_found()

    # Reuse the existing safe result serializer.
    if attempt.status == "completed":
        return serialize_result(attempt)

    # Non-completed attempts have no calculated scores.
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


def cancel_attempt(user, attempt_id, now=None):
    """Cancel an owned attempt using an atomic status update."""

    require_role(user, "student")

    validate_id(attempt_id)

    student_id = user.id

    attempt = db.session.get(
        TypingAttempt,
        attempt_id
    )

    if (
        attempt is None
        or attempt.student_id != student_id
    ):
        raise attempt_not_found()

    if now is None:
        now = datetime.now(timezone.utc)

    cutoff = as_utc(now) - timedelta(
        seconds=GRACE_PERIOD_SECONDS
    )

    statement = (
        update(TypingAttempt)
        .where(
            TypingAttempt.id == attempt_id,
            TypingAttempt.student_id == student_id,
            TypingAttempt.status == "started",
            TypingAttempt.deadline_at >= cutoff
        )
        .values(
            status="cancelled",
            rank_eligible=False
        )
        .execution_options(
            synchronize_session=False
        )
    )

    try:
        result = db.session.execute(statement)

        if result.rowcount == 1:
            db.session.commit()
            return

        db.session.rollback()

    except Exception:
        db.session.rollback()
        raise

    # The attempt could have expired or already reached
    # another terminal status.
    expire_abandoned_attempts(
        now=now,
        student_id=student_id,
        attempt_id=attempt_id
    )

    attempt = db.session.get(
        TypingAttempt,
        attempt_id
    )

    if attempt is None:
        raise attempt_not_found()

    if attempt.status == "expired":
        raise AttemptConflict(
            "Typing attempt has expired.",
            "attempt_expired"
        )

    raise AttemptConflict(
        "Typing attempt can no longer be cancelled."
    )
