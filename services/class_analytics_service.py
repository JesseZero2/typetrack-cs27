# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Authorized classroom analytics and report queries

from decimal import Decimal

from sqlalchemy import func, or_

from exceptions import ApiError
from extensions import db
from models import User, ClassMembership, PracticeText, TypingAttempt
from pipeline.process import ProcessStage
from services.authorization import (
    require_role, require_class_access, require_class_owner
)
from services.analytics_filters import parse_record_id
from services.attempt_service import utc_string


def authorize_class(user, class_id, *, owner=False):
    """Check role and safe ID bounds before resolving classroom access."""

    roles = ("instructor",) if owner else ("student", "instructor")
    require_role(user, *roles)
    identifier = parse_record_id(str(class_id))
    if owner:
        return require_class_owner(user, identifier)
    return require_class_access(user, identifier)


def completed_class_conditions(class_id, student_id=None, difficulty=None):
    """Use the same class boundary for history, statistics and CSV."""

    conditions = [
        TypingAttempt.class_id == class_id,
        TypingAttempt.status == "completed"
    ]
    if student_id is not None:
        conditions.append(TypingAttempt.student_id == student_id)
    if difficulty is not None:
        conditions.append(TypingAttempt.difficulty_snapshot == difficulty)
    return conditions


def active_benchmark(difficulty):
    """Refuse missing or ambiguous benchmark sets instead of mixing revisions."""

    benchmarks = db.session.scalars(
        db.select(PracticeText).where(
            PracticeText.difficulty == difficulty,
            PracticeText.is_active.is_(True),
            PracticeText.benchmark_key.is_not(None)
        ).limit(2)
    ).all()
    if not benchmarks:
        raise ApiError("Benchmark unavailable.", "benchmark_not_found", 404)
    if len(benchmarks) != 1:
        raise ApiError("Multiple active benchmarks require review.",
                       "benchmark_ambiguous", 409)
    return benchmarks[0]


def get_class_leaderboard(user, class_id, difficulty="beginner"):
    classroom = authorize_class(user, class_id)
    benchmark = active_benchmark(difficulty)
    scoring_version = ProcessStage().config["scoring_version"]
    ordering = (
        TypingAttempt.wpm.desc(), TypingAttempt.accuracy.desc(),
        TypingAttempt.completed_at, TypingAttempt.id
    )
    # Window selection is portable to SQLite and PostgreSQL.
    candidates = db.select(
        TypingAttempt.id,
        TypingAttempt.student_id,
        User.full_name,
        TypingAttempt.wpm,
        TypingAttempt.accuracy,
        TypingAttempt.completed_at,
        or_(User.is_demo, TypingAttempt.is_demo).label("is_demo"),
        func.row_number().over(
            partition_by=TypingAttempt.student_id, order_by=ordering
        ).label("student_position")
    ).join(User, User.id == TypingAttempt.student_id).where(
        *completed_class_conditions(classroom.id, difficulty=difficulty),
        User.role == "student",
        TypingAttempt.mode == "ranked",
        TypingAttempt.rank_eligible.is_(True),
        TypingAttempt.duration_seconds == 60,
        TypingAttempt.elapsed_ms == 60000,
        TypingAttempt.accuracy >= 90,
        TypingAttempt.benchmark_key_snapshot == benchmark.benchmark_key,
        TypingAttempt.benchmark_revision_snapshot == benchmark.benchmark_revision,
        TypingAttempt.scoring_version == scoring_version
    ).subquery()

    entries = db.session.execute(
        db.select(candidates).where(candidates.c.student_position == 1)
        .order_by(candidates.c.wpm.desc(), candidates.c.accuracy.desc(),
                  candidates.c.completed_at, candidates.c.id)
    ).all()
    return {
        "benchmark": {
            "benchmark_key": benchmark.benchmark_key,
            "benchmark_revision": benchmark.benchmark_revision,
            "difficulty": difficulty,
            "scoring_version": scoring_version,
            "duration_seconds": 60
        },
        "leaderboard": [
            {
                "rank": rank,
                "student_id": row.student_id,
                "full_name": row.full_name,
                "wpm": float(row.wpm),
                "accuracy": float(row.accuracy),
                "is_demo": bool(row.is_demo)
            }
            for rank, row in enumerate(entries, start=1)
        ]
    }


class PopulationStatistics:
    """Accumulate two metrics using Decimal Welford population variance."""

    def __init__(self):
        self.count = 0
        self.means = [Decimal(0), Decimal(0)]
        self.squared_deviations = [Decimal(0), Decimal(0)]

    def add(self, wpm, accuracy):
        self.count += 1
        for i, value in enumerate((wpm, accuracy)):
            value = Decimal(value)
            delta = value - self.means[i]
            self.means[i] += delta / self.count
            self.squared_deviations[i] += delta * (value - self.means[i])

    def mean(self, index):
        return float(self.means[index]) if self.count else None

    def variance(self, index):
        return (
            float(self.squared_deviations[index] / self.count)
            if self.count else None
        )


