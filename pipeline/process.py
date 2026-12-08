
# TypeTrack - CS-27
# Developer: John Nicole Adolfo
# Member 2 - Pipeline Processing Stage
# Date: December 8, 2026

from decimal import Decimal

from extensions import db
from models import ClassMembership, PracticeText
from pipeline.base import PipelineStage
from pipeline.validate import ValidationError
from services.scoring import calculate_scores


class ProcessStage(PipelineStage):
    """Calculate official typing scores."""

    def __init__(self):
        super().__init__(
            "process",
            {"scoring_version": "v1"}
        )

    def run(self, context):
        attempt = context["attempt"]
        replay = context["replay"]
        elapsed_ms = context["elapsed_ms"]

        scores = calculate_scores(
            replay["total_keystrokes"],
            replay["correct_keystrokes"],
            replay["correct_final_chars"],
            elapsed_ms
        )

        # Protect the database's Numeric(10, 4) limit.
        if scores["wpm"] > Decimal("999999.9999"):
            raise ValidationError(
                "Calculated speed exceeds the supported range."
            )

        context["scores"] = scores

        context["rank_eligible"] = self.check_rank(
            attempt,
            scores,
            elapsed_ms
        )

        return context

    def check_rank(self, attempt, scores, elapsed_ms):
        """Check eligibility for a comparable ranked result."""

        if attempt.mode != "ranked":
            return False

        if (
            attempt.duration_seconds != 60
            or elapsed_ms != 60000
            or scores["accuracy"] < Decimal("90")
            or attempt.class_id is None
            or attempt.scoring_version
            != self.config["scoring_version"]
        ):
            return False

        membership = db.session.scalar(
            db.select(ClassMembership.id).where(
                ClassMembership.class_id
                == attempt.class_id,
                ClassMembership.student_id
                == attempt.student_id
            )
        )

        if membership is None:
            return False

        benchmark = db.session.scalar(
            db.select(PracticeText.id).where(
                PracticeText.is_active.is_(True),
                PracticeText.benchmark_key
                == attempt.benchmark_key_snapshot,
                PracticeText.benchmark_revision
                == attempt.benchmark_revision_snapshot,
                PracticeText.difficulty
                == attempt.difficulty_snapshot
            )
        )

        return benchmark is not None
