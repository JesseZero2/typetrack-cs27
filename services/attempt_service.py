
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Typing Attempt Service
# Date: December 8, 2026

import re

from datetime import datetime, timedelta, timezone

from exceptions import ApiError
from extensions import db
from models import PracticeText, TypingAttempt
from services.authorization import (
    require_role,
    require_class_access
)


# ==========================================
# CONFIGURATION
# ==========================================

DIFFICULTIES = {
    "beginner",
    "intermediate",
    "advanced"
}

SENTENCE_LIMITS = {
    "beginner": 3,
    "intermediate": 5,
    "advanced": 8
}

RANKED_TARGET_LIMIT = 8000

# Developer: Codex; activity: retain the requested three-second preparation phase.
PREPARATION_SECONDS = 3


# ==========================================
# VALIDATE RECORD ID
# ==========================================

def validate_id(value):

    if type(value) is not int or not 1 <= value <= 2147483647:
        raise ApiError(
            "Invalid record ID.",
            "invalid_id"
        )

    return value


# ==========================================
# UTC TIMESTAMP
# ==========================================

def utc_string(value):
    """Convert a database timestamp to UTC ISO format."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).isoformat()


# ==========================================
# PRACTICE TARGET - NO REPETITION
# ==========================================

def build_practice_target(content, difficulty):
    """Select original sentences without repetition."""

    if not isinstance(content, str) or not content.strip():
        raise ApiError(
            "Typing passage is empty or invalid.",
            "invalid_passage"
        )

    sentence_limit = SENTENCE_LIMITS[difficulty]

    sentences = re.split(
        r"(?<=[.!?])\s+",
        content.strip()
    )

    sentences = [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]

    selected_sentences = sentences[:sentence_limit]

    return " ".join(selected_sentences)


# ==========================================
# RANKED TARGET
# ==========================================

def build_target(content, limit=RANKED_TARGET_LIMIT):
    """Preserve the standardized ranked benchmark."""

    if not isinstance(content, str) or not content.strip():
        raise ApiError(
            "Typing passage is empty or invalid.",
            "invalid_passage"
        )

    repetitions = limit // (len(content) + 1) + 1

    return " ".join([content] * repetitions)[:limit]


# ==========================================
# START TYPING ATTEMPT
# ==========================================

def start_attempt(user, data):
    """Start a validated typing assessment."""

    require_role(user, "student")

    required = {
        "mode",
        "duration_seconds",
        "difficulty"
    }

    allowed = required | {
        "text_id",
        "class_id"
    }

    if (
        not isinstance(data, dict)
        or not required.issubset(data)
        or set(data) - allowed
    ):
        raise ApiError(
            "Invalid attempt fields.",
            "invalid_fields"
        )

    mode = data["mode"]
    duration = data["duration_seconds"]
    difficulty = data["difficulty"]


    # ======================================
    # VALIDATE MODE
    # ======================================

    if mode not in ("practice", "ranked"):
        raise ApiError(
            "Invalid mode.",
            "invalid_mode"
        )


    # ======================================
    # VALIDATE DURATION
    # ======================================

    if type(duration) is not int or duration not in (30, 60, 120):
        raise ApiError(
            "Invalid duration.",
            "invalid_duration"
        )


    # ======================================
    # VALIDATE DIFFICULTY
    # ======================================

    if (
        not isinstance(difficulty, str)
        or difficulty not in DIFFICULTIES
    ):
        raise ApiError(
            "Invalid difficulty.",
            "invalid_difficulty"
        )


    # ======================================
    # VALIDATE CLASS AND PASSAGE
    # ======================================

    class_id = data.get("class_id")
    text_id = data.get("text_id")

    if class_id is not None:

        validate_id(class_id)

        require_class_access(
            user,
            class_id
        )

    if text_id is not None:

        validate_id(text_id)


    # ======================================
    # RANKED MODE
    # ======================================

    if mode == "ranked":

        if duration != 60 or class_id is None:
            raise ApiError(
                "Ranked mode requires a classroom and 60 seconds.",
                "invalid_ranked_settings"
            )

        passage = db.session.execute(
            db.select(PracticeText).where(
                PracticeText.difficulty == difficulty,
                PracticeText.is_active.is_(True),
                PracticeText.benchmark_key.is_not(None)
            )
        ).scalar_one_or_none()

        if passage is None:
            raise ApiError(
                "Benchmark unavailable.",
                "benchmark_not_found",
                404
            )

        if text_id is not None and text_id != passage.id:
            raise ApiError(
                "Incorrect ranked benchmark.",
                "invalid_benchmark"
            )


    # ======================================
    # PRACTICE MODE
    # ======================================

    else:

        if text_id is None:
            raise ApiError(
                "Practice text is required.",
                "text_required"
            )

        passage = db.session.get(
            PracticeText,
            text_id
        )

        if passage is None or not passage.is_active:
            raise ApiError(
                "Practice text not found.",
                "text_not_found",
                404
            )

        if passage.difficulty != difficulty:
            raise ApiError(
                "Passage difficulty does not match.",
                "invalid_difficulty"
            )


    # ======================================
    # GENERATE TARGET PASSAGE
    # ======================================

    if mode == "ranked":

        target = build_target(
            passage.content,
            limit=RANKED_TARGET_LIMIT
        )

    else:

        target = build_practice_target(
            passage.content,
            difficulty
        )


    # ======================================
    # SERVER-CONTROLLED PREPARATION COUNTDOWN
    # ======================================

    created_at = datetime.now(timezone.utc)

    starts_at = created_at + timedelta(
        seconds=PREPARATION_SECONDS
    )

    deadline = starts_at + timedelta(
        seconds=duration
    )


    # ======================================
    # CREATE TYPING ATTEMPT
    # ======================================

    attempt = TypingAttempt(

        student_id=user.id,

        class_id=class_id,

        text_id=passage.id,

        mode=mode,

        status="started",

        target_text_snapshot=target,

        difficulty_snapshot=difficulty,

        benchmark_key_snapshot=(
            passage.benchmark_key
            if mode == "ranked"
            else None
        ),

        benchmark_revision_snapshot=(
            passage.benchmark_revision
            if mode == "ranked"
            else None
        ),

        scoring_version="v1",

        duration_seconds=duration,

        started_at=starts_at,

        deadline_at=deadline,

        rank_eligible=False

    )


    # ======================================
    # SAVE ATTEMPT
    # ======================================

    db.session.add(attempt)

    db.session.commit()


    # ======================================
    # RETURN API RESPONSE
    # ======================================

    return {

        "id": attempt.id,

        "target_text": attempt.target_text_snapshot,

        "started_at": utc_string(
            attempt.started_at
        ),

        "deadline_at": utc_string(
            attempt.deadline_at
        ),

        "duration_seconds": attempt.duration_seconds,

        "mode": attempt.mode,

        "difficulty": attempt.difficulty_snapshot,

        "preparation_seconds": PREPARATION_SECONDS,

        "server_now": utc_string(
            datetime.now(timezone.utc)
        )

    }
