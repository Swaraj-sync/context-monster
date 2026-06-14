"""Context Monster desktop overlay.

Draws a transparent pixel monster that grows with LLM context usage.
Auto-detects the frontmost macOS application and switches to the
matching per-app session.  Double-click to expand the info panel.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import sys
import threading
import tkinter as tk
from typing import Any

from .config import load_config, save_config
from .server import make_server
from .sessions import SessionManager
from .sprite import draw_pixel_monster
from .thresholds import classify_usage, format_tokens


# -- dark panel theme -------------------------------------------------------
PANEL_BG = "#1a1b26"
PANEL_BORDER = "#2f3347"
PANEL_TEXT = "#c0caf5"
PANEL_DIM = "#565f89"
PANEL_ACCENT = "#7aa2f7"
PROGRESS_BG = "#24283b"


class ContextMonsterApp:
    """The main desktop overlay application."""

    def __init__(self, start_server: bool = True, port: int | None = None) -> None:
        self.config = load_config()
        self.port = int(port or self.config["port"])

        # Per-app session tracking
        self.session_mgr = SessionManager(self.config)

        self.frame = 0
        self.panel_open = False
        self.drag_start: tuple[int, int] | None = None
        self.server = None
        self.server_thread = None
        self.visible = False
        self.current_app: str | None = None
        self.current_state: dict[str, Any] | None = None

        # --- Tk window setup --------------------------------------------------
        self.root = tk.Tk()
        self.root.title("Context Monster")
        self.root.withdraw()  # start hidden until a tracked app is detected
        self._setup_window()

        self.canvas = tk.Canvas(self.root, highlightthickness=0)
        self._apply_transparency(self.canvas)
        self.canvas.pack(fill="both", expand=True)

        # events
        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<Double-Button-1>", self._toggle_panel)
        self.canvas.bind("<Button-3>", self._toggle_panel)
        self.canvas.bind("<Control-Button-1>", self._toggle_panel)
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

        # --- HTTP server -------------------------------------------------------
        if start_server:
            self.server = make_server(self.port, quiet=True)
            self.server.session_manager = self.session_mgr  # type: ignore[attr-defined]
            self.server_thread = threading.Thread(
                target=self.server.serve_forever, daemon=True
            )
            self.server_thread.start()

        # --- initial position & timers ----------------------------------------
        self._place_initial_window()
        self._anim_tick()
        self.root.after(300, self._setup_macos_overlay)
        self.root.after(500, self._app_tick)

    # ======================================================================
    # Window setup
    # ======================================================================

    def _setup_window(self) -> None:
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self._apply_transparency(self.root)
        if sys.platform == "darwin":
            try:
                self.root.tk.call(
                    "::tk::unsupported::MacWindowStyle", "style",
                    self.root._w, "plain", "none",  # type: ignore[attr-defined]
                )
            except tk.TclError:
                pass

    def _apply_transparency(self, widget: tk.Misc) -> None:
        """Apply true transparency on macOS; dark fallback elsewhere."""
        if sys.platform == "darwin":
            try:
                self.root.attributes("-transparent", True)
                widget.config(bg="systemTransparent")
                return
            except (tk.TclError, AttributeError):
                pass
        # fallback for Linux / Windows / old Tk
        widget.config(bg="#0d1117")

    def _setup_macos_overlay(self) -> None:
        """Use the ObjC runtime to float over fullscreen apps on macOS."""
        if sys.platform != "darwin":
            return
        try:
            lib = ctypes.util.find_library("objc")
            if not lib:
                return
            objc = ctypes.cdll.LoadLibrary(lib)

            objc.objc_getClass.restype = ctypes.c_void_p
            objc.objc_getClass.argtypes = [ctypes.c_char_p]
            objc.sel_registerName.restype = ctypes.c_void_p
            objc.sel_registerName.argtypes = [ctypes.c_char_p]

            # (id, SEL) -> id
            msg = ctypes.CFUNCTYPE(
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            )(("objc_msgSend", objc))

            # (id, SEL, long) -> id
            msg_i = ctypes.CFUNCTYPE(
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long,
            )(("objc_msgSend", objc))

            # (id, SEL) -> long
            msg_r = ctypes.CFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p,
            )(("objc_msgSend", objc))

            sel = objc.sel_registerName

            ns_app = msg(
                objc.objc_getClass(b"NSApplication"),
                sel(b"sharedApplication"),
            )
            windows = msg(ns_app, sel(b"windows"))
            count = msg_r(windows, sel(b"count"))

            # NSStatusWindowLevel = 25
            # NSWindowCollectionBehaviorCanJoinAllSpaces      = 1 << 0
            # NSWindowCollectionBehaviorFullScreenAuxiliary    = 1 << 8
            level = 25
            behavior = (1 << 0) | (1 << 8)

            for i in range(count):
                win = msg_i(windows, sel(b"objectAtIndex:"), i)
                msg_i(win, sel(b"setLevel:"), level)
                msg_i(win, sel(b"setCollectionBehavior:"), behavior)
        except Exception:
            pass  # silently fall back to basic -topmost

    # ======================================================================
    # Window placement
    # ======================================================================

    def _place_initial_window(self) -> None:
        position = self.config.get("position")
        if position:
            self.root.geometry(f"+{position['x']}+{position['y']}")
            return
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        corner = self.config.get("corner", "top-right")
        x = 24 if "left" in corner else screen_w - 80
        y = 36 if "top" in corner else self.root.winfo_screenheight() - 120
        self.root.geometry(f"+{x}+{y}")

    # ======================================================================
    # Show / hide
    # ======================================================================

    def _show(self) -> None:
        if not self.visible:
            self.root.deiconify()
            self.visible = True

    def _hide(self) -> None:
        if self.visible:
            self.root.withdraw()
            self.visible = False
            self.panel_open = False

    # ======================================================================
    # Drag
    # ======================================================================

    def _start_drag(self, event: Any) -> None:
        self.drag_start = (
            event.x_root - self.root.winfo_x(),
            event.y_root - self.root.winfo_y(),
        )

    def _drag(self, event: Any) -> None:
        if not self.drag_start:
            return
        dx, dy = self.drag_start
        x = event.x_root - dx
        y = event.y_root - dy
        self.root.geometry(f"+{x}+{y}")
        self.config["position"] = {"x": x, "y": y}
        save_config(self.config)

    # ======================================================================
    # Toggle info panel
    # ======================================================================

    def _toggle_panel(self, _event: Any = None) -> None:
        self.panel_open = not self.panel_open
        if self.current_state:
            self._draw()

    # ======================================================================
    # Tick loops
    # ======================================================================

    def _app_tick(self) -> None:
        """Every ~2 s, detect the frontmost app and switch sessions."""
        app, state = self.session_mgr.tick()
        self.current_app = app
        self.current_state = state
        if app and state:
            self._show()
            self._draw()
        else:
            self._hide()
        self.root.after(2000, self._app_tick)

    def _anim_tick(self) -> None:
        """Every 1 s, advance the animation frame and redraw."""
        self.frame += 1
        if self.visible and self.current_state:
            self._draw()
        self.root.after(1000, self._anim_tick)

    # ======================================================================
    # Drawing
    # ======================================================================

    def _draw(self) -> None:
        if not self.current_state:
            return

        risk = classify_usage(
            self.current_state.get("tokens", 0),
            self.current_state.get("limit", 1),
            thresholds=self.config["thresholds"],
            min_size=self.config.get("min_size", 22),
            max_size=self.config.get("max_size", 188),
            task_changed=self.current_state.get("task_changed", False),
        )

        sprite_box = risk.size + 12

        if self.panel_open:
            panel_w = 248
            panel_h = 116
            gap = 6
            width = max(panel_w + 24, sprite_box)
            height = sprite_box + gap + panel_h
        else:
            width = sprite_box
            height = sprite_box

        self.root.geometry(
            f"{width}x{height}+{self.root.winfo_x()}+{self.root.winfo_y()}"
        )
        self.canvas.configure(width=width, height=height)
        self.canvas.delete("all")

        draw_pixel_monster(self.canvas, risk.size, risk.stage, self.frame)

        if self.panel_open:
            self._draw_panel(risk, sprite_box + gap, width)

    def _draw_panel(self, risk: Any, y_start: int, total_width: int) -> None:
        pad = 12
        px = pad
        py = y_start
        pw = total_width - 2 * pad
        ph = 108

        # rounded-rect background
        self._rounded_rect(px, py, px + pw, py + ph, 8,
                           fill=PANEL_BG, outline=PANEL_BORDER, width=1)

        cx = px + 12
        cy = py + 10

        # app name
        app = self.current_app or "unknown"
        self.canvas.create_text(
            cx, cy, anchor="nw", text=app,
            fill=PANEL_ACCENT, font=("Helvetica Neue", 11, "bold"),
        )
        cy += 18

        # model + percentage
        state = self.current_state or {}
        model = state.get("model", "—")
        pct = risk.percent * 100
        self.canvas.create_text(
            cx, cy, anchor="nw", text=f"{model}  {pct:.1f}%",
            fill=PANEL_TEXT, font=("Menlo", 10),
        )
        cy += 18

        # progress bar
        bar_w = pw - 24
        bar_h = 6
        self.canvas.create_rectangle(
            cx, cy, cx + bar_w, cy + bar_h,
            fill=PROGRESS_BG, outline="",
        )
        fill_w = max(1, int(bar_w * risk.percent))
        self.canvas.create_rectangle(
            cx, cy, cx + fill_w, cy + bar_h,
            fill=risk.color, outline="",
        )
        cy += bar_h + 6

        # tokens
        tokens = format_tokens(state.get("tokens", 0))
        limit = format_tokens(state.get("limit", 1))
        self.canvas.create_text(
            cx, cy, anchor="nw", text=f"{tokens} / {limit} tokens",
            fill=PANEL_DIM, font=("Menlo", 9),
        )
        cy += 16

        # stage message
        self.canvas.create_text(
            cx, cy, anchor="nw", text=risk.message,
            fill=risk.color, font=("Helvetica Neue", 10),
            width=pw - 24,
        )

    def _rounded_rect(
        self, x1: int, y1: int, x2: int, y2: int, r: int, **kw: Any,
    ) -> int:
        points = [
            x1 + r, y1,   x2 - r, y1,   x2, y1,   x2, y1 + r,
            x2, y2 - r,   x2, y2,   x2 - r, y2,   x1 + r, y2,
            x1, y2,   x1, y2 - r,   x1, y1 + r,   x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kw)

    # ======================================================================
    # Main loop
    # ======================================================================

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
