from __future__ import annotations

import json
import os
import tempfile
from importlib import resources
from pathlib import Path
from typing import Any


APP_HOME = Path(os.environ.get("CONTEXT_MONSTER_HOME", Path.home() / ".context-monster"))
CONFIG_PATH = APP_HOME / "config.json"
STATE_PATH = APP_HOME / "state.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "model": "gpt-5.5",
    "port": 49499,
    "corner": "top-right",
    "position": None,
    "min_size": 22,
    "max_size": 188,
    "apps": {},
    "thresholds": {
        "watch": 0.25,
        "prepare": 0.50,
        "compact": 0.70,
        "urgent": 0.82,
        "clear": 0.92,
        "topic_drift_similarity": 0.18,
        "topic_drift_min_usage": 0.25
    }
}


def ensure_home() -> Path:
    global APP_HOME, CONFIG_PATH, STATE_PATH
    try:
        APP_HOME.mkdir(parents=True, exist_ok=True)
    except OSError:
        APP_HOME = Path(tempfile.gettempdir()) / "context-monster"
        CONFIG_PATH = APP_HOME / "config.json"
        STATE_PATH = APP_HOME / "state.json"
        APP_HOME.mkdir(parents=True, exist_ok=True)
    return APP_HOME


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    ensure_home()
    fallback_path = APP_HOME / path.name
    if not path.exists() and fallback_path.exists():
        path = fallback_path
    if not path.exists():
        return dict(default)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data: dict[str, Any]) -> None:
    ensure_home()
    if not path.parent.exists():
        path = APP_HOME / path.name
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
    tmp_path.replace(path)


def load_config() -> dict[str, Any]:
    ensure_home()
    loaded = read_json(CONFIG_PATH, {})
    return deep_merge(DEFAULT_CONFIG, loaded)


def save_config(config: dict[str, Any]) -> None:
    write_json(CONFIG_PATH, config)


def load_models() -> dict[str, Any]:
    with resources.files("context_monster").joinpath("models.json").open(
        "r", encoding="utf-8"
    ) as handle:
        return json.load(handle)


def resolve_model(model_name: str | None) -> dict[str, Any]:
    data = load_models()
    model_name = model_name or DEFAULT_CONFIG["model"]
    model_key = data.get("aliases", {}).get(model_name, model_name)
    models = data.get("models", {})
    model = models.get(model_key)
    if not model:
        model = models[DEFAULT_CONFIG["model"]]
        model_key = DEFAULT_CONFIG["model"]
    resolved = dict(model)
    resolved["id"] = model_key
    return resolved
