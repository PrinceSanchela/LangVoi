"""
Pro DAW Voice Studio Editor Console for LangVoi Voice Studio Pro v2.3.0.0.
Responsive, zero-clipping Horizontal Module Bar + Full-Width Workbench architecture
integrated directly below the Master Oscilloscope:
- Works cleanly across all screen resolutions & Windows DPI scales (with auto-scroll fallback)
- Selection-Scoped Editing Toggle: Whole Clip vs Selection Only
- Module 1 (Cut & Arrange): Trim, Cut, Mute, Duplicate, Insert Silence, Auto-Trim Silence, Crossfade Merge
- Module 2 (Loudness & Fade): Live Headroom/Clipping Meter, Clean Vocal Gain (10%-400%), Fade Envelope, Normalize & -14 LUFS
- Module 3 (5-Band Voice EQ): Full-width Interactive Parametric EQ Curve (80Hz, 250Hz, 1k, 3.5k, 10k) + 6 Studio Presets
- Module 4 (Pitch, Speed & FX): Independent Speed/Tempo, Pitch Shift (-12..+12 st), Studio Reverb, Rumble Cut, Denoise+De-Ess, Reverse
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np

from app.theme import Theme
from core.i18n import t as _t
from core.audio_loader import AudioLoader
from core.drag_drop import enable_drag_and_drop
from core.dsp_processor import (
    highpass_filter,
    spectral_noise_gate,
    deess_filter,
    master_voice_audio,
    export_mastered_audio,
)
from core.audio_editor import (
    trim_audio,
    cut_range,
    silence_range,
    duplicate_range,
    insert_silence,
    merge_audio,
    adjust_volume,
    fade_audio,
    reverse_audio,
    normalize_peak,
    trim_silence,
    change_speed,
    apply_eq_5band,
    shift_pitch,
    apply_reverb_echo,
    apply_to_selection,
)


EQ_PRESETS = {
    "Flat": [0.0, 0.0, 0.0, 0.0, 0.0],
    "Podcast": [-3.0, 1.5, 0.5, 4.0, 3.0],
    "Warm": [3.5, 3.0, 0.0, -1.5, -1.0],
    "Crisp": [-4.0, -1.0, 1.0, 5.0, 6.0],
    "Radio": [-6.0, 2.0, 4.5, 3.5, -2.0],
    "Deep": [5.5, 2.5, -1.0, 1.5, 0.0],
}


class StudioFader(tk.Canvas):
    """Sleek hardware-style horizontal fader drawn on Canvas with glowing fill & machined thumb."""

    def __init__(
        self,
        parent,
        from_=0.0,
        to=100.0,
        value=50.0,
        resolution=1.0,
        accent="#38bdf8",
        command=None,
        height=22,
        bg=Theme.BG_SUBRACK,
    ):
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, cursor="sb_h_double_arrow")
        self.from_ = float(from_)
        self.to = float(to)
        self.resolution = float(resolution)
        self.accent = accent
        self.command = command
        self._value = float(value)
        self._dragging = False

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_dragging", False))

    def get(self) -> float:
        return self._value

    def set(self, val: float, trigger: bool = False):
        v = max(self.from_, min(self.to, float(val)))
        if self.resolution > 0:
            v = round(v / self.resolution) * self.resolution
        self._value = v
        self._draw()
        if trigger and self.command:
            self.command(self._value)

    def _x_to_val(self, x: int) -> float:
        w = max(40, self.winfo_width())
        pad = 10
        ratio = max(0.0, min(1.0, (x - pad) / max(1, w - 2 * pad)))
        return self.from_ + ratio * (self.to - self.from_)

    def _on_press(self, event):
        self._dragging = True
        self.set(self._x_to_val(event.x), trigger=True)

    def _on_drag(self, event):
        if self._dragging:
            self.set(self._x_to_val(event.x), trigger=True)

    def _draw(self):
        self.delete("all")
        w = max(60, self.winfo_width())
        h = max(18, self.winfo_height())
        pad = 10
        cy = h // 2
        track_w = max(10, w - 2 * pad)
        ratio = (self._value - self.from_) / max(1e-6, self.to - self.from_)
        ratio = max(0.0, min(1.0, ratio))
        tx = pad + ratio * track_w

        for i in range(9):
            gx = pad + (i / 8.0) * track_w
            self.create_line(gx, cy - 6, gx, cy + 6, fill="#1e293b", width=1)

        self.create_rectangle(pad, cy - 3, w - pad, cy + 3, fill="#050811", outline="#243044", width=1)
        if tx > pad + 1:
            self.create_rectangle(pad + 1, cy - 2, tx, cy + 2, fill=self.accent, outline="")

        self.create_rectangle(tx - 6, cy - 7, tx + 6, cy + 7, fill="#1e293b", outline="#94a3b8", width=1)
        self.create_line(tx, cy - 5, tx, cy + 5, fill=self.accent, width=2)


class FadeEnvelopeCanvas(tk.Canvas):
    """Live visual trapezoid envelope showing Fade-In, Sustain, and Fade-Out shape."""

    def __init__(self, parent, height=46, bg="#060911"):
        super().__init__(parent, height=height, bg=bg, highlightthickness=1, highlightbackground="#243044")
        self.fin = 0.5
        self.fout = 0.5
        self.dur = 5.0
        self.bind("<Configure>", lambda _e: self.redraw())

    def update_envelope(self, fin: float, fout: float, dur: float):
        self.fin = max(0.0, float(fin))
        self.fout = max(0.0, float(fout))
        self.dur = max(0.1, float(dur))
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = max(80, self.winfo_width())
        h = max(38, self.winfo_height())
        pad_x, pad_y = 10, 6
        inner_w = w - 2 * pad_x
        top_y = pad_y
        bot_y = h - pad_y

        self.create_line(pad_x, (top_y + bot_y) / 2, w - pad_x, (top_y + bot_y) / 2, fill="#111827", dash=(2, 2))
        r_in = min(0.48, self.fin / self.dur) if self.dur > 0 else 0.0
        r_out = min(0.48, self.fout / self.dur) if self.dur > 0 else 0.0
        x0 = pad_x
        x1 = pad_x + r_in * inner_w
        x2 = w - pad_x - r_out * inner_w
        x3 = w - pad_x

        pts = [x0, bot_y, x1, top_y, x2, top_y, x3, bot_y]
        self.create_polygon(pts, fill="#0c3b2e", outline="")
        self.create_line(x0, bot_y, x1, top_y, x2, top_y, x3, bot_y, fill="#34d399", width=2)
        self.create_oval(x1 - 3, top_y - 3, x1 + 3, top_y + 3, fill="#38bdf8", outline="")
        self.create_oval(x2 - 3, top_y - 3, x2 + 3, top_y + 3, fill="#fbbf24", outline="")
        self.create_text(w // 2, bot_y - 8, text=f"FADE IN {self.fin:.2f}s   •   FADE OUT {self.fout:.2f}s", fill="#94a3b8", font=("Consolas", 7, "bold"))


class DynamicsMeterCanvas(tk.Canvas):
    """Live Headroom & Projected Gain Preview Meter (-48 dBFS to +6 dBFS)."""

    def __init__(self, parent, height=44, bg="#060911"):
        super().__init__(parent, height=height, bg=bg, highlightthickness=1, highlightbackground="#243044")
        self.peak_db = -48.0
        self.rms_db = -48.0
        self.gain_pct = 100.0
        self.soft_clip = True
        self.bind("<Configure>", lambda _e: self.redraw())

    def update_levels(self, peak_db: float, rms_db: float, gain_pct: float, soft_clip: bool):
        self.peak_db = float(peak_db)
        self.rms_db = float(rms_db)
        self.gain_pct = float(gain_pct)
        self.soft_clip = bool(soft_clip)
        self.redraw()

    def _db_to_x(self, db: float, w: int, pad: int) -> float:
        clamped = max(-48.0, min(6.0, db))
        return pad + ((clamped + 48.0) / 54.0) * max(10, w - 2 * pad)

    def redraw(self):
        self.delete("all")
        w = max(120, self.winfo_width())
        h = max(38, self.winfo_height())
        pad = 10

        gain_db = 20.0 * np.log10(max(1.0, self.gain_pct) / 100.0)
        proj_peak = self.peak_db + gain_db
        clipped = proj_peak > 0.0
        shown_peak = min(-0.35, proj_peak) if (clipped and self.soft_clip) else proj_peak

        for db, lbl in [(-42, "-42"), (-30, "-30"), (-18, "-18"), (-12, "-12"), (-6, "-6"), (-3, "-3"), (0, "0dB")]:
            x = self._db_to_x(db, w, pad)
            col = "#f43f5e" if db == 0 else "#475569"
            self.create_line(x, 4, x, h - 13, fill=col, width=1)
            self.create_text(x, h - 6, text=lbl, fill=col, font=("Consolas", 6))

        x_rms = self._db_to_x(self.rms_db + gain_db, w, pad)
        x_pk = self._db_to_x(shown_peak, w, pad)
        pk_col = "#10b981" if (clipped and self.soft_clip) else ("#f43f5e" if clipped else ("#f59e0b" if shown_peak > -3.0 else "#38bdf8"))

        self.create_rectangle(pad, 6, x_pk, 15, fill=pk_col, outline="")
        self.create_rectangle(pad, 18, x_rms, 24, fill="#0ea5e9", outline="")

        status = "LIMITER (-0.35 dB)" if (clipped and self.soft_clip) else ("CLIPPING!" if clipped else f"PEAK {shown_peak:+.1f} dB")
        self.create_text(w - pad, 10, anchor="e", text=status, fill=pk_col, font=("Consolas", 7, "bold"))


class VoiceEQCanvas(tk.Canvas):
    """Interactive 5-Band Parametric Voice EQ curve with draggable nodes."""

    BAND_LABELS = ("80 Hz", "250 Hz", "1 kHz", "3.5 kHz", "10 kHz")

    def __init__(self, parent, on_change=None, height=112, bg="#060911"):
        super().__init__(parent, height=height, bg=bg, highlightthickness=1, highlightbackground="#243044", cursor="hand2")
        self.gains = [0.0, 0.0, 0.0, 0.0, 0.0]
        self.on_change = on_change
        self._active_idx = None

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_active_idx", None))
        self.bind("<Double-Button-1>", self._on_double_click)

    def set_gains(self, gains):
        self.gains = [max(-12.0, min(12.0, float(g))) for g in gains[:5]]
        while len(self.gains) < 5:
            self.gains.append(0.0)
        self.redraw()

    def _node_xy(self, idx: int, w: int, h: int):
        pad_x, pad_y = 44, 14
        x = pad_x + (idx / 4.0) * max(20, w - 2 * pad_x)
        y = pad_y + ((12.0 - self.gains[idx]) / 24.0) * max(20, h - 2 * pad_y - 12)
        return x, y

    def _on_press(self, event):
        w, h = max(120, self.winfo_width()), max(60, self.winfo_height())
        best_i, best_d = 0, 1e9
        for i in range(5):
            nx, ny = self._node_xy(i, w, h)
            d = (nx - event.x) ** 2 + (ny - event.y) ** 2
            if d < best_d:
                best_d = d
                best_i = i
        self._active_idx = best_i
        self._update_from_y(best_i, event.y, h)

    def _on_drag(self, event):
        if self._active_idx is not None:
            h = max(60, self.winfo_height())
            self._update_from_y(self._active_idx, event.y, h)

    def _on_double_click(self, event):
        w, h = max(120, self.winfo_width()), max(60, self.winfo_height())
        best_i = min(range(5), key=lambda i: abs(self._node_xy(i, w, h)[0] - event.x))
        self.gains[best_i] = 0.0
        self.redraw()
        if self.on_change:
            self.on_change(list(self.gains))

    def _update_from_y(self, idx: int, y: int, h: int):
        pad_y = 14
        usable_h = max(20, h - 2 * pad_y - 12)
        ratio = max(0.0, min(1.0, (y - pad_y) / usable_h))
        self.gains[idx] = round((1.0 - ratio) * 24.0 - 12.0, 1)
        self.redraw()
        if self.on_change:
            self.on_change(list(self.gains))

    def redraw(self):
        self.delete("all")
        w = max(160, self.winfo_width())
        h = max(70, self.winfo_height())
        pad_x, pad_y = 44, 14
        bot_y = h - pad_y - 12
        mid_y = (pad_y + bot_y) / 2.0

        for y_pos, lbl, col, dash in [
            (pad_y, "+12 dB", "#475569", None),
            ((pad_y + mid_y) / 2, "+6 dB", "#1e293b", (2, 4)),
            (mid_y, "  0 dB", "#64748b", (3, 3)),
            ((mid_y + bot_y) / 2, "-6 dB", "#1e293b", (2, 4)),
            (bot_y, "-12 dB", "#475569", None),
        ]:
            self.create_line(pad_x, y_pos, w - pad_x, y_pos, fill="#111827" if col != "#64748b" else "#243044", dash=dash)
            self.create_text(20, y_pos, text=lbl, fill=col, font=("Consolas", 6))

        pts = [self._node_xy(i, w, h) for i in range(5)]
        xs = np.linspace(pts[0][0], pts[-1][0], 80)
        ys = np.interp(xs, [p[0] for p in pts], [p[1] for p in pts])

        poly_pts = [pts[0][0], mid_y]
        line_pts = []
        for x, y in zip(xs, ys):
            poly_pts.extend([float(x), float(y)])
            line_pts.extend([float(x), float(y)])
        poly_pts.extend([pts[-1][0], mid_y])

        self.create_polygon(poly_pts, fill="#0c4a6e", outline="")
        self.create_line(line_pts, fill="#38bdf8", width=2.5, smooth=True)

        for i, (nx, ny) in enumerate(pts):
            self.create_line(nx, pad_y, nx, bot_y, fill="#111827")
            col = "#34d399" if abs(self.gains[i]) > 0.1 else "#38bdf8"
            self.create_oval(nx - 6, ny - 6, nx + 6, ny + 6, fill=col, outline="#0f172a", width=2)
            self.create_text(nx, h - 8, text=self.BAND_LABELS[i], fill="#94a3b8", font=("Consolas", 7, "bold"))
            if abs(self.gains[i]) >= 0.2:
                ty = ny - 11 if ny > pad_y + 13 else ny + 11
                self.create_text(nx, ty, text=f"{self.gains[i]:+.1f} dB", fill="#f8fafc", font=("Consolas", 7, "bold"))


class AudioEditorComponent(tk.Frame):
    """Responsive, Zero-Clipping Pro DAW Voice Studio Editor Console."""

    def __init__(
        self,
        parent,
        get_audio_cb,
        apply_audio_cb,
        undo_cb=None,
        redo_cb=None,
        on_selection_cb=None,
        get_playhead_cb=None,
        zoom_selection_cb=None,
    ):
        super().__init__(parent, bg=Theme.BG_ROOT, relief="flat", bd=0)
        self.get_audio_cb = get_audio_cb
        self.apply_audio_cb = apply_audio_cb
        self.undo_cb = undo_cb
        self.redo_cb = redo_cb
        self.on_selection_cb = on_selection_cb
        self.get_playhead_cb = get_playhead_cb
        self.zoom_selection_cb = zoom_selection_cb

        self.state = {"sel_start": 0.0, "sel_end": 0.0, "playing": False}
        self._clip_peak_db = -48.0
        self._clip_rms_db = -48.0
        self._edit_count = 0
        self._selection_only = False
        self._active_module = "cut"

        # 1. Studio Master Header Bar
        hdr = tk.Frame(self, bg="#0f1522", padx=10, pady=4)
        hdr.pack(side="top", fill="x")
        tk.Frame(self, bg="#243044", height=1).pack(side="top", fill="x")

        self.lbl_hdr = tk.Label(
            hdr,
            text=f"● {_t('ed_title', 'VOICE STUDIO EDITOR')}",
            font=("Inter", 9, "bold"),
            fg="#38bdf8",
            bg="#0f1522",
        )
        self.lbl_hdr.pack(side="left")

        self.lbl_stats = tk.Label(
            hdr,
            text="DUR: 0.00s  |  44100 Hz  |  PEAK: -- dBFS  |  RMS: -- dBFS",
            font=Theme.FONT_MONO,
            fg="#94a3b8",
            bg="#0f1522",
        )
        self.lbl_stats.pack(side="left", padx=14)

        self._make_btn(hdr, "💾 Export Audio", self._do_export, bg="#0284c7", fg="#ffffff", padx=10).pack(side="right", padx=(4, 0))
        self.btn_redo = self._make_btn(hdr, "↪ Redo", self._do_redo, bg="#1e293b", fg="#e2e8f0", padx=8)
        self.btn_redo.pack(side="right", padx=2)
        self.btn_undo = self._make_btn(hdr, "↩ Undo", self._do_undo, bg="#1e293b", fg="#e2e8f0", padx=8)
        self.btn_undo.pack(side="right", padx=2)

        self.btn_scope = self._make_btn(hdr, "🎯 Scope: Whole Clip", self._toggle_scope, bg="#172033", fg="#34d399", padx=9)
        self.btn_scope.pack(side="right", padx=(2, 8))

        # 2. Selection & Playhead Transport Strip
        sel_strip = tk.Frame(self, bg="#090d16", pady=4, padx=10)
        sel_strip.pack(fill="x")
        tk.Frame(self, bg="#1e293b", height=1).pack(fill="x")

        self.var_start = tk.StringVar(value="0.00")
        self.var_end = tk.StringVar(value="0.00")

        self._make_btn(sel_strip, "[ In", self._mark_in_at_playhead, bg="#172033", fg="#22d3ee", padx=6).pack(side="left", padx=(0, 3))
        tk.Label(sel_strip, text=_t("ed_start_sec", "Start:"), bg="#090d16", fg="#22d3ee", font=Theme.FONT_LABEL).pack(side="left")
        ent_s = tk.Entry(sel_strip, textvariable=self.var_start, width=6, bg="#050811", fg="#22d3ee", insertbackground="#ffffff", font=Theme.FONT_MONO_BOLD, relief="flat", bd=1)
        ent_s.pack(side="left", padx=(4, 8))

        self._make_btn(sel_strip, "] Out", self._mark_out_at_playhead, bg="#172033", fg="#fbbf24", padx=6).pack(side="left", padx=(0, 3))
        tk.Label(sel_strip, text=_t("ed_end_sec", "End:"), bg="#090d16", fg="#fbbf24", font=Theme.FONT_LABEL).pack(side="left")
        ent_e = tk.Entry(sel_strip, textvariable=self.var_end, width=6, bg="#050811", fg="#fbbf24", insertbackground="#ffffff", font=Theme.FONT_MONO_BOLD, relief="flat", bd=1)
        ent_e.pack(side="left", padx=(4, 10))

        for ent in (ent_s, ent_e):
            ent.bind("<Return>", lambda _e: self._sync_selection_from_entries())
            ent.bind("<FocusOut>", lambda _e: self._sync_selection_from_entries())

        self._make_btn(sel_strip, "All", self._do_select_all, bg="#1e293b", fg="#cbd5e1", padx=7).pack(side="left", padx=2)
        self._make_btn(sel_strip, "🔍 Zoom Sel", self._do_zoom_selection, bg="#1e293b", fg="#38bdf8", padx=7).pack(side="left", padx=2)
        self._make_btn(sel_strip, "▶ Preview Sel", lambda: self._play_preview(True), bg="#059669", fg="#ffffff", padx=9).pack(side="left", padx=(6, 2))
        self._make_btn(sel_strip, "⏹", self._stop_preview, bg="#334155", fg="#ffffff", padx=6).pack(side="left")

        self.lbl_sel_dur = tk.Label(sel_strip, text="Selection: 0.00s", font=Theme.FONT_MONO_BOLD, fg="#fbbf24", bg="#090d16")
        self.lbl_sel_dur.pack(side="right")

        # 3. Horizontal Studio Module Pill Bar + Quick 1-Click Actions (Zero Clipping on Any Screen!)
        mod_bar = tk.Frame(self, bg="#0d1320", padx=10, pady=4)
        mod_bar.pack(fill="x")
        tk.Frame(self, bg="#243044", height=1).pack(fill="x")

        self._nav_btns = {}
        modules = [
            ("cut", "✂️ Cut & Arrange", "#38bdf8"),
            ("loud", "🎚️ Loudness & Fade", "#10b981"),
            ("eq", "🎛️ 5-Band Voice EQ", "#0ea5e9"),
            ("fx", "✨ Pitch, Speed & FX", "#f59e0b"),
        ]
        for key, title, accent in modules:
            b = tk.Button(
                mod_bar,
                text=title,
                command=lambda k=key: self.switch_module(k),
                bg="#172033" if key == "cut" else "#0d1320",
                fg=accent if key == "cut" else "#94a3b8",
                activebackground="#1e293b",
                activeforeground="#ffffff",
                font=("Inter", 8, "bold"),
                relief="flat",
                bd=0,
                padx=12,
                pady=4,
                cursor="hand2",
            )
            b.pack(side="left", padx=(0, 4))
            self._nav_btns[key] = (b, accent)

        # Quick 1-Click Pills on the right of the module bar
        self._make_btn(mod_bar, "⚡ Master (-14 LUFS)", lambda: self._apply_fx(lambda a, s: master_voice_audio(a, s, denoise=True, highpass=True, target_lufs=-14.0), "Mastered (-14 LUFS)"), bg="#059669", fg="#ffffff", padx=8, pady=3).pack(side="right", padx=(3, 0))
        self._make_btn(mod_bar, "🔊 +150%", lambda: self._apply_gain(150), bg="#172033", fg="#34d399", padx=8, pady=3).pack(side="right", padx=2)
        self._make_btn(mod_bar, "🗑️ Cut", self._do_cut, bg="#172033", fg="#fb7185", padx=8, pady=3).pack(side="right", padx=2)
        self._make_btn(mod_bar, "✂️ Trim", self._do_trim, bg="#172033", fg="#38bdf8", padx=8, pady=3).pack(side="right", padx=2)

        # 4. Scrollable Full-Width Workbench Stage (Auto-fits large screens, scrolls cleanly on small screens!)
        stage_wrap = tk.Frame(self, bg=Theme.BG_ROOT, padx=8, pady=4)
        stage_wrap.pack(fill="both", expand=True)

        self._stage_canvas = tk.Canvas(stage_wrap, bg=Theme.BG_SUBRACK, highlightthickness=1, highlightbackground="#243044")
        self._stage_scroll = tk.Scrollbar(stage_wrap, orient="vertical", command=self._stage_canvas.yview)
        self._stage_canvas.configure(yscrollcommand=self._stage_scroll.set)

        self._stage_canvas.pack(side="left", fill="both", expand=True)
        self.stage = tk.Frame(self._stage_canvas, bg=Theme.BG_SUBRACK, padx=12, pady=8)
        self._stage_win = self._stage_canvas.create_window((0, 0), window=self.stage, anchor="nw")

        def _on_stage_cfg(_e=None):
            self._stage_canvas.configure(scrollregion=self._stage_canvas.bbox("all"))
            req_h = self.stage.winfo_reqheight()
            vis_h = self._stage_canvas.winfo_height()
            if req_h > vis_h + 2 and vis_h > 20:
                if not self._stage_scroll.winfo_ismapped():
                    self._stage_scroll.pack(side="right", fill="y")
            else:
                if self._stage_scroll.winfo_ismapped():
                    self._stage_scroll.pack_forget()

        self.stage.bind("<Configure>", _on_stage_cfg)
        self._stage_canvas.bind(
            "<Configure>",
            lambda e: (
                self._stage_canvas.itemconfigure(self._stage_win, width=e.width),
                _on_stage_cfg(),
            ),
        )

        self._module_frames = {}
        self._build_cut_module()
        self._build_loudness_module()
        self._build_eq_module()
        self._build_fx_module()
        self.switch_module("cut")

        # 5. Studio Status Footer
        self.lbl_status = tk.Label(
            self,
            text="Shortcuts: Ctrl+Z Undo • Ctrl+Y Redo • Drag on Master Waveform above to select range • Toggle Scope for Selection-Only FX",
            font=("Inter", 7),
            fg="#64748b",
            bg=Theme.BG_ROOT,
            anchor="w",
            padx=10,
            pady=2,
        )
        self.lbl_status.pack(fill="x")

        try:
            enable_drag_and_drop(self, lambda files: self._merge_path(files[0]) if files else None)
        except Exception:
            pass

    def _build_cut_module(self):
        f = tk.Frame(self.stage, bg=Theme.BG_SUBRACK)
        self._module_frames["cut"] = f

        cols = tk.Frame(f, bg=Theme.BG_SUBRACK)
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1, uniform="cut_cols")
        cols.columnconfigure(1, weight=1, uniform="cut_cols")

        # Left column: Region Operations
        left = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(left, text="✂️ REGION CUT, TRIM & SILENCE", bg="#0f1522", fg="#38bdf8", font=("Inter", 8, "bold")).pack(anchor="w", pady=(0, 6))

        g = tk.Frame(left, bg="#0f1522")
        g.pack(fill="x")
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=1)
        self._make_btn(g, f"✂️ {_t('ed_btn_trim', 'Keep Selection (Trim)')}", self._do_trim, bg="#0284c7", fg="#ffffff", pady=5).grid(row=0, column=0, sticky="ew", padx=(0, 3), pady=2)
        self._make_btn(g, f"🗑️ {_t('ed_btn_cut', 'Cut Out Selection')}", self._do_cut, bg="#be123c", fg="#ffffff", pady=5).grid(row=0, column=1, sticky="ew", padx=(3, 0), pady=2)
        self._make_btn(g, "🔇 Mute Selection (Silence)", self._do_silence, bg="#1e293b", fg="#e2e8f0", pady=4).grid(row=1, column=0, sticky="ew", padx=(0, 3), pady=2)
        self._make_btn(g, "📋 Duplicate Selection", self._do_duplicate, bg="#1e293b", fg="#e2e8f0", pady=4).grid(row=1, column=1, sticky="ew", padx=(3, 0), pady=2)

        ins_row = tk.Frame(left, bg="#0f1522")
        ins_row.pack(fill="x", pady=(6, 0))
        self.var_sil_dur = tk.DoubleVar(value=0.5)
        tk.Label(ins_row, text="Insert Silence (s):", bg="#0f1522", fg=Theme.TEXT_MUTED, font=Theme.FONT_SMALL).pack(side="left")
        tk.Entry(ins_row, textvariable=self.var_sil_dur, width=5, bg="#050811", fg="#38bdf8", font=Theme.FONT_MONO, relief="flat").pack(side="left", padx=6)
        self._make_btn(ins_row, "⏸ Insert at Start", self._do_insert_silence, bg="#1e293b", fg="#38bdf8", padx=8, pady=3).pack(side="left")

        self._make_btn(left, _t("ed_btn_silence", "✂️ Auto-Trim Leading / Trailing Silence"), lambda: self._apply_fx(lambda a, s: trim_silence(a, s, -40.0), "Trimmed silence", allow_scope=False), bg="#1e293b", fg="#34d399", pady=4).pack(fill="x", pady=(6, 0))

        # Right column: Merge & Drag-Drop Deck
        right = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        tk.Label(right, text="➕ CROSSFADE & MULTI-FILE MERGE", bg="#0f1522", fg="#34d399", font=("Inter", 8, "bold")).pack(anchor="w", pady=(0, 6))

        self.var_crossfade = tk.DoubleVar(value=15.0)
        cf_hdr = tk.Frame(right, bg="#0f1522")
        cf_hdr.pack(fill="x")
        tk.Label(cf_hdr, text="Crossfade Smoothness:", bg="#0f1522", fg=Theme.TEXT_MAIN, font=Theme.FONT_SMALL).pack(side="left")
        self.lbl_cf_val = tk.Label(cf_hdr, text="15 ms", bg="#0f1522", fg="#34d399", font=Theme.FONT_MONO_BOLD)
        self.lbl_cf_val.pack(side="right")

        self.fader_cf = StudioFader(right, from_=0, to=200, value=15, resolution=5, accent="#10b981", command=self._on_cf_slide, height=22, bg="#0f1522")
        self.fader_cf.pack(fill="x", pady=(2, 8))

        self._make_btn(right, _t("ed_btn_merge", "➕ Append / Merge Audio File..."), self._do_merge, bg="#059669", fg="#ffffff", pady=6).pack(fill="x")
        tk.Label(
            right,
            text="📥 Drag & Drop any WAV, MP3, FLAC, OGG, M4A, or MP4 file onto this editor to append with smooth crossfade.",
            bg="#0f1522",
            fg="#64748b",
            font=("Inter", 7),
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    def _build_loudness_module(self):
        f = tk.Frame(self.stage, bg=Theme.BG_SUBRACK)
        self._module_frames["loud"] = f

        cols = tk.Frame(f, bg=Theme.BG_SUBRACK)
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=3, uniform="loud_cols")
        cols.columnconfigure(1, weight=2, uniform="loud_cols")

        # Left: Gain + Transparent Limiter + Live Headroom Meter
        left = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.dyn_meter = DynamicsMeterCanvas(left, height=44)
        self.dyn_meter.pack(fill="x", pady=(0, 6))

        self.var_gain = tk.IntVar(value=150)
        self.var_softclip = tk.BooleanVar(value=True)

        gv_top = tk.Frame(left, bg="#0f1522")
        gv_top.pack(fill="x")
        tk.Label(gv_top, text="Clean Vocal Gain:", bg="#0f1522", fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
        self.lbl_gain_pct = tk.Label(gv_top, text="150%", bg="#0f1522", fg="#38bdf8", font=Theme.FONT_MONO_BOLD)
        self.lbl_gain_pct.pack(side="left", padx=(6, 4))
        self.lbl_db_eq = tk.Label(gv_top, text="+3.5 dB", font=Theme.FONT_MONO_BOLD, fg="#34d399", bg="#0f1522")
        self.lbl_db_eq.pack(side="left")
        self._make_btn(gv_top, _t("ed_btn_apply_vol", "Apply Gain"), self._apply_gain, bg="#0284c7", fg="#ffffff", padx=10, pady=2).pack(side="right")

        self.fader_gain = StudioFader(left, from_=10, to=400, value=150, resolution=5, accent="#38bdf8", command=self._on_gain_slide, height=22, bg="#0f1522")
        self.fader_gain.pack(fill="x", pady=(3, 5))

        gp_row = tk.Frame(left, bg="#0f1522")
        gp_row.pack(fill="x", pady=(0, 5))
        for pct in (50, 100, 150, 200, 250, 300):
            self._make_btn(gp_row, f"{pct}%", lambda p=pct: self._apply_gain(p), bg="#1e293b", fg="#e2e8f0", font=("Consolas", 8, "bold"), padx=4, pady=2).pack(side="left", padx=1, expand=True, fill="x")

        tk.Checkbutton(
            left,
            text="Transparent Lookahead Limiter (Zero Distortion / Natural Voice Tone)",
            variable=self.var_softclip,
            command=self._refresh_dynamics_meter,
            bg="#0f1522",
            fg="#94a3b8",
            selectcolor="#050811",
            activebackground="#0f1522",
            font=("Inter", 7),
        ).pack(anchor="w")

        # Right: Fade Envelope + Broadcast Master
        right = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.fade_canvas = FadeEnvelopeCanvas(right, height=46)
        self.fade_canvas.pack(fill="x", pady=(0, 6))

        fd_row = tk.Frame(right, bg="#0f1522")
        fd_row.pack(fill="x", pady=(0, 6))
        self.var_fin = tk.DoubleVar(value=0.5)
        self.var_fout = tk.DoubleVar(value=0.5)
        tk.Label(fd_row, text="In (s):", bg="#0f1522", fg=Theme.TEXT_MUTED, font=Theme.FONT_SMALL).pack(side="left")
        e_in = tk.Entry(fd_row, textvariable=self.var_fin, width=4, bg="#050811", fg="#38bdf8", font=Theme.FONT_MONO, relief="flat")
        e_in.pack(side="left", padx=(2, 6))
        tk.Label(fd_row, text="Out (s):", bg="#0f1522", fg=Theme.TEXT_MUTED, font=Theme.FONT_SMALL).pack(side="left")
        e_out = tk.Entry(fd_row, textvariable=self.var_fout, width=4, bg="#050811", fg="#fbbf24", font=Theme.FONT_MONO, relief="flat")
        e_out.pack(side="left", padx=(2, 6))
        for ent in (e_in, e_out):
            ent.bind("<KeyRelease>", lambda _e: self._refresh_fade_preview())
        self._make_btn(fd_row, "Apply Fade", lambda: self._apply_fx(lambda a, s: fade_audio(a, s, self.var_fin.get(), self.var_fout.get()), "Applied Fade In/Out"), bg="#0284c7", fg="#ffffff", padx=8, pady=2).pack(side="right")

        self._make_btn(right, _t("ed_btn_norm", "📏 Peak Normalize (-1.0 dBFS)"), lambda: self._apply_fx(lambda a, s: normalize_peak(a, -1.0), "Normalized to -1.0 dBFS"), bg="#1e293b", fg="#e2e8f0", pady=4).pack(fill="x", pady=2)
        self._make_btn(right, "⚡ One-Click Broadcast Master (-14 LUFS)", lambda: self._apply_fx(lambda a, s: master_voice_audio(a, s, denoise=True, highpass=True, target_lufs=-14.0), "Mastered (-14 LUFS Broadcast)"), bg="#059669", fg="#ffffff", pady=5).pack(fill="x", pady=2)

    def _build_eq_module(self):
        f = tk.Frame(self.stage, bg=Theme.BG_SUBRACK)
        self._module_frames["eq"] = f

        top = tk.Frame(f, bg=Theme.BG_SUBRACK)
        top.pack(fill="x", pady=(0, 4))
        tk.Label(top, text="🎛️ 5-BAND PARAMETRIC VOICE EQUALIZER (Drag Nodes • Double-Click to Reset)", bg=Theme.BG_SUBRACK, fg="#38bdf8", font=("Inter", 8, "bold")).pack(side="left")
        self._make_btn(top, "✓ Apply EQ Curve", self._apply_eq, bg="#0284c7", fg="#ffffff", padx=12, pady=3).pack(side="right")

        self.eq_canvas = VoiceEQCanvas(f, height=112)
        self.eq_canvas.pack(fill="both", expand=True, pady=(0, 6))

        p_row = tk.Frame(f, bg=Theme.BG_SUBRACK)
        p_row.pack(fill="x")
        tk.Label(p_row, text="PRESETS:", bg=Theme.BG_SUBRACK, fg="#64748b", font=("Inter", 7, "bold")).pack(side="left", padx=(0, 6))
        for name in ("Flat", "Podcast", "Warm", "Crisp", "Radio", "Deep"):
            self._make_btn(p_row, name, lambda n=name: self._select_eq_preset(n), bg="#1e293b", fg="#e2e8f0", padx=10, pady=3).pack(side="left", padx=2)

    def _build_fx_module(self):
        f = tk.Frame(self.stage, bg=Theme.BG_SUBRACK)
        self._module_frames["fx"] = f

        cols = tk.Frame(f, bg=Theme.BG_SUBRACK)
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1, uniform="fx_cols")
        cols.columnconfigure(1, weight=1, uniform="fx_cols")

        # Left: Speed + Pitch Shift
        left = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.var_spd = tk.DoubleVar(value=1.0)
        sp_top = tk.Frame(left, bg="#0f1522")
        sp_top.pack(fill="x")
        tk.Label(sp_top, text="Tempo / Speed:", bg="#0f1522", fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
        self.lbl_spd_val = tk.Label(sp_top, text="1.00x", bg="#0f1522", fg="#f59e0b", font=Theme.FONT_MONO_BOLD)
        self.lbl_spd_val.pack(side="left", padx=6)
        self._make_btn(sp_top, "Apply Speed", lambda: self._apply_fx(lambda a, s: change_speed(a, self.var_spd.get()), f"Speed: {self.var_spd.get():.2f}x"), bg="#0284c7", fg="#ffffff", padx=8, pady=2).pack(side="right")

        self.fader_spd = StudioFader(left, from_=0.5, to=2.0, value=1.0, resolution=0.05, accent="#f59e0b", command=self._on_spd_slide, height=22, bg="#0f1522")
        self.fader_spd.pack(fill="x", pady=(2, 8))

        self.var_pitch = tk.DoubleVar(value=0.0)
        pt_top = tk.Frame(left, bg="#0f1522")
        pt_top.pack(fill="x")
        tk.Label(pt_top, text="Pitch Shift (Keeps Speed):", bg="#0f1522", fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
        self.lbl_pitch_val = tk.Label(pt_top, text="+0.0 st", bg="#0f1522", fg="#38bdf8", font=Theme.FONT_MONO_BOLD)
        self.lbl_pitch_val.pack(side="left", padx=6)
        self._make_btn(pt_top, "Apply Pitch", lambda: self._apply_fx(lambda a, s: shift_pitch(a, s, self.var_pitch.get()), f"Pitch shifted: {self.var_pitch.get():+.1f} st"), bg="#0284c7", fg="#ffffff", padx=8, pady=2).pack(side="right")

        self.fader_pitch = StudioFader(left, from_=-12.0, to=12.0, value=0.0, resolution=0.5, accent="#38bdf8", command=self._on_pitch_slide, height=22, bg="#0f1522")
        self.fader_pitch.pack(fill="x", pady=(2, 0))

        # Right: Studio Reverb + Cleanup FX
        right = tk.Frame(cols, bg="#0f1522", padx=12, pady=8, highlightthickness=1, highlightbackground="#1e293b")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.var_reverb_wet = tk.DoubleVar(value=25.0)
        rv_top = tk.Frame(right, bg="#0f1522")
        rv_top.pack(fill="x")
        tk.Label(rv_top, text="Studio Room Reverb:", bg="#0f1522", fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
        self.lbl_rv_val = tk.Label(rv_top, text="25%", bg="#0f1522", fg="#34d399", font=Theme.FONT_MONO_BOLD)
        self.lbl_rv_val.pack(side="left", padx=6)
        self._make_btn(rv_top, "Apply Reverb", lambda: self._apply_fx(lambda a, s: apply_reverb_echo(a, s, delay_ms=85.0, decay=0.35, wet=self.var_reverb_wet.get() / 100.0), f"Applied Studio Reverb ({int(self.var_reverb_wet.get())}%)"), bg="#059669", fg="#ffffff", padx=8, pady=2).pack(side="right")

        self.fader_rv = StudioFader(right, from_=0, to=80, value=25, resolution=5, accent="#10b981", command=self._on_rv_slide, height=22, bg="#0f1522")
        self.fader_rv.pack(fill="x", pady=(2, 8))

        self._make_btn(right, "🔇 80 Hz Rumble / Wind Cut (High-Pass)", lambda: self._apply_fx(lambda a, s: highpass_filter(a, s, 80.0), "Applied 80 Hz High-Pass"), bg="#1e293b", fg="#e2e8f0", pady=3).pack(fill="x", pady=2)
        self._make_btn(right, "✨ Spectral Noise Gate & De-Esser", lambda: self._apply_fx(lambda a, s: deess_filter(spectral_noise_gate(a, s), s), "Applied Noise Gate & De-Esser"), bg="#1e293b", fg="#e2e8f0", pady=3).pack(fill="x", pady=2)
        self._make_btn(right, f"⏪ {_t('ed_btn_rev', 'Reverse Audio Clip')}", lambda: self._apply_fx(lambda a, s: reverse_audio(a), "Reversed audio"), bg="#1e293b", fg="#e2e8f0", pady=3).pack(fill="x", pady=2)

    def switch_module(self, key: str):
        self._active_module = key
        for k, frm in self._module_frames.items():
            if k == key:
                frm.pack(fill="both", expand=True)
            else:
                frm.pack_forget()
        for k, (btn, accent) in self._nav_btns.items():
            if k == key:
                btn.config(bg="#172033", fg=accent)
            else:
                btn.config(bg="#0d1320", fg="#94a3b8")
        self.stage.update_idletasks()
        self._stage_canvas.configure(scrollregion=self._stage_canvas.bbox("all"))
        self._stage_canvas.yview_moveto(0.0)

    def _toggle_scope(self):
        self._selection_only = not self._selection_only
        if self._selection_only:
            self.btn_scope.config(text="🎯 Scope: Selection Only", fg="#fbbf24", bg="#2a1f0d")
        else:
            self.btn_scope.config(text="🎯 Scope: Whole Clip", fg="#34d399", bg="#172033")

    def _make_btn(self, parent, text, command, bg="#1e293b", fg="#e2e8f0", font=None, padx=8, pady=3) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground="#0ea5e9",
            activeforeground="#ffffff",
            font=font or Theme.FONT_LABEL,
            relief="flat",
            bd=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
        )

    def _on_cf_slide(self, val):
        self.var_crossfade.set(float(val))
        self.lbl_cf_val.config(text=f"{int(round(val))} ms")

    def _on_gain_slide(self, val=None):
        pct = max(1, int(round(float(val if val is not None else self.var_gain.get()))))
        self.var_gain.set(pct)
        db = 20.0 * np.log10(pct / 100.0)
        self.lbl_gain_pct.config(text=f"{pct}%")
        self.lbl_db_eq.config(text=f"{db:+.1f} dB")
        self._refresh_dynamics_meter()

    def _on_spd_slide(self, val):
        v = round(float(val), 2)
        self.var_spd.set(v)
        self.lbl_spd_val.config(text=f"{v:.2f}x")

    def _on_pitch_slide(self, val):
        v = round(float(val), 1)
        self.var_pitch.set(v)
        self.lbl_pitch_val.config(text=f"{v:+.1f} st")

    def _on_rv_slide(self, val):
        v = int(round(float(val)))
        self.var_reverb_wet.set(v)
        self.lbl_rv_val.config(text=f"{v}%")

    def _refresh_dynamics_meter(self):
        self.dyn_meter.update_levels(
            self._clip_peak_db,
            self._clip_rms_db,
            self.var_gain.get(),
            self.var_softclip.get(),
        )

    def _refresh_fade_preview(self):
        try:
            fin = float(self.var_fin.get())
            fout = float(self.var_fout.get())
        except Exception:
            return
        _, _, cur_dur = self.get_audio_cb()
        self.fade_canvas.update_envelope(fin, fout, max(0.2, cur_dur or 5.0))

    def _select_eq_preset(self, name: str):
        gains = EQ_PRESETS.get(name, EQ_PRESETS["Flat"])
        self.eq_canvas.set_gains(gains)
        self.lbl_status.config(text=f"Loaded EQ preset: {name} (click Apply EQ Curve to render)")

    def _apply_eq(self):
        gains = list(self.eq_canvas.gains)
        self._apply_fx(lambda a, s: apply_eq_5band(a, s, gains), "Applied 5-Band Voice EQ")

    def _mark_in_at_playhead(self):
        if self.get_playhead_cb:
            t = float(self.get_playhead_cb())
            e = max(t, self.state["sel_end"])
            self.set_selection_range(t, e)
            if self.on_selection_cb:
                self.on_selection_cb(self.state["sel_start"], self.state["sel_end"])

    def _mark_out_at_playhead(self):
        if self.get_playhead_cb:
            t = float(self.get_playhead_cb())
            s = min(t, self.state["sel_start"])
            self.set_selection_range(s, t)
            if self.on_selection_cb:
                self.on_selection_cb(self.state["sel_start"], self.state["sel_end"])

    def _do_zoom_selection(self):
        if self.zoom_selection_cb:
            self.zoom_selection_cb(self.state["sel_start"], self.state["sel_end"])

    def set_selection_range(self, start_sec: float, end_sec: float):
        """Called when the user drags a selection directly on the Master Oscilloscope."""
        _, _, cur_dur = self.get_audio_cb()
        s = max(0.0, min(cur_dur, float(start_sec)))
        e = max(s, min(cur_dur, float(end_sec)))
        self.state["sel_start"] = s
        self.state["sel_end"] = e
        self.var_start.set(f"{s:.2f}")
        self.var_end.set(f"{e:.2f}")
        self.lbl_sel_dur.config(text=f"Selection: {max(0.0, e - s):.2f}s ({s:.2f}s → {e:.2f}s)")

    def refresh_i18n(self):
        self.lbl_hdr.config(text=f"● {_t('ed_title', 'VOICE STUDIO EDITOR')}")

    def refresh_from_audio(self):
        cur, cur_sr, cur_dur = self.get_audio_cb()
        if cur is not None and len(cur) > 0:
            pk = float(np.max(np.abs(cur)))
            rms = float(np.sqrt(np.mean(cur * cur)))
            self._clip_peak_db = 20.0 * np.log10(max(1e-7, pk))
            self._clip_rms_db = 20.0 * np.log10(max(1e-7, rms))
            self.lbl_stats.config(
                text=f"DUR: {cur_dur:.2f}s  |  {cur_sr} Hz  |  PEAK: {self._clip_peak_db:.1f} dBFS  |  RMS: {self._clip_rms_db:.1f} dBFS"
            )
        else:
            self._clip_peak_db = -48.0
            self._clip_rms_db = -48.0
            self.lbl_stats.config(text="DUR: 0.00s  |  44100 Hz  |  PEAK: -- dBFS  |  RMS: -- dBFS")
        if self.state["sel_end"] <= self.state["sel_start"] or self.state["sel_end"] > cur_dur:
            self.state["sel_start"] = 0.0
            self.state["sel_end"] = cur_dur
        self.var_start.set(f"{self.state['sel_start']:.2f}")
        self.var_end.set(f"{self.state['sel_end']:.2f}")
        self.lbl_sel_dur.config(
            text=f"Selection: {max(0.0, self.state['sel_end'] - self.state['sel_start']):.2f}s ({self.state['sel_start']:.2f}s → {self.state['sel_end']:.2f}s)"
        )
        self._refresh_dynamics_meter()
        self._refresh_fade_preview()
        if self.on_selection_cb:
            self.on_selection_cb(self.state["sel_start"], self.state["sel_end"])

    def _sync_selection_from_entries(self):
        _, _, cur_dur = self.get_audio_cb()
        s, e = self._parse_range()
        if s is None:
            return
        self.state["sel_start"] = max(0.0, min(cur_dur, s))
        self.state["sel_end"] = max(self.state["sel_start"], min(cur_dur, e))
        self.refresh_from_audio()

    def _ensure_audio(self) -> bool:
        cur, _, _ = self.get_audio_cb()
        if cur is None or len(cur) == 0:
            messagebox.showinfo(_t("ed_title", "Voice Studio Editor"), _t("ed_no_audio", "Please open or record audio first."), parent=self.winfo_toplevel())
            return False
        return True

    def _commit(self, new_audio, new_sr, msg):
        self._edit_count += 1
        self.apply_audio_cb(new_audio, new_sr, msg)
        _, _, new_dur = self.get_audio_cb()
        self.state["sel_start"] = 0.0
        self.state["sel_end"] = new_dur
        self.lbl_status.config(text=f"✓ {msg}")
        self.refresh_from_audio()

    def _apply_fx(self, fn, msg, allow_scope: bool = True):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        if allow_scope and self._selection_only:
            s, e = self._parse_range()
            if s is not None and e > s + 0.02:
                out = apply_to_selection(cur, cur_sr, s, e, fn)
                self._commit(out, cur_sr, f"{msg} [Selection {s:.2f}s-{e:.2f}s]")
                return
        self._commit(fn(cur, cur_sr), cur_sr, msg)

    def _apply_gain(self, pct=None):
        if not self._ensure_audio():
            return
        val = pct if pct is not None else self.var_gain.get()
        self.fader_gain.set(val)
        self._on_gain_slide(val)
        self._apply_fx(
            lambda a, s: adjust_volume(a, val, soft_clip=self.var_softclip.get()),
            f"Applied volume gain: {val}%",
        )

    def _parse_range(self):
        try:
            return float(self.var_start.get()), float(self.var_end.get())
        except ValueError:
            messagebox.showwarning("Invalid Range", "Enter numeric start and end times in seconds.", parent=self.winfo_toplevel())
            return None, None

    def _do_trim(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        s, e = self._parse_range()
        if s is not None:
            self._commit(trim_audio(cur, cur_sr, s, e), cur_sr, f"Trimmed audio to {s:.2f}s - {e:.2f}s")

    def _do_cut(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        s, e = self._parse_range()
        if s is not None:
            self._commit(cut_range(cur, cur_sr, s, e), cur_sr, f"Cut range {s:.2f}s - {e:.2f}s")

    def _do_silence(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        s, e = self._parse_range()
        if s is not None:
            self._commit(silence_range(cur, cur_sr, s, e), cur_sr, f"Muted range {s:.2f}s - {e:.2f}s")

    def _do_duplicate(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        s, e = self._parse_range()
        if s is not None:
            self._commit(duplicate_range(cur, cur_sr, s, e), cur_sr, f"Duplicated range {s:.2f}s - {e:.2f}s")

    def _do_insert_silence(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        s, _ = self._parse_range()
        if s is None:
            return
        try:
            dur = max(0.05, float(self.var_sil_dur.get()))
        except ValueError:
            dur = 0.5
        self._commit(insert_silence(cur, cur_sr, s, dur), cur_sr, f"Inserted {dur:.2f}s silence at {s:.2f}s")

    def _merge_path(self, path):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        try:
            other, other_sr, _ = AudioLoader.load_audio(path)
            if other_sr != cur_sr and len(other) > 1:
                new_len = max(1, int(round(len(other) * (cur_sr / float(other_sr)))))
                other = np.interp(np.linspace(0, len(other) - 1, new_len), np.arange(len(other)), other).astype(np.float32)
            merged = merge_audio(cur, other, cur_sr, crossfade_ms=self.var_crossfade.get())
            self._commit(merged, cur_sr, f"Merged: {os.path.basename(path)}")
        except Exception as exc:
            messagebox.showerror("Merge Failed", f"Could not load/merge file:\n{exc}", parent=self.winfo_toplevel())

    def _do_merge(self):
        if not self._ensure_audio():
            return
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(),
            title="Select Audio/Video to Append / Merge",
            filetypes=[("Audio & Video", "*.wav *.mp3 *.flac *.ogg *.m4a *.aac *.mp4 *.mov"), ("All Files", "*.*")],
        )
        if path:
            self._merge_path(path)

    def _do_select_all(self):
        _, _, cur_dur = self.get_audio_cb()
        self.state["sel_start"] = 0.0
        self.state["sel_end"] = cur_dur
        self.refresh_from_audio()

    def _do_undo(self):
        if self.undo_cb and self.undo_cb():
            self.lbl_status.config(text="↩ Undid last edit.")
            self.refresh_from_audio()

    def _do_redo(self):
        if self.redo_cb and self.redo_cb():
            self.lbl_status.config(text="↪ Redid audio edit.")
            self.refresh_from_audio()

    def _play_preview(self, selection_only=False):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        clip = cur
        if selection_only:
            s, e = self._parse_range()
            if s is not None:
                clip = trim_audio(cur, cur_sr, s, e)
        self.state["playing"] = True

        def _worker():
            try:
                import sounddevice as sd
                sd.stop()
                sd.play(clip, cur_sr)
            except Exception:
                pass
        threading.Thread(target=_worker, daemon=True).start()

    def _stop_preview(self):
        self.state["playing"] = False
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass

    def _do_export(self):
        if not self._ensure_audio():
            return
        cur, cur_sr, _ = self.get_audio_cb()
        out_path = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Export Edited Studio Audio",
            defaultextension=".wav",
            filetypes=[("WAV Studio Master", "*.wav"), ("FLAC Lossless", "*.flac"), ("MP3 Audio", "*.mp3"), ("OGG Vorbis", "*.ogg")],
        )
        if not out_path:
            return
        try:
            export_mastered_audio(cur, cur_sr, out_path)
            self.lbl_status.config(text=f"✓ Exported: {os.path.basename(out_path)}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc), parent=self.winfo_toplevel())