def get_class_statistics(user, class_id, difficulty=None):
    classroom = authorize_class(user, class_id, owner=True)
    roster = db.session.execute(
        db.select(User.id, User.full_name, User.is_demo)
        .join(ClassMembership, ClassMembership.student_id == User.id)
        .where(ClassMembership.class_id == classroom.id, User.role == "student")
        .order_by(User.id)
    ).all()
    students = {
        row.id: {
            "student_id": row.id, "full_name": row.full_name,
            "is_demo": row.is_demo, "statistics": PopulationStatistics()
        }
        for row in roster
    }
    total = PopulationStatistics()
    # Stream minimal columns. Historical contributors survive membership changes.
    records = db.session.execute(
        db.select(TypingAttempt.student_id, User.full_name, User.is_demo,
                  TypingAttempt.is_demo.label("attempt_demo"),
                  TypingAttempt.wpm, TypingAttempt.accuracy)
        .join(User, User.id == TypingAttempt.student_id)
        .where(*completed_class_conditions(classroom.id, difficulty=difficulty))
        .order_by(TypingAttempt.id)
        .execution_options(yield_per=500)
    )
    try:
        for row in records:
            student = students.setdefault(row.student_id, {
                "student_id": row.student_id, "full_name": row.full_name,
                "is_demo": row.is_demo, "statistics": PopulationStatistics()
            })
            student["is_demo"] = bool(student["is_demo"] or row.attempt_demo)
            student["statistics"].add(row.wpm, row.accuracy)
            total.add(row.wpm, row.accuracy)
    finally:
        records.close()

    return {
        "summary": {
            "student_count": len(roster),
            "attempt_count": total.count,
            "mean_wpm": total.mean(0),
            "mean_accuracy": total.mean(1),
            "wpm_variance": total.variance(0),
            "accuracy_variance": total.variance(1)
        },
        "students": [
            {
                "student_id": student["student_id"],
                "full_name": student["full_name"],
                "is_demo": student["is_demo"],
                "attempt_count": student["statistics"].count,
                "mean_wpm": student["statistics"].mean(0),
                "mean_accuracy": student["statistics"].mean(1)
            }
            for _, student in sorted(students.items())
        ]
    }


def class_attempt_statement(class_id, student_id=None, difficulty=None):
    """Project only public report fields; never load raw events or secrets."""

    return db.select(
        TypingAttempt.id, TypingAttempt.student_id, User.full_name,
        TypingAttempt.completed_at, TypingAttempt.mode,
        TypingAttempt.difficulty_snapshot.label("difficulty"),
        TypingAttempt.wpm, TypingAttempt.accuracy, TypingAttempt.rank_eligible,
        or_(User.is_demo, TypingAttempt.is_demo).label("is_demo"),
        TypingAttempt.benchmark_key_snapshot.label("benchmark_key"),
        TypingAttempt.benchmark_revision_snapshot.label("benchmark_revision"),
        TypingAttempt.scoring_version
    ).join(User, User.id == TypingAttempt.student_id).where(
        *completed_class_conditions(class_id, student_id, difficulty)
    ).order_by(TypingAttempt.completed_at.desc(), TypingAttempt.id.desc())


def serialize_class_attempt(row):
    return {
        "id": row.id, "student_id": row.student_id,
        "full_name": row.full_name, "completed_at": utc_string(row.completed_at),
        "mode": row.mode, "difficulty": row.difficulty,
        "wpm": float(row.wpm), "accuracy": float(row.accuracy),
        "rank_eligible": bool(row.rank_eligible), "is_demo": bool(row.is_demo),
        "benchmark_key": row.benchmark_key,
        "benchmark_revision": row.benchmark_revision,
        "scoring_version": row.scoring_version
    }


def get_class_attempts(user, class_id, student_id=None, difficulty=None,
                       page=1, per_page=20):
    classroom = authorize_class(user, class_id, owner=True)
    total = db.session.scalar(
        db.select(func.count(TypingAttempt.id)).where(
            *completed_class_conditions(classroom.id, student_id, difficulty)
        )
    )
    records = db.session.execute(
        class_attempt_statement(classroom.id, student_id, difficulty)
        .limit(per_page).offset((page - 1) * per_page)
    ).all()
    pages = (total + per_page - 1) // per_page
    return {
        "attempts": [serialize_class_attempt(row) for row in records],
        "pagination": {
            "page": page, "per_page": per_page, "total": total,
            "total_pages": pages, "has_next": page < pages,
            "has_prev": page > 1
        }
    }


def get_report_rows(user, class_id, student_id=None, difficulty=None):
    classroom = authorize_class(user, class_id, owner=True)
    return db.session.execute(
        class_attempt_statement(classroom.id, student_id, difficulty)
        .execution_options(yield_per=500)
    )
