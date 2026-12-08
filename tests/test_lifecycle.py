
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Attempt Lifecycle Tests
# Date: December 8, 2026

import unittest

from datetime import timedelta
from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    User,
    PracticeText,
    TypingAttempt,
    CharacterError
)

from pipeline.validate import as_utc

from services.attempt_lifecycle import (
    expire_abandoned_attempts
)


class TestAttemptLifecycle(unittest.TestCase):
    """Test cancellation and abandoned attempt expiration."""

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

            student = self.create_user(
                "Test Student",
                "student@example.com",
                "student"
            )

            self.create_user(
                "Another Student",
                "another@example.com",
                "student"
            )

            instructor = self.create_user(
                "Test Instructor",
                "instructor@example.com",
                "instructor"
            )

            db.session.flush()

            passage = PracticeText(
                created_by=instructor.id,
                title="Practice Passage",
                content="Practice typing every single day.",
                difficulty="beginner",
                source="original"
            )

            db.session.add(passage)
            db.session.commit()

            self.student_id = student.id
            self.text_id = passage.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    # ==========================================
    # Test helpers
    # ==========================================

    def create_user(self, name, email, role):
        user = User(
            full_name=name,
            email=email,
            role=role
        )

        user.set_password(self.password)

        db.session.add(user)

        return user

    def csrf_headers(self):
        response = self.client.get(
            "/api/auth/csrf"
        )

        self.assertEqual(
            response.status_code, 200
        )

        return {
            "X-CSRFToken":
                response.get_json()["csrf_token"]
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

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

    def start_attempt(self, duration=30):
        response = self.client.post(
            "/api/attempts",
            json={
                "mode": "practice",
                "duration_seconds": duration,
                "difficulty": "beginner",
                "text_id": self.text_id
            },
            headers=self.csrf_headers()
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

            deadline = as_utc(
                attempt.deadline_at
            )

        return attempt_id, deadline

    def cancel_at(self, attempt_id, now):
        with patch(
            "routes.attempts.submission_received_at",
            return_value=now
        ):
            return self.client.delete(
                f"/api/attempts/{attempt_id}",
                headers=self.csrf_headers()
            )

    def retrieve_at(self, attempt_id, now):
        with patch(
            "routes.attempts.submission_received_at",
            return_value=now
        ):
            return self.client.get(
                f"/api/attempts/{attempt_id}"
            )

    def submit_at(self, attempt_id, now):
        with patch(
            "routes.attempts.submission_received_at",
            return_value=now
        ):
            return self.client.put(
                f"/api/attempts/{attempt_id}",
                json={"events": []},
                headers=self.csrf_headers()
            )

    def assert_attempt_status(
        self,
        attempt_id,
        expected_status
    ):
        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertIsNotNone(attempt)

            self.assertEqual(
                attempt.status,
                expected_status
            )

            if expected_status != "completed":

                empty_fields = (
                    "completed_at",
                    "elapsed_ms",
                    "typed_text",
                    "event_json",
                    "total_keystrokes",
                    "correct_keystrokes",
                    "incorrect_chars",
                    "correct_final_chars",
                    "wpm",
                    "accuracy"
                )

                for field in empty_fields:
                    self.assertIsNone(
                        getattr(attempt, field)
                    )

                self.assertFalse(
                    attempt.rank_eligible
                )

                error_count = db.session.scalar(
                    db.select(
                        db.func.count(CharacterError.id)
                    ).where(
                        CharacterError.attempt_id
                        == attempt_id
                    )
                )

                self.assertEqual(error_count, 0)

    # ==========================================
    # Cancellation tests
    # ==========================================

    def test_cancel_own_started_attempt(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        response = self.cancel_at(
            attempt_id,
            deadline - timedelta(seconds=10)
        )

        self.assertEqual(
            response.status_code, 204
        )

        self.assertEqual(response.data, b"")

        self.assert_attempt_status(
            attempt_id,
            "cancelled"
        )

        # Cancelled attempts cannot be submitted again.
        submission = self.submit_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            submission.status_code, 409
        )

        self.assert_attempt_status(
            attempt_id,
            "cancelled"
        )

    def test_cancel_already_cancelled(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        first = self.cancel_at(
            attempt_id,
            deadline
        )

        second = self.cancel_at(
            attempt_id,
            deadline
        )

        self.assertEqual(first.status_code, 204)
        self.assertEqual(second.status_code, 409)

        self.assert_attempt_status(
            attempt_id,
            "cancelled"
        )

    def test_cancel_completed_attempt(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        submitted = self.submit_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            submitted.status_code, 200
        )

        response = self.cancel_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            response.status_code, 409
        )

        retrieved = self.retrieve_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            retrieved.get_json(),
            submitted.get_json()
        )

        self.assert_attempt_status(
            attempt_id,
            "completed"
        )

    def test_cancel_expired_attempt(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        response = self.cancel_at(
            attempt_id,
            deadline + timedelta(
                seconds=5,
                milliseconds=1
            )
        )

        self.assertEqual(
            response.status_code, 409
        )

        self.assertEqual(
            response.get_json()["code"],
            "attempt_expired"
        )

        self.assert_attempt_status(
            attempt_id,
            "expired"
        )

    def test_cancel_exact_grace_boundary(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        response = self.cancel_at(
            attempt_id,
            deadline + timedelta(seconds=5)
        )

        self.assertEqual(
            response.status_code, 204
        )

        self.assert_attempt_status(
            attempt_id,
            "cancelled"
        )

    # ==========================================
    # Authorization tests
    # ==========================================

    def test_cancel_wrong_owner(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        self.login("another@example.com")

        response = self.cancel_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            response.status_code, 404
        )

        self.assert_attempt_status(
            attempt_id,
            "started"
        )

    def test_cancel_instructor_forbidden(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        self.login("instructor@example.com")

        response = self.cancel_at(
            attempt_id,
            deadline
        )

        self.assertEqual(
            response.status_code, 403
        )

        self.assert_attempt_status(
            attempt_id,
            "started"
        )

    def test_cancel_missing_attempt(self):
        self.login()

        response = self.client.delete(
            "/api/attempts/999999",
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code, 404
        )

    def test_cancel_unauthenticated(self):
        response = self.client.delete(
            "/api/attempts/1",
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code, 401
        )

    def test_cancel_missing_csrf(self):
        self.login()

        attempt_id, _ = self.start_attempt()

        response = self.client.delete(
            f"/api/attempts/{attempt_id}"
        )

        self.assertEqual(
            response.status_code, 400
        )

        self.assert_attempt_status(
            attempt_id,
            "started"
        )

    # ==========================================
    # Automatic expiration tests
    # ==========================================

    def test_retrieval_expires_abandoned_attempt(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        now = deadline + timedelta(
            seconds=5,
            milliseconds=1
        )

        response = self.retrieve_at(
            attempt_id,
            now
        )

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertEqual(
            result["status"], "expired"
        )

        self.assertIsNone(result["wpm"])
        self.assertIsNone(result["accuracy"])

        self.assert_attempt_status(
            attempt_id,
            "expired"
        )

        submission = self.submit_at(
            attempt_id,
            now
        )

        self.assertEqual(
            submission.status_code, 409
        )

    def test_retrieval_exact_grace_boundary(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        response = self.retrieve_at(
            attempt_id,
            deadline + timedelta(seconds=5)
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.get_json()["status"],
            "started"
        )

        self.assert_attempt_status(
            attempt_id,
            "started"
        )

    def test_unauthorized_retrieval_no_expiration(self):
        self.login()

        attempt_id, deadline = self.start_attempt()

        self.login("another@example.com")

        response = self.retrieve_at(
            attempt_id,
            deadline + timedelta(seconds=6)
        )

        self.assertEqual(
            response.status_code, 404
        )

        self.assert_attempt_status(
            attempt_id,
            "started"
        )

    # ==========================================
    # Maintenance expiration tests
    # ==========================================

    def test_expiration_sweep_preserves_other_statuses(self):
        self.login()

        overdue_id, deadline = self.start_attempt()

        active_id, _ = self.start_attempt(
            duration=120
        )

        cancelled_id, cancel_deadline = (
            self.start_attempt()
        )

        cancelled = self.cancel_at(
            cancelled_id,
            cancel_deadline
        )

        self.assertEqual(
            cancelled.status_code, 204
        )

        completed_id, complete_deadline = (
            self.start_attempt()
        )

        completed = self.submit_at(
            completed_id,
            complete_deadline
        )

        self.assertEqual(
            completed.status_code, 200
        )

        now = deadline + timedelta(seconds=6)

        with self.app.app_context():
            count = expire_abandoned_attempts(
                now=now
            )

            self.assertEqual(count, 1)

            # Repeated maintenance must not change
            # records that are already expired.
            repeated_count = expire_abandoned_attempts(
                now=now
            )

            self.assertEqual(
                repeated_count, 0
            )

        self.assert_attempt_status(
            overdue_id,
            "expired"
        )

        self.assert_attempt_status(
            active_id,
            "started"
        )

        self.assert_attempt_status(
            cancelled_id,
            "cancelled"
        )

        self.assert_attempt_status(
            completed_id,
            "completed"
        )


if __name__ == "__main__":
    unittest.main()
