
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Validation
# Date: December 8, 2026

from datetime import timedelta, timezone

from sqlalchemy import update

from exceptions import ApiError
from extensions import db
from models import TypingAttempt
from pipeline.base import PipelineStage
from services.authorization import require_class_access


class ValidationError(ApiError):
    def __init__(self, message, code="invalid_attempt"):
        super().__init__(message, code, 400)


class AttemptConflict(ApiError):
    def __init__(self, message, code="attempt_conflict"):
        super().__init__(message, code, 409)


def as_utc(value):
    """Normalize database timestamps to UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def resolve_elapsed_ms(
    mode,
    duration_seconds,
    started_at,
    deadline_at,
    received_at
):
    """Calculate elapsed time using the server clock."""

    started_at = as_utc(started_at)
    deadline_at = as_utc(deadline_at)
    received_at = as_utc(received_at)

    if mode not in ("practice", "ranked"):
        raise ValidationError("Invalid attempt mode.")

    if duration_seconds not in (30, 60, 120):
        raise ValidationError("Invalid duration.")

    if mode == "ranked" and duration_seconds != 60:
        raise ValidationError("Invalid ranked duration.")

    if deadline_at != started_at + timedelta(
        seconds=duration_seconds
    ):
        raise ValidationError("Invalid attempt deadline.")

    grace_deadline = deadline_at + timedelta(seconds=5)

    if received_at > grace_deadline:
        raise AttemptConflict(
            "Typing attempt has expired.",
            "attempt_expired"
        )

    if received_at >= deadline_at:
        return duration_seconds * 1000

    if mode == "ranked":
        raise ValidationError(
            "Ranked attempts cannot finish early.",
            "early_submission"
        )

    elapsed_ms = (
        received_at - started_at
    ) // timedelta(milliseconds=1)

    if elapsed_ms <= 0:
        raise ValidationError("Invalid elapsed time.")

    return elapsed_ms


def validate_early_finish(
    typed_text,
    target_text,
    elapsed_ms,
    duration_seconds
):
    """Require a full target for early practice completion."""

    if elapsed_ms < duration_seconds * 1000:

        if len(typed_text) != len(target_text):
            raise ValidationError(
                "Complete the target before finishing early.",
                "incomplete_target"
            )


def validate_event_stream(events, elapsed_ms):
    """Validate the structure and timing of submitted events."""

    if not isinstance(events, list) or len(events) > 10000:
        raise ValidationError(
            "Invalid event list.",
            "invalid_events"
        )

    previous_time = 0

    for expected_seq, event in enumerate(events, start=1):

        if not isinstance(event, dict):
            raise ValidationError(
                "Invalid event object.",
                "invalid_events"
            )

        sequence = event.get("seq")
        timestamp = event.get("t_ms")
        event_type = event.get("type")

        if (
            type(sequence) is not int
            or sequence != expected_seq
        ):
            raise ValidationError(
                "Invalid event sequence.",
                "invalid_events"
            )

        if (
            type(timestamp) is not int
            or not previous_time <= timestamp <= elapsed_ms
        ):
            raise ValidationError(
                "Invalid event timestamp.",
                "invalid_events"
            )

        previous_time = timestamp

        if event_type == "backspace":

            if set(event) != {"seq", "t_ms", "type"}:
                raise ValidationError(
                    "Invalid backspace event.",
                    "invalid_events"
                )

            continue

        if (
            event_type != "char"
            or set(event) != {
                "seq", "t_ms", "type", "char"
            }
        ):
            raise ValidationError(
                "Invalid character event.",
                "invalid_events"
            )

        char = event["char"]

        if (
            not isinstance(char, str)
            or len(char) != 1
            or not 32 <= ord(char) <= 126
        ):
            raise ValidationError(
                "Invalid character.",
                "invalid_events"
            )


def expire_attempt(attempt):
    """Expire an attempt using a guarded status transition."""

    statement = (
        update(TypingAttempt)
        .where(
            TypingAttempt.id == attempt.id,
            TypingAttempt.student_id == attempt.student_id,
            TypingAttempt.status == "started"
        )
        .values(
            status="expired",
            rank_eligible=False
        )
        .execution_options(
            synchronize_session=False
        )
    )

    result = db.session.execute(statement)

    if result.rowcount != 1:
        db.session.rollback()

        raise AttemptConflict(
            "Attempt is no longer available."
        )

    db.session.commit()


class ValidateStage(PipelineStage):
    """Validate submission status, timing and event data."""

    def __init__(self):
        super().__init__("validate")

    def run(self, context):
        attempt = context["attempt"]
        data = context["data"]

        if attempt.status == "expired":
            raise AttemptConflict(
                "Typing attempt has expired.",
                "attempt_expired"
            )

        if attempt.status != "started":
            raise AttemptConflict(
                "Attempt is no longer available for submission."
            )

        if (
            not isinstance(data, dict)
            or set(data) != {"events"}
        ):
            raise ValidationError(
                "Only the events field is accepted.",
                "invalid_fields"
            )

        try:
            elapsed_ms = resolve_elapsed_ms(
                attempt.mode,
                attempt.duration_seconds,
                attempt.started_at,
                attempt.deadline_at,
                context["received_at"]
            )

        except AttemptConflict as error:

            if error.code == "attempt_expired":
                expire_attempt(attempt)

            raise

        if attempt.mode == "ranked":
            require_class_access(
                context["actor"],
                attempt.class_id
            )

        events = data["events"]

        validate_event_stream(events, elapsed_ms)

        context["events"] = events
        context["elapsed_ms"] = elapsed_ms

        return context
