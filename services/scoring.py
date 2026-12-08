
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Engine
# Date: December 8, 2026

from decimal import Decimal, ROUND_HALF_UP


def calculate_scores(
    total_keystrokes,
    correct_keystrokes,
    correct_final_chars,
    elapsed_ms
):
    """Calculate typing speed, accuracy and incorrect characters."""

    values = (
        total_keystrokes,
        correct_keystrokes,
        correct_final_chars,
        elapsed_ms
    )

    # Reject invalid data types.
    if any(type(value) is not int for value in values):
        raise ValueError("All scoring inputs must be integers.")

    # Reject invalid character counts.
    if not (
        0 <= correct_final_chars
        <= correct_keystrokes
        <= total_keystrokes
    ):
        raise ValueError("Invalid character counts.")

    # Prevent division by zero.
    if elapsed_ms <= 0:
        raise ValueError("Elapsed time must be positive.")

    incorrect_chars = total_keystrokes - correct_keystrokes

    if total_keystrokes == 0:
        wpm = Decimal("0")
        accuracy = Decimal("0")

    else:
        elapsed_minutes = (
            Decimal(elapsed_ms) / Decimal(60000)
        )

        wpm = (
            Decimal(correct_final_chars) / Decimal(5)
        ) / elapsed_minutes

        accuracy = (
            Decimal(correct_keystrokes)
            / Decimal(total_keystrokes)
        ) * Decimal(100)

    # Round metrics to four decimal places.
    precision = Decimal("0.0001")

    return {
        "total_keystrokes": total_keystrokes,
        "correct_keystrokes": correct_keystrokes,
        "incorrect_chars": incorrect_chars,
        "correct_final_chars": correct_final_chars,
        "wpm": wpm.quantize(
            precision,
            rounding=ROUND_HALF_UP
        ),
        "accuracy": accuracy.quantize(
            precision,
            rounding=ROUND_HALF_UP
        )
    }
