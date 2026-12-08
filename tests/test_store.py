
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Storage and Result Tests
# Date: December 8, 2026

import unittest

from unittest.mock import patch
from sqlalchemy.exc import IntegrityError

from app import create_app
from extensions import db
from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText,
    TypingAttempt,
    CharacterError
)

from services.attempt_service import start_attempt
from pipeline.clean import replay_events
from pipeline.validate import as_utc, AttemptConflict
from pipeline.process import ProcessStage
from pipeline.store import StoreStage, StorageError
from pipeline.serve import ServeStage


class TestResultStorage(unittest.TestCase):

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        })

        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()

        student = User(
            full_name="Test Student",
            email="student@example.com",
            role="student"
        )

        instructor = User(
            full_name="Test Instructor",
            email="instructor@example.com",
            role="instructor"
        )

        student.set_password("TestPassword123!")
        instructor.set_password("TestPassword123!")

        db.session.add_all([student, instructor])
        db.session.flush()

        classroom = Classroom(
            instructor_id=instructor.id,
            class_name="Test Class",
            section="TEST"
        )

        passage = PracticeText(
            created_by=instructor.id,
            title="Test Benchmark",
            content="Practice typing every single day.",
            difficulty="beginner",
            source="seed",
            benchmark_key="cs27-beginner",
            benchmark_revision=1
        )

        db.session.add_all([classroom, passage])
        db.session.flush()

        db.session.add(
            ClassMembership(
                class_id=classroom.id,
                student_id=student.id
            )
        )

        db.session.commit()

        self.student_id = student.id
        self.class_id = classroom.id
        self.text_id = passage.id

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.app_context.pop()

    def make_context(self, mode="practice", correct=False):

        student = db.session.get(
            User, self.student_id
        )

        duration = 60 if mode == "ranked" else 30

        data = {
            "mode": mode,
            "duration_seconds": duration,
            "difficulty": "beginner",
            "text_id": self.text_id
        }

        if mode == "ranked":
            data["class_id"] = self.class_id

        started = start_attempt(student, data)

        attempt = db.session.get(
            TypingAttempt,
            started["id"]
        )

        events = [
            {
                "seq": 1,
                "t_ms": 100,
                "type": "char",
                "char": "P"
            },
            {
                "seq": 2,
                "t_ms": 200,
                "type": "char",
                "char": "r" if correct else "x"
            }
        ]

        elapsed_ms = duration * 1000

        return {
            "attempt": attempt,
            "received_at": as_utc(attempt.deadline_at),
            "elapsed_ms": elapsed_ms,
            "events": events,
            "replay": replay_events(
                attempt.target_text_snapshot,
                events,
                elapsed_ms
            )
        }

    def test_atomic_save_and_safe_json(self):
        context = self.make_context()

        ProcessStage().run(context)
        StoreStage().run(context)
        ServeStage().run(context)

        result = context["result"]

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["wpm"], 0.4)
        self.assertEqual(result["accuracy"], 50.0)
        self.assertEqual(result["total_keystrokes"], 2)
        self.assertEqual(result["incorrect_chars"], 1)
        self.assertFalse(result["rank_eligible"])

        self.assertEqual(result["errors"], [
            {
                "expected_char": "r",
                "actual_char": "x",
                "error_count": 1
            }
        ])

        self.assertNotIn("event_json", result)
        self.assertNotIn("password_hash", result)

        saved = db.session.get(
            TypingAttempt,
            result["id"]
        )

        self.assertEqual(saved.status, "completed")
        self.assertEqual(saved.typed_text, "Px")
        self.assertIsNotNone(saved.event_json)

    def test_duplicate_submission(self):
        context = self.make_context()

        ProcessStage().run(context)
        StoreStage().run(context)

        with self.assertRaises(AttemptConflict):
            StoreStage().run(context)

        count = db.session.scalar(
            db.select(db.func.count(CharacterError.id))
        )

        self.assertEqual(count, 1)

    def test_storage_failure_rolls_back(self):
        context = self.make_context()

        ProcessStage().run(context)

        attempt_id = context["attempt"].id

        with patch.object(
            db.session,
            "add_all",
            side_effect=IntegrityError(
                "forced test failure",
                {},
                Exception("test")
            )
        ):
            with self.assertRaises(StorageError):
                StoreStage().run(context)

        saved = db.session.get(
            TypingAttempt,
            attempt_id
        )

        self.assertEqual(saved.status, "started")
        self.assertIsNone(saved.wpm)
        self.assertIsNone(saved.completed_at)
        self.assertIsNone(saved.event_json)

        count = db.session.scalar(
            db.select(db.func.count(CharacterError.id))
        )

        self.assertEqual(count, 0)

    def test_ranked_eligible(self):
        context = self.make_context(
            mode="ranked",
            correct=True
        )

        ProcessStage().run(context)
        StoreStage().run(context)
        ServeStage().run(context)

        result = context["result"]

        self.assertEqual(result["accuracy"], 100.0)
        self.assertTrue(result["rank_eligible"])

    def test_inactive_benchmark_not_eligible(self):
        context = self.make_context(
            mode="ranked",
            correct=True
        )

        passage = db.session.get(
            PracticeText,
            self.text_id
        )

        passage.is_active = False
        db.session.commit()

        ProcessStage().run(context)

        self.assertFalse(context["rank_eligible"])


if __name__ == "__main__":
    unittest.main()
