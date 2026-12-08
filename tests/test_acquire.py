
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Acquire Stage Tests
# Date: December 8, 2026

import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from exceptions import ApiError
from pipeline.acquire import AcquireStage


class TestAcquireStage(unittest.TestCase):
    """Test authorized acquisition of typing submissions."""

    def setUp(self):

        self.actor = SimpleNamespace(
            id=1,
            role="student",
            is_authenticated=True,
            is_active=True
        )

        self.attempt = SimpleNamespace(
            id=10,
            student_id=1
        )

        self.payload = {
            "events": [
                {
                    "seq": 1,
                    "t_ms": 100,
                    "type": "char",
                    "char": "a"
                }
            ]
        }

        self.loader = Mock(
            return_value=self.payload
        )

        self.context = {
            "actor": self.actor,
            "requested_id": 10,
            "load_data": self.loader
        }

        self.stage = AcquireStage()

        self.patcher = patch(
            "pipeline.acquire.db.session.get",
            return_value=self.attempt
        )

        self.mock_get = self.patcher.start()

        self.addCleanup(self.patcher.stop)

    def test_authorized_envelope(self):

        result = self.stage.run(self.context)

        self.assertIs(
            result["attempt"],
            self.attempt
        )

        self.assertEqual(
            result["attempt_id"],
            10
        )

        self.assertEqual(
            result["data"],
            self.payload
        )

        self.loader.assert_called_once_with()

    def test_empty_events_acquired(self):

        self.loader.return_value = {
            "events": []
        }

        result = self.stage.run(self.context)

        self.assertEqual(
            result["data"],
            {"events": []}
        )

    def test_malformed_payload_forwarded_for_validation(self):

        # Acquire loads the envelope.
        # Validate is responsible for checking event fields.
        for payload in (
            {},
            {"events": "invalid"}
        ):

            with self.subTest(payload=payload):

                self.loader.return_value = payload

                result = self.stage.run(
                    dict(self.context)
                )

                self.assertEqual(
                    result["data"],
                    payload
                )

    def test_invalid_attempt_id(self):

        self.context["requested_id"] = -1

        with self.assertRaises(ApiError) as error:

            self.stage.run(self.context)

        self.assertEqual(
            error.exception.status,
            400
        )

        self.mock_get.assert_not_called()
        self.loader.assert_not_called()

    def test_instructor_denied(self):

        self.actor.role = "instructor"

        with self.assertRaises(ApiError) as error:

            self.stage.run(self.context)

        self.assertEqual(
            error.exception.status,
            403
        )

        self.mock_get.assert_not_called()
        self.loader.assert_not_called()

    def test_missing_attempt(self):

        self.mock_get.return_value = None

        with self.assertRaises(ApiError) as error:

            self.stage.run(self.context)

        self.assertEqual(
            error.exception.status,
            404
        )

        self.assertNotIn(
            "attempt_id",
            self.context
        )

        self.loader.assert_not_called()

    def test_wrong_owner(self):

        self.attempt.student_id = 2

        with self.assertRaises(ApiError) as error:

            self.stage.run(self.context)

        self.assertEqual(
            error.exception.status,
            404
        )

        self.assertNotIn(
            "attempt_id",
            self.context
        )

        self.loader.assert_not_called()

    def test_payload_loading_error(self):

        self.loader.side_effect = ApiError(
            "Invalid JSON body.",
            "invalid_json",
            400
        )

        with self.assertRaises(ApiError) as error:

            self.stage.run(self.context)

        self.assertEqual(
            error.exception.status,
            400
        )

        self.assertNotIn(
            "data",
            self.context
        )


if __name__ == "__main__":
    unittest.main()
