from __future__ import annotations

from typing import Any


PALETTES = {
    "tiny": {"body": "#4bbf73", "shade": "#267a4d", "horn": "#e8f1d4", "mouth": "#263238"},
    "watch": {"body": "#7ccf5b", "shade": "#3f8e3f", "horn": "#f0f4c3", "mouth": "#263238"},
    "prepare": {"body": "#d0c846", "shade": "#8f862f", "horn": "#fff3bf", "mouth": "#3d2d22"},
    "compact": {"body": "#e58b35", "shade": "#9a5026", "horn": "#ffe1a8", "mouth": "#4a261c"},
    "urgent": {"body": "#de4a32", "shade": "#8c251e", "horn": "#ffe1d2", "mouth": "#361313"},
    "clear": {"body": "#a83bff", "shade": "#6324a8", "horn": "#f4dcff", "mouth": "#251333"}
}


BODY = {
    (5, 3), (6, 3), (9, 3), (10, 3),
    (4, 4), (5, 4), (6, 4), (7, 4), (8, 4), (9, 4), (10, 4), (11, 4),
    (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5), (11, 5), (12, 5),
    (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (10, 6), (11, 6), (12, 6),
    (2, 7), (3, 7), (4, 7), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7), (11, 7), (12, 7), (13, 7),
    (2, 8), (3, 8), (4, 8), (5, 8), (6, 8), (7, 8), (8, 8), (9, 8), (10, 8), (11, 8), (12, 8), (13, 8),
    (3, 9), (4, 9), (5, 9), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9), (11, 9), (12, 9),
    (3, 10), (4, 10), (5, 10), (6, 10), (7, 10), (8, 10), (9, 10), (10, 10), (11, 10), (12, 10),
    (4, 11), (5, 11), (6, 11), (7, 11), (8, 11), (9, 11), (10, 11), (11, 11),
    (5, 12), (6, 12), (9, 12), (10, 12)
}

SHADE = {(10, 5), (11, 5), (12, 6), (11, 7), (12, 7), (13, 8), (10, 10), (11, 10)}
HORNS = {(4, 2), (5, 2), (10, 2), (11, 2), (3, 3), (12, 3)}
EYES = {(5, 6), (6, 6), (9, 6), (10, 6)}
PUPILS = {(6, 6), (9, 6)}
MOUTH = {(6, 9), (7, 9), (8, 9), (9, 9)}
TEETH = {(7, 9), (8, 9)}
ARMS = {(1, 8), (14, 8), (1, 9), (14, 9)}
FEET = {(4, 13), (5, 13), (10, 13), (11, 13)}


def draw_pixel_monster(canvas: Any, size: int, stage: str, frame: int = 0) -> None:
    palette = PALETTES.get(stage, PALETTES["tiny"])
    scale = max(1, size / 16)
    offset = max(4, int(scale))
    bob = 1 if frame % 2 and size > 60 else 0

    def rect(cell: tuple[int, int], color: str) -> None:
        x, y = cell
        x0 = round(offset + x * scale)
        y0 = round(offset + (y + bob) * scale)
        x1 = round(offset + (x + 1) * scale)
        y1 = round(offset + (y + 1 + bob) * scale)
        canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline=color)

    for cell in HORNS:
        rect(cell, palette["horn"])
    for cell in ARMS | FEET:
        rect(cell, palette["shade"])
    for cell in BODY:
        rect(cell, palette["shade"] if cell in SHADE else palette["body"])
    for cell in EYES:
        rect(cell, "#f9fff6")
    for cell in PUPILS:
        rect(cell, "#101820")
    for cell in MOUTH:
        rect(cell, palette["mouth"])
    if stage in {"compact", "urgent", "clear"}:
        for cell in TEETH:
            rect(cell, "#fffaf0")

