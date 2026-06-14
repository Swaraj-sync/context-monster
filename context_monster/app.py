from __future__ import annotations

import threading
import tkinter as tk
from typing import Any

from .config import load_config, save_config
from .server import make_server
from .sprite import draw_pixel_monster
from .state import load_state, reset_state
from .thresholds import classify_usage, format_tokens


TRANSPARENT = "#ff00ff"


class ContextMonsterApp:
    def __init__(self, start_server: bool = True, port: int | None = None) -> None:
        self.config = load_config()
        self.port = int(port or self.config["port"])
        self.state = load_state()
        if self.state.get("updated_at") is None:
            self.state = reset_state(self.config["model"])

        self.frame = 0
        self.panel_open = False
        self.drag_start: tuple[int, int] | None = None
        self.server = None
        self.server_thread = None

        if start_server:
            self.server = make_server(self.port, quiet=True)
            self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.server_thread.start()

        self.root = tk.Tk()
        self.root.title("Context Monster")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        try:
            self.root.attributes("-transparentcolor", TRANSPARENT)
        except tk.TclError:
            self.root.attributes("-alpha", 0.94)

        self.canvas = tk.Canvas(self.root, bg=TRANSPARENT, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<Double-Button-1>", self._toggle_panel)
        self.canvas.bind("<Button-3>", self._toggle_panel)
        self.canvas.bind("<Control-Button-1>", self._toggle_panel)
        self.root.bind("<Escape>", lambda _event: self.root.destroy())

        self._place_initial_window()
        self._tick()

    def _place_initial_window(self) -> None:
        position = self.config.get("position")
        if position:
            self.root.geometry(f"+{position['x']}+{position['y']}")
            return

        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        size = 54
        corner = self.config.get("corner", "top-right")
        x = 24 if "left" in corner else screen_w - size - 24
        y = 36 if "top" in corner else screen_h - size - 64
        self.root.geometry(f"+{x}+{y}")

    def _start_drag(self, event: Any) -> None:
        self.drag_start = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _drag(self, event: Any) -> None:
        if not self.drag_start:
            return
        dx, dy = self.drag_start
        x = event.x_root - dx
        y = event.y_root - dy
        self.root.geometry(f"+{x}+{y}")
        self.config["position"] = {"x": x, "y": y}
        save_config(self.config)

    def _toggle_panel(self, _event: Any = None) -> None:
        self.panel_open = not self.panel_open
        self._draw()

    def _tick(self) -> None:
        self.state = load_state()
        self.frame += 1
        self._draw()
        self.root.after(1000, self._tick)

    def _draw(self) -> None:
        thresholds = self.config["thresholds"]
        risk = classify_usage(
            self.state.get("tokens", 0),
            self.state.get("limit", 1),
            thresholds=thresholds,
            min_size=self.config.get("min_size", 22),
            max_size=self.config.get("max_size", 188),
            task_changed=self.state.get("task_changed", False),
        )
        sprite_box = risk.size + 12
        width = sprite_box if not self.panel_open else max(340, sprite_box + 230)
        height = sprite_box if not self.panel_open else max(172, sprite_box + 18)
        self.root.geometry(f"{width}x{height}+{self.root.winfo_x()}+{self.root.winfo_y()}")
        self.canvas.configure(width=width, height=height)
        self.canvas.delete("all")
        draw_pixel_monster(self.canvas, risk.size, risk.stage, self.frame)

        if not self.panel_open:
            return

        x = sprite_box + 12
        pct = risk.percent * 100
        tokens = format_tokens(self.state.get("tokens", 0))
        limit = format_tokens(self.state.get("limit", 1))
        confidence = "exact" if self.state.get("exact") else "estimated"
        lines = [
            "Context Monster",
            f"{self.state.get('model')}  {pct:.1f}%",
            f"{tokens} / {limit} tokens ({confidence})",
            risk.message,
            "Double-click or right-click to hide.",
            f"Local endpoint: 127.0.0.1:{self.port}/v1/usage"
        ]
        colors = ["#ffffff", "#dce6ff", "#dce6ff", risk.color, "#b9c3d6", "#8ea0bd"]
        y = 16
        for index, line in enumerate(lines):
            font = ("Monaco", 13, "bold") if index == 0 else ("Monaco", 10)
            self.canvas.create_text(x, y, anchor="nw", text=line, fill=colors[index], font=font, width=210)
            y += 24 if index == 0 else 20

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            if self.server is not None:
                self.server.shutdown()
                self.server.server_close()


def run_app(start_server: bool = True, port: int | None = None) -> None:
    app = ContextMonsterApp(start_server=start_server, port=port)
    app.run()

