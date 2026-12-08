
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Storage Stage
# Date: December 8, 2026

import json

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from exceptions import ApiError
from extensions import db
from models import TypingAttempt, CharacterError
from pipeline.base import PipelineStage
from pipeline.validate import AttemptConflict


class StorageError(ApiError):
    """Represents a failed database storage operation."""

    def __init__(self, status=500):
        super().__init__(
            "Unable to save typing results.",
            "storage_error",
            status
        )


class StoreStage(PipelineStage):
    """Atomically save typing results and character errors."""

    def __init__(self):
        super().__init__("store")

    def run(self, context):
        attempt = context["attempt"]
        replay = context["replay"]
        scores = context["scores"]

        attempt_id = attempt.id
        student_id = attempt.student_id

        try:
            statement = (
                update(TypingAttempt)
                .where(
                    TypingAttempt.id == attempt_id,
                    TypingAttempt.student_id == student_id,
                    TypingAttempt.status == "started"
                )
                .values(
                    status="completed",
                    completed_at=context["received_at"],
                    elapsed_ms=context["elapsed_ms"],
                    typed_text=replay["typed_text"],
                    event_json=json.dumps(
                        context["events"],
                        separators=(",", ":")
                    ),
                    rank_eligible=context["rank_eligible"],
                    **scores
                )
                .execution_options(
                    synchronize_session=False
                )
            )

            result = db.session.execute(statement)

            if result.rowcount != 1:
                raise AttemptConflict(
                    "Attempt is no longer available for submission."
                )

            error_records = []

            for pair, count in replay["errors"].items():
                expected, actual = pair

                error_records.append(
                    CharacterError(
                        attempt_id=attempt_id,
                        expected_char=expected,
                        actual_char=actual,
                        error_count=count
                    )
                )

            db.session.add_all(error_records)
            db.session.flush()
            db.session.commit()

        except IntegrityError as error:
            db.session.rollback()
            raise StorageError() from error

        except SQLAlchemyError as error:
            db.session.rollback()
            raise StorageError(503) from error

        except Exception:
            db.session.rollback()
            raise

        context["attempt_id"] = attempt_id

        return context
