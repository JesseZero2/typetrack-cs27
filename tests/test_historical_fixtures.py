
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Historical Fixture Tests
# Date: December 8, 2026

import unittest

from collections import Counter
from datetime import timedelta

from pipeline.clean import replay_events

from services.scoring import calculate_scores

from services.attempt_service import build_target

from services.historical_fixtures import (
    SEED_VERSION,
    build_fixture_plan,
    build_typing_events
)


class TestHistoricalFixtures(unittest.TestCase):
    """Verify deterministic historical typing fixtures."""

    def setUp(self):

        self.fixtures = build_fixture_plan()

        self.target = build_target(
            "Learning typing takes time and patience. "
            "Practice every day and do your best."
        )

    def test_total_fixture_count(self):

        self.assertEqual(
            len(self.fixtures), 120
        )

        students = Counter(
            fixture["student_email"]
            for fixture in self.fixtures
        )

        self.assertEqual(len(students), 20)

        self.assertEqual(
            set(students.values()),
            {6}
        )

    def test_unique_and_stable_identifiers(self):

        keys = {
            fixture["fixture_key"]
            for fixture in self.fixtures
        }

        self.assertEqual(len(keys), 120)

        for fixture in self.fixtures:

            self.assertEqual(
                fixture["seed_version"],
                SEED_VERSION
            )

        self.assertEqual(
            self.fixtures,
            build_fixture_plan()
        )

    def test_modes_and_difficulties(self):

        modes = Counter(
            fixture["mode"]
            for fixture in self.fixtures
        )

        levels = Counter(
            fixture["difficulty"]
            for fixture in self.fixtures
        )

        self.assertEqual(
            modes,
            {
                "practice": 60,
                "ranked": 60
            }
        )

        self.assertEqual(
            levels,
            {
                "beginner": 40,
                "intermediate": 40,
                "advanced": 40
            }
        )

        for fixture in self.fixtures:

            if fixture["mode"] == "ranked":

                self.assertEqual(
                    fixture["duration_seconds"],
                    60
                )

                self.assertEqual(
                    fixture["passage_number"],
                    1
                )

    def test_class_membership_distribution(self):

        classes = Counter(
            fixture["class_number"]
            for fixture in self.fixtures
        )

        self.assertEqual(len(classes), 20)

        self.assertEqual(
            set(classes.values()),
            {6}
        )

        for fixture in self.fixtures:

            student_index = (
                fixture["student_number"] - 1
            )

            allowed_classes = {
                (student_index + offset) % 20 + 1
                for offset in range(3)
            }

            self.assertIn(
                fixture["class_number"],
                allowed_classes
            )

    def test_historical_dates_and_duration(self):

        dates = set()

        for fixture in self.fixtures:

            started = fixture["started_at"]

            deadline = fixture["deadline_at"]

            dates.add(started.date())

            self.assertIsNotNone(
                started.tzinfo
            )

            self.assertEqual(
                deadline - started,
                timedelta(
                    seconds=fixture["duration_seconds"]
                )
            )

            self.assertEqual(
                started.year,
                2026
            )

        self.assertGreater(
            len(dates), 10
        )

        self.assertEqual(
            min(dates).isoformat(),
            "2026-11-12"
        )

        self.assertEqual(
            max(dates).isoformat(),
            "2026-12-05"
        )

    def test_events_replay_and_error_counts(self):

        grouped_errors = 0

        for fixture in self.fixtures:

            with self.subTest(
                fixture=fixture["fixture_key"]
            ):

                events = build_typing_events(
                    fixture,
                    self.target
                )

                self.assertLessEqual(
                    len(events),
                    10000
                )

                elapsed = (
                    fixture["duration_seconds"] * 1000
                )

                replayed = replay_events(
                    self.target,
                    events,
                    elapsed
                )

                self.assertGreaterEqual(
                    len(replayed["errors"]),
                    2
                )

                grouped_errors += len(
                    replayed["errors"]
                )

                self.assertGreater(
                    replayed["correct_final_chars"],
                    0
                )

                self.assertGreaterEqual(
                    replayed["incorrect_chars"],
                    2
                )

        self.assertGreaterEqual(
            grouped_errors,
            240
        )

    def test_ranked_accuracy_variation(self):

        high_accuracy = 0
        low_accuracy = 0

        for fixture in self.fixtures:

            if fixture["mode"] != "ranked":
                continue

            events = build_typing_events(
                fixture,
                self.target
            )

            replayed = replay_events(
                self.target,
                events,
                60000
            )

            scores = calculate_scores(
                replayed["total_keystrokes"],
                replayed["correct_keystrokes"],
                replayed["correct_final_chars"],
                60000
            )

            if scores["accuracy"] >= 90:
                high_accuracy += 1

            else:
                low_accuracy += 1

        self.assertEqual(
            high_accuracy, 56
        )

        self.assertEqual(
            low_accuracy, 4
        )

    def test_event_generation_is_deterministic(self):

        fixture = self.fixtures[0]

        first = build_typing_events(
            fixture,
            self.target
        )

        second = build_typing_events(
            fixture,
            self.target
        )

        self.assertEqual(first, second)

    def test_invalid_target_rejected(self):

        fixture = self.fixtures[0]

        for target in (
            "",
            "short",
            "a" * 8001,
            "é" * 100,
            None
        ):

            with self.subTest(target=target):

                with self.assertRaises(ValueError):

                    build_typing_events(
                        fixture,
                        target
                    )


if __name__ == "__main__":
    unittest.main()
