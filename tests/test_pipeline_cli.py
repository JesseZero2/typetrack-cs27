
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline CLI Tests
# Date: December 8, 2026

import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    User,
    PracticeText,
    TypingAttempt,
    CharacterError,
    PipelineRun
)

from pipeline.validate import ValidationError

from pipeline.cli import (
    RAW_DIR,
    DEFAULT_FIXTURE,
    read_fixture,
    validate_fixture,
    select_fixture,
    execute_fixture,
    write_result,
    ensure_local_database
)


class TestPipelineCLI(unittest.TestCase):
    """Test file handling and fictional CLI pipeline runs."""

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

        student.set_password("TestPassword123!")
        instructor.set_password("TestPassword123!")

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

        self.student_id = student.id

        self.temp_dir = TemporaryDirectory()
        self.output_dir = Path(self.temp_dir.name)

        self.fixture = read_fixture(
            RAW_DIR / DEFAULT_FIXTURE
        )

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()

        self.app_context.pop()

        self.temp_dir.cleanup()

    def test_read_raw_fixture(self):
        """Read the committed fictional JSON file."""

        self.assertEqual(
            self.fixture["student_email"],
            "seed.student01@example.com"
        )

        self.assertEqual(
            self.fixture["duration_seconds"],
            30
        )

        self.assertEqual(
            len(self.fixture["events"]),
            7
        )

    def test_execute_and_export_result(self):
        """Execute all six stages and export real results."""

        context = execute_fixture(
            self.fixture
        )

        result = context["result"]

        self.assertEqual(
            result["status"],
            "completed"
        )

        self.assertEqual(result["wpm"], 2.0)

        self.assertAlmostEqual(
            result["accuracy"],
            83.3333,
            places=4
        )

        self.assertEqual(
            result["total_keystrokes"], 6
        )

        self.assertEqual(
            result["correct_keystrokes"], 5
        )

        self.assertEqual(
            result["incorrect_chars"], 1
        )

        self.assertEqual(
            result["correct_final_chars"], 5
        )

        self.assertFalse(
            result["rank_eligible"]
        )

        self.assertEqual(
            result["errors"],
            [
                {
                    "expected_char": "a",
                    "actual_char": "x",
                    "error_count": 1
                }
            ]
        )

        attempt = db.session.get(
            TypingAttempt,
            result["id"]
        )

        self.assertTrue(attempt.is_demo)

        self.assertEqual(
            attempt.typed_text,
            "Learn"
        )

        run = db.session.get(
            PipelineRun,
            context["run_id"]
        )

        self.assertEqual(run.origin, "cli")
        self.assertEqual(run.status, "done")

        self.assertEqual(
            run.actor_id,
            self.student_id
        )

        self.assertEqual(
            [log.stage for log in run.stage_logs],
            [
                "acquire",
                "validate",
                "clean",
                "process",
                "store",
                "serve"
            ]
        )

        self.assertEqual(
            [log.status for log in run.stage_logs],
            ["done"] * 6
        )

        for log in run.stage_logs:
            self.assertGreaterEqual(
                log.runtime_ms,
                0
            )

        output_path = write_result(
            context,
            self.output_dir
        )

        self.assertTrue(
            output_path.is_file()
        )

        with output_path.open(
            "r",
            encoding="utf-8"
        ) as file:
            exported = json.load(file)

        self.assertEqual(
            exported["result"],
            result
        )

        self.assertEqual(
            exported["run_id"],
            run.id
        )

        self.assertEqual(
            exported["origin"],
            "cli"
        )

        self.assertTrue(
            exported["is_demo"]
        )

        self.assertNotIn(
            "event_json",
            exported["result"]
        )

    def test_invalid_events_preserve_failure_logs(self):
        """Invalid input must not create a completed result."""

        self.fixture["events"][0]["seq"] = 2

        with self.assertRaises(ValidationError):
            execute_fixture(
                self.fixture
            )

        run = db.session.scalar(
            db.select(PipelineRun)
            .order_by(PipelineRun.id.desc())
            .limit(1)
        )

        self.assertIsNotNone(run)

        self.assertEqual(
            run.status,
            "failed"
        )

        self.assertEqual(
            [log.status for log in run.stage_logs],
            [
                "done",
                "failed",
                "skipped",
                "skipped",
                "skipped",
                "skipped"
            ]
        )

        attempt = db.session.get(
            TypingAttempt,
            run.attempt_id
        )

        self.assertEqual(
            attempt.status,
            "started"
        )

        self.assertIsNone(attempt.wpm)

        error_count = db.session.scalar(
            db.select(
                db.func.count(CharacterError.id)
            )
        )

        self.assertEqual(error_count, 0)

    def test_invalid_fixture_fields(self):
        """Reject missing or unsupported fields."""

        invalid = dict(self.fixture)

        invalid["accuracy"] = 100

        with self.assertRaises(ValueError):
            validate_fixture(invalid)

    def test_malformed_json(self):
        """Reject invalid JSON syntax."""

        path = self.output_dir / "invalid.json"

        path.write_text(
            '{"events": ',
            encoding="utf-8"
        )

        with self.assertRaises(
            json.JSONDecodeError
        ):
            read_fixture(path)

    def test_interactive_selection(self):
        """Select a fixture using simulated user input."""

        files = [
            Path("first.json"),
            Path("second.json")
        ]

        with patch(
            "builtins.input",
            return_value="2"
        ):
            selected = select_fixture(files)

        self.assertEqual(
            selected,
            Path("second.json")
        )

    def test_invalid_interactive_selection(self):
        """Reject an invalid fixture number."""

        files = [
            Path("first.json")
        ]

        with patch(
            "builtins.input",
            return_value="0"
        ):
            with self.assertRaises(ValueError):
                select_fixture(files)

    def test_cli_requires_persistent_database(self):
        """The CLI demo must not use a temporary database."""

        with self.assertRaises(ValueError):
            ensure_local_database(
                self.app
            )


if __name__ == "__main__":
    unittest.main()
