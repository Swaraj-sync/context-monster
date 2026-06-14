# CLAUDE.md — Context Monster

> This file is for AI agents picking up this project. Read this before making changes.

## Project Overview

**Context Monster** is a pixel desktop companion that grows with LLM context usage. It floats as a transparent overlay on macOS, auto-detects which agentic coding tool is in the foreground (Cursor, Antigravity, Codex, VS Code, etc.), and tracks context usage per app. When token usage reaches research-backed thresholds, it warns the user to compact, summarize, or start a fresh conversation.

**Key design constraints:**
- **Zero external dependencies** — stdlib + tkinter only (no pip packages)
- **Privacy-first** — never reads screen content or scrapes apps; usage is pushed via CLI/HTTP or estimated from files
- **macOS-native** — uses `systemTransparent`, ObjC ctypes for fullscreen overlay, `osascript` for app detection
- **Per-app tracking** — each IDE/tool gets its own session state file

## Architecture

```
context_monster/
├── __init__.py         # Package version
├── app.py              # Tkinter overlay: window, canvas, draw loop, session integration
├── cli.py              # CLI entry point: run, serve, update, estimate, register, etc.
├── config.py           # Config loading/saving, model resolution, paths
├── models.json         # Built-in model presets (OpenAI, Anthropic, Google)
├── server.py           # Local HTTP endpoint (ThreadingHTTPServer)
├── sessions.py         # Per-app session manager, frontmost app detection, KNOWN_APPS
├── sprite.py           # Pixel monster sprite rendering (body, horns, eyes, teeth)
├── state.py            # Global state management (load/save/update/reset)
├── thresholds.py       # Risk classification, stage colors, usage formatting
└── token_estimator.py  # Local token estimation (no API calls)
```

### Data flow

1. **App detection** → `sessions.py:detect_frontmost_app()` uses `osascript` every ~2s to get the macOS frontmost process name
2. **Session lookup** → `SessionManager` matches the process name against `KNOWN_APPS` + user config `apps`
3. **State loading** → Per-app state from `~/.context-monster/sessions/<app>.json`
4. **Risk classification** → `thresholds.py:classify_usage()` maps token percentage to a stage (tiny → watch → prepare → compact → urgent → clear)
5. **Drawing** → `app.py` renders the sprite at a size proportional to usage, with a dark info panel on double-click
6. **External updates** → CLI (`context-monster update`) or HTTP (`POST /v1/usage`) push exact token counts into a session

### Key paths

| Path | Purpose |
|------|---------|
| `~/.context-monster/config.json` | User configuration (model, port, thresholds, custom app mappings) |
| `~/.context-monster/state.json` | Global state (legacy, used when no per-app session is active) |
| `~/.context-monster/sessions/` | Per-app session state files |

## Conventions

- **No external dependencies.** Do not add pip packages. Everything uses stdlib + tkinter.
- **Type hints everywhere.** All functions have `-> ReturnType` annotations.
- **`from __future__ import annotations`** at the top of every module.
- **Config is deep-merged** with `DEFAULT_CONFIG` so missing keys always have defaults.
- **State files use atomic writes** (write to `.tmp`, then `replace()`).
- **macOS-specific code** is gated behind `sys.platform == "darwin"` with silent fallbacks.

## How to Build & Test

```bash
# Install locally
python3 -m pipx install . --force

# Run tests
python3 -m unittest discover -s tests -v

# Run the monster
context-monster run

# Sample the thresholds
context-monster sample

# List all models
context-monster models

# Push a test update
curl -X POST http://127.0.0.1:49499/v1/usage \
  -H "Content-Type: application/json" \
  -d '{"app":"Antigravity","tokens":500000,"model":"claude-opus-4-8","exact":true}'

# Register a custom app
context-monster register --app "MyIDE" --model claude-sonnet-4-6

# List tracked apps
context-monster register --list
```

## Known Agentic Apps (auto-detected)

These macOS process names are tracked automatically with default models:

| Process Name | Default Model | Type |
|-------------|---------------|------|
| Antigravity | claude-opus-4-8 | IDE |
| Cursor | claude-sonnet-4-6 | IDE |
| Windsurf | claude-sonnet-4-6 | IDE |
| Codex | gpt-5.5 | IDE |
| Code (VS Code) | claude-sonnet-4-6 | IDE |
| Xcode | gpt-5.5 | IDE |
| Trae | claude-sonnet-4-6 | IDE |
| Zed | claude-sonnet-4-6 | IDE |
| Terminal | gpt-5.5 | Terminal |
| iTerm2 | claude-sonnet-4-6 | Terminal |
| Warp | claude-sonnet-4-6 | Terminal |

Users can override any mapping via `context-monster register --app <name> --model <model>` or by editing `~/.context-monster/config.json` → `apps`.

## Design Decisions

1. **Why osascript for app detection?** — Avoids PyObjC dependency. The ~300ms latency is acceptable for 2-second polling.
2. **Why ctypes for fullscreen overlay?** — Native NSWindow manipulation is needed to appear over fullscreen apps. ctypes talks directly to the ObjC runtime without extra packages.
3. **Why per-app session files?** — Simpler than a database, atomic writes prevent corruption, each app's state is independent.
4. **Why no auto model detection from IDEs?** — Reading another app's internal state is not possible without their cooperation. Pre-configured defaults with easy overrides is the pragmatic choice.
5. **Why hide on untracked apps?** — The monster is irrelevant when you're in Chrome or Finder. Hiding reduces visual clutter.
6. **Thresholds** — Based on published research showing long-context degradation starts around 25% and becomes severe past 82%. See `RESEARCH.md`.

## Future Scope

- [ ] **Menu bar mode** — macOS menu bar icon as an alternative to the floating monster
- [ ] **System tray (Windows/Linux)** — tray icon for non-macOS platforms
- [ ] **MCP server** — Expose Context Monster as an MCP tool so agents can query/update directly
- [ ] **Browser extension** — Track context in ChatGPT / Claude web interfaces
- [ ] **PyPI publishing** — `pip install context-monster` for easy distribution
- [ ] **Homebrew tap** — `brew install context-monster` one-liner
- [ ] **Sound alerts** — Optional audio chime at threshold crossings
- [ ] **Auto-compaction trigger** — Automatically send compaction commands to supported tools
- [ ] **Multi-monitor support** — Monster follows the active screen
- [ ] **Conversation history** — Track token usage over time, show trends
- [ ] **IDE plugins** — Native extensions for Cursor/VS Code that push exact token counts
- [ ] **Linux app detection** — Use `xdotool` or D-Bus for frontmost window detection
- [ ] **Windows app detection** — Use `win32gui` for foreground window detection
- [ ] **Token counting via API** — Optional integration with provider token-counting endpoints
- [ ] **Widget themes** — Let users choose monster color palettes
