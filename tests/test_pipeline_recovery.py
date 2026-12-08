
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Recovery Tests
# Date: December 8, 2026

import unittest

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    PipelineRun,
    PipelineStageLog,
    TypingAttempt,
    User,
    PracticeText
)

from pipeline.base import PipelineStage
from pipeline.run import PipelineRunner

from pipeline.cli import (
    execute_fixture,
    read_fixture,
    RAW_DIR,
    DEFAULT_FIXTURE
)

from pipeline.recovery import (
    recover_stale_runs,
    STALE_AFTER_SECONDS,
    RECOVERY_ERROR_CODE
)

from scripts.recover_pipeline import main


class TestPipelineRecovery(unittest.TestCase):
    """Test safe recovery of interrupted pipeline runs."""

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "APP_ENV": "development",
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()

        self.now = datetime(
            2026, 12, 8, 12, 0, 0,
            tzinfo=timezone.utc
        )

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()

        self.app_context.pop()

    def create_run(
        self,
        age_seconds,
        status="running"
    ):
        """Create a controlled recovery test fixture."""

        started_at = self.now - timedelta(
            seconds=age_seconds
        )

        run = PipelineRun(
            origin="cli",
            status=status,
            started_at=started_at,
            finished_at=(
                None if status == "running"
                else started_at + timedelta(seconds=1)
            )
        )

        db.session.add(run)
        db.session.commit()

        return run.id

    def get_run(self, run_id):
        return db.session.get(
            PipelineRun,
            run_id
        )

    def test_stale_run_recovered(self):
        run_id = self.create_run(
            STALE_AFTER_SECONDS + 1
        )

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 1)

        run = self.get_run(run_id)

        self.assertEqual(
            run.status, "failed"
        )

        self.assertEqual(
            run.error_code,
            RECOVERY_ERROR_CODE
        )

        self.assertIsNotNone(
            run.finished_at
        )

        self.assertEqual(
            run.stage_logs, []
        )

    def test_recent_running_run_preserved(self):
        run_id = self.create_run(
            STALE_AFTER_SECONDS - 1
        )

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 0)

        run = self.get_run(run_id)

        self.assertEqual(
            run.status, "running"
        )

        self.assertIsNone(
            run.finished_at
        )

    def test_exact_stale_boundary(self):
        run_id = self.create_run(
            STALE_AFTER_SECONDS
        )

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 1)

        self.assertEqual(
            self.get_run(run_id).status,
            "failed"
        )

    def test_terminal_runs_preserved(self):
        done_id = self.create_run(
            1800,
            status="done"
        )

        failed_id = self.create_run(
            1800,
            status="failed"
        )

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 0)

        self.assertEqual(
            self.get_run(done_id).status,
            "done"
        )

        self.assertEqual(
            self.get_run(failed_id).status,
            "failed"
        )

    def test_recovery_is_idempotent(self):
        self.create_run(1800)

        first = recover_stale_runs(
            now=self.now
        )

        second = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(first, 1)
        self.assertEqual(second, 0)

    def test_existing_stage_logs_preserved(self):
        run_id = self.create_run(1800)

        log = PipelineStageLog(
            run_id=run_id,
            stage="acquire",
            ordinal=1,
            status="done",
            records_in=1,
            records_out=1,
            error_count=0,
            runtime_ms=12,
            message="Stage completed."
        )

        db.session.add(log)
        db.session.commit()

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 1)

        run = self.get_run(run_id)

        self.assertEqual(
            run.status, "failed"
        )

        self.assertEqual(
            len(run.stage_logs), 1
        )

        saved_log = run.stage_logs[0]

        self.assertEqual(
            saved_log.stage,
            "acquire"
        )

        self.assertEqual(
            saved_log.status,
            "done"
        )

        self.assertEqual(
            saved_log.runtime_ms, 12
        )

    def test_completed_attempt_preserved(self):
        """Recovery must never remove committed scores."""

        student = User(
            full_name="Sample Student 01",
            email="seed.student01@example.com",
            role="student",
            is_demo=True
        )

        instructor = User(
            full_name="Sample Instructor 01",
            email="seed.instructor01@example.com",
            role="instructor",
            is_demo=True
        )

        student.set_password(
            "TestPassword123!"
        )

        instructor.set_password(
            "TestPassword123!"
        )

        db.session.add_all([
            student,
            instructor
        ])

        db.session.flush()

        passage = PracticeText(
            created_by=instructor.id,
            title="Beginner Passage 01",
            content=(
                "Learning typing takes time and patience. "
                "Practice every day and do your best."
            ),
            difficulty="beginner",
            source="seed",
            benchmark_key="cs27-beginner",
            benchmark_revision=1,
            is_active=True
        )

        db.session.add(passage)
        db.session.commit()

        fixture = read_fixture(
            RAW_DIR / DEFAULT_FIXTURE
        )

        context = execute_fixture(fixture)

        attempt_id = context["result"]["id"]

        attempt = db.session.get(
            TypingAttempt,
            attempt_id
        )

        original_wpm = attempt.wpm
        original_accuracy = attempt.accuracy

        # Simulate an interrupted run associated with
        # an already committed result.
        interrupted_id = self.create_run(
            1800
        )

        interrupted = self.get_run(
            interrupted_id
        )

        interrupted.attempt_id = attempt_id

        db.session.commit()

        recovered = recover_stale_runs(
            now=self.now
        )

        self.assertEqual(recovered, 1)

        saved = db.session.get(
            TypingAttempt,
            attempt_id
        )

        self.assertEqual(
            saved.status, "completed"
        )

        self.assertEqual(
            saved.wpm, original_wpm
        )

        self.assertEqual(
            saved.accuracy,
            original_accuracy
        )

        self.assertEqual(
            self.get_run(interrupted_id).status,
            "failed"
        )

        original_run = self.get_run(
            context["run_id"]
        )

        self.assertEqual(
            original_run.status, "done"
        )

    def test_maintenance_requires_offline_flag(self):
        """Reject recovery without operator confirmation."""

        with patch(
            "scripts.recover_pipeline.create_app"
        ) as mock_app:

            result = main([])

            self.assertEqual(result, 1)

            mock_app.assert_not_called()

    def test_pipeline_inheritance_and_polymorphism(self):
        """Verify the shared stage interface."""

        runner = PipelineRunner()

        self.assertEqual(
            len(runner.stages), 6
        )

        self.assertEqual(
            [stage.name for stage in runner.stages],
            [
                "acquire",
                "validate",
                "clean",
                "process",
                "store",
                "serve"
            ]
        )

        for stage in runner.stages:

            self.assertIsInstance(
                stage,
                PipelineStage
            )

            self.assertIsNot(
                type(stage).run,
                PipelineStage.run
            )


if __name__ == "__main__":
    unittest.main()
