
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Result Retrieval Tests
# Date: December 8, 2026

import unittest

from unittest.mock import patch

from app import create_app
from extensions import db

from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText,
    TypingAttempt
)

from pipeline.validate import as_utc


class TestResultRetrieval(unittest.TestCase):
    """Test authorized access to saved typing results."""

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

            another_student = self.create_user(
                "Another Student",
                "another@example.com",
                "student"
            )

            instructor = self.create_user(
                "Test Instructor",
                "instructor@example.com",
                "instructor"
            )

            another_instructor = self.create_user(
                "Another Instructor",
                "other.instructor@example.com",
                "instructor"
            )

            db.session.flush()

            classroom = Classroom(
                instructor_id=instructor.id,
                class_name="Typing Class",
                section="TEST"
            )

            other_classroom = Classroom(
                instructor_id=another_instructor.id,
                class_name="Other Typing Class",
                section="TEST-2"
            )

            passage = PracticeText(
                created_by=instructor.id,
                title="Practice Passage",
                content="Practice typing every single day.",
                difficulty="beginner",
                source="original"
            )

            db.session.add_all([
                classroom,
                other_classroom,
                passage
            ])

            db.session.flush()

            membership = ClassMembership(
                class_id=classroom.id,
                student_id=student.id
            )

            other_membership = ClassMembership(
                class_id=other_classroom.id,
                student_id=another_student.id
            )

            db.session.add_all([
                membership,
                other_membership
            ])

            db.session.commit()

            self.student_id = student.id
            self.class_id = classroom.id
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
            "X-CSRFToken": (
                response.get_json()["csrf_token"]
            )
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

    def start_attempt(self, include_class=True):
        data = {
            "mode": "practice",
            "duration_seconds": 30,
            "difficulty": "beginner",
            "text_id": self.text_id
        }

        if include_class:
            data["class_id"] = self.class_id

        response = self.client.post(
            "/api/attempts",
            json=data,
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_json()
        )

        return response.get_json()["id"]

    def complete_attempt(self, include_class=True):
        """Create a result through the actual POST and PUT APIs."""

        attempt_id = self.start_attempt(
            include_class=include_class
        )

        with self.app.app_context():
            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            deadline = as_utc(attempt.deadline_at)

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
                "char": "x"
            }
        ]

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):
            response = self.client.put(
                f"/api/attempts/{attempt_id}",
                json={"events": events},
                headers=self.csrf_headers()
            )

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

        return attempt_id, response.get_json()

    def retrieve(self, attempt_id):
        return self.client.get(
            f"/api/attempts/{attempt_id}"
        )

    def assert_safe_response(self, result):
        private_fields = {
            "event_json",
            "password",
            "password_hash",
            "email",
            "target_text_snapshot",
            "typed_text"
        }

        self.assertTrue(
            private_fields.isdisjoint(result)
        )

    # ==========================================
    # Student result retrieval tests
    # ==========================================

    def test_student_own_completed_result(self):
        self.login()

        attempt_id, submitted_result = (
            self.complete_attempt()
        )

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertEqual(result, submitted_result)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["wpm"], 0.4)
        self.assertEqual(result["accuracy"], 50.0)

        self.assertEqual(
            result["errors"],
            [{
                "expected_char": "r",
                "actual_char": "x",
                "error_count": 1
            }]
        )

        self.assert_safe_response(result)

        self.assertEqual(
            response.headers.get("Cache-Control"),
            "no-store"
        )

        # Repeated GET requests must return the same result.
        second_response = self.retrieve(attempt_id)

        self.assertEqual(
            second_response.get_json(),
            submitted_result
        )

    def test_student_own_started_attempt(self):
        self.login()

        attempt_id = self.start_attempt()

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertEqual(result["status"], "started")
        self.assertIsNone(result["wpm"])
        self.assertIsNone(result["accuracy"])
        self.assertIsNone(result["elapsed_ms"])
        self.assertFalse(result["rank_eligible"])
        self.assertEqual(result["errors"], [])

        self.assert_safe_response(result)

    def test_student_other_attempt_denied(self):
        self.login()

        attempt_id, _ = self.complete_attempt()

        self.login("another@example.com")

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 404
        )

        self.assertEqual(
            response.get_json()["code"],
            "attempt_not_found"
        )

    def test_student_terminal_attempt_statuses(self):
        self.login()

        for status in ("cancelled", "expired"):

            with self.subTest(status=status):

                attempt_id = self.start_attempt()

                # Set fixture status directly.
                # Cancellation API testing is separate.
                with self.app.app_context():
                    attempt = db.session.get(
                        TypingAttempt,
                        attempt_id
                    )

                    attempt.status = status

                    db.session.commit()

                response = self.retrieve(attempt_id)

                self.assertEqual(
                    response.status_code, 200
                )

                result = response.get_json()

                self.assertEqual(
                    result["status"], status
                )

                self.assertIsNone(result["wpm"])
                self.assertIsNone(result["accuracy"])
                self.assertEqual(result["errors"], [])

    # ==========================================
    # Instructor permission tests
    # ==========================================

    def test_instructor_own_class_result(self):
        self.login()

        attempt_id, submitted_result = (
            self.complete_attempt()
        )

        self.login("instructor@example.com")

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.get_json(),
            submitted_result
        )

        self.assert_safe_response(
            response.get_json()
        )

    def test_instructor_other_class_denied(self):
        self.login()

        attempt_id, _ = self.complete_attempt()

        self.login(
            "other.instructor@example.com"
        )

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 404
        )

    def test_instructor_unfinished_attempt_denied(self):
        self.login()

        attempt_id = self.start_attempt()

        self.login("instructor@example.com")

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 404
        )

    def test_instructor_classless_attempt_denied(self):
        self.login()

        attempt_id, _ = self.complete_attempt(
            include_class=False
        )

        self.login("instructor@example.com")

        response = self.retrieve(attempt_id)

        self.assertEqual(
            response.status_code, 404
        )

    # ==========================================
    # Missing resource and authentication tests
    # ==========================================

    def test_missing_attempt(self):
        self.login()

        response = self.retrieve(999999)

        self.assertEqual(
            response.status_code, 404
        )

        self.assertEqual(
            response.get_json()["code"],
            "attempt_not_found"
        )

    def test_unauthenticated_retrieval(self):
        response = self.retrieve(1)

        self.assertEqual(
            response.status_code, 401
        )


if __name__ == "__main__":
    unittest.main()
