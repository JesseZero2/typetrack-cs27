
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Duration Formatting Tests
# Date: December 8, 2026

import unittest

from services.time_format import format_duration


class TestTimeFormat(unittest.TestCase):

    def test_zero_duration(self):

        self.assertEqual(
            format_duration(0),
            "00:00"
        )

    def test_supported_typing_durations(self):

        examples = {
            30: "00:30",
            60: "01:00",
            120: "02:00"
        }

        for seconds, expected in examples.items():

            with self.subTest(seconds=seconds):

                self.assertEqual(
                    format_duration(seconds),
                    expected
                )

    def test_remaining_seconds(self):

        self.assertEqual(
            format_duration(95),
            "01:35"
        )

    def test_invalid_duration(self):

        for value in (
            -1,
            30.5,
            "60",
            True,
            None
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    format_duration(value)


if __name__ == "__main__":
    unittest.main()
