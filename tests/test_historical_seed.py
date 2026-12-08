
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Historical Database Seed Tests
# Date: December 8, 2026

import unittest

from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    TypingAttempt,
    CharacterError,
    PipelineRun,
    PipelineStageLog,
    ClassMembership
)

from scripts.seed import seed_data

from scripts.seed_history import main

from pipeline.cli import (
    execute_fixture,
    read_fixture,
    RAW_DIR,
    DEFAULT_FIXTURE
)

from services.historical_seed import (
    HistoricalSeedError,
    prepare_fixtures,
    inspect_history,
    create_historical_attempt,
    seed_history,
    verify_history
)


class TestHistoricalSeed(unittest.TestCase):
    """Verify real historical pipeline seeding."""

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

        seed_data("TestPassword123!")

    def tearDown(self):

        db.session.remove()
        db.drop_all()
        db.engine.dispose()

        self.app_context.pop()

    def count_records(self, model):

        return db.session.scalar(
            db.select(db.func.count())
            .select_from(model)
        )

    def test_preflight_is_read_only(self):

        items, existing, pending = inspect_history()

        self.assertEqual(len(items), 120)
        self.assertEqual(len(existing), 0)
        self.assertEqual(len(pending), 120)

        self.assertEqual(
            len({
                item["student_id"]
                for item in items
            }),
            20
        )

        self.assertEqual(
            len({
                item["class_id"]
                for item in items
            }),
            20
        )

        self.assertEqual(
            self.count_records(TypingAttempt),
            0
        )

        self.assertEqual(
            self.count_records(PipelineRun),
            0
        )

    def test_complete_history_and_idempotency(self):
        """Seed 120 actual executions and rerun safely."""

        # Preserve an existing unrelated CLI result.
        fixture = read_fixture(
            RAW_DIR / DEFAULT_FIXTURE
        )

        cli_context = execute_fixture(fixture)

        cli_attempt_id = cli_context["result"]["id"]

        original_cli = db.session.get(
            TypingAttempt,
            cli_attempt_id
        )

        original_wpm = original_cli.wpm
        original_accuracy = original_cli.accuracy

        # First historical execution.
        first = seed_history()

        self.assertEqual(first["created"], 120)
        self.assertEqual(first["skipped"], 0)

        verified = verify_history()

        self.assertEqual(
            verified["completed_attempts"],
            120
        )

        self.assertGreaterEqual(
            verified["grouped_errors"],
            240
        )

        self.assertEqual(
            verified["pipeline_runs"],
            120
        )

        self.assertEqual(
            verified["stage_logs"],
            720
        )

        self.assertEqual(
            verified["practice_attempts"],
            60
        )

        self.assertEqual(
            verified["ranked_attempts"],
            60
        )

        self.assertEqual(
            verified["rank_eligible"],
            56
        )

        self.assertEqual(
            verified["rank_ineligible"],
            4
        )

        for level in (
            "beginner",
            "intermediate",
            "advanced"
        ):

            self.assertEqual(
                verified[level],
                40
            )

        # Include the unrelated CLI attempt.
        self.assertEqual(
            self.count_records(TypingAttempt),
            121
        )

        self.assertEqual(
            self.count_records(PipelineRun),
            121
        )

        self.assertEqual(
            self.count_records(PipelineStageLog),
            726
        )

        self.assertEqual(
            self.count_records(CharacterError),
            verified["grouped_errors"] + 1
        )

        models = (
            TypingAttempt,
            CharacterError,
            PipelineRun,
            PipelineStageLog
        )

        before = {
            model.__tablename__:
                self.count_records(model)
            for model in models
        }

        # Second execution must not create new records.
        second = seed_history()

        self.assertEqual(
            second["created"], 0
        )

        self.assertEqual(
            second["skipped"], 120
        )

        after = {
            model.__tablename__:
                self.count_records(model)
            for model in models
        }

        self.assertEqual(
            before,
            after
        )

        self.assertEqual(
            verify_history(),
            verified
        )

        saved_cli = db.session.get(
            TypingAttempt,
            cli_attempt_id
        )

        self.assertEqual(
            saved_cli.status,
            "completed"
        )

        self.assertEqual(
            saved_cli.wpm,
            original_wpm
        )

        self.assertEqual(
            saved_cli.accuracy,
            original_accuracy
        )

    def test_missing_membership_stops_seeding(self):

        item = prepare_fixtures()[0]

        membership = db.session.scalar(
            db.select(ClassMembership).where(
                ClassMembership.class_id
                == item["class_id"],
                ClassMembership.student_id
                == item["student_id"]
            )
        )

        db.session.delete(membership)
        db.session.commit()

        with self.assertRaises(HistoricalSeedError):

            seed_history()

        self.assertEqual(
            self.count_records(TypingAttempt),
            0
        )

    def test_non_demo_conflict_is_preserved(self):

        item = prepare_fixtures()[0]

        attempt_id = create_historical_attempt(
            item
        )

        existing = db.session.get(
            TypingAttempt,
            attempt_id
        )

        existing.is_demo = False

        db.session.commit()

        with self.assertRaises(HistoricalSeedError):

            seed_history()

        preserved = db.session.get(
            TypingAttempt,
            attempt_id
        )

        self.assertFalse(
            preserved.is_demo
        )

        self.assertEqual(
            preserved.status,
            "started"
        )

        self.assertEqual(
            self.count_records(TypingAttempt),
            1
        )

    def test_incomplete_fixture_is_preserved(self):

        item = prepare_fixtures()[0]

        attempt_id = create_historical_attempt(
            item
        )

        with self.assertRaises(HistoricalSeedError):

            seed_history()

        preserved = db.session.get(
            TypingAttempt,
            attempt_id
        )

        self.assertTrue(preserved.is_demo)

        self.assertEqual(
            preserved.status,
            "started"
        )

        self.assertEqual(
            self.count_records(TypingAttempt),
            1
        )

        self.assertEqual(
            self.count_records(PipelineRun),
            0
        )

    def test_apply_requires_offline_confirmation(self):

        with patch(
            "scripts.seed_history.create_app"
        ) as mock_app:

            result = main(["--apply"])

            self.assertEqual(result, 1)

            mock_app.assert_not_called()


if __name__ == "__main__":
    unittest.main()
