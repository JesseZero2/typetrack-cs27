# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Scoring Tests
# Date: December 8, 2026

import unittest
from decimal import Decimal

from services.scoring import calculate_scores


class TestScoring(unittest.TestCase):

    def test_standard_score(self):
        result = calculate_scores(250, 235, 235, 60000)

        self.assertEqual(
            result["wpm"], Decimal("47.0000")
        )
        self.assertEqual(
            result["accuracy"], Decimal("94.0000")
        )
        self.assertEqual(result["incorrect_chars"], 15)

    def test_zero_input(self):
        result = calculate_scores(0, 0, 0, 60000)

        self.assertEqual(result["wpm"], Decimal("0.0000"))
        self.assertEqual(result["accuracy"], Decimal("0.0000"))

    def test_all_correct(self):
        result = calculate_scores(50, 50, 50, 30000)

        self.assertEqual(result["wpm"], Decimal("20.0000"))
        self.assertEqual(result["accuracy"], Decimal("100.0000"))

    def test_all_incorrect(self):
        result = calculate_scores(50, 0, 0, 60000)

        self.assertEqual(result["wpm"], Decimal("0.0000"))
        self.assertEqual(result["accuracy"], Decimal("0.0000"))
        self.assertEqual(result["incorrect_chars"], 50)

    def test_backspace_scoring(self):
        result = calculate_scores(3, 2, 2, 60000)

        self.assertEqual(result["wpm"], Decimal("0.4000"))
        self.assertEqual(result["accuracy"], Decimal("66.6667"))
        self.assertEqual(result["incorrect_chars"], 1)

    def test_round_half_up(self):
        result = calculate_scores(128, 1, 1, 60000)

        self.assertEqual(result["accuracy"], Decimal("0.7813"))

    def test_invalid_elapsed_time(self):
        for elapsed in (0, -1):
            with self.assertRaises(ValueError):
                calculate_scores(10, 10, 10, elapsed)

    def test_invalid_counts(self):
        cases = [
            (-1, 0, 0, 60000),
            (10, 11, 10, 60000),
            (10, 5, 6, 60000),
            (10, 5, -1, 60000)
        ]

        for values in cases:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    calculate_scores(*values)

    def test_invalid_types(self):
        for value in ("10", 10.5, True, None):
            with self.assertRaises(ValueError):
                calculate_scores(value, 0, 0, 60000)


if __name__ == "__main__":
    unittest.main()
