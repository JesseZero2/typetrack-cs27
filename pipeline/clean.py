
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Character Event Replay
# Date: December 8, 2026

from pipeline.base import PipelineStage
from pipeline.validate import (
    ValidationError,
    validate_early_finish
)


def replay_events(target_text, events, elapsed_ms):
    """Replay typing events and record character errors."""

    if (
        not isinstance(target_text, str)
        or not 1 <= len(target_text) <= 8000
        or any(
            not 32 <= ord(char) <= 126
            for char in target_text
        )
    ):
        raise ValueError("Invalid target text.")

    if type(elapsed_ms) is not int or not 1 <= elapsed_ms <= 120000:
        raise ValueError("Invalid elapsed time.")

    if not isinstance(events, list) or len(events) > 10000:
        raise ValueError("Invalid event list.")

    buffer = []
    errors = {}
    seen_sequences = set()

    total_keystrokes = 0
    correct_keystrokes = 0
    previous_time = 0

    position = 0
    stream_error = None

    # Consume events sequentially using a while loop.
    while position < len(events):

        event = events[position]

        position += 1

        # Stop replay immediately on a malformed event.
        if not isinstance(event, dict):
            stream_error = "Invalid event."
            break

        sequence = event.get("seq")
        timestamp = event.get("t_ms")
        event_type = event.get("type")

        # Validate event sequence.
        if type(sequence) is not int:
            raise ValueError("Invalid event sequence.")

        if sequence in seen_sequences:
            raise ValueError("Duplicate event sequence.")

        if sequence != position:
            raise ValueError("Missing or unordered event.")

        seen_sequences.add(sequence)

        # Validate event timestamp.
        if (
            type(timestamp) is not int
            or not previous_time <= timestamp <= elapsed_ms
        ):
            raise ValueError("Invalid event timestamp.")

        previous_time = timestamp

        # Handle backspace without adding a scored keystroke.
        if event_type == "backspace":

            if set(event) != {"seq", "t_ms", "type"}:
                raise ValueError("Invalid backspace event.")

            if buffer:
                buffer.pop()

            continue

        if event_type != "char":
            raise ValueError("Unsupported event type.")

        if set(event) != {"seq", "t_ms", "type", "char"}:
            raise ValueError("Invalid character event.")

        char = event["char"]

        if (
            not isinstance(char, str)
            or len(char) != 1
            or not 32 <= ord(char) <= 126
        ):
            raise ValueError("Invalid character.")

        if len(buffer) >= len(target_text):
            raise ValueError("Target length exceeded.")

        expected_char = target_text[len(buffer)]

        total_keystrokes += 1

        if char == expected_char:
            correct_keystrokes += 1

        else:
            pair = (expected_char, char)

            errors[pair] = errors.get(pair, 0) + 1

        buffer.append(char)

    # Reject the entire malformed stream.
    # Never return a partially processed successful result.
    if stream_error is not None:
        raise ValueError(stream_error)

    typed_text = "".join(buffer)

    # Count correct characters remaining in the final buffer.
    correct_final_chars = sum(
        actual == expected
        for actual, expected in zip(
            typed_text, target_text
        )
    )

    return {
        "typed_text": typed_text,
        "total_keystrokes": total_keystrokes,
        "correct_keystrokes": correct_keystrokes,
        "incorrect_chars": (
            total_keystrokes - correct_keystrokes
        ),
        "correct_final_chars": correct_final_chars,
        "errors": errors
    }


class CleanStage(PipelineStage):
    """Replay validated events and reconstruct typed text."""

    def __init__(self):
        super().__init__("clean")

    def run(self, context):

        attempt = context["attempt"]

        try:
            replay = replay_events(
                attempt.target_text_snapshot,
                context["events"],
                context["elapsed_ms"]
            )

        except ValueError as error:

            raise ValidationError(
                str(error),
                "invalid_events"
            ) from error

        validate_early_finish(
            replay["typed_text"],
            attempt.target_text_snapshot,
            context["elapsed_ms"],
            attempt.duration_seconds
        )

        context["replay"] = replay

        return context
