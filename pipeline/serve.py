
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Serve Stage
# Date: December 8, 2026

from exceptions import ApiError
from extensions import db
from models import TypingAttempt, CharacterError
from pipeline.base import PipelineStage


def serialize_result(attempt):
    """Convert a completed attempt into safe JSON data."""

    if attempt.status != "completed":
        raise ApiError(
            "Typing result is not yet available.",
            "result_unavailable",
            409
        )

    errors = db.session.scalars(
        db.select(CharacterError)
        .where(
            CharacterError.attempt_id == attempt.id
        )
        .order_by(
            CharacterError.expected_char,
            CharacterError.actual_char
        )
    ).all()

    return {
        "id": attempt.id,
        "status": attempt.status,
        "mode": attempt.mode,
        "duration_seconds": attempt.duration_seconds,
        "elapsed_ms": attempt.elapsed_ms,
        "wpm": float(attempt.wpm),
        "accuracy": float(attempt.accuracy),
        "total_keystrokes": attempt.total_keystrokes,
        "correct_keystrokes": attempt.correct_keystrokes,
        "incorrect_chars": attempt.incorrect_chars,
        "correct_final_chars": attempt.correct_final_chars,
        "rank_eligible": attempt.rank_eligible,
        "errors": [
            {
                "expected_char": error.expected_char,
                "actual_char": error.actual_char,
                "error_count": error.error_count
            }
            for error in errors
        ]
    }


class ServeStage(PipelineStage):
    """Prepare persisted results for the client."""

    def __init__(self):
        super().__init__("serve")

    def run(self, context):
        attempt = db.session.get(
            TypingAttempt,
            context["attempt_id"]
        )

        if attempt is None:
            raise ApiError(
                "Typing attempt not found.",
                "attempt_not_found",
                404
            )

        context["result"] = serialize_result(attempt)

        return context
