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

Built-in presets are in `context_monster/models.json` and include current OpenAI, Anthropic, and Gemini context windows verified on 2026-06-14. You can override any run with `--limit` if your deployment has a different window.

```bash
context-monster models
context-monster update --tokens 90000 --limit 131072 --model custom-128k --exact
```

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
