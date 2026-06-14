from __future__ import annotations

import math
import re


_WORD_RE = re.compile(r"\b[\w'-]+\b", re.UNICODE)
_CJK_RE = re.compile(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]")
_CODE_CHARS = set("{}[]();=<>/\\|`~#$%^&*")


def estimate_text_tokens(text: str) -> int:
    """Return a deterministic local estimate when exact provider counts are unavailable."""
    if not text:
        return 0

    characters = len(text)
    words = len(_WORD_RE.findall(text))
    cjk_chars = len(_CJK_RE.findall(text))
    punctuation = sum(1 for char in text if char in _CODE_CHARS)
    punctuation_density = punctuation / max(1, characters)

    english_estimate = max(characters / 4.0, words / 0.75)
    cjk_estimate = cjk_chars * 1.15
    code_estimate = characters / 3.2 if punctuation_density > 0.12 else 0

    return int(math.ceil(max(english_estimate, cjk_estimate, code_estimate, 1)))


def estimate_file_tokens(path: str) -> int:
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return estimate_text_tokens(handle.read())

