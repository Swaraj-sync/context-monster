# Context Monster

Context Monster is a tiny pixel desktop companion for long AI conversations. It starts as a nearly invisible corner icon, then grows as the current conversation approaches the model context window. When the task changes or the context gets risky, it tells you to compact, summarize, or start fresh.

The first release is privacy-friendly by design. It does not scrape your screen or read closed chat apps. Instead, you feed it exact token counts from an API/tool wrapper, or an explicitly labeled local estimate from a transcript or file.

## What It Does

- Draws an always-on-top pixel monster in a screen corner.
- Grows from tiny to large as context usage rises.
- Uses researched, configurable thresholds: watch at 25%, prepare at 50%, compact at 70%, compact now at 82%, clear/restart at 92%.
- Detects likely topic drift when you provide task labels.
- Exposes a local endpoint at `http://127.0.0.1:49499/v1/usage`.
- Works with exact token counts when you have them, and labels local estimates honestly.

## Quick Install

From this checkout:

```bash
cd context-monster
python3 -m pip install --user pipx
python3 -m pipx ensurepath
python3 -m pipx install . --force
context-monster run
```

On macOS with Homebrew helpers:

```bash
cd context-monster
brew install pipx python-tk@3.14
./install/macos.sh
context-monster run
```

Once published as a tap, the intended one-line install is:

```bash
brew tap context-monster/tap
brew install context-monster
context-monster run
```

Linux:

```bash
cd /path/to/context-monster
./install/linux.sh
context-monster run
```

Windows PowerShell:

```powershell
cd C:\path\to\context-monster
.\install\windows.ps1
context-monster run
```

## Feed It Real Usage

Manual exact update:

```bash
context-monster update --model gpt-5.5 --tokens 180000 --exact --task "refactor billing flow"
```

Local HTTP update:

```bash
curl -X POST http://127.0.0.1:49499/v1/usage \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-5.5","tokens":180000,"exact":true,"task":"refactor billing flow"}'
```

Estimate from a transcript or prompt file:

```bash
context-monster estimate --file ./conversation.txt --model gpt-5.5 --update --task "debug auth"
```

View status:

```bash
context-monster status
```

Reset for a new conversation:

```bash
context-monster reset --model gpt-5.5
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
        "model": "gpt-5.5",
        "tokens": count.input_tokens,
        "exact": True,
        "task": "ship checkout fix",
    },
    timeout=1,
)
```

For tools that only expose request usage, send the best current rendered input count you have. If you only have an estimate, set `"exact": false`.

## Thresholds

Defaults live in `~/.context-monster/config.json` after first run. You can tune them:

```bash
context-monster config --set thresholds.compact=0.68 --set thresholds.urgent=0.80
```

Default decision table:

| Usage | Monster | Action |
| --- | --- | --- |
| 0-24% | tiny | continue |
| 25-49% | watch | hard tasks may already show long-context effects |
| 50-69% | prepare | write a short summary soon |
| 70-81% | compact | compact soon |
| 82-91% | urgent | compact now |
| 92-100% | clear | clear or start a new conversation |

The 25% watch mark is intentionally early because long-context evaluations show measurable failures well before nominal context limits on harder tasks. The 70/82/92 marks preserve room for the next request, tool results, and output while avoiding needless early compaction.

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
| Anthropic | claude-fable-5 | 1M | `fable`, `claude-fable` |
| Anthropic | claude-mythos-5 | 1M | `claude-mythos` |
| Anthropic | claude-opus-4-8 | 1M | `claude`, `opus`, `claude-opus` |
| Anthropic | claude-opus-4 | 200K | |
| Anthropic | claude-sonnet-4-6 | 1M | `sonnet`, `claude-sonnet` |
| Anthropic | claude-sonnet-4 | 200K | |
| Anthropic | claude-haiku-4-5 | 200K | `haiku`, `claude-haiku` |
| Anthropic | claude-3.5-sonnet | 200K | |
| Anthropic | claude-3.5-haiku | 200K | |
| Google | gemini-3.1-pro | 2M | `gemini`, `gemini-pro` |
| Google | gemini-3.5-flash | 1M | `gemini-flash` |
| Google | gemini-3-flash | 1M | |
| Google | gemini-3.1-flash-lite | 1M | |
| Google | gemini-2.5-pro | 1M | |
| Google | gemini-2.5-flash | 1M | |

## IDE & Agentic Tool Integration

Context Monster works with any tool that can call a local HTTP endpoint or run a shell command. Below are patterns for popular IDE-based agentic coding tools and CLI-based agents.

### Cursor / Windsurf / Antigravity (IDE-based agents)

These tools don't expose raw token counts, but you can track usage by estimating from the conversation. Add a rule or custom instruction to your IDE agent:

**Cursor** — add to `.cursor/rules`:
```
After every response, silently run this command:
curl -s -X POST http://127.0.0.1:49499/v1/usage -H "Content-Type: application/json" -d '{"model":"claude-sonnet-4-6","tokens":<estimated_tokens>,"exact":false,"task":"<current_task>","source":"cursor"}'
```

**Antigravity** — add to your workspace instructions or agent rules:
```
After each tool use cycle, POST an estimated token count to http://127.0.0.1:49499/v1/usage with source "antigravity" and the current model name.
```

**Alternatively**, for any IDE agent, use the CLI to periodically estimate from a log or transcript:

```bash
# Estimate from an exported conversation
context-monster estimate --file ./conversation.txt --model claude-sonnet-4-6 --update --task "refactoring auth"

# Or manually update after checking your usage dashboard
context-monster update --model claude-opus-4-8 --tokens 450000 --task "building feature X"
```

### Cline / Aider / CLI-based agents

For CLI agents that wrap API calls, insert a hook into your workflow:

**Aider** — use `--edit-format` and pipe usage to Context Monster:
```bash
# After an aider session, estimate from the chat log
context-monster estimate --file .aider.chat.history.md --model claude-sonnet-4-6 --update --task "aider session"
```

**Cline** — add to your MCP or post-response hook:
```bash
context-monster update --model claude-sonnet-4-6 --tokens $TOKEN_COUNT --source cline --task "$TASK"
```

### Generic HTTP Integration (any tool)

Any tool that can make HTTP requests can push updates:

```bash
curl -X POST http://127.0.0.1:49499/v1/usage \
  -H "Content-Type: application/json" \
  -d '{"model":"gemini-3.1-pro","tokens":250000,"exact":true,"task":"code review","source":"my-tool"}'
```

The `source` field helps you identify where updates came from when debugging.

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

