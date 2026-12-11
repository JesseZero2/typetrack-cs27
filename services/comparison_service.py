# TypeTrack CS-27 - Codex, for Jesse: evidence disclosure, never baseline execution.
import json
from pathlib import Path


def get_comparison_evidence():
    """Read repository evidence data; generated source is never imported."""
    path = Path(__file__).resolve().parents[1] / "docs" / "comparison.json"
    with path.open(encoding="utf-8") as evidence_file:
        return json.load(evidence_file)
