
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Attempt API Tests
# Date: December 8, 2026

import unittest

from datetime import timedelta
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
    CharacterError,
    PipelineRun
)

from pipeline.validate import as_utc


class TestAttemptAPI(unittest.TestCase):
    """Test typing attempt initialization and submission."""

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True
        })

        self.client = self.app.test_client()
        self.password = "TestPassword123!"

        with self.app.app_context():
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

            student.set_password(self.password)
            instructor.set_password(self.password)

            db.session.add_all([student, instructor])
            db.session.flush()

            classroom = Classroom(
                instructor_id=instructor.id,
                class_name="Typing Class",
                section="TEST"
            )

            passage = PracticeText(
                created_by=instructor.id,
                title="Practice Passage",
                content="Practice typing every single day.",
                difficulty="beginner",
                source="original"
            )

            benchmark = PracticeText(
                created_by=instructor.id,
                title="Beginner Benchmark",
                content="Learning requires time and patience.",
                difficulty="beginner",
                source="seed",
                benchmark_key="cs27-beginner",
                benchmark_revision=1
            )

            db.session.add_all([
                classroom,
                passage,
                benchmark
            ])

            db.session.flush()

            membership = ClassMembership(
                class_id=classroom.id,
                student_id=student.id
            )

            db.session.add(membership)
            db.session.commit()

            self.student_id = student.id
            self.class_id = classroom.id
            self.text_id = passage.id
            self.benchmark_id = benchmark.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    # ==========================================
    # Authentication and request helpers
    # ==========================================

    def csrf_headers(self):
        response = self.client.get("/api/auth/csrf")

        self.assertEqual(response.status_code, 200)

        return {
            "X-CSRFToken": response.get_json()["csrf_token"]
        }

    def login(self, email="student@example.com"):
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": self.password
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 200)

    def practice_data(self):
        return {
            "mode": "practice",
            "duration_seconds": 30,
            "difficulty": "beginner",
            "text_id": self.text_id
        }

    def post_attempt(self, data):
        return self.client.post(
            "/api/attempts",
            json=data,
            headers=self.csrf_headers()
        )

    # ==========================================
    # Submission helpers
    # ==========================================

    def prepare_submission(self, data=None):
        """Start an attempt and retrieve its deadline."""

        response = self.post_attempt(
            self.practice_data() if data is None else data
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        attempt_id = response.get_json()["id"]

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            deadline = as_utc(attempt.deadline_at)

        return attempt_id, deadline

    def submit_at(self, attempt_id, data, received_at):
        """Submit using a deterministic server clock."""

        with patch(
            "routes.attempts.submission_received_at",
            return_value=received_at
        ):
            return self.client.put(
                f"/api/attempts/{attempt_id}",
                json=data,
                headers=self.csrf_headers()
            )

    def sample_events(self):
        """Return events containing one correct and one error."""

        return [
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
                "char": "x"
            }
        ]

    def assert_pipeline_status(
        self,
        expected_status,
        expected_stages
    ):
        """Verify persisted pipeline execution evidence."""

        with self.app.app_context():
            run = db.session.scalar(
                db.select(PipelineRun)
                .order_by(PipelineRun.id.desc())
                .limit(1)
            )

            self.assertIsNotNone(run)
            self.assertEqual(run.status, expected_status)
            self.assertEqual(run.origin, "web")
            self.assertIsNotNone(run.finished_at)

            logs = run.stage_logs

            self.assertEqual(len(logs), 6)

            self.assertEqual(
                [log.stage for log in logs],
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
                [log.ordinal for log in logs],
                [1, 2, 3, 4, 5, 6]
            )

            self.assertEqual(
                [log.status for log in logs],
                expected_stages
            )

            for log in logs:
                self.assertGreaterEqual(
                    log.runtime_ms, 0
                )

                if log.status == "skipped":
                    self.assertEqual(log.runtime_ms, 0)
                    self.assertEqual(log.records_in, 0)
                    self.assertEqual(log.records_out, 0)

                elif log.status == "done":
                    self.assertEqual(log.records_in, 1)
                    self.assertEqual(log.records_out, 1)
                    self.assertEqual(log.error_count, 0)

                else:
                    self.assertEqual(log.records_in, 1)
                    self.assertEqual(log.records_out, 0)
                    self.assertEqual(log.error_count, 1)

    # ==========================================
    # POST /api/attempts
    # Original 10 initialization tests
    # ==========================================

    def test_start_practice(self):
        self.login()

        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(
            response.status_code, 201,
            response.get_json()
        )

        result = response.get_json()

        self.assertEqual(result["mode"], "practice")
        self.assertEqual(result["duration_seconds"], 30)
        self.assertEqual(result["target_text"], "Practice typing every single day.")

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                result["id"]
            )

            self.assertIsNotNone(attempt)
            self.assertEqual(attempt.status, "started")

            self.assertEqual(
                attempt.student_id,
                self.student_id
            )

            self.assertEqual(
                attempt.deadline_at - attempt.started_at,
                timedelta(seconds=30)
            )

    def test_start_ranked(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id
        })

        self.assertEqual(
            response.status_code, 201,
            response.get_json()
        )

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                response.get_json()["id"]
            )

            self.assertEqual(
                attempt.text_id,
                self.benchmark_id
            )

            self.assertEqual(
                attempt.benchmark_key_snapshot,
                "cs27-beginner"
            )

            self.assertFalse(attempt.rank_eligible)

    def test_unauthenticated(self):
        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(response.status_code, 401)

    def test_instructor_forbidden(self):
        self.login("instructor@example.com")

        response = self.post_attempt(
            self.practice_data()
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_duration(self):
        self.login()

        data = self.practice_data()
        data["duration_seconds"] = 45

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 400)

    def test_unknown_score_field(self):
        self.login()

        data = self.practice_data()
        data["wpm"] = 999

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 400)

    def test_ranked_without_class(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner"
        })

        self.assertEqual(response.status_code, 400)

    def test_wrong_ranked_passage(self):
        self.login()

        response = self.post_attempt({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id,
            "text_id": self.text_id
        })

        self.assertEqual(response.status_code, 400)

    def test_missing_passage(self):
        self.login()

        data = self.practice_data()
        data["text_id"] = 999999

        response = self.post_attempt(data)

        self.assertEqual(response.status_code, 404)

    def test_missing_csrf(self):
        self.login()

        response = self.client.post(
            "/api/attempts",
            json=self.practice_data()
        )

        self.assertEqual(response.status_code, 400)

    # ==========================================
    # PUT /api/attempts/{id}
    # Successful submission tests
    # ==========================================

    def test_submission_success(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        response = self.submit_at(
            attempt_id,
            {"events": self.sample_events()},
            deadline
        )

        self.assertEqual(
            response.status_code, 200,
            response.get_json()
        )

        result = response.get_json()

        self.assertEqual(result["id"], attempt_id)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["elapsed_ms"], 30000)
        self.assertEqual(result["wpm"], 0.4)
        self.assertEqual(result["accuracy"], 50.0)
        self.assertEqual(result["incorrect_chars"], 1)

        self.assertEqual(
            result["errors"],
            [{
                "expected_char": "r",
                "actual_char": "x",
                "error_count": 1
            }]
        )

        self.assertNotIn("event_json", result)
        self.assertNotIn("password_hash", result)

        self.assert_pipeline_status(
            "done",
            ["done"] * 6
        )

    def test_submission_zero_input(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        response = self.submit_at(
            attempt_id,
            {"events": []},
            deadline
        )

        self.assertEqual(response.status_code, 200)

        result = response.get_json()

        self.assertEqual(result["wpm"], 0.0)
        self.assertEqual(result["accuracy"], 0.0)
        self.assertEqual(result["errors"], [])

    def test_submission_ranked_success(self):
        self.login()

        attempt_id, deadline = self.prepare_submission({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id
        })

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            target = attempt.target_text_snapshot

        events = [
            {
                "seq": 1,
                "t_ms": 100,
                "type": "char",
                "char": target[0]
            }
        ]

        response = self.submit_at(
            attempt_id,
            {"events": events},
            deadline
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.get_json()["rank_eligible"]
        )

    # ==========================================
    # Duplicate and expired submission tests
    # ==========================================

    def test_submission_duplicate(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        data = {
            "events": self.sample_events()
        }

        first = self.submit_at(
            attempt_id,
            data,
            deadline
        )

        second = self.submit_at(
            attempt_id,
            data,
            deadline
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)

        with self.app.app_context():
            count = db.session.scalar(
                db.select(
                    db.func.count(CharacterError.id)
                )
            )

            self.assertEqual(count, 1)

    def test_submission_expired(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        response = self.submit_at(
            attempt_id,
            {"events": []},
            deadline + timedelta(
                seconds=5,
                milliseconds=1
            )
        )

        self.assertEqual(response.status_code, 409)

        self.assertEqual(
            response.get_json()["code"],
            "attempt_expired"
        )

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertEqual(attempt.status, "expired")
            self.assertIsNone(attempt.wpm)

    # ==========================================
    # Validation and timing tests
    # ==========================================

    def test_submission_invalid_event_sequence(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        events = self.sample_events()

        events[1]["seq"] = 1

        response = self.submit_at(
            attempt_id,
            {"events": events},
            deadline
        )

        self.assertEqual(response.status_code, 400)

        self.assert_pipeline_status(
            "failed",
            [
                "done",
                "failed",
                "skipped",
                "skipped",
                "skipped",
                "skipped"
            ]
        )

    def test_submission_rejects_client_scores(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        response = self.submit_at(
            attempt_id,
            {
                "events": [],
                "wpm": 999,
                "accuracy": 100
            },
            deadline
        )

        self.assertEqual(response.status_code, 400)

    def test_submission_early_practice_incomplete(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        response = self.submit_at(
            attempt_id,
            {"events": self.sample_events()},
            deadline - timedelta(seconds=10)
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.get_json()["code"],
            "incomplete_target"
        )

        self.assert_pipeline_status(
            "failed",
            [
                "done",
                "done",
                "failed",
                "skipped",
                "skipped",
                "skipped"
            ]
        )

    def test_submission_early_ranked(self):
        self.login()

        attempt_id, deadline = self.prepare_submission({
            "mode": "ranked",
            "duration_seconds": 60,
            "difficulty": "beginner",
            "class_id": self.class_id
        })

        response = self.submit_at(
            attempt_id,
            {"events": []},
            deadline - timedelta(milliseconds=1)
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.get_json()["code"],
            "early_submission"
        )

    # ==========================================
    # Authentication and authorization tests
    # ==========================================

    def test_submission_wrong_owner(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        with self.app.app_context():
            another_student = User(
                full_name="Another Student",
                email="another@example.com",
                role="student"
            )

            another_student.set_password(
                self.password
            )

            db.session.add(another_student)
            db.session.commit()

        self.login("another@example.com")

        response = self.submit_at(
            attempt_id,
            {"events": []},
            deadline
        )

        self.assertEqual(response.status_code, 404)

        with self.app.app_context():
            run = db.session.scalar(
                db.select(PipelineRun)
                .order_by(PipelineRun.id.desc())
                .limit(1)
            )

            self.assertIsNone(run.attempt_id)

    def test_submission_instructor_forbidden(self):
        self.login("instructor@example.com")

        response = self.client.put(
            "/api/attempts/1",
            json={"events": []},
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 403)

    def test_submission_missing_csrf(self):
        self.login()

        attempt_id, _ = self.prepare_submission()

        response = self.client.put(
            f"/api/attempts/{attempt_id}",
            json={"events": []}
        )

        self.assertEqual(response.status_code, 400)

    def test_submission_unauthenticated(self):
        response = self.client.put(
            "/api/attempts/1",
            json={"events": []},
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 401)

    # ==========================================
    # Atomic storage and failure logging test
    # ==========================================

    def test_submission_store_failure_logs(self):
        self.login()

        attempt_id, deadline = (
            self.prepare_submission()
        )

        with patch(
            "pipeline.store.CharacterError",
            side_effect=IntegrityError(
                "forced test failure",
                {},
                Exception("test")
            )
        ):
            response = self.submit_at(
                attempt_id,
                {"events": self.sample_events()},
                deadline
            )

        self.assertEqual(response.status_code, 500)

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertEqual(attempt.status, "started")
            self.assertIsNone(attempt.wpm)
            self.assertIsNone(attempt.event_json)

            count = db.session.scalar(
                db.select(
                    db.func.count(CharacterError.id)
                )
            )

            self.assertEqual(count, 0)

        self.assert_pipeline_status(
            "failed",
            [
                "done",
                "done",
                "done",
                "done",
                "failed",
                "skipped"
            ]
        )


if __name__ == "__main__":
    unittest.main()
