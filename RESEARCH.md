# Research Notes

Last verified: 2026-06-14.

Context Monster uses conservative defaults because the nominal context window is not the same thing as the context that remains easy for a model to use. The app should be treated as a decision aid, not a universal scientific law.

## What Already Exists

Searches for ChatGPT token counters, Claude token counters, context-window meters, and "context monster" found adjacent tools and articles, but no exact public match for this concept: a small always-on-top pixel desktop creature that grows as LLM context pressure rises.

Adjacent prior art:

- Provider-native token-counting and compaction APIs.
- Browser or web UI token counters.
- Chat limit articles that recommend summarizing and restarting long conversations.

This project deliberately avoids scraping closed chat UIs. It accepts exact usage from tools that can report it, and marks fallback estimates as estimates.

## Evidence Used

### Lost in the Middle

Paper: "Lost in the Middle: How Language Models Use Long Contexts" by Liu et al.

Source: https://arxiv.org/abs/2307.03172

Finding used: Performance is often strongest when relevant information appears near the beginning or end of the context, and can degrade when relevant information is in the middle. This supports warning before the hard limit, because context organization and position matter, not only total token count.

### RULER

Paper: "RULER: What's the Real Context Size of Your Long-Context Language Models?" by Hsieh et al.

Source: https://arxiv.org/abs/2404.06654

Finding used: RULER evaluated 17 long-context models across 13 tasks. The paper reports that almost all models show large drops as context length increases, and only about half maintain satisfactory performance at 32K despite claimed context sizes of 32K or greater. This supports a staged warning system rather than waiting for the model's formal window.

### NoLiMa

Paper: "NoLiMa: Long-Context Evaluation Beyond Literal Matching" by Modarressi et al.

Source: https://arxiv.org/abs/2502.05167

Finding used: On a harder retrieval setting with minimal lexical overlap, 12 models claiming at least 128K context were strong under 1K tokens, but at 32K tokens 10 models dropped below 50% of their short-context baselines. GPT-4o was reported as dropping from 99.3% to 69.7%. Since 32K is 25% of a 128K window, Context Monster starts visibly watching at 25%.

### Context Length Alone

Paper: "Context Length Alone Hurts LLM Performance Despite Perfect Retrieval" by Du et al.

Source: https://arxiv.org/abs/2510.05381

Finding used: The paper reports 13.9% to 85% degradation as input length increases even when all relevant evidence can be retrieved. This supports separating context health from retrieval quality and avoiding a "full window means fine" assumption.

### LongBench

Paper: "LongBench: A Bilingual, Multitask Benchmark for Long Context Understanding" by Bai et al.

Source: https://arxiv.org/abs/2308.14508

Finding used: LongBench covers single-document QA, multi-document QA, summarization, few-shot learning, synthetic tasks, and code completion. The authors found commercial long-context models still struggled on longer contexts, and context compression helped weaker models but did not fully close the gap. This supports using compaction as a useful but lossy intervention.

### OpenAI Token Counting And Compaction

Sources:

- https://developers.openai.com/api/docs/guides/token-counting
- https://developers.openai.com/api/docs/guides/compaction

Findings used: OpenAI documents a token-counting API for accurate rendered input counts and a compaction flow for long-running workflows. The docs note that exact counting is better than local tokenizer or character estimates for files, images, tools, schemas, and model-specific behavior. Context Monster therefore treats provider-reported counts as exact and local estimates as lower-confidence.

### Model Context Windows

Sources:

- OpenAI model table: https://developers.openai.com/api/docs/models
- Anthropic model table: https://platform.claude.com/docs/en/about-claude/models/overview
- Gemini 3.1 Pro Preview: https://ai.google.dev/gemini-api/docs/models/gemini-3.1-pro-preview
- Gemini 3.5 Flash: https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash

Findings used: Built-in model presets use official provider context-window tables where available. Users can override the limit because enterprise deployments, compatibility layers, and hosted chat products may differ from public API limits.

## Default Thresholds

| Threshold | Value | Reason |
| --- | ---: | --- |
| watch | 25% | NoLiMa reports major degradation at 32K for many 128K+ models. That is 25% of a 128K window. |
| prepare | 50% | Mid-context position effects and attention dilution become more relevant as conversations grow. A summary prepared here is cheap insurance. |
| compact | 70% | Leaves about 30% of the window for new user input, tool outputs, and model output while avoiding premature lossy compaction. |
| urgent | 82% | Leaves less than one fifth of the window. The next tool-heavy turn can overflow or force hidden truncation. |
| clear/restart | 92% | The remaining room is too small for high-confidence continuation. If the task has changed, clear earlier. |

## Topic Drift Rule

If a caller provides task labels, Context Monster compares the previous task and current task with a small word-set Jaccard similarity. If similarity is below 0.18 and usage is already at least 25%, the monster switches to "start new thread".

This is intentionally simple and deterministic. It avoids sending task labels to another model just to decide whether a new chat is cleaner.

## Limits Of This Version

- Exact usage is only as good as the integration feeding the app.
- ChatGPT and Claude web apps do not expose a universal public context percentage to arbitrary desktop utilities.
- Local token estimates are deterministic, but not exact. Provider token-counting APIs are preferred for deterministic production behavior.
- Thresholds are defaults, not universal optima. Different models, tasks, and retrieval layouts can need earlier or later compaction.

