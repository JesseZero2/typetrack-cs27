
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Historical Database Seeder
# Date: December 8, 2026

import json

from collections import Counter

from extensions import db

from models import (
    User,
    Classroom,
    ClassMembership,
    PracticeText,
    TypingAttempt,
    PipelineRun
)

from scripts.seed import (
    TOPICS,
    PASSAGE_TEMPLATES,
    BENCHMARK_KEYS
)

from services.attempt_service import build_target
from services.scoring import calculate_scores

from services.historical_fixtures import (
    SEED_VERSION,
    build_fixture_plan,
    build_typing_events
)

from pipeline.clean import replay_events
from pipeline.validate import as_utc
from pipeline.run import run_submission


STAGE_NAMES = (
    "acquire",
    "validate",
    "clean",
    "process",
    "store",
    "serve"
)


class HistoricalSeedError(Exception):
    """A historical seed consistency failure."""


def require(condition, message):
    """Stop seeding when a consistency check fails."""

    if not condition:
        raise HistoricalSeedError(message)


def resolve_demo_user(email, role):
    """Retrieve only an active fictional account."""

    user = db.session.scalar(
        db.select(User).where(
            User.email == email
        )
    )

    require(
        user is not None,
        f"Missing fictional account: {email}"
    )

    require(
        user.is_demo
        and user.is_active
        and user.role == role,
        f"Conflicting fictional account: {email}"
    )

    return user


def resolve_classroom(number, student_id):
    """Resolve a seeded classroom using stable names."""

    instructor = resolve_demo_user(
        f"seed.instructor{number:02d}@example.com",
        "instructor"
    )

    classroom = db.session.execute(
        db.select(Classroom).where(
            Classroom.instructor_id == instructor.id,
            Classroom.class_name
            == f"Typing Class {number:02d}",
            Classroom.section
            == f"DEMO-{number:02d}"
        )
    ).scalar_one_or_none()

    require(
        classroom is not None,
        f"Missing fictional classroom: {number:02d}"
    )

    membership = db.session.scalar(
        db.select(ClassMembership).where(
            ClassMembership.class_id == classroom.id,
            ClassMembership.student_id == student_id
        )
    )

    require(
        membership is not None,
        "Missing required fictional class membership."
    )

    return classroom


def resolve_passage(fixture):
    """Resolve and validate an original seeded passage."""

    number = fixture["passage_number"]
    difficulty = fixture["difficulty"]

    instructor = resolve_demo_user(
        f"seed.instructor{number:02d}@example.com",
        "instructor"
    )

    passage = db.session.execute(
        db.select(PracticeText).where(
            PracticeText.created_by == instructor.id,
            PracticeText.title
            == f"{difficulty.title()} Passage {number:02d}",
            PracticeText.source == "seed"
        )
    ).scalar_one_or_none()

    require(
        passage is not None,
        "Missing required seeded passage."
    )

    expected_content = PASSAGE_TEMPLATES[
        difficulty
    ].format(
        topic=TOPICS[number - 1]
    )

    require(
        passage.is_active
        and passage.difficulty == difficulty
        and passage.content == expected_content,
        "Seeded passage content or status conflicts."
    )

    if fixture["mode"] == "ranked":

        require(
            passage.benchmark_key
            == BENCHMARK_KEYS[difficulty]
            and passage.benchmark_revision == 1,
            "Ranked benchmark configuration conflicts."
        )

        active_benchmarks = db.session.scalars(
            db.select(PracticeText.id).where(
                PracticeText.difficulty == difficulty,
                PracticeText.is_active.is_(True),
                PracticeText.benchmark_key.is_not(None)
            )
        ).all()

        require(
            active_benchmarks == [passage.id],
            "Expected one active ranked benchmark."
        )

    return passage


