"""Per-application session tracking for Context Monster.

Auto-detects the frontmost macOS application and switches context
tracking to that app's session. Known agentic coding tools are
pre-configured with sensible default models.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from .config import APP_HOME, ensure_home, read_json, resolve_model, write_json
from .state import DEFAULT_STATE, now_iso


# ---------------------------------------------------------------------------
# Known agentic coding applications and their default models.
# Users can override via:  context-monster register --app <name> --model <id>
# ---------------------------------------------------------------------------
KNOWN_APPS: dict[str, dict[str, str]] = {
    # IDE-based agentic tools
    "Antigravity": {"model": "claude-opus-4-8"},
    "Cursor": {"model": "claude-sonnet-4-6"},
    "Windsurf": {"model": "claude-sonnet-4-6"},
    "Codex": {"model": "gpt-5.5"},
    "Code": {"model": "claude-sonnet-4-6"},        # VS Code
    "Xcode": {"model": "gpt-5.5"},
    "Trae": {"model": "claude-sonnet-4-6"},
    "Zed": {"model": "claude-sonnet-4-6"},
    "JetBrains Client": {"model": "claude-sonnet-4-6"},
    # Terminal emulators (where aider / CLI tools run)
    "Warp": {"model": "claude-sonnet-4-6"},
    "Terminal": {"model": "gpt-5.5"},
    "iTerm2": {"model": "claude-sonnet-4-6"},
    "Alacritty": {"model": "claude-sonnet-4-6"},
    "kitty": {"model": "claude-sonnet-4-6"},
    "Hyper": {"model": "claude-sonnet-4-6"},
}

# Process names that belong to Context Monster itself – never hide for these.
_SELF_NAMES = frozenset({
    "Python", "python3", "python3.14", "python3.13", "context-monster",
})


# ---------------------------------------------------------------------------
# Frontmost-app detection (macOS only via osascript)
# ---------------------------------------------------------------------------

def detect_frontmost_app() -> str | None:
    """Return the name of the frontmost macOS application, or *None*."""
    if sys.platform != "darwin":
        return None
    try:
        result = subprocess.run(
            [
                "osascript", "-e",
                'tell application "System Events" to get name of first '
                'application process whose frontmost is true',
            ],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            name = result.stdout.strip()
            return name if name else None
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Session manager
# ---------------------------------------------------------------------------

class SessionManager:
    """Manages per-application context-tracking sessions."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        ensure_home()
        self.sessions_dir = APP_HOME / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

        # Merge built-in known apps with user overrides from config
        self._apps: dict[str, dict[str, str]] = dict(KNOWN_APPS)
        for app_name, app_cfg in config.get("apps", {}).items():
            self._apps[app_name] = app_cfg

        self.active_app: str | None = None
        self._last_state: dict[str, Any] | None = None

    # ---- lookup helpers ---------------------------------------------------

    def is_tracked(self, app_name: str) -> bool:
        return app_name in self._apps

    def list_apps(self) -> dict[str, dict[str, str]]:
        return dict(self._apps)

    def get_session_path(self, app_name: str) -> Path:
        safe = app_name.replace("/", "_").replace(" ", "_").replace(".", "_")
        return self.sessions_dir / f"{safe}.json"

    # ---- state I/O --------------------------------------------------------

    def load_session(self, app_name: str) -> dict[str, Any]:
        path = self.get_session_path(app_name)
        app_cfg = self._apps.get(app_name, {})
        model = resolve_model(app_cfg.get("model"))

        state = read_json(path, dict(DEFAULT_STATE))
        merged = dict(DEFAULT_STATE)
        merged.update(state)
        merged["model"] = model["id"]
        merged["provider"] = model["provider"]
        merged["limit"] = state.get("limit") or model["context_window"]
        merged["app"] = app_name
        return merged

    def save_session(self, app_name: str, state: dict[str, Any]) -> None:
        write_json(self.get_session_path(app_name), state)

    def update_session(
        self,
        app_name: str,
        *,
        tokens: int | None = None,
        limit: int | None = None,
        model_name: str | None = None,
        source: str = "manual",
        exact: bool = False,
        task: str | None = None,
    ) -> dict[str, Any]:
        """Update a specific app's session and persist to disk."""
        previous = self.load_session(app_name)
        app_cfg = self._apps.get(app_name, {})
        model = resolve_model(
            model_name or app_cfg.get("model") or previous.get("model")
        )
        resolved_limit = limit or previous.get("limit") or model["context_window"]

        state = dict(previous)
        state.update(
            {
                "tokens": max(
                    0,
                    int(
                        tokens
                        if tokens is not None
                        else previous.get("tokens", 0)
                    ),
                ),
                "limit": max(1, int(resolved_limit)),
                "model": model["id"],
                "provider": model["provider"],
                "source": source,
                "exact": bool(exact),
                "app": app_name,
                "updated_at": now_iso(),
            }
        )
        if task is not None:
            state["task"] = task.strip()

        self.save_session(app_name, state)
        if app_name == self.active_app:
            self._last_state = state
        return state

    # ---- tick (called every ~2 s from the UI loop) -----------------------

    def tick(self) -> tuple[str | None, dict[str, Any] | None]:
        """Detect frontmost app and return *(app, state)* or *(None, None)*.

        - Tracked app detected → show monster with that app's state
        - Our own process detected → keep current (don't flicker)
        - Anything else → hide (returns None, None)
        """
        app = detect_frontmost_app()

        if app in _SELF_NAMES:
            return self.active_app, self._last_state

        if app and self.is_tracked(app):
            if app != self.active_app:
                self.active_app = app
            # Reload to pick up external updates (HTTP / CLI)
            self._last_state = self.load_session(app)
            return app, self._last_state

        # Not a tracked app → hide
        self.active_app = None
        self._last_state = None
        return None, None
