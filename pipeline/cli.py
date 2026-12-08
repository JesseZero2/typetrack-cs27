
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Command-Line Interface
# Date: December 8, 2026

import argparse
import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

from exceptions import ApiError
from extensions import db

from models import (
    User,
    PracticeText,
    TypingAttempt,
    PipelineRun
)

from services.attempt_service import start_attempt
from services.time_format import format_duration
from pipeline.run import run_submission


ROOT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

DEFAULT_FIXTURE = "typing_demo.json"


def validate_fixture(data):
    """Validate the structure of a fictional input fixture."""

    required_fields = {
        "student_email",
        "benchmark_key",
        "duration_seconds",
        "events"
    }

    if (
        not isinstance(data, dict)
        or set(data) != required_fields
    ):
        raise ValueError("Invalid fixture fields.")

    email = data["student_email"]

    if (
        not isinstance(email, str)
        or not email.startswith("seed.student")
        or not email.endswith("@example.com")
    ):
        raise ValueError(
            "Fixture requires a fictional student."
        )

    if data["benchmark_key"] not in (
        "cs27-beginner",
        "cs27-intermediate",
        "cs27-advanced"
    ):
        raise ValueError("Invalid benchmark key.")

    duration = data["duration_seconds"]

    if (
        type(duration) is not int
        or duration not in (30, 60, 120)
    ):
        raise ValueError("Invalid fixture duration.")

    events = data["events"]

    if (
        not isinstance(events, list)
        or len(events) > 10000
    ):
        raise ValueError("Invalid fixture events.")

    return data


def read_fixture(path):
    """Read and validate a raw JSON input file."""

    path = Path(path)

    if path.stat().st_size > 1024 * 1024:
        raise ValueError("Fixture file is too large.")

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    return validate_fixture(data)


def select_fixture(files):
    """Allow the user to select an available fixture."""

    if not files:
        raise ValueError("No JSON fixtures available.")

    print("\nAvailable fictional fixtures:")

    for number, path in enumerate(files, start=1):
        print(f"{number}. {path.name}")

    choice = input("\nSelect fixture number: ").strip()

    try:
        index = int(choice) - 1

    except ValueError as error:
        raise ValueError(
            "Selection must be a number."
        ) from error

    if not 0 <= index < len(files):
        raise ValueError("Invalid fixture selection.")

    return files[index]


def execute_fixture(data):
    """Execute a fictional attempt using the shared pipeline."""

    validate_fixture(data)

    student = db.session.scalar(
        db.select(User).where(
            User.email == data["student_email"],
            User.role == "student",
            User.is_demo.is_(True),
            User.is_active.is_(True)
        )
    )

    if student is None:
        raise ValueError(
            "Fictional student account is unavailable."
        )

    passage = db.session.scalar(
        db.select(PracticeText).where(
            PracticeText.benchmark_key
            == data["benchmark_key"],
            PracticeText.is_active.is_(True),
            PracticeText.source == "seed"
        )
    )

    if passage is None:
        raise ValueError(
            "Active seeded benchmark is unavailable."
        )

    student_id = student.id
    duration = data["duration_seconds"]

    # Reuse the existing attempt initialization service.
    started = start_attempt(
        student,
        {
            "mode": "practice",
            "duration_seconds": duration,
            "difficulty": passage.difficulty,
            "text_id": passage.id
        }
    )

    attempt = db.session.get(
        TypingAttempt,
        started["id"]
    )

    # Fixture-only clock adjustment.
    # This is never exposed through HTTP requests.
    received_at = datetime.now(timezone.utc)

    attempt.started_at = received_at - timedelta(
        seconds=duration
    )

    attempt.deadline_at = received_at
    attempt.is_demo = True

    attempt_id = attempt.id

    db.session.commit()

    student = db.session.get(
        User,
        student_id
    )

    # Execute the same six-stage pipeline used by the web API.
    return run_submission(
        actor=student,
        attempt_id=attempt_id,
        load_data=lambda: {
            "events": data["events"]
        },
        received_at=received_at,
        origin="cli"
    )


def write_result(context, directory):
    """Write the processed result to a JSON file."""

    directory = Path(directory)

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    run_id = context["run_id"]

    output_path = (
        directory / f"pipeline_run_{run_id}.json"
    )

    payload = {
        "run_id": run_id,
        "origin": "cli",
        "is_demo": True,
        "result": context["result"]
    }

    with output_path.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            payload,
            file,
            indent=4,
            ensure_ascii=True
        )

        file.write("\n")

    return output_path


