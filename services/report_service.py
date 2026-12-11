# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Streaming CSV serialization with spreadsheet-safe text

import csv

from io import StringIO

from services.class_analytics_service import serialize_class_attempt


REPORT_COLUMNS = (
    "id", "student_id", "full_name", "completed_at", "mode", "difficulty",
    "wpm", "accuracy", "rank_eligible", "is_demo", "benchmark_key",
    "benchmark_revision", "scoring_version"
)


def spreadsheet_safe(value):
    """Preserve text while preventing formulas after leading whitespace/BOM."""

    if isinstance(value, str):
        candidate = value.lstrip("\ufeff \t\r\n\v\f")
        if candidate.startswith(("=", "+", "-", "@")) or value.startswith(
            ("\t", "\r", "\n")
        ):
            return "'" + value
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def iter_report_csv(records):
    """Yield the complete result in small chunks and release its DB cursor."""

    try:
        with StringIO(newline="") as output:
            writer = csv.writer(output)
            writer.writerow(REPORT_COLUMNS)
            yield output.getvalue()
            for row in records:
                output.seek(0)
                output.truncate(0)
                data = serialize_class_attempt(row)
                writer.writerow([spreadsheet_safe(data[key])
                                 for key in REPORT_COLUMNS])
                yield output.getvalue()
    finally:
        records.close()
