# TypeTrack - CS-27
# Student analytics query validation
# ELEC4 Python Case Study Project

import re

from datetime import date, datetime, time, timezone

from exceptions import ApiError


def parse_calendar_date(value):
    """Accept an ISO calendar date without time or offset fields."""

    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ApiError(
            "Dates must use YYYY-MM-DD.",
            "invalid_date"
        )

    try:
        return date.fromisoformat(value)

    except ValueError:
        raise ApiError(
            "Invalid calendar date.",
            "invalid_date"
        ) from None


def parse_pagination_value(value, maximum):
    """Bound decimal input before integer conversion or SQL offset use."""

    if not re.fullmatch(r"[1-9][0-9]{0,6}", value):
        raise ApiError(
            "Pagination values must be positive decimal integers.",
            "invalid_pagination"
        )

    number = int(value)

    if number > maximum:
        raise ApiError(
            "Invalid pagination range.",
            "invalid_pagination"
        )

    return number


def get_progress_parameters(args):
    """Validate progress filters and construct UTC calendar boundaries."""

    allowed = {
        "mode", "difficulty", "from", "to", "page", "per_page"
    }

    if set(args) - allowed:
        raise ApiError(
            "Unknown query parameter.",
            "invalid_query"
        )

    for key in args:
        if len(args.getlist(key)) != 1:
            raise ApiError(
                "Duplicate query parameter.",
                "invalid_query"
            )

    mode = args.get("mode")
    difficulty = args.get("difficulty")

    if mode is not None and mode not in ("practice", "ranked"):
        raise ApiError("Invalid mode.", "invalid_mode")

    if difficulty is not None and difficulty not in (
        "beginner", "intermediate", "advanced"
    ):
        raise ApiError("Invalid difficulty.", "invalid_difficulty")

    start_date = (
        parse_calendar_date(args["from"]) if "from" in args else None
    )
    end_date = (
        parse_calendar_date(args["to"]) if "to" in args else None
    )

    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise ApiError(
                "The from date must not follow the to date.",
                "invalid_date_range"
            )

    # An inclusive final microsecond avoids next-day overflow at date.max.
    return {
        "mode": mode,
        "difficulty": difficulty,
        "from_at": (
            datetime.combine(start_date, time.min, timezone.utc)
            if start_date is not None else None
        ),
        "to_at": (
            datetime.combine(end_date, time.max, timezone.utc)
            if end_date is not None else None
        ),
        "page": parse_pagination_value(args.get("page", "1"), 1000000),
        "per_page": parse_pagination_value(args.get("per_page", "20"), 100)
    }