def display_execution(context, output_path):
    """Print actual database-backed execution evidence."""

    run = db.session.get(
        PipelineRun,
        context["run_id"]
    )

    print("\n=== PIPELINE EXECUTION ===")

    print(f"Run ID: {run.id}")
    print(f"Origin: {run.origin}")
    print(f"Status: {run.status}")

    print(
        f"\n{'Stage':<12}"
        f"{'Status':<10}"
        f"{'In':>5}"
        f"{'Out':>5}"
        f"{'Errors':>8}"
        f"{'Time':>10}"
    )

    print("-" * 50)

    for log in run.stage_logs:

        print(
            f"{log.stage:<12}"
            f"{log.status:<10}"
            f"{log.records_in:>5}"
            f"{log.records_out:>5}"
            f"{log.error_count:>8}"
            f"{log.runtime_ms:>7} ms"
        )

    result = context["result"]

    print("\n=== TYPING RESULT ===")

    print(f"Attempt ID: {result['id']}")
    print("Configured duration:", format_duration(result["duration_seconds"]))
    print(f"WPM: {result['wpm']:.2f}")
    print(f"Accuracy: {result['accuracy']:.2f}%")

    print(
        "Total keystrokes: "
        f"{result['total_keystrokes']}"
    )

    print(
        "Correct keystrokes: "
        f"{result['correct_keystrokes']}"
    )

    print(
        "Incorrect keystrokes: "
        f"{result['incorrect_chars']}"
    )

    print("\nCharacter errors:")

    for error in result["errors"]:
        print(
            f"{error['expected_char']!r} -> "
            f"{error['actual_char']!r}: "
            f"{error['error_count']}"
        )

    print(f"\nProcessed JSON: {output_path}")
    print("Pipeline execution completed.")


def ensure_local_database(app):
    """Prevent the demonstration from modifying a remote DB."""

    if app.config.get("APP_ENV") != "development":
        raise ValueError(
            "CLI demonstration requires development mode."
        )

    if db.engine.dialect.name != "sqlite":
        raise ValueError(
            "CLI demonstration requires local SQLite."
        )

    database = db.engine.url.database

    if not database or database == ":memory:":
        raise ValueError(
            "CLI requires a persistent local database."
        )

    database_path = Path(database).resolve()

    if not database_path.is_relative_to(ROOT_DIR):
        raise ValueError(
            "Database must be inside this project workspace."
        )


def main(argv=None):
    """Run the command-line pipeline demonstration."""

    parser = argparse.ArgumentParser(
        description="TypeTrack fictional pipeline runner"
    )

    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Select a fictional JSON fixture"
    )

    parser.add_argument(
        "--fixture",
        default=DEFAULT_FIXTURE,
        help="Filename inside data/raw"
    )

    args = parser.parse_args(argv)

    context = None

    try:
        files = sorted(RAW_DIR.glob("*.json"))

        if args.interactive:
            fixture_path = select_fixture(files)

        else:
            available = {
                path.name: path
                for path in files
            }

            if args.fixture not in available:
                raise ValueError(
                    "Requested fixture is unavailable."
                )

            fixture_path = available[args.fixture]

        data = read_fixture(fixture_path)

        # Import here to avoid a circular import
        # during Flask application initialization.
        from app import create_app

        app = create_app()

        print("TypeTrack CS-27 - Pipeline CLI")
        print("----------------------------------")
        print(f"Input fixture: {fixture_path.name}")

        with app.app_context():

            try:
                ensure_local_database(app)

                context = execute_fixture(data)

                output_path = write_result(
                    context,
                    PROCESSED_DIR
                )

                display_execution(
                    context,
                    output_path
                )

            finally:
                db.session.remove()
                db.engine.dispose()

    except (OSError, ValueError, ApiError) as error:
        print(
            "Pipeline CLI failed: "
            f"{type(error).__name__}"
        )

        if context is not None:
            print(
                "Result already saved in database. "
                f"Run ID: {context['run_id']}"
            )

        return 1

    except Exception as error:
        print(
            "Unexpected CLI failure: "
            f"{type(error).__name__}"
        )

        if context is not None:
            print(
                "Result already saved in database. "
                f"Run ID: {context['run_id']}"
            )

        return 1

    return 0
