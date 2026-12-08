
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Processing Pipeline Runner
# Date: December 8, 2026

from datetime import datetime, timezone
from time import perf_counter

from flask import current_app
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from exceptions import ApiError
from extensions import db
from models import PipelineRun, PipelineStageLog

from pipeline.acquire import AcquireStage
from pipeline.validate import ValidateStage, as_utc
from pipeline.clean import CleanStage
from pipeline.process import ProcessStage
from pipeline.store import StoreStage
from pipeline.serve import ServeStage


class PipelineRunner:
    """Execute all six processing stages in order."""

    def __init__(self):
        self.stages = [
            AcquireStage(),
            ValidateStage(),
            CleanStage(),
            ProcessStage(),
            StoreStage(),
            ServeStage()
        ]

    @staticmethod
    def describe_error(error):
        """Return a controlled, sanitized error description."""

        if isinstance(error, ApiError):
            return error.code, error.message

        if isinstance(error, HTTPException):
            return f"http_{error.code}", error.name

        if isinstance(error, SQLAlchemyError):
            return (
                "database_unavailable",
                "Database operation unavailable."
            )

        return (
            "pipeline_error",
            "Unexpected pipeline operation failure."
        )

    def create_run(self, context):
        """Persist run metadata before processing."""

        run = PipelineRun(
            actor_id=context["actor"].id,
            origin=context.get("origin", "web"),
            status="running",
            started_at=datetime.now(timezone.utc)
        )

        db.session.add(run)
        db.session.flush()

        run_id = run.id

        db.session.commit()

        return run_id

    def attach_attempt(self, run_id, attempt_id):
        """Associate an authorized attempt with the run."""

        run = db.session.get(PipelineRun, run_id)

        run.attempt_id = attempt_id

        db.session.commit()

    def finalize_run(
        self,
        run_id,
        context,
        stage_records,
        failure
    ):
        """Persist stage logs independently of result storage."""

        run = db.session.get(PipelineRun, run_id)

        run.attempt_id = context.get("attempt_id")

        run.finished_at = max(
            datetime.now(timezone.utc),
            as_utc(run.started_at)
        )

        if failure is None:
            run.status = "done"
            run.error_code = None
            run.error_message = None

        else:
            run.status = "failed"

            code, message = self.describe_error(failure)

            run.error_code = code[:40]
            run.error_message = message[:250]

        logs = [
            PipelineStageLog(
                run_id=run_id,
                **record
            )
            for record in stage_records
        ]

        db.session.add_all(logs)
        db.session.commit()

    def execute(self, context):
        """Execute stages and persist measured outcomes."""

        run_id = self.create_run(context)

        context["run_id"] = run_id

        stage_records = []
        failure = None

        for ordinal, stage in enumerate(
            self.stages, start=1
        ):

            if failure is not None:
                stage_records.append({
                    "stage": stage.name,
                    "ordinal": ordinal,
                    "status": "skipped",
                    "records_in": 0,
                    "records_out": 0,
                    "error_count": 0,
                    "runtime_ms": 0,
                    "message": "Previous stage failed."
                })

                continue

            started = perf_counter()

            try:
                context = stage.run(context)

                if stage.name == "acquire":
                    self.attach_attempt(
                        run_id,
                        context["attempt_id"]
                    )

            except Exception as error:
                failure = error

                status = "failed"
                records_out = 0
                error_count = 1

                _, message = self.describe_error(error)

            else:
                status = "done"
                records_out = 1
                error_count = 0
                message = "Stage completed."

            finally:
                runtime_ms = max(
                    0,
                    int(
                        (perf_counter() - started) * 1000
                    )
                )

                stage_records.append({
                    "stage": stage.name,
                    "ordinal": ordinal,
                    "status": status,
                    "records_in": 1,
                    "records_out": records_out,
                    "error_count": error_count,
                    "runtime_ms": runtime_ms,
                    "message": message[:250]
                })

            if failure is not None:
                db.session.rollback()

        self.finalize_run(
            run_id,
            context,
            stage_records,
            failure
        )

        if failure is not None:

            if isinstance(
                failure,
                (ApiError, HTTPException, SQLAlchemyError)
            ):
                raise failure

            current_app.logger.error(
                "Pipeline failed: %s",
                type(failure).__name__
            )

            raise ApiError(
                "Unexpected pipeline operation failure.",
                "pipeline_error",
                500
            ) from failure

        return context


def run_submission(
    actor,
    attempt_id,
    load_data,
    received_at,
    origin="web"
):
    """Process a submission through the shared runner."""

    context = {
        "actor": actor,
        "requested_id": attempt_id,
        "load_data": load_data,
        "received_at": received_at,
        "origin": origin
    }

    return PipelineRunner().execute(context)


if __name__ == "__main__":
    from pipeline.cli import main

    raise SystemExit(main())
