
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Historical Typing Fixtures
# Date: December 8, 2026

from datetime import datetime, timedelta, timezone


SEED_VERSION = "cs27-history-v1"

STUDENT_COUNT = 20
ATTEMPTS_PER_STUDENT = 6

BASE_DATE = datetime(
    2026, 11, 12, 8, 0,
    tzinfo=timezone.utc
)

DIFFICULTIES = (
    "beginner",
    "intermediate",
    "advanced"
)


def build_fixture_plan():
    """Create a stable plan for 120 fictional attempts."""

    fixtures = []

    for student_index in range(STUDENT_COUNT):

        student_number = student_index + 1

        for slot in range(ATTEMPTS_PER_STUDENT):

            fixture_number = slot + 1

            class_number = (
                (student_index + slot % 3)
                % STUDENT_COUNT
            ) + 1

            difficulty = DIFFICULTIES[
                (student_index + slot // 2) % 3
            ]

            mode = (
                "ranked"
                if slot % 2 == 1
                else "practice"
            )

            if mode == "ranked":

                duration = 60
                passage_number = 1

            else:

                duration = (30, 60, 120)[slot // 2]

                passage_number = (
                    2 + (student_index * 3 + slot) % 9
                )

            started_at = BASE_DATE + timedelta(
                days=slot * 4 + student_index % 4,
                hours=student_index // 4
            )

            fixture_key = (
                f"{SEED_VERSION}-"
                f"{student_number:02d}-"
                f"{fixture_number:02d}"
            )

            planned_wpm = (
                20 + (student_index * 7 + slot * 11) % 36
            )

            low_accuracy = (
                mode == "ranked"
                and slot == 5
                and student_index % 5 == 0
            )

            fixtures.append({
                "fixture_key": fixture_key,
                "seed_version": SEED_VERSION,
                "student_number": student_number,
                "student_email": (
                    f"seed.student{student_number:02d}"
                    "@example.com"
                ),
                "class_number": class_number,
                "difficulty": difficulty,
                "mode": mode,
                "duration_seconds": duration,
                "passage_number": passage_number,
                "started_at": started_at,
                "deadline_at": (
                    started_at + timedelta(seconds=duration)
                ),
                "planned_wpm": planned_wpm,
                "low_accuracy": low_accuracy
            })

    return fixtures


def wrong_character(expected, preferred):
    """Choose a printable character different from the target."""

    if expected != preferred:
        return preferred

    return preferred.upper()


def build_typing_events(fixture, target_text):
    """Generate fictional events without calculating final scores."""

    if (
        not isinstance(target_text, str)
        or not 25 <= len(target_text) <= 8000
    ):
        raise ValueError("Invalid fixture target length.")

    if any(
        not 32 <= ord(char) <= 126
        for char in target_text
    ):
        raise ValueError(
            "Fixture target must contain printable ASCII."
        )

    duration = fixture["duration_seconds"]

    if duration not in (30, 60, 120):
        raise ValueError("Invalid fixture duration.")

    planned_wpm = fixture["planned_wpm"]

    character_count = (
        planned_wpm * 5 * duration // 60
    )

    character_count = min(
        character_count,
        len(target_text)
    )

    if character_count < 25:
        raise ValueError(
            "Not enough characters for the fixture."
        )

    raw_events = []

    for position in range(character_count):

        expected = target_text[position]

        # First error: type incorrectly, then correct it.
        if position == 10:

            raw_events.append({
                "type": "char",
                "char": wrong_character(expected, "x")
            })

            raw_events.append({
                "type": "backspace"
            })

            raw_events.append({
                "type": "char",
                "char": expected
            })

            continue

        # Second error: intentionally leave it uncorrected.
        if position == 24:

            raw_events.append({
                "type": "char",
                "char": wrong_character(expected, "q")
            })

            continue

        # A small subset demonstrates low-accuracy
        # ranked attempts that must not qualify.
        if (
            fixture["low_accuracy"]
            and position % 5 == 0
        ):

            raw_events.append({
                "type": "char",
                "char": wrong_character(expected, "z")
            })

            continue

        raw_events.append({
            "type": "char",
            "char": expected
        })

    events = []

    elapsed_ms = duration * 1000

    event_count = len(raw_events)

    for sequence, event in enumerate(
        raw_events,
        start=1
    ):

        timestamp = (
            sequence * elapsed_ms
            // (event_count + 1)
        )

        events.append({
            "seq": sequence,
            "t_ms": timestamp,
            **event
        })

    return events