def prepare_fixtures():
    """Resolve and validate all fixtures before writing."""

    prepared = []

    for fixture in build_fixture_plan():

        student = resolve_demo_user(
            fixture["student_email"],
            "student"
        )

        classroom = resolve_classroom(
            fixture["class_number"],
            student.id
        )

        passage = resolve_passage(fixture)

        target = build_target(passage.content)

        events = build_typing_events(
            fixture,
            target
        )

        elapsed_ms = (
            fixture["duration_seconds"] * 1000
        )

        replayed = replay_events(
            target,
            events,
            elapsed_ms
        )

        scores = calculate_scores(
            replayed["total_keystrokes"],
            replayed["correct_keystrokes"],
            replayed["correct_final_chars"],
            elapsed_ms
        )

        require(
            len(replayed["errors"]) >= 2,
            f"Insufficient errors: {fixture['fixture_key']}"
        )

        ranked = fixture["mode"] == "ranked"

        prepared.append({
            "fixture": fixture,
            "student_id": student.id,
            "class_id": classroom.id,
            "text_id": passage.id,
            "target": target,
            "events": events,
            "benchmark_key": (
                passage.benchmark_key
                if ranked else None
            ),
            "benchmark_revision": (
                passage.benchmark_revision
                if ranked else None
            ),
            "replayed": replayed,
            "scores": scores,
            "rank_eligible": (
                ranked and scores["accuracy"] >= 90
            )
        })

    require(
        len(prepared) == 120,
        "Unexpected historical fixture count."
    )

    return prepared


def find_existing_attempt(item):
    """Find a historical attempt using its stable identity."""

    fixture = item["fixture"]

    matches = db.session.scalars(
        db.select(TypingAttempt).where(
            TypingAttempt.student_id
            == item["student_id"],
            TypingAttempt.started_at
            == fixture["started_at"]
        )
    ).all()

    require(
        len(matches) <= 1,
        f"Duplicate fixture identity: {fixture['fixture_key']}"
    )

    return matches[0] if matches else None


def verify_existing_attempt(attempt, item):
    """Verify a persisted fixture without modifying it."""

    fixture = item["fixture"]
    key = fixture["fixture_key"]

    require(
        attempt.is_demo,
        f"Non-demo attempt conflicts with {key}"
    )

    require(
        attempt.class_id == item["class_id"]
        and attempt.text_id == item["text_id"]
        and attempt.mode == fixture["mode"]
        and attempt.duration_seconds
        == fixture["duration_seconds"]
        and attempt.difficulty_snapshot
        == fixture["difficulty"]
        and attempt.target_text_snapshot == item["target"]
        and attempt.benchmark_key_snapshot
        == item["benchmark_key"]
        and attempt.benchmark_revision_snapshot
        == item["benchmark_revision"]
        and attempt.scoring_version == "v1"
        and as_utc(attempt.deadline_at)
        == fixture["deadline_at"],
        f"Historical snapshot conflict: {key}"
    )

    require(
        attempt.status == "completed",
        f"Incomplete fixture requires review: {key}"
    )

    require(
        attempt.completed_at is not None
        and as_utc(attempt.completed_at)
        == fixture["deadline_at"]
        and attempt.elapsed_ms
        == fixture["duration_seconds"] * 1000,
        f"Historical timing conflict: {key}"
    )

    try:
        stored_events = json.loads(attempt.event_json)

    except (TypeError, ValueError) as error:
        raise HistoricalSeedError(
            f"Invalid stored events: {key}"
        ) from error

    if isinstance(stored_events, dict):
        stored_events = stored_events.get("events")

    require(
        stored_events == item["events"],
        f"Stored events do not match fixture: {key}"
    )

    replayed = item["replayed"]

    for field in (
        "total_keystrokes",
        "correct_keystrokes",
        "incorrect_chars",
        "correct_final_chars"
    ):

        require(
            getattr(attempt, field) == replayed[field],
            f"Stored character count conflict: {key}"
        )

    require(
        attempt.wpm == item["scores"]["wpm"]
        and attempt.accuracy
        == item["scores"]["accuracy"]
        and attempt.rank_eligible
        == item["rank_eligible"],
        f"Stored score conflict: {key}"
    )

    errors = attempt.errors

    require(
        len(errors) == len(replayed["errors"])
        and sum(
            row.error_count for row in errors
        ) == replayed["incorrect_chars"],
        f"Stored character error conflict: {key}"
    )

    runs = db.session.scalars(
        db.select(PipelineRun).where(
            PipelineRun.attempt_id == attempt.id
        )
    ).all()

    require(
        len(runs) == 1,
        f"Expected one execution for fixture: {key}"
    )

    run = runs[0]

    require(
        run.origin == "seed"
        and run.status == "done"
        and run.actor_id == item["student_id"]
        and run.finished_at is not None,
        f"Pipeline execution conflict: {key}"
    )

    logs = run.stage_logs

    require(
        tuple(log.stage for log in logs)
        == STAGE_NAMES,
        f"Missing or unordered pipeline stages: {key}"
    )

    for ordinal, log in enumerate(logs, start=1):

        require(
            log.ordinal == ordinal
            and log.status == "done"
            and log.records_in == 1
            and log.records_out == 1
            and log.error_count == 0
            and log.runtime_ms >= 0,
            f"Invalid pipeline stage evidence: {key}"
        )

    return {
        "attempt_id": attempt.id,
        "run_id": run.id,
        "grouped_errors": len(errors),
        "stage_logs": len(logs),
        "rank_eligible": attempt.rank_eligible
    }


