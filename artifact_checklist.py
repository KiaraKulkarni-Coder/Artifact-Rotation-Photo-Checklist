"""
Artifact Rotation Photo Checklist
==================================
A standalone Tkinter application for tracking photography angles
of a rotating artifact during a photo session.

Architecture:
  - ArtifactModel  : data layer (captured state, session log)
  - ArtifactView   : presentation layer (all Tkinter widgets)
  - AppController  : wires model ↔ view, handles all events
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math
import datetime
import os

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

APP_TITLE = "Artifact Rotation Photo Checklist"
APP_VERSION = "1.0"
WINDOW_SIZE = "960x700"
WINDOW_MIN = (820, 620)

# Rotation angles with display name and polar angle (degrees from top, 0=front)
ANGLES = [
    {"id": "front",         "label": "Front",         "deg": 0,    "desc": "Head-on primary view"},
    {"id": "back",          "label": "Back",          "deg": 180,  "desc": "Reverse side view"},
    {"id": "left_profile",  "label": "Left Profile",  "deg": 270,  "desc": "Left lateral view"},
    {"id": "right_profile", "label": "Right Profile", "deg": 90,   "desc": "Right lateral view"},
    {"id": "top",           "label": "Top",           "deg": None, "desc": "Overhead plan view"},
    {"id": "bottom",        "label": "Bottom",        "deg": None, "desc": "Underside view"},
    {"id": "detail",        "label": "Detail",        "deg": None, "desc": "Close-up detail shot"},
]

# Colour palette
C = {
    "bg":           "#1e1e2e",
    "surface":      "#2a2a3e",
    "surface2":     "#313145",
    "border":       "#44445a",
    "accent":       "#7c5cd8",
    "accent_hover": "#9b7fe8",
    "success":      "#3fb950",
    "warning":      "#d29922",
    "danger":       "#f85149",
    "text":         "#e6edf3",
    "text_muted":   "#8b949e",
    "captured":     "#1f4d2a",
    "captured_fg":  "#3fb950",
    "uncaptured":   "#2a2a3e",
    "active_btn":   "#5a3fa8",
}


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

class ArtifactModel:
    """Holds all mutable application state."""

    def __init__(self):
        self.captured: dict[str, bool] = {a["id"]: False for a in ANGLES}
        self.log_entries: list[dict] = []
        self.active_angle: str | None = None
        self.session_start = datetime.datetime.now()

    # ---- state mutations ---------------------------------------------------

    def set_active(self, angle_id: str) -> None:
        self.active_angle = angle_id

    def mark_captured(self, angle_id: str) -> bool:
        """Mark an angle captured. Returns True if state changed."""
        if not self.captured[angle_id]:
            self.captured[angle_id] = True
            self._log(angle_id, "captured")
            return True
        return False

    def unmark_captured(self, angle_id: str) -> bool:
        """Toggle off a captured angle. Returns True if state changed."""
        if self.captured[angle_id]:
            self.captured[angle_id] = False
            self._log(angle_id, "uncaptured")
            return True
        return False

    def mark_all(self) -> None:
        for angle_id in self.captured:
            if not self.captured[angle_id]:
                self.captured[angle_id] = True
                self._log(angle_id, "captured")

    def reset(self) -> None:
        for angle_id in self.captured:
            self.captured[angle_id] = False
        self.active_angle = None
        self._log(None, "session_reset")

    # ---- queries -----------------------------------------------------------

    @property
    def total(self) -> int:
        return len(self.captured)

    @property
    def count(self) -> int:
        return sum(1 for v in self.captured.values() if v)

    @property
    def percent(self) -> float:
        return (self.count / self.total) * 100 if self.total else 0

    @property
    def complete(self) -> bool:
        return self.count == self.total

    # ---- logging -----------------------------------------------------------

    def _log(self, angle_id: str | None, event: str) -> None:
        self.log_entries.append({
            "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
            "angle":     angle_id or "—",
            "event":     event,
        })

    def export_log(self) -> str:
        lines = [
            f"Artifact Rotation Photo Checklist — Session Log",
            f"Session started : {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Exported        : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Completion      : {self.count}/{self.total} angles ({self.percent:.0f}%)",
            "",
            f"{'Timestamp':<22}  {'Angle':<16}  Event",
            "-" * 58,
        ]
        for entry in self.log_entries:
            lines.append(f"{entry['timestamp']:<22}  {entry['angle']:<16}  {entry['event']}")
        if not self.log_entries:
            lines.append("  (no events recorded)")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# View helpers
# ---------------------------------------------------------------------------

def _make_button(parent, text, command, style="normal", **kw):
    styles = {
        "normal":  {"bg": C["surface2"], "activebackground": C["border"]},
        "accent":  {"bg": C["accent"],   "activebackground": C["accent_hover"]},
        "success": {"bg": "#1f4d2a",     "activebackground": "#2a6e3b"},
        "danger":  {"bg": "#4d1f1f",     "activebackground": "#7a2b2b"},
    }
    s = styles.get(style, styles["normal"])
    btn = tk.Button(
        parent, text=text, command=command,
        bg=s["bg"], fg=C["text"],
        activebackground=s["activebackground"], activeforeground=C["text"],
        relief="flat", bd=0, cursor="hand2",
        padx=12, pady=6,
        font=("Segoe UI", 10),
        **kw,
    )
    return btn


# ---------------------------------------------------------------------------
# View
# ---------------------------------------------------------------------------

class ArtifactView:
    """Creates and owns all Tkinter widgets. Exposes refs for the controller."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self._build_root()
        self._build_layout()

    # ---- root setup --------------------------------------------------------

    def _build_root(self):
        self.root.title(f"{APP_TITLE}  v{APP_VERSION}")
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*WINDOW_MIN)
        self.root.configure(bg=C["bg"])
        self.root.resizable(True, True)

        # ttk style overrides
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Session.Horizontal.TProgressbar",
            troughcolor=C["surface2"],
            background=C["accent"],
            bordercolor=C["border"],
            lightcolor=C["accent"],
            darkcolor=C["accent"],
        )
        style.configure(
            "Complete.Horizontal.TProgressbar",
            troughcolor=C["surface2"],
            background=C["success"],
            bordercolor=C["border"],
            lightcolor=C["success"],
            darkcolor=C["success"],
        )

    # ---- top-level layout --------------------------------------------------

    def _build_layout(self):
        # Header
        hdr = tk.Frame(self.root, bg=C["surface"], pady=10)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="📷  Artifact Rotation Photo Checklist",
            bg=C["surface"], fg=C["text"],
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left", padx=20)
        self.lbl_status = tk.Label(
            hdr, text="", bg=C["surface"], fg=C["text_muted"],
            font=("Segoe UI", 10),
        )
        self.lbl_status.pack(side="right", padx=20)

        # Main content (left panel + right panel)
        body = tk.Frame(self.root, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=16, pady=12)

        left = tk.Frame(body, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        right = tk.Frame(body, bg=C["bg"])
        right.pack(side="right", fill="y", padx=(8, 0))

        self._build_viewer(left)
        self._build_progress(left)
        self._build_rotation_buttons(right)
        self._build_controls(right)

    # ---- artifact viewer (canvas) ------------------------------------------

    def _build_viewer(self, parent):
        frame = tk.LabelFrame(
            parent, text=" Artifact Viewer ",
            bg=C["bg"], fg=C["text_muted"],
            font=("Segoe UI", 9), relief="flat",
            highlightthickness=1, highlightbackground=C["border"],
        )
        frame.pack(fill="both", expand=True, pady=(0, 10))

        self.canvas = tk.Canvas(
            frame, bg=C["surface"], highlightthickness=0,
            width=420, height=300,
        )
        self.canvas.pack(fill="both", expand=True, padx=6, pady=6)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        self.lbl_angle = tk.Label(
            frame, text="Select a rotation angle →",
            bg=C["surface"], fg=C["text_muted"],
            font=("Segoe UI", 10, "italic"),
        )
        self.lbl_angle.pack(pady=(0, 6))

    def _on_canvas_resize(self, _event=None):
        # Redraw is triggered by controller after canvas resize
        pass

    # ---- progress / thumbnail grid -----------------------------------------

    def _build_progress(self, parent):
        frame = tk.LabelFrame(
            parent, text=" Session Progress ",
            bg=C["bg"], fg=C["text_muted"],
            font=("Segoe UI", 9), relief="flat",
            highlightthickness=1, highlightbackground=C["border"],
        )
        frame.pack(fill="x", pady=(0, 0))

        # Counter row
        top = tk.Frame(frame, bg=C["bg"])
        top.pack(fill="x", padx=10, pady=(8, 4))
        self.lbl_count = tk.Label(
            top, text="0 / 7 captured",
            bg=C["bg"], fg=C["text"],
            font=("Segoe UI", 11, "bold"),
        )
        self.lbl_count.pack(side="left")
        self.lbl_percent = tk.Label(
            top, text="0%",
            bg=C["bg"], fg=C["accent"],
            font=("Segoe UI", 11, "bold"),
        )
        self.lbl_percent.pack(side="right")

        # Progress bar
        pb_frame = tk.Frame(frame, bg=C["bg"])
        pb_frame.pack(fill="x", padx=10, pady=(0, 8))
        self.progress_bar = ttk.Progressbar(
            pb_frame, orient="horizontal", mode="determinate",
            style="Session.Horizontal.TProgressbar",
            maximum=100,
        )
        self.progress_bar.pack(fill="x", ipady=3)

        # Thumbnail grid
        grid_outer = tk.Frame(frame, bg=C["bg"])
        grid_outer.pack(fill="x", padx=10, pady=(0, 10))

        self.thumb_frames: dict[str, tk.Frame] = {}
        self.thumb_canvases: dict[str, tk.Canvas] = {}
        self.thumb_labels: dict[str, tk.Label] = {}

        for i, angle in enumerate(ANGLES):
            col = i % 4
            row = i // 4
            cell = tk.Frame(grid_outer, bg=C["bg"], padx=4, pady=4)
            cell.grid(row=row, column=col, sticky="nsew")
            grid_outer.columnconfigure(col, weight=1)

            thumb = tk.Canvas(
                cell, bg=C["uncaptured"],
                width=80, height=70,
                highlightthickness=1,
                highlightbackground=C["border"],
                cursor="hand2",
            )
            thumb.pack()
            lbl = tk.Label(
                cell, text=angle["label"],
                bg=C["bg"], fg=C["text_muted"],
                font=("Segoe UI", 8),
            )
            lbl.pack()

            self.thumb_frames[angle["id"]] = cell
            self.thumb_canvases[angle["id"]] = thumb
            self.thumb_labels[angle["id"]] = lbl

    # ---- rotation buttons panel --------------------------------------------

    def _build_rotation_buttons(self, parent):
        frame = tk.LabelFrame(
            parent, text=" Rotation Angles ",
            bg=C["bg"], fg=C["text_muted"],
            font=("Segoe UI", 9), relief="flat",
            highlightthickness=1, highlightbackground=C["border"],
        )
        frame.pack(fill="x", pady=(0, 10))

        self.angle_buttons: dict[str, tk.Button] = {}

        for angle in ANGLES:
            row_frame = tk.Frame(frame, bg=C["bg"])
            row_frame.pack(fill="x", padx=10, pady=3)

            btn = tk.Button(
                row_frame,
                text=f"  {angle['label']}",
                anchor="w",
                bg=C["surface2"], fg=C["text"],
                activebackground=C["active_btn"], activeforeground=C["text"],
                relief="flat", bd=0, cursor="hand2",
                padx=10, pady=8,
                font=("Segoe UI", 10),
                width=18,
            )
            btn.pack(side="left", fill="x", expand=True)

            # Capture status indicator dot
            dot = tk.Label(
                row_frame, text="●",
                bg=C["surface2"], fg=C["border"],
                font=("Segoe UI", 12),
                padx=6,
            )
            dot.pack(side="right")

            self.angle_buttons[angle["id"]] = btn
            # Store dot reference on button for updates
            btn._dot = dot  # type: ignore[attr-defined]

        # Capture / toggle button
        tk.Frame(frame, bg=C["border"], height=1).pack(fill="x", padx=10, pady=6)
        self.btn_capture = _make_button(
            frame, "📷  Capture This Angle", None, style="accent",
            width=22,
        )
        self.btn_capture.pack(padx=10, pady=(0, 10), fill="x")

    # ---- controls panel ----------------------------------------------------

    def _build_controls(self, parent):
        frame = tk.LabelFrame(
            parent, text=" Controls ",
            bg=C["bg"], fg=C["text_muted"],
            font=("Segoe UI", 9), relief="flat",
            highlightthickness=1, highlightbackground=C["border"],
        )
        frame.pack(fill="x", pady=(0, 0))

        self.btn_mark_all = _make_button(frame, "✔  Mark All Captured", None, style="success", width=22)
        self.btn_mark_all.pack(padx=10, pady=(10, 4), fill="x")

        self.btn_reset = _make_button(frame, "↺  Reset Checklist", None, style="danger", width=22)
        self.btn_reset.pack(padx=10, pady=4, fill="x")

        tk.Frame(frame, bg=C["border"], height=1).pack(fill="x", padx=10, pady=6)

        self.btn_export = _make_button(frame, "⬇  Export Session Log", None, width=22)
        self.btn_export.pack(padx=10, pady=(0, 10), fill="x")


# ---------------------------------------------------------------------------
# Artifact canvas renderer
# ---------------------------------------------------------------------------

class ArtifactRenderer:
    """Draws a schematic artifact on a tk.Canvas for a given angle."""

    # Colour palette for the artefact illustration
    _BODY   = "#c9a96e"
    _SHADOW = "#7a5e35"
    _SHINE  = "#f0d49a"
    _MARK   = "#3b82d4"
    _ACTIVE = "#7c5cd8"
    _TEXT   = "#e6edf3"
    _GRID   = "#3a3a52"

    def draw(self, canvas: tk.Canvas, angle_id: str | None, is_captured: bool):
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 10:
            w, h = 420, 300

        # Background grid
        self._draw_grid(canvas, w, h)

        if angle_id is None:
            canvas.create_text(
                w // 2, h // 2,
                text="← Select a rotation angle",
                fill=self._TEXT, font=("Segoe UI", 11, "italic"),
            )
            return

        self._draw_artifact(canvas, w, h, angle_id)
        self._draw_angle_label(canvas, w, h, angle_id, is_captured)

    def _draw_grid(self, canvas, w, h):
        for x in range(0, w, 30):
            canvas.create_line(x, 0, x, h, fill=self._GRID, width=1)
        for y in range(0, h, 30):
            canvas.create_line(0, y, w, y, fill=self._GRID, width=1)

    def _draw_artifact(self, canvas, w, h, angle_id):
        cx, cy = w // 2, h // 2 - 10

        # Rotation indicator arc (compass ring)
        r = min(w, h) // 2 - 30
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                            outline=C["border"], width=1, dash=(4, 4))

        # Draw angle-specific artifact silhouette
        draw_fn = {
            "front":         self._draw_front,
            "back":          self._draw_back,
            "left_profile":  self._draw_left,
            "right_profile": self._draw_right,
            "top":           self._draw_top,
            "bottom":        self._draw_bottom,
            "detail":        self._draw_detail,
        }.get(angle_id, self._draw_front)
        draw_fn(canvas, cx, cy, r)

        # Direction pointer
        angle_data = next((a for a in ANGLES if a["id"] == angle_id), None)
        if angle_data and angle_data["deg"] is not None:
            deg = angle_data["deg"]
            rad = math.radians(deg - 90)
            px = cx + int((r + 14) * math.cos(rad))
            py = cy + int((r + 14) * math.sin(rad))
            canvas.create_oval(px - 6, py - 6, px + 6, py + 6,
                                fill=self._ACTIVE, outline="")

    def _draw_front(self, canvas, cx, cy, r):
        # Jar / vase shape — front
        pts = self._vase_polygon(cx, cy, r * 0.55, skew=0)
        canvas.create_polygon(pts, fill=self._BODY, outline=self._SHADOW, width=2)
        canvas.create_polygon(pts, fill="", outline=self._SHINE,
                               width=1, dash=(6, 4))
        # Handle
        canvas.create_arc(cx + int(r * 0.28), cy - int(r * 0.2),
                          cx + int(r * 0.55), cy + int(r * 0.2),
                          start=-90, extent=180,
                          outline=self._SHADOW, width=2, style="arc")
        # Decorative band
        bx = int(r * 0.32)
        canvas.create_line(cx - bx, cy, cx + bx, cy,
                            fill=self._MARK, width=2, dash=(4, 3))

    def _draw_back(self, canvas, cx, cy, r):
        pts = self._vase_polygon(cx, cy, r * 0.55, skew=0)
        canvas.create_polygon(pts, fill=self._SHADOW, outline=self._BODY, width=2)
        # Back handle (other side)
        canvas.create_arc(cx - int(r * 0.55), cy - int(r * 0.2),
                          cx - int(r * 0.28), cy + int(r * 0.2),
                          start=90, extent=180,
                          outline=self._BODY, width=2, style="arc")

    def _draw_left(self, canvas, cx, cy, r):
        sc = r * 0.45
        # Compressed profile
        pts = self._vase_polygon(cx, cy, sc, skew=0.35)
        canvas.create_polygon(pts, fill=self._BODY, outline=self._SHADOW, width=2)
        canvas.create_line(cx - int(sc * 0.1), cy - int(sc * 0.6),
                           cx - int(sc * 0.1), cy + int(sc * 0.6),
                           fill=self._SHINE, width=1, dash=(3, 3))

    def _draw_right(self, canvas, cx, cy, r):
        sc = r * 0.45
        pts = self._vase_polygon(cx, cy, sc, skew=-0.35)
        canvas.create_polygon(pts, fill=self._BODY, outline=self._SHADOW, width=2)
        canvas.create_line(cx + int(sc * 0.1), cy - int(sc * 0.6),
                           cx + int(sc * 0.1), cy + int(sc * 0.6),
                           fill=self._SHINE, width=1, dash=(3, 3))

    def _draw_top(self, canvas, cx, cy, r):
        sc = r * 0.45
        # Overhead ellipse
        canvas.create_oval(cx - sc, cy - sc * 0.55,
                           cx + sc, cy + sc * 0.55,
                           fill=self._BODY, outline=self._SHADOW, width=2)
        # Rim detail
        rim = sc * 0.35
        canvas.create_oval(cx - rim, cy - rim * 0.55,
                           cx + rim, cy + rim * 0.55,
                           fill=C["surface"], outline=self._MARK, width=1)
        # Handle shadow top view
        canvas.create_arc(cx + int(sc * 0.4), cy - int(sc * 0.3),
                          cx + int(sc * 0.85), cy + int(sc * 0.3),
                          start=0, extent=360,
                          outline=self._SHADOW, width=2, style="arc")

    def _draw_bottom(self, canvas, cx, cy, r):
        sc = r * 0.45
        # Base ellipse
        canvas.create_oval(cx - sc, cy - sc * 0.4,
                           cx + sc, cy + sc * 0.4,
                           fill=self._SHADOW, outline=self._BODY, width=2)
        # Base ring
        ring = sc * 0.55
        canvas.create_oval(cx - ring, cy - ring * 0.4,
                           cx + ring, cy + ring * 0.4,
                           fill="", outline=self._BODY, width=1, dash=(3, 3))

    def _draw_detail(self, canvas, cx, cy, r):
        sc = r * 0.4
        # Magnified section of the decorative band
        canvas.create_rectangle(cx - sc, cy - sc * 0.7,
                                 cx + sc, cy + sc * 0.7,
                                 fill=self._BODY, outline=self._MARK, width=2)
        # Pattern lines
        for i in range(-3, 4):
            y = cy + i * int(sc * 0.2)
            col = self._MARK if abs(i) == 1 else self._SHADOW
            canvas.create_line(cx - sc + 6, y, cx + sc - 6, y,
                                fill=col, width=1)
        # Magnifier frame
        canvas.create_oval(cx - sc + 2, cy - sc * 0.7 + 2,
                           cx + sc - 2, cy + sc * 0.7 - 2,
                           outline=self._SHINE, width=1, dash=(6, 3))

    @staticmethod
    def _vase_polygon(cx, cy, sc, skew=0.0):
        """Generate a vase-shaped polygon point list."""
        # cx,cy = centre; sc = scale; skew compresses width
        skf = 1.0 - abs(skew)
        hw = sc * 0.45 * skf   # half-width at widest
        neck = sc * 0.18 * skf # neck half-width
        mouth = sc * 0.25 * skf
        top_y    = cy - sc * 0.68
        neck_y   = cy - sc * 0.35
        mid_y    = cy
        base_y   = cy + sc * 0.68
        base_hw  = sc * 0.35 * skf
        ox = cx + int(sc * skew * 0.3)  # slight x offset for profile feel
        return [
            ox, top_y - sc * 0.12,          # top centre (mouth top)
            ox + mouth, top_y,
            ox + neck, neck_y,
            ox + hw, mid_y,
            ox + base_hw, base_y,
            ox - base_hw, base_y,
            ox - hw, mid_y,
            ox - neck, neck_y,
            ox - mouth, top_y,
        ]

    def _draw_angle_label(self, canvas, w, h, angle_id, is_captured):
        angle_data = next((a for a in ANGLES if a["id"] == angle_id), None)
        if not angle_data:
            return
        label = angle_data["label"]
        desc  = angle_data["desc"]
        tag   = "✔ CAPTURED" if is_captured else "○ not yet captured"
        col   = C["success"] if is_captured else C["text_muted"]

        canvas.create_rectangle(0, h - 52, w, h, fill=C["surface2"], outline="")
        canvas.create_text(12, h - 38, anchor="w",
                           text=label, fill=C["text"],
                           font=("Segoe UI", 11, "bold"))
        canvas.create_text(12, h - 20, anchor="w",
                           text=desc, fill=C["text_muted"],
                           font=("Segoe UI", 9))
        canvas.create_text(w - 12, h - 28, anchor="e",
                           text=tag, fill=col,
                           font=("Segoe UI", 9, "bold"))


