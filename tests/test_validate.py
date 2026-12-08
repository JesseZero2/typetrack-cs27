# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Timing Validation Tests
# Date: December 8, 2026

import unittest
from datetime import datetime, timedelta, timezone

from pipeline.validate import (
    resolve_elapsed_ms,
    validate_early_finish,
    ValidationError,
    AttemptConflict
)


class TestTimingValidation(unittest.TestCase):

    def setUp(self):
        self.start = datetime(
            2026, 12, 8, 12, 0, 0,
            tzinfo=timezone.utc
        )

        self.deadline = self.start + timedelta(seconds=60)

    def elapsed(self, seconds, mode="ranked"):
        received = self.start + timedelta(seconds=seconds)

        return resolve_elapsed_ms(
            mode,
            60,
            self.start,
            self.deadline,
            received
        )

    def test_exact_deadline(self):
        self.assertEqual(self.elapsed(60), 60000)

    def test_grace_period(self):
        self.assertEqual(self.elapsed(63), 60000)

    def test_exact_grace_boundary(self):
        self.assertEqual(self.elapsed(65), 60000)

    def test_expired_submission(self):
        with self.assertRaises(AttemptConflict):
            self.elapsed(65.001)

    def test_ranked_early_submission(self):
        with self.assertRaises(ValidationError):
            self.elapsed(59)

    def test_practice_early_elapsed(self):
        self.assertEqual(
            self.elapsed(20, "practice"),
            20000
        )

    def test_practice_completed_target(self):
        validate_early_finish(
            "abc", "abc", 20000, 60
        )

    def test_practice_incomplete_target(self):
        with self.assertRaises(ValidationError):
            validate_early_finish(
                "ab", "abc", 20000, 60
            )

    def test_invalid_elapsed(self):
        for seconds in (0, -1, 0.0005):

            with self.subTest(seconds=seconds):
                with self.assertRaises(ValidationError):
                    self.elapsed(seconds, "practice")


if __name__ == "__main__":
    unittest.main()
