# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Validation
# Date: December 8, 2026

from datetime import timedelta, timezone

from exceptions import ApiError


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
