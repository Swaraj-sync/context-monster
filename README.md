# Context Monster

Context Monster is a pixel desktop companion for long AI conversations. It floats as a transparent overlay on your screen, auto-detects which agentic coding tool is in the foreground, and tracks context usage per app. When token usage hits research-backed thresholds, it warns you to compact, summarize, or start fresh.

The monster starts as a tiny corner sprite and grows as context fills up. It hides automatically when you switch to a non-coding app.

## What It Does

- Draws a transparent, always-on-top pixel monster — no title bar, no background, just the sprite.
- Auto-detects your IDE: Cursor, Antigravity, Codex, VS Code, Windsurf, Xcode, and more.
- Tracks context **per app** — each tool gets its own session with the right model preset.
- Grows from tiny to large as context usage rises.
- Hides when you switch to non-coding apps (Chrome, Finder, etc.).
- Appears over **fullscreen apps** on macOS.
- Uses researched thresholds: watch at 25%, prepare at 50%, compact at 70%, urgent at 82%, clear at 92%.
- Double-click the monster to see a dark info panel with usage details.
- Exposes a local endpoint at `http://127.0.0.1:49499/v1/usage`.

## Quick Install

From this checkout:

```bash
cd context-monster
python3 -m pip install --user pipx
python3 -m pipx ensurepath
python3 -m pipx install . --force
context-monster run
```

On macOS with Homebrew:

```bash
cd context-monster
./install/macos.sh
context-monster run
```

Linux:

```bash
cd context-monster
./install/linux.sh
context-monster run
```

Windows PowerShell:

```powershell
cd context-monster
.\install\windows.ps1
context-monster run
```

## Per-App Tracking (Auto-Detection)

Context Monster automatically detects which coding tool is in the foreground and switches context tracking. No setup needed for common tools:

| App | Default Model | Type |
| --- | --- | --- |
| Antigravity | claude-opus-4-8 | IDE |
| Cursor | claude-sonnet-4-6 | IDE |
| Windsurf | claude-sonnet-4-6 | IDE |
| Codex | gpt-5.5 | IDE |
| VS Code | claude-sonnet-4-6 | IDE |
| Xcode | gpt-5.5 | IDE |
| Terminal / iTerm2 / Warp | varies | Terminal |

Override a model for any app:

```bash
context-monster register --app "Cursor" --model claude-opus-4-8
context-monster register --list        # see all tracked apps
context-monster register --remove "Cursor"  # remove custom override
```

When you switch to a non-coding app, the monster hides. When you switch back, it reappears with that app's context state.

## Feed It Real Usage

Manual exact update (targets the active app session):

```bash
context-monster update --tokens 180000 --exact --task "refactor billing flow"
```

Target a specific app:

```bash
context-monster update --tokens 180000 --exact --app "Antigravity" --task "refactor billing"
```

Local HTTP update:

```bash
curl -X POST http://127.0.0.1:49499/v1/usage \
  -H "Content-Type: application/json" \
  -d '{"app":"Antigravity","tokens":180000,"exact":true,"task":"refactor billing"}'
```

Estimate from a transcript or prompt file:

```bash
context-monster estimate --file ./conversation.txt --model claude-opus-4-8 --update --task "debug auth"
```

View status / reset:

```bash
context-monster status
context-monster reset --model claude-opus-4-8
```

## API Wrapper Pattern

For OpenAI API workflows, the most accurate pattern is to call the provider token-counting endpoint for the current rendered input, then post that number to Context Monster before the next turn.

```python
from openai import OpenAI
import requests

client = OpenAI()

count = client.responses.input_tokens.count(
    model="gpt-5.5",
    input=conversation_items,
)

requests.post(
    "http://127.0.0.1:49499/v1/usage",
    json={
        "app": "Codex",
        "model": "gpt-5.5",
        "tokens": count.input_tokens,
        "exact": True,
        "task": "ship checkout fix",
    },
    timeout=1,
)
```

## Thresholds

Defaults live in `~/.context-monster/config.json` after first run. You can tune them:

```bash
context-monster config --set thresholds.compact=0.68 --set thresholds.urgent=0.80
```

| Usage | Monster | Action |
| --- | --- | --- |
| 0-24% | tiny | continue |
| 25-49% | watch | hard tasks may already show long-context effects |
| 50-69% | prepare | write a short summary soon |
| 70-81% | compact | compact soon |
| 82-91% | urgent | compact now |
| 92-100% | clear | clear or start a new conversation |

The 25% watch mark is intentionally early because long-context evaluations show measurable failures well before nominal context limits on harder tasks.

## Model Presets

Built-in presets cover all current OpenAI, Anthropic, and Google Gemini models (verified 2026-06-15). You can use shorthand aliases for convenience.

```bash
context-monster models                  # list all presets
context-monster reset --model sonnet    # use alias
context-monster update --tokens 90000 --limit 131072 --model custom-128k --exact
```

| Provider | Model | Context Window | Alias |
| --- | --- | --- | --- |
| OpenAI | gpt-5.5 | 1M | `openai`, `gpt` |
| OpenAI | gpt-5.4 | 1M | |
| OpenAI | gpt-5.4-mini | 400K | |
| Anthropic | claude-fable-5 | 1M | `fable` |
| Anthropic | claude-mythos-5 | 1M | |
| Anthropic | claude-opus-4-8 | 1M | `claude`, `opus` |
| Anthropic | claude-sonnet-4-6 | 1M | `sonnet` |
| Anthropic | claude-haiku-4-5 | 200K | `haiku` |
| Google | gemini-3.1-pro | 2M | `gemini` |
| Google | gemini-3.5-flash | 1M | `gemini-flash` |
| Google | gemini-2.5-pro | 1M | |
| Google | gemini-2.5-flash | 1M | |

See `context-monster models` for the full list.

## Prior Art

I found adjacent token counters, provider-native token-counting and compaction APIs, and articles about hidden chat limits. I did not find a public, cross-platform pixel desktop monster that grows with LLM context usage. See `RESEARCH.md` for citations and the rationale behind the defaults.

## Development

```bash
cd context-monster
python3 -m unittest discover -s tests
python3 -m context_monster.cli sample
python3 -m context_monster.cli serve
```

The app uses only the Python standard library. Tkinter is the only desktop requirement; on Linux and Homebrew Python it is often a separate package.

See `CLAUDE.md` for architecture details, conventions, and future scope.
