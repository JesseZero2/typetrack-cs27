
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Backend API Acceptance Tests
# Date: December 8, 2026

import unittest
import requests

from unittest.mock import Mock, patch

from app import create_app
from extensions import db

from exceptions import AccessDenied

from models import (
    User,
    PracticeText,
    TypingAttempt,
    PipelineRun
)

from pipeline.acquire import AcquireStage
from pipeline.clean import replay_events
from pipeline.validate import as_utc

from services.dictionary_service import (
    DictionaryServiceError,
    fetch_provider,
    PROVIDER_URL
)


class TestAPIAcceptance(unittest.TestCase):
    """Verify remaining Member 2 acceptance requirements."""

    def setUp(self):

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": True,
            "DICTIONARY_API_BASE_URL": PROVIDER_URL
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

            another = User(
                full_name="Another Student",
                email="another@example.com",
                role="student"
            )

            instructor = User(
                full_name="Test Instructor",
                email="instructor@example.com",
                role="instructor"
            )

            for user in (student, another, instructor):

                user.set_password(self.password)

                db.session.add(user)

            db.session.flush()

            passage = PracticeText(
                created_by=instructor.id,
                title="Acceptance Test Passage",
                content=("abc def ghi. " * 20).strip(),
                difficulty="beginner",
                source="original"
            )

            db.session.add(passage)

            db.session.commit()

            self.student_id = student.id

            self.other_student_id = another.id

            self.instructor_id = instructor.id

            self.text_id = passage.id

    def tearDown(self):

        with self.app.app_context():

            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    # -----------------------------------------
    # Shared test helpers
    # -----------------------------------------

    def csrf_headers(self):

        response = self.client.get(
            "/api/auth/csrf"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        return {
            "X-CSRFToken":
                response.get_json()["csrf_token"]
        }

    def login(self):

        response = self.client.post(
            "/api/auth/login",
            json={
                "email": "student@example.com",
                "password": self.password
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            200,
            response.get_json()
        )

    def start_attempt(self):

        self.login()

        response = self.client.post(
            "/api/attempts",
            json={
                "mode": "practice",
                "duration_seconds": 30,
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

    def assert_controlled_error(
        self,
        response,
        expected_status
    ):

        self.assertEqual(
            response.status_code,
            expected_status
        )

        self.assertTrue(response.is_json)

        payload = response.get_json()

        self.assertIn("error", payload)
        self.assertIn("code", payload)

        self.assertIsInstance(
            payload["error"],
            str
        )

        self.assertIsInstance(
            payload["code"],
            str
        )

    def assert_attempt_not_completed(self, attempt_id):

        with self.app.app_context():

            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertEqual(
                attempt.status,
                "started"
            )

            self.assertIsNone(attempt.wpm)

            self.assertIsNone(attempt.accuracy)

            self.assertEqual(
                len(attempt.errors),
                0
            )

    # -----------------------------------------
    # HTTP request acceptance tests
    # -----------------------------------------

    def test_oversized_request_returns_413(self):
        """Reject a request larger than one MiB."""

        attempt_id, deadline = self.start_attempt()

        limit = self.app.config["MAX_CONTENT_LENGTH"]

        self.assertEqual(
            limit,
            1024 * 1024
        )

        oversized = (
            b'{"events":[],"padding":"'
            + b"x" * limit
            + b'"}'
        )

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):

            response = self.client.put(
                f"/api/attempts/{attempt_id}",
                data=oversized,
                content_type="application/json",
                headers=self.csrf_headers()
            )

        self.assert_controlled_error(
            response,
            413
        )

        self.assert_attempt_not_completed(
            attempt_id
        )

    def test_wrong_content_type_returns_415(self):
        """Reject non-JSON attempt submissions."""

        attempt_id, deadline = self.start_attempt()

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):

            response = self.client.put(
                f"/api/attempts/{attempt_id}",
                data='{"events":[]}',
                content_type="text/plain",
                headers=self.csrf_headers()
            )

        self.assert_controlled_error(
            response,
            415
        )

        self.assert_attempt_not_completed(
            attempt_id
        )

    def test_serve_failure_preserves_stored_result(self):
        """A failure after Store must not erase results."""

        attempt_id, deadline = self.start_attempt()

        events = [
            {
                "seq": 1,
                "t_ms": 100,
                "type": "char",
                "char": "x"
            },
            {
                "seq": 2,
                "t_ms": 200,
                "type": "backspace"
            },
            {
                "seq": 3,
                "t_ms": 300,
                "type": "char",
                "char": "a"
            }
        ]

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):

            with patch(
                "pipeline.serve.ServeStage.run",
                side_effect=RuntimeError(
                    "Internal diagnostic must not leak."
                )
            ):

                response = self.client.put(
                    f"/api/attempts/{attempt_id}",
                    json={"events": events},
                    headers=self.csrf_headers()
                )

        self.assert_controlled_error(
            response,
            500
        )

        self.assertNotIn(
            "Internal diagnostic",
            response.get_data(as_text=True)
        )

        with self.app.app_context():

            attempt = db.session.get(
                TypingAttempt,
                attempt_id
            )

            self.assertEqual(
                attempt.status,
                "completed"
            )

            self.assertEqual(
                len(attempt.errors),
                1
            )

            run = db.session.scalar(
                db.select(PipelineRun).where(
                    PipelineRun.attempt_id == attempt_id
                )
            )

            self.assertIsNotNone(run)

            self.assertEqual(
                run.status,
                "failed"
            )

            self.assertEqual(
                [log.status for log in run.stage_logs],
                ["done"] * 5 + ["failed"]
            )

            self.assertNotIn(
                "Internal diagnostic",
                run.error_message or ""
            )

            self.assertNotIn(
                "Internal diagnostic",
                run.stage_logs[-1].message or ""
            )

        # Retry retrieval after the temporary Serve failure.
        recovered = self.client.get(
            f"/api/attempts/{attempt_id}"
        )

        self.assertEqual(
            recovered.status_code,
            200
        )

        result = recovered.get_json()

        self.assertEqual(
            result["status"],
            "completed"
        )

        self.assertEqual(
            result["wpm"],
            0.4
        )

        self.assertEqual(
            result["accuracy"],
            50.0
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

    # -----------------------------------------
    # Custom exception tests
    # -----------------------------------------

    def test_access_denied_wrong_owner(self):

        attempt_id, _ = self.start_attempt()

        loader = Mock(
            return_value={"events": []}
        )

        with self.app.app_context():

            actor = db.session.get(
                User,
                self.other_student_id
            )

            context = {
                "actor": actor,
                "requested_id": attempt_id,
                "load_data": loader
            }

            with self.assertRaises(
                AccessDenied
            ) as error:

                AcquireStage().run(context)

            self.assertEqual(
                error.exception.status,
                404
            )

            self.assertNotIn(
                "attempt_id",
                context
            )

            loader.assert_not_called()

    def test_access_denied_instructor(self):

        loader = Mock(
            return_value={"events": []}
        )

        with self.app.app_context():

            actor = db.session.get(
                User,
                self.instructor_id
            )

            context = {
                "actor": actor,
                "requested_id": 1,
                "load_data": loader
            }

            with self.assertRaises(
                AccessDenied
            ) as error:

                AcquireStage().run(context)

            self.assertEqual(
                error.exception.status,
                403
            )

            loader.assert_not_called()

    def test_dictionary_service_custom_exception(self):

        with self.app.app_context():

            with patch(
                "services.dictionary_service.requests.get",
                side_effect=requests.Timeout()
            ):

                with self.assertRaises(
                    DictionaryServiceError
                ) as error:

                    fetch_provider("hello")

                self.assertEqual(
                    error.exception.status,
                    503
                )

                self.assertTrue(
                    error.exception.allow_stale
                )

    # -----------------------------------------
    # Event stream boundary tests
    # -----------------------------------------

    def build_backspace_events(self, count):

        return [
            {
                "seq": sequence,
                "t_ms": sequence,
                "type": "backspace"
            }

            for sequence in range(
                1,
                count + 1
            )
        ]

    def test_maximum_event_count_allowed(self):

        attempt_id, deadline = self.start_attempt()

        events = self.build_backspace_events(
            10000
        )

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

        result = response.get_json()

        self.assertEqual(
            result["status"],
            "completed"
        )

        self.assertEqual(
            result["total_keystrokes"],
            0
        )

        self.assertEqual(result["wpm"], 0)
        self.assertEqual(result["accuracy"], 0)

    def test_excess_event_count_rejected(self):

        attempt_id, deadline = self.start_attempt()

        events = self.build_backspace_events(
            10001
        )

        with patch(
            "routes.attempts.submission_received_at",
            return_value=deadline
        ):

            response = self.client.put(
                f"/api/attempts/{attempt_id}",
                json={"events": events},
                headers=self.csrf_headers()
            )

        self.assert_controlled_error(
            response,
            400
        )

        self.assert_attempt_not_completed(
            attempt_id
        )

    def test_malformed_event_interrupts_replay(self):

        events = [
            {
                "seq": 1,
                "t_ms": 100,
                "type": "char",
                "char": "a"
            },
            None
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Invalid event"
        ):

            replay_events(
                "abc",
                events,
                1000
            )


if __name__ == "__main__":
    unittest.main()
