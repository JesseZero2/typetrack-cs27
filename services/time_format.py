
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Duration Formatting Service
# Date: December 8, 2026


def format_duration(seconds):
    """Convert nonnegative whole seconds into MM:SS."""

    if type(seconds) is not int or seconds < 0:

        raise ValueError(
            "Duration must be a nonnegative integer."
        )

    # Floor division calculates whole minutes.
    minutes = seconds // 60

    # Modulo calculates the remaining seconds.
    remaining_seconds = seconds % 60

    return f"{minutes:02d}:{remaining_seconds:02d}"
