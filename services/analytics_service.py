# TypeTrack - CS-27
# Student progress analytics service
# ELEC4 Python Case Study Project

from sqlalchemy import func

from extensions import db
from models import TypingAttempt
from services.authorization import require_role
from services.attempt_service import utc_string


def student_attempt_conditions(user, mode=None, difficulty=None,
                               from_at=None, to_at=None):
    """Share student ownership and completed-result filters with charts."""

    require_role(user, "student")

    conditions = [
        TypingAttempt.student_id == user.id,
        TypingAttempt.status == "completed"
    ]

    if mode is not None:
        conditions.append(TypingAttempt.mode == mode)

    if difficulty is not None:
        conditions.append(
            TypingAttempt.difficulty_snapshot == difficulty
        )

    if from_at is not None:
        conditions.append(TypingAttempt.completed_at >= from_at)

    if to_at is not None:
        conditions.append(TypingAttempt.completed_at <= to_at)

    return conditions


def get_student_progress(
    user,
    mode=None,
    difficulty=None,
    from_at=None,
    to_at=None,
    page=1,
    per_page=20
):
    """Read completed results for the active student, without side effects."""

    conditions = student_attempt_conditions(
        user, mode, difficulty, from_at, to_at
    )

    # Aggregate the full filtered set independently of the history page.
    total, best_wpm, average_accuracy = db.session.execute(
        db.select(
            func.count(TypingAttempt.id),
            func.max(TypingAttempt.wpm),
            func.avg(TypingAttempt.accuracy)
        ).where(*conditions)
    ).one()

    wpm_change = None

    if total >= 2:
        scores = db.select(TypingAttempt.wpm).where(*conditions)

        earliest = db.session.scalar(
            scores.order_by(
                TypingAttempt.completed_at,
                TypingAttempt.id
            ).limit(1)
        )

        latest = db.session.scalar(
            scores.order_by(
                TypingAttempt.completed_at.desc(),
                TypingAttempt.id.desc()
            ).limit(1)
        )

        wpm_change = float(latest - earliest)

    # Select only public history columns, avoiding event and passage payloads.
    history = db.session.execute(
        db.select(
            TypingAttempt.id,
            TypingAttempt.completed_at,
            TypingAttempt.mode,
            TypingAttempt.difficulty_snapshot,
            TypingAttempt.wpm,
            TypingAttempt.accuracy,
            TypingAttempt.rank_eligible,
            TypingAttempt.is_demo
        )
        .where(*conditions)
        .order_by(
            TypingAttempt.completed_at.desc(),
            TypingAttempt.id.desc()
        )
        .limit(per_page)
        .offset((page - 1) * per_page)
    ).all()

    total_pages = (total + per_page - 1) // per_page

    return {
        "summary": {
            "best_wpm": float(best_wpm) if best_wpm is not None else None,
            "average_accuracy": (
                float(average_accuracy)
                if average_accuracy is not None else None
            ),
            "total_attempts": total,
            "wpm_change": wpm_change
        },
        "history": [
            {
                "id": attempt.id,
                "completed_at": utc_string(attempt.completed_at),
                "mode": attempt.mode,
                "difficulty": attempt.difficulty_snapshot,
                "wpm": float(attempt.wpm),
                "accuracy": float(attempt.accuracy),
                "rank_eligible": attempt.rank_eligible,
                "is_demo": attempt.is_demo
            }
            for attempt in history
        ],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
    }
