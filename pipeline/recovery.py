
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Interrupted Pipeline Recovery
# Date: December 8, 2026

from datetime import datetime, timedelta, timezone

from sqlalchemy import update

from extensions import db
from models import PipelineRun
from pipeline.validate import as_utc


STALE_AFTER_SECONDS = 900

RECOVERY_ERROR_CODE = "pipeline_interrupted"

RECOVERY_MESSAGE = (
    "Stale pipeline run recovered. "
    "Unrecorded stage outcomes are unknown."
)


def recover_stale_runs(now=None):
    """Recover interrupted runs during offline maintenance."""

    if now is None:
        now = datetime.now(timezone.utc)

    now = as_utc(now)

    cutoff = now - timedelta(
        seconds=STALE_AFTER_SECONDS
    )

    statement = (
        update(PipelineRun)
        .where(
            PipelineRun.status == "running",
            PipelineRun.started_at <= cutoff
        )
        .values(
            status="failed",
            finished_at=now,
            error_code=RECOVERY_ERROR_CODE,
            error_message=RECOVERY_MESSAGE
        )
        .execution_options(
            synchronize_session=False
        )
    )

    try:
        result = db.session.execute(statement)

        recovered_count = result.rowcount

        db.session.commit()

        return recovered_count

    except Exception:
        db.session.rollback()
        raise
