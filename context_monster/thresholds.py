from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from .config import DEFAULT_CONFIG


@dataclass(frozen=True)
class Risk:
    stage: str
    action: str
    message: str
    percent: float
    size: int
    color: str
    severity: int
    task_changed: bool = False


STAGE_COLORS = {
    "tiny": "#4bbf73",
    "watch": "#7ccf5b",
    "prepare": "#d0c846",
    "compact": "#e58b35",
    "urgent": "#de4a32",
    "clear": "#a83bff"
}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def usage_percent(tokens: int | float, limit: int | float) -> float:
    if limit <= 0:
        return 0.0
    return clamp(float(tokens) / float(limit))


def monster_size(percent: float, min_size: int = 22, max_size: int = 188) -> int:
    percent = clamp(percent)
    eased = percent * percent * (3 - 2 * percent)
    return int(round(min_size + (max_size - min_size) * eased))


def classify_usage(
    tokens: int | float,
    limit: int | float,
    thresholds: dict[str, Any] | None = None,
    min_size: int = 22,
    max_size: int = 188,
    task_changed: bool = False,
) -> Risk:
    thresholds = thresholds or DEFAULT_CONFIG["thresholds"]
    percent = usage_percent(tokens, limit)
    size = monster_size(percent, min_size=min_size, max_size=max_size)

    drift_usage = thresholds.get("topic_drift_min_usage", 0.25)
    if task_changed and percent >= drift_usage:
        return Risk(
            stage="clear",
            action="start_new_thread",
            message="New task detected. Start a fresh conversation.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["clear"],
            severity=5,
            task_changed=True,
        )

    if percent >= thresholds.get("clear", 0.92):
        return Risk(
            stage="clear",
            action="clear_or_restart",
            message="Clear or restart before the model loses important state.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["clear"],
            severity=5,
        )
    if percent >= thresholds.get("urgent", 0.82):
        return Risk(
            stage="urgent",
            action="compact_now",
            message="Compact now. There is little clean room left.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["urgent"],
            severity=4,
        )
    if percent >= thresholds.get("compact", 0.70):
        return Risk(
            stage="compact",
            action="compact_soon",
            message="Compact soon and keep the next request focused.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["compact"],
            severity=3,
        )
    if percent >= thresholds.get("prepare", 0.50):
        return Risk(
            stage="prepare",
            action="prepare_summary",
            message="Prepare a short summary before the task gets long.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["prepare"],
            severity=2,
        )
    if percent >= thresholds.get("watch", 0.25):
        return Risk(
            stage="watch",
            action="watch",
            message="Long-context effects can start showing up on hard tasks.",
            percent=percent,
            size=size,
            color=STAGE_COLORS["watch"],
            severity=1,
        )
    return Risk(
        stage="tiny",
        action="continue",
        message="Plenty of room.",
        percent=percent,
        size=size,
        color=STAGE_COLORS["tiny"],
        severity=0,
    )


_WORD_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)


def task_similarity(left: str, right: str) -> float:
    left_words = set(_WORD_RE.findall(left.lower()))
    right_words = set(_WORD_RE.findall(right.lower()))
    if not left_words or not right_words:
        return 1.0 if left.strip() == right.strip() else 0.0
    return len(left_words & right_words) / len(left_words | right_words)


def is_topic_drift(previous_task: str, current_task: str, threshold: float = 0.18) -> bool:
    if not previous_task or not current_task:
        return False
    return task_similarity(previous_task, current_task) < threshold


def format_tokens(value: int | float) -> str:
    value = int(math.ceil(float(value)))
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return str(value)

