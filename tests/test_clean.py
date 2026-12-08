# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Character Replay Tests
# Date: December 8, 2026

import unittest
from decimal import Decimal

from pipeline.clean import replay_events
from services.scoring import calculate_scores


class TestEventReplay(unittest.TestCase):

    def make_events(self, keys):
        events = []

        for number, key in enumerate(keys, start=1):

            event = {
                "seq": number,
                "t_ms": number * 100,
                "type": "char"
            }

            if key == "Backspace":
                event["type"] = "backspace"

            else:
                event["char"] = key

            events.append(event)

        return events

    def test_correct_typing(self):
        events = self.make_events(["a", "b"])

        result = replay_events("ab", events, 60000)

        self.assertEqual(result["typed_text"], "ab")
        self.assertEqual(result["correct_keystrokes"], 2)
        self.assertEqual(result["errors"], {})

    def test_backspace_correction(self):
        events = self.make_events(
            ["a", "x", "Backspace", "b"]
        )

        result = replay_events("ab", events, 60000)

        self.assertEqual(result["typed_text"], "ab")
        self.assertEqual(result["total_keystrokes"], 3)
        self.assertEqual(result["correct_keystrokes"], 2)
        self.assertEqual(result["correct_final_chars"], 2)
        self.assertEqual(result["incorrect_chars"], 1)
        self.assertEqual(result["errors"], {("b", "x"): 1})

        scores = calculate_scores(
            result["total_keystrokes"],
            result["correct_keystrokes"],
            result["correct_final_chars"],
            60000
        )

        self.assertEqual(scores["wpm"], Decimal("0.4000"))
        self.assertEqual(
            scores["accuracy"], Decimal("66.6667")
        )

    def test_empty_events(self):
        result = replay_events("abc", [], 60000)

        self.assertEqual(result["typed_text"], "")
        self.assertEqual(result["total_keystrokes"], 0)

    def test_empty_backspace(self):
        events = self.make_events(["Backspace"])

        result = replay_events("abc", events, 60000)

        self.assertEqual(result["typed_text"], "")
        self.assertEqual(result["total_keystrokes"], 0)

    def test_preserve_spaces(self):
        events = self.make_events([" ", "a", " "])

        result = replay_events(" a ", events, 60000)

        self.assertEqual(result["typed_text"], " a ")
        self.assertEqual(result["correct_final_chars"], 3)

    def test_duplicate_sequence(self):
        events = self.make_events(["a", "b"])
        events[1]["seq"] = 1

        with self.assertRaises(ValueError):
            replay_events("ab", events, 60000)

    def test_sequence_gap(self):
        events = self.make_events(["a", "b"])
        events[1]["seq"] = 3

        with self.assertRaises(ValueError):
            replay_events("ab", events, 60000)

    def test_target_overflow(self):
        events = self.make_events(["a", "b"])

        with self.assertRaises(ValueError):
            replay_events("a", events, 60000)

    def test_invalid_character(self):
        for char in ("\n", "ab", "é"):
            events = self.make_events([char])

            with self.assertRaises(ValueError):
                replay_events("abc", events, 60000)

    def test_invalid_timestamp(self):
        events = self.make_events(["a"])
        events[0]["t_ms"] = 60001

        with self.assertRaises(ValueError):
            replay_events("abc", events, 60000)


if __name__ == "__main__":
    unittest.main()