# ---------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------

class AppController:
    """Wires model ↔ view and handles all UI events."""

    def __init__(self, root: tk.Tk):
        self.model    = ArtifactModel()
        self.view     = ArtifactView(root)
        self.renderer = ArtifactRenderer()
        self._bind_events()
        self._refresh()

    # ---- event binding -----------------------------------------------------

    def _bind_events(self):
        v = self.view

        # Angle buttons
        for angle in ANGLES:
            aid = angle["id"]
            v.angle_buttons[aid].config(
                command=lambda a=aid: self._on_angle_select(a)
            )
            v.thumb_canvases[aid].bind(
                "<Button-1>", lambda e, a=aid: self._on_angle_select(a)
            )

        # Capture button
        v.btn_capture.config(command=self._on_capture)

        # Controls
        v.btn_mark_all.config(command=self._on_mark_all)
        v.btn_reset.config(command=self._on_reset)
        v.btn_export.config(command=self._on_export)

        # Canvas resize
        v.canvas.bind("<Configure>", self._on_canvas_resize)

    # ---- event handlers ----------------------------------------------------

    def _on_angle_select(self, angle_id: str):
        self.model.set_active(angle_id)
        self._refresh()

    def _on_capture(self):
        aid = self.model.active_angle
        if aid is None:
            messagebox.showinfo("No Angle Selected",
                                "Please select a rotation angle first.")
            return
        if self.model.captured[aid]:
            # Toggle off
            self.model.unmark_captured(aid)
        else:
            self.model.mark_captured(aid)
        self._refresh()

    def _on_mark_all(self):
        if self.model.complete:
            return
        if messagebox.askyesno("Mark All Captured",
                               "Mark all angles as captured?"):
            self.model.mark_all()
            self._refresh()

    def _on_reset(self):
        if messagebox.askyesno("Reset Checklist",
                               "Clear all captured angles and start over?",
                               icon="warning"):
            self.model.reset()
            self._refresh()

    def _on_export(self):
        default_name = (
            f"photo_session_{self.model.session_start.strftime('%Y%m%d_%H%M%S')}.txt"
        )
        path = filedialog.asksaveasfilename(
            title="Export Session Log",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.model.export_log())
                messagebox.showinfo("Export Successful",
                                    f"Session log saved to:\n{path}")
            except OSError as e:
                messagebox.showerror("Export Failed", str(e))

    def _on_canvas_resize(self, _event=None):
        self.view.root.after(50, self._redraw_canvas)

    # ---- full UI refresh ---------------------------------------------------

    def _refresh(self):
        m = self.model
        v = self.view

        # Header status
        v.lbl_status.config(
            text=f"Session: {m.session_start.strftime('%Y-%m-%d %H:%M')}"
        )

        # Progress
        v.lbl_count.config(text=f"{m.count} / {m.total} captured")
        v.lbl_percent.config(
            text=f"{m.percent:.0f}%",
            fg=C["success"] if m.complete else C["accent"],
        )
        v.progress_bar["value"] = m.percent
        if m.complete:
            ttk.Style().configure(
                "Session.Horizontal.TProgressbar", background=C["success"]
            )
        else:
            ttk.Style().configure(
                "Session.Horizontal.TProgressbar", background=C["accent"]
            )

        # Angle buttons & dots
        for angle in ANGLES:
            aid   = angle["id"]
            cap   = m.captured[aid]
            btn   = v.angle_buttons[aid]
            dot   = btn._dot  # type: ignore[attr-defined]
            is_active = m.active_angle == aid

            btn.config(
                bg=C["active_btn"] if is_active else (
                    C["captured"] if cap else C["surface2"]
                ),
                fg=C["success"] if cap else C["text"],
            )
            dot.config(
                fg=C["success"] if cap else C["border"],
                bg=C["active_btn"] if is_active else (
                    C["captured"] if cap else C["surface2"]
                ),
            )

        # Capture button label
        aid = m.active_angle
        if aid and m.captured[aid]:
            v.btn_capture.config(
                text="✕  Unmark This Angle",
                bg=C["warning"],
                activebackground="#b87d16",
            )
        else:
            v.btn_capture.config(
                text="📷  Capture This Angle",
                bg=C["accent"],
                activebackground=C["accent_hover"],
            )
        v.btn_capture.config(state="normal" if aid else "disabled")

        # Thumbnail canvases
        for angle in ANGLES:
            self._draw_thumb(angle["id"])

        # Main angle label
        if aid:
            angle_data = next(a for a in ANGLES if a["id"] == aid)
            v.lbl_angle.config(
                text=f"{angle_data['label']} — {angle_data['desc']}",
                fg=C["success"] if m.captured[aid] else C["text_muted"],
            )
        else:
            v.lbl_angle.config(
                text="Select a rotation angle →",
                fg=C["text_muted"],
            )

        # Main canvas
        self._redraw_canvas()

    def _redraw_canvas(self):
        m = self.model
        aid = m.active_angle
        cap = m.captured[aid] if aid else False
        self.renderer.draw(self.view.canvas, aid, cap)

    def _draw_thumb(self, angle_id: str):
        m   = self.model
        tc  = self.view.thumb_canvases[angle_id]
        lbl = self.view.thumb_labels[angle_id]
        cap = m.captured[angle_id]
        act = m.active_angle == angle_id

        tc.config(
            bg=C["captured"] if cap else C["uncaptured"],
            highlightbackground=C["accent"] if act else (
                C["success"] if cap else C["border"]
            ),
            highlightthickness=2 if act else 1,
        )
        tc.delete("all")

        w = tc.winfo_width() or 80
        h = tc.winfo_height() or 70
        cx, cy = w // 2, h // 2

        if cap:
            # Green check
            tc.create_text(cx, cy - 8, text="✔",
                           fill=C["success"], font=("Segoe UI", 18, "bold"))
            tc.create_text(cx, cy + 14, text="captured",
                           fill=C["captured_fg"], font=("Segoe UI", 7))
        else:
            # Camera icon placeholder
            tc.create_text(cx, cy - 6, text="◎",
                           fill=C["text_muted"], font=("Segoe UI", 16))
            tc.create_text(cx, cy + 14, text="pending",
                           fill=C["text_muted"], font=("Segoe UI", 7))

        lbl.config(
            fg=C["success"] if cap else (C["accent"] if act else C["text_muted"])
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    root = tk.Tk()
    # App icon (suppress error if no icon available)
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    AppController(root)
    root.mainloop()


if __name__ == "__main__":
    main()
