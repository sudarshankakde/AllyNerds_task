"""small helper funcs."""

from __future__ import annotations

import json
import re
from statistics import mean
from typing import Any

from db.models import DifficultyLevel


def parse_json_safely(raw_text: str) -> dict[str, Any]:
    """json parse."""

    cleaned = raw_text.strip()
    code_fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if code_fence_match:
        cleaned = code_fence_match.group(1)

    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]

    return json.loads(cleaned)


def adjust_difficulty(current: DifficultyLevel, score: float) -> DifficultyLevel:
    """move diff up/down from score."""

    if score >= 8.0:
        if current == DifficultyLevel.EASY:
            return DifficultyLevel.MEDIUM
        if current == DifficultyLevel.MEDIUM:
            return DifficultyLevel.HARD
    if score <= 4.0:
        if current == DifficultyLevel.HARD:
            return DifficultyLevel.MEDIUM
        if current == DifficultyLevel.MEDIUM:
            return DifficultyLevel.EASY
    return current


def summarize_history(questions: list[str], scores: list[float]) -> str:
    """tiny summary text from history."""

    if not questions:
        return "No previous questions yet."

    avg = mean(scores) if scores else 0.0
    recent_questions = questions[-3:]
    return (
        f"Total questions asked: {len(questions)}. "
        f"Average score so far: {avg:.2f}/10. "
        f"Recent topics/questions: {' | '.join(recent_questions)}"
    )