def create_historical_attempt(item):
    """Create a validated demo attempt with fixture timing."""

    fixture = item["fixture"]

    attempt = TypingAttempt(
        student_id=item["student_id"],
        class_id=item["class_id"],
        text_id=item["text_id"],
        mode=fixture["mode"],
        status="started",
        target_text_snapshot=item["target"],
        difficulty_snapshot=fixture["difficulty"],
        benchmark_key_snapshot=item["benchmark_key"],
        benchmark_revision_snapshot=(
            item["benchmark_revision"]
        ),
        scoring_version="v1",
        duration_seconds=fixture["duration_seconds"],
        started_at=fixture["started_at"],
        deadline_at=fixture["deadline_at"],
        is_demo=True,
        rank_eligible=False
    )

    db.session.add(attempt)

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return attempt.id


def execute_historical_fixture(item):
    """Use the real six-stage pipeline for one fixture."""

    attempt_id = create_historical_attempt(item)

    student = db.session.get(
        User,
        item["student_id"]
    )

    run_submission(
        actor=student,
        attempt_id=attempt_id,
        load_data=lambda: {
            "events": item["events"]
        },
        received_at=item["fixture"]["deadline_at"],
        origin="seed"
    )

    attempt = db.session.get(
        TypingAttempt,
        attempt_id
    )

    return verify_existing_attempt(
        attempt,
        item
    )


def inspect_history():
    """Preflight all fixtures and detect existing conflicts."""

    items = prepare_fixtures()

    existing = []
    pending = []

    for item in items:

        attempt = find_existing_attempt(item)

        if attempt is None:
            pending.append(item)

        else:
            verified = verify_existing_attempt(
                attempt,
                item
            )

            existing.append(verified)

    return items, existing, pending


def seed_history():
    """Create only missing verified historical fixtures."""

    items, existing, pending = inspect_history()

    created = []

    for item in pending:

        # Recheck immediately before creating a new record.
        require(
            find_existing_attempt(item) is None,
            "Fixture identity changed during seeding."
        )

        result = execute_historical_fixture(item)

        created.append(result)

    return {
        "seed_version": SEED_VERSION,
        "planned": len(items),
        "created": len(created),
        "skipped": len(existing)
    }


def verify_history():
    """Verify historical records and actual pipeline logs."""

    items, existing, pending = inspect_history()

    require(
        not pending,
        f"Missing historical fixtures: {len(pending)}"
    )

    grouped_errors = sum(
        row["grouped_errors"]
        for row in existing
    )

    stage_logs = sum(
        row["stage_logs"]
        for row in existing
    )

    eligible = sum(
        row["rank_eligible"]
        for row in existing
    )

    modes = Counter(
        item["fixture"]["mode"]
        for item in items
    )

    levels = Counter(
        item["fixture"]["difficulty"]
        for item in items
    )

    seed_runs = db.session.scalars(
        db.select(PipelineRun.id).where(
            PipelineRun.origin == "seed"
        )
    ).all()

    expected_runs = {
        row["run_id"]
        for row in existing
    }

    require(
        len(existing) == 120,
        "Expected 120 completed historical attempts."
    )

    require(
        grouped_errors >= 240,
        "Insufficient historical character errors."
    )

    require(
        stage_logs == 720,
        "Expected 720 historical stage logs."
    )

    require(
        set(seed_runs) == expected_runs,
        "Unexpected or missing seed-origin runs."
    )

    require(
        eligible == 56,
        "Unexpected ranked eligibility distribution."
    )

    return {
        "seed_version": SEED_VERSION,
        "completed_attempts": len(existing),
        "grouped_errors": grouped_errors,
        "pipeline_runs": len(expected_runs),
        "stage_logs": stage_logs,
        "practice_attempts": modes["practice"],
        "ranked_attempts": modes["ranked"],
        "rank_eligible": eligible,
        "rank_ineligible": modes["ranked"] - eligible,
        "beginner": levels["beginner"],
        "intermediate": levels["intermediate"],
        "advanced": levels["advanced"]
    }
