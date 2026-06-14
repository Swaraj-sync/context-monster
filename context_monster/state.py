from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .config import STATE_PATH, load_config, read_json, resolve_model, write_json
from .thresholds import is_topic_drift


DEFAULT_STATE: dict[str, Any] = {
    "tokens": 0,
    "limit": 1000000,
    "model": "gpt-5.5",
    "provider": "OpenAI",
    "source": "manual",
    "exact": False,
    "task": "",
    "previous_task": "",
    "task_changed": False,
    "updated_at": None
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_state() -> dict[str, Any]:
    state = read_json(STATE_PATH, DEFAULT_STATE)
    merged = dict(DEFAULT_STATE)
    merged.update(state)
    return merged


def reset_state(model_name: str | None = None) -> dict[str, Any]:
    config = load_config()
    model = resolve_model(model_name or config["model"])
    state = dict(DEFAULT_STATE)
    state.update(
        {
            "limit": model["context_window"],
            "model": model["id"],
            "provider": model["provider"],
            "updated_at": now_iso()
        }
    )
    write_json(STATE_PATH, state)
    return state


def update_state(
    *,
    tokens: int | None = None,
    limit: int | None = None,
    model_name: str | None = None,
    source: str = "manual",
    exact: bool = False,
    task: str | None = None,
) -> dict[str, Any]:
    previous = load_state()
    config = load_config()
    model = resolve_model(model_name or previous.get("model") or config["model"])
    resolved_limit = limit or model["context_window"]
    current_task = previous.get("task", "")
    previous_task = previous.get("previous_task", "")
    task_changed = False

    if task is not None:
        if current_task and task.strip() and task.strip() != current_task:
            previous_task = current_task
            threshold = config["thresholds"].get("topic_drift_similarity", 0.18)
            task_changed = is_topic_drift(current_task, task, threshold=threshold)
        current_task = task.strip()
    else:
        task_changed = bool(previous.get("task_changed", False))

    state = dict(previous)
    state.update(
        {
            "tokens": max(0, int(tokens if tokens is not None else previous.get("tokens", 0))),
            "limit": max(1, int(resolved_limit)),
            "model": model["id"],
            "provider": model["provider"],
            "source": source,
            "exact": bool(exact),
            "task": current_task,
            "previous_task": previous_task,
            "task_changed": task_changed,
            "updated_at": now_iso()
        }
    )
    write_json(STATE_PATH, state)
    return state

