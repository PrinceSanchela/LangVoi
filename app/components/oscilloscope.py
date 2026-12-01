"""
Master Audio Oscilloscope & Waveform Display Component for LangVoi Voice Studio Pro.
Features:
- Vectorized NumPy Peak Envelope + RMS Acoustic Energy Core (60+ FPS Zoom & Pan).
- Persistent Canvas Item Pool (zero flicker, zero delete("all") during zoom/scroll).
- Interactive Map-Style Zoom Engine (Mouse Wheel zoom centered at cursor, 1.0x to 64.0x).
- Professional DAW Overview Minimap & Movable Viewport Slider Track (cached full-file lens).
- Dedicated Hand Tool / Waveform Shifting Mode (Left-drag, Right-drag, Middle-drag, Shift+Wheel).
- Precision Non-Clipping Time Ruler with adaptive sub-second timecodes.
- Studio Decibel Ruler (+0dB to -0dB with color-coded headroom metrics).
- High-Visibility 60-FPS Laser Playhead with active-transient highlight & auto-follow.
- Real-Time Live Microphone Recording Waveform (Peak + RMS scrolling/expanding view).
- Interactive Click-to-Play, Click-and-Drag Audio Scrubbing, and Hover Timestamp Tracking.
"""

import tkinter as tk
import numpy as np
from app.theme import Theme
from core.i18n import t as _t


class OscilloscopeComponent(tk.Frame):
    MAX_ZOOM = 64.0
    MAX_BARS = 800
    OVERVIEW_BARS = 400

    def __init__(self, parent, on_seek_callback=None, on_zoom_callback=None, on_shift_callback=None):
        super().__init__(parent, bg=Theme.BG_OSCILLOSCOPE, relief="sunken", bd=2)
        self.on_seek = on_seek_callback
        self.on_zoom = on_zoom_callback
        self.on_shift = on_shift_callback
        self.audio_raw = None
        self.duration = 0.0
        self.current_sec = 0.0

        # Cached audio metrics for ultra-fast zoom/pan
        self._max_sig = 1.0
        self._overview_peaks = None
        self._coarse_peaks = None
        self._coarse_rms = None
        self._coarse_len = 0

        # Persistent canvas item pools
        self.bar_items_peak = []
        self.bar_items_rms = []
        self.bar_x_coords = []
        self.last_highlight_idx = -1
        self._active_pulse_idx = -1
        self._canvas_w = 0
        self._canvas_h = 0
        self._overview_w = 0
        self._overview_rendered = False
        self._static_built = False

        # Live Recording State
        self._is_recording = False
        self._rec_buckets = []  # list of (peak, rms)
        self._rec_duration = 0.0

        # Zoom & Navigation State (Google Maps / DAW Style)
        self.zoom_level = 1.0       # 1.0x (full view) up to 64.0x
        self.view_offset = 0.0      # Start time of visible window in seconds
        self._pan_start_x = 0
        self._pan_start_offset = 0.0
        self._is_panning = False
        self.tool_mode = "pointer"  # "pointer" (scrub/seek) or "hand" (direct left-drag pan/shift)
        self.amp_scale = 1.0        # Vertical amplitude zoom (0.2x to 8.0x)

        # Overview Minimap state
        self._overview_dragging = False
        self._overview_drag_start_x = 0
        self._overview_drag_start_offset = 0.0

        # Coalesced redraw scheduling for ultra-smooth rapid wheel/drag
        self._redraw_pending = False
        self._redraw_after_id = None
        self.bind("<Destroy>", self._on_destroy)

        # Assembly: Left dB ruler + Center Waveform canvas
        self.db_ruler = tk.Frame(self, bg="#070a12", width=38)
        self.db_ruler.pack(side="left", fill="y")

        db_scales = [
            ("+0dB", "#f43f5e"),
            ("-6dB", "#f59e0b"),
            ("0", "#38bdf8"),
            ("-6dB", "#f59e0b"),
            ("-0dB", "#f43f5e")
        ]
        for val, col in db_scales:
            tk.Label(
                self.db_ruler, text=val, font=("Consolas", 7, "bold" if val == "0" else "normal"),
                fg=col, bg="#070a12"
            ).pack(expand=True, anchor="e", padx=2)

        # Waveform Canvas area
        self.canvas_wrap = tk.Frame(self, bg=Theme.BG_OSCILLOSCOPE)
        self.canvas_wrap.pack(side="left", fill="both", expand=True)

        # 1. Upper Time Ruler (Height 22px - non-clipping studio timecodes)
        self.time_ruler = tk.Canvas(self.canvas_wrap, bg="#0b0f19", height=22, highlightthickness=0)
        self.time_ruler.pack(side="top", fill="x")

        # 2. DAW Overview Minimap & Movable Viewport Slider Track (Height 16px)
        self.overview_canvas = tk.Canvas(
            self.canvas_wrap, bg="#050811", height=16,
            highlightthickness=0, cursor="hand2"
        )
        self.overview_canvas.pack(side="top", fill="x")

        # 3. Main Waveform Canvas (flexible responsive height)
        self.canvas = tk.Canvas(
            self.canvas_wrap, bg=Theme.BG_OSCILLOSCOPE, height=122,
            highlightthickness=0, cursor="crosshair"
        )
        self.canvas.pack(side="top", fill="both", expand=True)

        # Bind events on canvas: Resize, Click/Scrub, Hover, Map Zoom & Pan
        self.canvas.bind("<Configure>", lambda e: self.redraw(full_rebuild=True))
        self.canvas.bind("<Button-1>", self._handle_click)
        self.canvas.bind("<B1-Motion>", self._handle_drag)
        self.canvas.bind("<ButtonRelease-1>", self._handle_release)
        self.canvas.bind("<Motion>", self._handle_hover)
        self.canvas.bind("<Leave>", self._handle_leave)
        self.canvas.bind("<Double-Button-1>", lambda e: self.zoom_reset())

        # Zoom bindings (Mouse wheel & Linux buttons)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", lambda e: self._zoom_step(1.25, e.x))
        self.canvas.bind("<Button-5>", lambda e: self._zoom_step(0.8, e.x))

        self.time_ruler.bind("<MouseWheel>", self._on_mousewheel)
        self.time_ruler.bind("<Button-4>", lambda e: self._zoom_step(1.25, e.x))
        self.time_ruler.bind("<Button-5>", lambda e: self._zoom_step(0.8, e.x))
        self.time_ruler.bind("<Button-1>", self._handle_ruler_click)
        self.time_ruler.bind("<B1-Motion>", self._handle_ruler_drag)

        # Overview Minimap slider bindings
        self.overview_canvas.bind("<Configure>", lambda e: self._invalidate_overview())
        self.overview_canvas.bind("<Button-1>", self._on_overview_click)
        self.overview_canvas.bind("<B1-Motion>", self._on_overview_drag)
        self.overview_canvas.bind("<ButtonRelease-1>", self._on_overview_release)
        self.overview_canvas.bind("<MouseWheel>", self._on_mousewheel)

        # Horizontal Scroll Wheel (<Shift-MouseWheel>) for waveform shifting
        self.canvas.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)
        self.time_ruler.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)
        self.overview_canvas.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)

        # Panning bindings (Right-click drag, Middle-click drag, Shift-Left drag)
        self.canvas.bind("<Button-3>", self._start_pan)
        self.canvas.bind("<B3-Motion>", self._do_pan)
        self.canvas.bind("<ButtonRelease-3>", self._end_pan)

        self.canvas.bind("<Button-2>", self._start_pan)
        self.canvas.bind("<B2-Motion>", self._do_pan)
        self.canvas.bind("<ButtonRelease-2>", self._end_pan)

        self.canvas.bind("<Shift-B1-Motion>", self._do_pan_shift)
        self.canvas.bind("<Shift-Button-1>", self._start_pan)

    # =========================================================================
    # AUDIO DATA & CACHE PREPARATION
    # =========================================================================
    def set_audio(self, audio: np.ndarray, duration: float):
        """Set new audio data, precompute fast caches, and reset zoom to full view."""
        self._is_recording = False
        self._rec_buckets = []
        self._rec_duration = 0.0

        if audio is not None and len(audio) > 0:
            arr = np.asarray(audio, dtype=np.float32).reshape(-1)
            self.audio_raw = arr
            self._max_sig = float(np.max(np.abs(arr)))
            self._build_audio_caches(arr)
        else:
            self.audio_raw = audio
            self._max_sig = 1.0
            self._overview_peaks = None
            self._coarse_peaks = None
            self._coarse_rms = None
            self._coarse_len = 0

        self.duration = max(0.0, float(duration))
        self.current_sec = 0.0
        self.zoom_level = 1.0
        self.view_offset = 0.0
        self._overview_rendered = False
        self._static_built = False
        if self.on_zoom:
            self.on_zoom(self.zoom_level)
        self.redraw(full_rebuild=True)

    def _build_audio_caches(self, arr: np.ndarray):
        """Precomputes vectorized overview & coarse multi-res envelopes for instant zoom/pan."""
        n = len(arr)
        # 1. Overview minimap envelope (400 bars)
        ob = min(self.OVERVIEW_BARS, n)
        if ob > 0:
            step = n // ob
            if step >= 1:
                trimmed = arr[: ob * step].reshape(ob, step)
                self._overview_peaks = np.max(np.abs(trimmed), axis=1)
            else:
                self._overview_peaks = np.abs(arr)

        # 2. Coarse envelope (up to 4096 buckets) for ultra-fast zoomed-out rendering
        target_coarse = 4096
        if n > target_coarse * 2:
            step = n // target_coarse
            trimmed = arr[: target_coarse * step].reshape(target_coarse, step)
            self._coarse_peaks = np.max(np.abs(trimmed), axis=1)
            self._coarse_rms = np.sqrt(np.mean(trimmed * trimmed, axis=1))
            self._coarse_len = target_coarse
        else:
            self._coarse_peaks = None
            self._coarse_rms = None
            self._coarse_len = 0

    def _invalidate_overview(self):
        self._overview_rendered = False
        self._render_overview_minimap()

    # =========================================================================
    # LIVE RECORDING WAVEFORM API
    # =========================================================================
    def begin_recording(self):
        """Switches oscilloscope into live microphone recording visualization mode."""
        self._is_recording = True
        self._rec_buckets = []
        self._rec_duration = 0.0
        self._rec_max_peak = 0.0
        self.audio_raw = None
        self.duration = 0.0
        self.current_sec = 0.0
        self.zoom_level = 1.0
        self.view_offset = 0.0
        self._overview_peaks = None
        self._overview_rendered = False
        self._static_built = False
        self.redraw(full_rebuild=True)

    def update_recording_waveform(self, new_buckets: list, elapsed_sec: float):
        """Appends new (peak, rms) buckets from live mic and repaints at 40 FPS."""
        if not self._is_recording:
            return
        if new_buckets:
            self._rec_buckets.extend(new_buckets)
            max_new = max(b[0] for b in new_buckets)
            if max_new > self._rec_max_peak:
                self._rec_max_peak = max_new
        self._rec_duration = max(0.0, float(elapsed_sec))
        self._render_live_recording()

    def end_recording(self):
        """Exits live recording mode (caller will typically call set_audio next)."""
        self._is_recording = False

    def _render_live_recording(self):
        """Fast 40-FPS rendering of live microphone waveform matching processed waveform styling."""
        w = max(400, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())
        rw = max(400, self.time_ruler.winfo_width())
        ow = max(400, self.overview_canvas.winfo_width())
        cy = h / 2.0

        if not self._static_built or w != self._canvas_w or h != self._canvas_h:
            self._build_static_canvas(w, h)

        self.canvas.delete("empty_prompt")

        num_bars = len(self.bar_items_peak)
        if num_bars <= 0:
            return

        # 10-second live timeline window: grows 0->10s, then scrolls smoothly
        vis_window_sec = 10.0
        if self._rec_duration <= vis_window_sec:
            start_sec = 0.0
            frac = max(0.0, min(1.0, self._rec_duration / vis_window_sec))
            active_bars = max(1, min(num_bars, int(frac * num_bars))) if self._rec_buckets else 0
            vis_buckets = self._rec_buckets
        else:
            start_sec = self._rec_duration - vis_window_sec
            active_bars = num_bars
            total_b = len(self._rec_buckets)
            buckets_per_sec = total_b / max(0.05, self._rec_duration)
            vis_count = max(1, min(total_b, int(vis_window_sec * buckets_per_sec)))
            vis_buckets = self._rec_buckets[-vis_count:]

        # Update time ruler for live recording
        self.time_ruler.delete("all")
        self.time_ruler.create_line(0, 21, rw, 21, fill="#1e293b", width=1)
        num_ticks = max(3, min(8, int(rw / 110)))
        for i in range(num_ticks):
            sec = start_sec + (i / max(1, num_ticks - 1)) * vis_window_sec
            x = (i / max(1, num_ticks - 1)) * (rw - 40) + 4
            self.time_ruler.create_line(x, 13, x, 21, fill="#38bdf8" if i % 2 == 0 else "#334155", width=1)
            m = int(sec // 60)
            s = sec % 60
            self.time_ruler.create_text(
                x + 3, 9, text=f"{m:02d}:{s:04.1f}", fill="#cbd5e1",
                font=("Consolas", 8, "bold"), anchor="w"
            )

        # Update overview bar with live REC badge
        self.overview_canvas.delete("all")
        self.overview_canvas.create_rectangle(0, 0, ow, 16, fill="#050811", outline="")
        self.overview_canvas.create_line(0, 15, ow, 15, fill="#1e293b", width=1)
        rec_pulse_w = min(ow, max(8, (self._rec_duration % 4.0) / 4.0 * ow))
        self.overview_canvas.create_rectangle(0, 2, rec_pulse_w, 13, fill="#881337", outline="#f43f5e", width=1)
        self.overview_canvas.create_text(
            ow / 2, 8,
            text=f"● LIVE MICROPHONE RECORDING  •  {self._rec_duration:05.2f}s",
            fill="#fda4af", font=("Consolas", 7, "bold")
        )

        # Exact same auto-gain normalization as processed _render_waveform_bars()
        max_sig = getattr(self, "_rec_max_peak", 0.0)
        base_gain = 0.85 / max(0.15, max_sig) if max_sig < 0.75 else 0.88
        gain = base_gain * getattr(self, "amp_scale", 1.0)

        head_x = 4.0
        draw_count = len(vis_buckets)
        if draw_count > 0 and active_bars > 0:
            arr = np.asarray(vis_buckets, dtype=np.float32)
            # Reduce buckets into active_bars using max(peak) and mean(rms) when draw_count >= active_bars
            if draw_count >= active_bars:
                step = draw_count // active_bars
                trimmed = arr[: active_bars * step].reshape(active_bars, step, 2)
                bar_pks = np.max(trimmed[:, :, 0], axis=1) * gain
                bar_rms = np.mean(trimmed[:, :, 1], axis=1) * gain
            else:
                idx = np.linspace(0, draw_count - 1, active_bars).astype(int)
                bar_pks = arr[idx, 0] * gain
                bar_rms = arr[idx, 1] * gain

            peak_hs = np.maximum(2.0, np.minimum(h - 4.0, bar_pks * h))
            rms_hs = np.maximum(1.0, np.minimum(h - 8.0, bar_rms * h))
            p_hs_list = (peak_hs / 2.0).tolist()
            r_hs_list = (rms_hs / 2.0).tolist()

            for i in range(num_bars):
                p_id = self.bar_items_peak[i]
                r_id = self.bar_items_rms[i]
                if i < active_bars:
                    ph = p_hs_list[i]
                    rh = r_hs_list[i]
                    x = self.bar_x_coords[i]
                    self.canvas.coords(p_id, x, cy - ph, x, cy + ph)
                    self.canvas.coords(r_id, x, cy - rh, x, cy + rh)
                    # Exact same Dual-Tone Neon Cyan / Studio Azure as processed waveform
                    self.canvas.itemconfigure(p_id, fill="#00f2fe")
                    self.canvas.itemconfigure(r_id, fill="#38bdf8")
                    head_x = x
                else:
                    self.canvas.coords(p_id, -10, 0, -10, 0)
                    self.canvas.coords(r_id, -10, 0, -10, 0)
        else:
            for i in range(num_bars):
                self.canvas.coords(self.bar_items_peak[i], -10, 0, -10, 0)
                self.canvas.coords(self.bar_items_rms[i], -10, 0, -10, 0)

        # Position red live recording head
        self.canvas.coords("playhead_glow", head_x, 0, head_x, h)
        self.canvas.itemconfigure("playhead_glow", fill="#881337")
        self.canvas.coords("playhead", head_x, 0, head_x, h)
        self.canvas.itemconfigure("playhead", fill="#f43f5e")
        self.canvas.coords("playhead_cap_top", head_x - 5, 0, head_x + 5, 0, head_x, 8)
        self.canvas.itemconfigure("playhead_cap_top", fill="#f43f5e")
        self.canvas.coords("playhead_cap_bottom", head_x - 5, h, head_x + 5, h, head_x, h - 8)
        self.canvas.itemconfigure("playhead_cap_bottom", fill="#f43f5e")
        self._raise_playhead()

    # =========================================================================
    # PLAYHEAD CONTROL
    # =========================================================================
    def set_playhead_time(self, seconds: float):
        """Update playhead position with smooth continuous auto-follow during zoomed playback."""
        if self._is_recording:
            return
        self.current_sec = max(0.0, min(self.duration, float(seconds)))

        # Smooth continuous auto-follow when zoomed in
        if self.zoom_level > 1.0 and self.duration > 0:
            vis_dur = self.duration / self.zoom_level
            max_offset = max(0.0, self.duration - vis_dur)
            follow_edge = self.view_offset + (0.75 * vis_dur)
            if self.current_sec > follow_edge and self.view_offset < max_offset - 1e-4:
                new_offset = min(max_offset, self.current_sec - 0.75 * vis_dur)
                if abs(new_offset - self.view_offset) > 0.002:
                    self.view_offset = new_offset
                    self._fast_viewport_update()
                    if self.on_shift:
                        self.on_shift(self.view_offset)
                    return
            elif self.current_sec < self.view_offset:
                new_offset = max(0.0, self.current_sec - 0.10 * vis_dur)
                if abs(new_offset - self.view_offset) > 0.002:
                    self.view_offset = new_offset
                    self._fast_viewport_update()
                    if self.on_shift:
                        self.on_shift(self.view_offset)
                    return

        self._update_playhead_and_highlights()
        self._update_overview_needle()

    update_playhead = set_playhead_time

    # =========================================================================
    # TOOL MODE & SHIFT CONTROLS (PROFESSIONAL DAW NAVIGATION)
    # =========================================================================
    def set_tool_mode(self, mode: str):
        """Sets active tool mode: 'pointer' (scrub/seek), 'hand' (move/shift), or 'select' (edit range)."""
        if mode in ("hand", "select"):
            self.tool_mode = mode
        else:
            self.tool_mode = "pointer"
        cursor = "fleur" if self.tool_mode == "hand" else ("xterm" if self.tool_mode == "select" else "crosshair")
        self.canvas.config(cursor=cursor)

    def toggle_tool_mode(self):
        """Toggles between pointer and hand move/shift mode."""
        new_mode = "hand" if self.tool_mode != "hand" else "pointer"
        self.set_tool_mode(new_mode)
        return self.tool_mode

    def zoom_to_selection(self, start_sec: float, end_sec: float):
        """Zooms and pans the Master Oscilloscope to frame [start_sec, end_sec]."""
        if self.duration <= 0:
            return
        s = max(0.0, min(self.duration, float(start_sec)))
        e = max(s, min(self.duration, float(end_sec)))
        span = e - s
        if span <= 0.02:
            self.zoom_level = 1.0
            self.view_offset = 0.0
        else:
            pad = span * 0.12
            target_span = min(self.duration, span + 2.0 * pad)
            self.zoom_level = max(1.0, min(self.MAX_ZOOM, self.duration / max(0.05, target_span)))
            vis_dur = self.duration / self.zoom_level
            self.view_offset = max(0.0, min(self.duration - vis_dur, s - pad))
        self._schedule_fast_update()
        if self.on_zoom:
            self.on_zoom(self.zoom_level)

    def shift_left(self, ratio: float = 0.25):
        """Shifts visible zoomed window to the left by a fraction of visible duration."""
        if self.duration <= 0 or self.zoom_level <= 1.0:
            return
        vis_dur = self.duration / self.zoom_level
        step = vis_dur * ratio
        self.view_offset = max(0.0, self.view_offset - step)
        self._schedule_fast_update()
        if self.on_shift:
            self.on_shift(self.view_offset)

    def shift_right(self, ratio: float = 0.25):
        """Shifts visible zoomed window to the right by a fraction of visible duration."""
        if self.duration <= 0 or self.zoom_level <= 1.0:
            return
        vis_dur = self.duration / self.zoom_level
        max_offset = max(0.0, self.duration - vis_dur)
        step = vis_dur * ratio
        self.view_offset = min(max_offset, self.view_offset + step)
        self._schedule_fast_update()
        if self.on_shift:
            self.on_shift(self.view_offset)

    def shift_to_time(self, target_sec: float):
        """Centers visible zoomed window on target_sec."""
        if self.duration <= 0:
            return
        vis_dur = self.duration / self.zoom_level
        max_offset = max(0.0, self.duration - vis_dur)
        self.view_offset = max(0.0, min(max_offset, target_sec - (vis_dur / 2.0)))
        self._schedule_fast_update()
        if self.on_shift:
            self.on_shift(self.view_offset)

    def set_amp_scale(self, scale: float):
        """Sets vertical amplitude scaling multiplier (e.g. 1.0x, 1.5x, 2.0x, 3.0x)."""
        self.amp_scale = max(0.2, min(8.0, float(scale)))
        self._schedule_fast_update()

    # =========================================================================
    # ZOOM & PANNING ENGINE (GOOGLE MAPS & DAW SCALING)
    # =========================================================================
    def zoom_in(self, factor=1.5):
        """Zoom in centered on playhead (if visible) or center of view."""
        w = max(400, self.canvas.winfo_width())
        split_x = self._time_to_canvas_x(self.current_sec)
        anchor_x = split_x if (0 <= split_x <= w and self.current_sec > 0) else (w / 2.0)
        self._zoom_step(factor, anchor_x)

    def zoom_out(self, factor=1.5):
        """Zoom out centered on center of view."""
        w = max(400, self.canvas.winfo_width())
        self._zoom_step(1.0 / factor, w / 2.0)

    def zoom_reset(self):
        """Reset zoom to 1.0x (full view)."""
        self.zoom_level = 1.0
        self.view_offset = 0.0
        if self.on_zoom:
            self.on_zoom(self.zoom_level)
        self._schedule_fast_update()

    def set_zoom(self, level: float):
        """Set zoom to an explicit magnification factor."""
        w = max(400, self.canvas.winfo_width())
        split_x = self._time_to_canvas_x(self.current_sec)
        anchor_x = split_x if (0 <= split_x <= w and self.current_sec > 0) else (w / 2.0)
        factor = level / max(0.001, self.zoom_level)
        self._zoom_step(factor, anchor_x)

    def _on_mousewheel(self, event):
        """Handles mouse wheel: Shift+Wheel shifts horizontally; normal wheel zooms at cursor."""
        if event.state & 0x0001:
            self._on_shift_mousewheel(event)
            return

        if self._is_recording or self.duration <= 0 or self.audio_raw is None:
            return
        delta = getattr(event, "delta", 0)
        factor = 1.25 if delta > 0 else 0.8
        self._zoom_step(factor, event.x)

    def _on_shift_mousewheel(self, event):
        """Smoothly shifts/scrolls waveform horizontally with Shift + Mouse Wheel."""
        if self._is_recording or self.duration <= 0 or self.zoom_level <= 1.0:
            return
        vis_dur = self.duration / self.zoom_level
        max_offset = max(0.0, self.duration - vis_dur)
        delta = getattr(event, "delta", 0)
        step = (vis_dur * 0.12) if delta < 0 else -(vis_dur * 0.12)
        new_offset = max(0.0, min(max_offset, self.view_offset + step))
        if abs(new_offset - self.view_offset) > 1e-6:
            self.view_offset = new_offset
            self._schedule_fast_update()
            if self.on_shift:
                self.on_shift(self.view_offset)

    def _zoom_step(self, factor: float, anchor_x: float):
        """Applies zoom multiplication factor keeping anchor_x pinned in audio time."""
        if self._is_recording or self.duration <= 0 or self.audio_raw is None:
            return
        w = max(400, self.canvas.winfo_width())

        old_zoom = self.zoom_level
        new_zoom = max(1.0, min(self.MAX_ZOOM, old_zoom * factor))
        if abs(new_zoom - old_zoom) < 0.001:
            return

        old_vis_dur = self.duration / old_zoom
        new_vis_dur = self.duration / new_zoom

        ratio_x = max(0.0, min(1.0, float(anchor_x) / float(w)))
        anchor_time = self.view_offset + (ratio_x * old_vis_dur)

        new_offset = anchor_time - (ratio_x * new_vis_dur)
        max_offset = max(0.0, self.duration - new_vis_dur)
        self.view_offset = max(0.0, min(max_offset, new_offset))
        self.zoom_level = new_zoom

        if self.on_zoom:
            self.on_zoom(self.zoom_level)

        self._schedule_fast_update()

    # =========================================================================
    # INTERACTIVE OVERVIEW MINIMAP SLIDER (DRAGGABLE VIEWPORT LENS)
    # =========================================================================
    def _on_overview_click(self, event):
        """Click on overview track: jumps viewport or begins dragging the viewport lens."""
        if self._is_recording or self.duration <= 0:
            return
        ow = max(400, self.overview_canvas.winfo_width())
        vis_dur = self.duration / self.zoom_level
        max_offset = max(0.0, self.duration - vis_dur)

        lens_start = (self.view_offset / self.duration) * ow
        lens_w = max(18.0, (vis_dur / self.duration) * ow)
        lens_end = lens_start + lens_w

        if lens_start - 4 <= event.x <= lens_end + 4:
            self._overview_dragging = True
            self._overview_drag_start_x = event.x
            self._overview_drag_start_offset = self.view_offset
            self.overview_canvas.config(cursor="fleur")
        else:
            click_ratio = max(0.0, min(1.0, float(event.x) / float(ow)))
            target_time = click_ratio * self.duration
            self.view_offset = max(0.0, min(max_offset, target_time - (vis_dur / 2.0)))
            self._overview_dragging = True
            self._overview_drag_start_x = event.x
            self._overview_drag_start_offset = self.view_offset
            self.overview_canvas.config(cursor="fleur")
            self._schedule_fast_update()
            if self.on_shift:
                self.on_shift(self.view_offset)

    def _on_overview_drag(self, event):
        """Dragging on overview track shifts the zoomed waveform in real time."""
        if self._is_recording or not self._overview_dragging or self.duration <= 0:
            return
        ow = max(400, self.overview_canvas.winfo_width())
        vis_dur = self.duration / self.zoom_level
        max_offset = max(0.0, self.duration - vis_dur)

        dx = event.x - self._overview_drag_start_x
        dt = (float(dx) / float(ow)) * self.duration
        new_offset = max(0.0, min(max_offset, self._overview_drag_start_offset + dt))
        if abs(new_offset - self.view_offset) > 0.0005:
            self.view_offset = new_offset
            self._schedule_fast_update()
            if self.on_shift:
                self.on_shift(self.view_offset)

    def _on_overview_release(self, event):
        """End overview dragging."""
        self._overview_dragging = False
        self.overview_canvas.config(cursor="hand2")

    # =========================================================================
    # DRAG & PANNING HANDLERS
    # =========================================================================
    def _start_pan(self, event):
        """Initiate horizontal panning."""
        if self._is_recording or self.zoom_level <= 1.0:
            return
        self._is_panning = True
        self._pan_start_x = event.x
        self._pan_start_offset = self.view_offset
        self.canvas.config(cursor="fleur")

    def _do_pan(self, event):
        """Pan visible window horizontally."""
        if self._is_recording or not self._is_panning or self.zoom_level <= 1.0 or self.duration <= 0:
            return
        w = max(400, self.canvas.winfo_width())
        dx = event.x - self._pan_start_x
        vis_dur = self.duration / self.zoom_level
        dt = (float(dx) / float(w)) * vis_dur
        new_offset = self._pan_start_offset - dt
        max_offset = max(0.0, self.duration - vis_dur)
        clamped = max(0.0, min(max_offset, new_offset))
        if abs(clamped - self.view_offset) > 1e-6:
            self.view_offset = clamped
            self._schedule_fast_update()
            if self.on_shift:
                self.on_shift(self.view_offset)

    def _do_pan_shift(self, event):
        """Handles Shift + Left Drag panning."""
        if not self._is_panning:
            self._start_pan(event)
        self._do_pan(event)

    def _end_pan(self, event):
        """Finish panning and restore cursor."""
        self._is_panning = False
        cursor = "fleur" if self.tool_mode == "hand" else "crosshair"
        self.canvas.config(cursor=cursor)

    # =========================================================================
    # INTERACTIVE PLAYHEAD SCRUBBING
    # =========================================================================
    def _canvas_x_to_time(self, x: float) -> float:
        if self.duration <= 0:
            return 0.0
        w = max(400, self.canvas.winfo_width())
        vis_dur = self.duration / self.zoom_level
        ratio = max(0.0, min(1.0, float(x) / float(w)))
        return max(0.0, min(self.duration, self.view_offset + (ratio * vis_dur)))

    def _time_to_canvas_x(self, t: float) -> float:
        if self.duration <= 0:
            return 0.0
        w = max(400, self.canvas.winfo_width())
        vis_dur = self.duration / self.zoom_level
        return ((t - self.view_offset) / max(0.0001, vis_dur)) * float(w)

    def _handle_click(self, event):
        """Handle mouse click: in hand mode shifts waveform, in select mode starts selection, in pointer mode jumps playhead."""
        if self._is_recording or self.duration <= 0 or self.audio_raw is None:
            return

        if self.tool_mode == "hand" or (event.state & 0x0008):
            self._start_pan(event)
            return

        if self.tool_mode == "select":
            t = self._canvas_x_to_time(event.x)
            self._is_selecting = True
            self._sel_anchor = t
            self.set_selection(t, t)
            return

        self.current_sec = self._canvas_x_to_time(event.x)
        self._update_playhead_and_highlights()
        self._update_overview_needle()
        if self.on_seek:
            self.on_seek(self.current_sec, start_play=True)

    def _handle_drag(self, event):
        """Handle mouse drag: in hand mode pans waveform, in select mode drags selection, in pointer mode scrubs audio."""
        if self._is_recording or self.duration <= 0 or self.audio_raw is None:
            return

        if self._is_panning:
            self._do_pan(event)
            return

        if getattr(self, "_is_selecting", False):
            t = self._canvas_x_to_time(event.x)
            s = min(self._sel_anchor, t)
            e = max(self._sel_anchor, t)
            self.set_selection(s, e)
            cb = getattr(self, "on_selection_change", None)
            if cb:
                cb(s, e)
            return

        self.current_sec = self._canvas_x_to_time(event.x)
        self._update_playhead_and_highlights()
        self._update_overview_needle()
        if self.on_seek:
            self.on_seek(self.current_sec, start_play=False)

    def _handle_release(self, event):
        """Handle mouse button release."""
        if self._is_panning:
            self._end_pan(event)
            return
        if getattr(self, "_is_selecting", False):
            self._is_selecting = False
            t = self._canvas_x_to_time(event.x)
            s = min(self._sel_anchor, t)
            e = max(self._sel_anchor, t)
            if abs(e - s) < 0.05:
                # Single click in select mode seeks playhead and resets selection to full
                self.set_selection(0.0, self.duration)
                cb = getattr(self, "on_selection_change", None)
                if cb:
                    cb(0.0, self.duration)
                self.current_sec = t
                self._update_playhead_and_highlights()
                self._update_overview_needle()
                if self.on_seek:
                    self.on_seek(self.current_sec, start_play=False)
            else:
                self.set_selection(s, e)
                cb = getattr(self, "on_selection_change", None)
                if cb:
                    cb(s, e)

    def _handle_ruler_click(self, event):
        """Click on time ruler jumps playhead."""
        if self._is_recording or self.duration <= 0:
            return
        self.current_sec = self._canvas_x_to_time(event.x)
        self._update_playhead_and_highlights()
        self._update_overview_needle()
        if self.on_seek:
            self.on_seek(self.current_sec, start_play=True)

    def _handle_ruler_drag(self, event):
        """Dragging on time ruler scrubs playhead."""
        if self._is_recording or self.duration <= 0:
            return
        self.current_sec = self._canvas_x_to_time(event.x)
        self._update_playhead_and_highlights()
        self._update_overview_needle()
        if self.on_seek:
            self.on_seek(self.current_sec, start_play=False)

    def _handle_hover(self, event):
        """Draw faint hover guidelines and cursor timestamp badge."""
        if self._is_recording or self.duration <= 0 or self.audio_raw is None:
            return
        w = max(400, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())
        hx = max(0, min(w, event.x))
        hover_sec = self._canvas_x_to_time(hx)

        self.canvas.coords("hover_line", hx, 0, hx, h)
        bx = min(w - 38, max(38, hx))
        self.canvas.coords("hover_box", bx - 32, 2, bx + 32, 17)
        self.canvas.coords("hover_text", bx, 9)
        self.canvas.itemconfigure(
            "hover_text",
            text=f"{hover_sec:.3f}s" if self.zoom_level > 2.0 else f"{hover_sec:.2f}s"
        )
        self.canvas.tag_raise("hover_line")
        self.canvas.tag_raise("hover_box")
        self.canvas.tag_raise("hover_text")
        self._raise_playhead()

    def _handle_leave(self, event):
        """Hide hover guidelines when mouse leaves canvas."""
        self.canvas.coords("hover_line", -10, 0, -10, 0)
        self.canvas.coords("hover_box", -100, 0, -100, 0)
        self.canvas.coords("hover_text", -100, 0)

    def _raise_playhead(self):
        self.canvas.tag_raise("playhead_glow")
        self.canvas.tag_raise("playhead")
        self.canvas.tag_raise("playhead_cap_top")
        self.canvas.tag_raise("playhead_cap_bottom")

    # =========================================================================
    # 60-FPS PLAYHEAD & HIGHLIGHT RENDERING
    # =========================================================================
    def _update_playhead_and_highlights(self):
        """Fast 60-FPS update of laser playhead, active-transient pulse, and played waveform highlights."""
        w = max(400, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())
        if self.duration <= 0:
            return

        split_x = self._time_to_canvas_x(self.current_sec)

        if split_x < -10 or split_x > w + 10:
            self.canvas.coords("playhead_glow", -20, 0, -20, h)
            self.canvas.coords("playhead", -20, 0, -20, h)
            self.canvas.coords("playhead_cap_top", -30, 0, -20, 0, -25, 8)
            self.canvas.coords("playhead_cap_bottom", -30, h, -20, h, -25, h - 8)
        else:
            self.canvas.coords("playhead_glow", split_x, 0, split_x, h)
            self.canvas.coords("playhead", split_x, 0, split_x, h)
            self.canvas.coords("playhead_cap_top", split_x - 5, 0, split_x + 5, 0, split_x, 8)
            self.canvas.coords("playhead_cap_bottom", split_x - 5, h, split_x + 5, h, split_x, h - 8)
            self._raise_playhead()

        # Update played/unplayed waveform highlights cleanly without off-by-one drift
        total_items = len(self.bar_items_peak)
        if total_items > 0:
            if self.current_sec <= 0.0 or split_x < 0:
                target_idx = -1
            elif split_x >= w:
                target_idx = total_items - 1
            else:
                target_idx = max(0, min(total_items - 1, int((split_x / max(1.0, float(w))) * total_items)))

            if target_idx != self.last_highlight_idx:
                if target_idx > self.last_highlight_idx:
                    start = max(0, self.last_highlight_idx + 1)
                    end = target_idx + 1
                    for i in range(start, end):
                        self.canvas.itemconfigure(self.bar_items_peak[i], fill="#00f2fe")
                        self.canvas.itemconfigure(self.bar_items_rms[i], fill="#38bdf8")
                else:
                    start = max(0, target_idx + 1)
                    end = self.last_highlight_idx + 1
                    for i in range(start, end):
                        self.canvas.itemconfigure(self.bar_items_peak[i], fill="#0369a1")
                        self.canvas.itemconfigure(self.bar_items_rms[i], fill="#075985")
                self.last_highlight_idx = target_idx

            # Active transient pulse right at the playhead bar
            old_pulse = self._active_pulse_idx
            new_pulse = target_idx if (0 <= split_x <= w and self.current_sec > 0) else -1
            if old_pulse != new_pulse:
                if 0 <= old_pulse < total_items:
                    played_old = (old_pulse <= target_idx)
                    self.canvas.itemconfigure(
                        self.bar_items_peak[old_pulse],
                        fill="#00f2fe" if played_old else "#0369a1"
                    )
                    self.canvas.itemconfigure(
                        self.bar_items_rms[old_pulse],
                        fill="#38bdf8" if played_old else "#075985"
                    )
                if 0 <= new_pulse < total_items:
                    self.canvas.itemconfigure(self.bar_items_peak[new_pulse], fill="#ffffff")
                    self.canvas.itemconfigure(self.bar_items_rms[new_pulse], fill="#e0f2fe")
                self._active_pulse_idx = new_pulse

    def _update_overview_needle(self):
        """Updates the mini playhead needle on the overview track."""
        if self.duration <= 0:
            return
        ow = max(400, self.overview_canvas.winfo_width())
        needle_x = (self.current_sec / max(0.001, self.duration)) * ow
        self.overview_canvas.coords("overview_needle", needle_x, 0, needle_x, 16)
        self.overview_canvas.tag_raise("overview_needle")

    # =========================================================================
    # COALESCED FAST VIEWPORT UPDATE & FULL REBUILD
    # =========================================================================
    def _on_destroy(self, event=None):
        """Cancels any pending idle redraw callback when widget is destroyed."""
        if event is not None and event.widget is not self:
            return
        if self._redraw_after_id is not None:
            try:
                self.after_cancel(self._redraw_after_id)
            except Exception:
                pass
            self._redraw_after_id = None
        self._redraw_pending = False

    def _schedule_fast_update(self):
        """Coalesces rapid zoom/pan events onto the next idle frame for 60+ FPS smoothness."""
        if self._redraw_pending:
            return
        self._redraw_pending = True
        self._redraw_after_id = self.after_idle(self._run_scheduled_update)

    def _run_scheduled_update(self):
        self._redraw_pending = False
        self._redraw_after_id = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self._fast_viewport_update()

    def _fast_viewport_update(self):
        """Updates only dynamic layers (time ruler, overview lens, waveform bars, playhead)."""
        if self._is_recording:
            self._render_live_recording()
            return
        w = max(400, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())
        if not self._static_built or w != self._canvas_w or h != self._canvas_h:
            self.redraw(full_rebuild=True)
            return

        self._render_time_ruler()
        self._update_overview_lens()
        self._render_waveform_bars(w, h)
        self._update_overview_needle()

    def redraw(self, full_rebuild: bool = True):
        """Full or fast canvas repaint."""
        if self._is_recording:
            self._render_live_recording()
            return

        w = max(400, self.canvas.winfo_width())
        h = max(80, self.canvas.winfo_height())

        if full_rebuild or not self._static_built or w != self._canvas_w or h != self._canvas_h:
            self._build_static_canvas(w, h)

        self._render_time_ruler()
        self._render_overview_minimap()
        self._render_waveform_bars(w, h)
        self._update_overview_needle()

    def _build_static_canvas(self, w: int, h: int):
        """Creates static reticle grid, persistent waveform bar pool, hover & playhead items."""
        self.canvas.delete("all")
        self.bar_items_peak = []
        self.bar_items_rms = []
        self.bar_x_coords = []
        self.last_highlight_idx = -1
        self._active_pulse_idx = -1
        self._canvas_w = w
        self._canvas_h = h

        cy = h / 2.0
        self.canvas.create_line(0, cy, w, cy, fill="#1e293b", width=1)
        for y_rat in (0.25, 0.75):
            self.canvas.create_line(0, h * y_rat, w, h * y_rat, fill="#131b2a", width=1, dash=(2, 4))
        for vx in range(1, 12):
            self.canvas.create_line(w * (vx / 12.0), 0, w * (vx / 12.0), h, fill="#0f1624", width=1, dash=(1, 5))

        num_bars = min(w, self.MAX_BARS)
        for i in range(num_bars):
            x = (i / num_bars) * w
            p_line = self.canvas.create_line(-10, 0, -10, 0, fill="#0369a1", width=1)
            r_line = self.canvas.create_line(-10, 0, -10, 0, fill="#075985", width=1)
            self.bar_items_peak.append(p_line)
            self.bar_items_rms.append(r_line)
            self.bar_x_coords.append(x)

        # Hover guide & badge
        self.canvas.create_line(-10, 0, -10, h, fill="#38bdf8", width=1, dash=(2, 2), tags="hover_line")
        self.canvas.create_rectangle(-100, 0, -100, 0, fill="#0f172a", outline="#38bdf8", tags="hover_box")
        self.canvas.create_text(-100, 0, text="0.00s", font=("Consolas", 8, "bold"), fill="#38bdf8", tags="hover_text")

        # Playhead laser line, glow & pointer caps
        self.canvas.create_line(-20, 0, -20, h, fill="#0284c7", width=5, tags="playhead_glow")
        self.canvas.create_line(-20, 0, -20, h, fill="#ffffff", width=2, tags="playhead")
        self.canvas.create_polygon(-30, 0, -20, 0, -25, 9, fill="#00f2fe", outline="", tags="playhead_cap_top")
        self.canvas.create_polygon(-30, h, -20, h, -25, h - 9, fill="#00f2fe", outline="", tags="playhead_cap_bottom")

        self._static_built = True

    def _render_time_ruler(self):
        """Draws crisp adaptive timecodes along the upper time ruler."""
        self.time_ruler.delete("all")
        rw = max(400, self.time_ruler.winfo_width())
        self.time_ruler.create_line(0, 21, rw, 21, fill="#1e293b", width=1)

        if self.duration <= 0:
            return

        vis_dur = self.duration / self.zoom_level
        num_ticks = max(3, min(10, int(rw / 95)))
        step_sec = vis_dur / max(1, num_ticks - 1)

        for i in range(num_ticks):
            sec = self.view_offset + (i * step_sec)
            if sec > self.duration + 0.001:
                continue
            x = (i / max(1, num_ticks - 1)) * (rw - 40) + 4
            self.time_ruler.create_line(x, 13, x, 21, fill="#38bdf8" if i % 2 == 0 else "#334155", width=1)

            if i < num_ticks - 1:
                sub_x = x + ((rw - 40) / max(1, num_ticks - 1)) / 2.0
                self.time_ruler.create_line(sub_x, 16, sub_x, 21, fill="#1e293b", width=1)

            m = int(sec // 60)
            s = sec % 60
            t_str = f"{m:02d}:{s:05.2f}" if self.zoom_level > 8.0 else f"{m:02d}:{s:04.1f}"
            self.time_ruler.create_text(
                x + 3, 9, text=t_str, fill="#cbd5e1",
                font=("Consolas", 8, "bold"), anchor="w"
            )

    def _render_overview_minimap(self):
        """Draws the cached full-track overview envelope once, then updates lens."""
        ow = max(400, self.overview_canvas.winfo_width())
        self.overview_canvas.delete("all")
        self._overview_w = ow
        self.overview_canvas.create_line(0, 15, ow, 15, fill="#1e293b", width=1)
        self.overview_canvas.create_line(0, 8, ow, 8, fill="#0f172a", width=1)

        if self.duration > 0 and self._overview_peaks is not None and len(self._overview_peaks) > 0:
            peaks = self._overview_peaks
            n_p = len(peaks)
            for mb in range(n_p):
                m_h = max(2, min(14, int(float(peaks[mb]) * 14)))
                mx = (mb / n_p) * ow
                self.overview_canvas.create_line(mx, 8 - m_h // 2, mx, 8 + m_h // 2, fill="#1e3a5f", width=1)

            # Shrouds, draggable lens, grips, and needle
            self.overview_canvas.create_rectangle(-10, 0, -10, 15, fill="#020617", outline="", stipple="gray50", tags="overview_shroud_l")
            self.overview_canvas.create_rectangle(-10, 0, -10, 15, fill="#020617", outline="", stipple="gray50", tags="overview_shroud_r")
            self.overview_canvas.create_rectangle(0, 1, ow, 14, fill="#0c4a6e", outline="#38bdf8", width=1.5, tags="overview_lens")
            self.overview_canvas.create_line(-10, 4, -10, 11, fill="#7dd3fc", width=1, tags="overview_grip_l")
            self.overview_canvas.create_line(-10, 4, -10, 11, fill="#e0f2fe", width=1.5, tags="overview_grip_c")
            self.overview_canvas.create_line(-10, 4, -10, 11, fill="#7dd3fc", width=1, tags="overview_grip_r")
            self.overview_canvas.create_line(-10, 0, -10, 16, fill="#f43f5e", width=1.5, tags="overview_needle")
            self._overview_rendered = True
            self._update_overview_lens()
        else:
            self.overview_canvas.create_text(
                ow / 2, 8, text=_t("osc_rail", "TRACK OVERVIEW & TIMELINE SHIFT RAIL"),
                fill="#334155", font=("Inter", 7, "bold")
            )
            self.overview_canvas.create_line(-10, 0, -10, 16, fill="#f43f5e", width=1.5, tags="overview_needle")
            self._overview_rendered = True

    def _update_overview_lens(self):
        """Fast coordinate-only update of the draggable viewport lens on the overview track."""
        if not self._overview_rendered or self.duration <= 0 or self._overview_peaks is None:
            return
        ow = max(400, self.overview_canvas.winfo_width())
        if ow != self._overview_w:
            self._render_overview_minimap()
            return

        vis_dur = self.duration / self.zoom_level
        lens_start = (self.view_offset / self.duration) * ow
        lens_w = max(18.0, (vis_dur / self.duration) * ow)
        lens_end = min(ow, lens_start + lens_w)

        if self.zoom_level > 1.0:
            if lens_start > 0:
                self.overview_canvas.coords("overview_shroud_l", 0, 0, lens_start, 15)
            else:
                self.overview_canvas.coords("overview_shroud_l", -10, 0, -10, 15)
            if lens_end < ow:
                self.overview_canvas.coords("overview_shroud_r", lens_end, 0, ow, 15)
            else:
                self.overview_canvas.coords("overview_shroud_r", -10, 0, -10, 15)
        else:
            self.overview_canvas.coords("overview_shroud_l", -10, 0, -10, 15)
            self.overview_canvas.coords("overview_shroud_r", -10, 0, -10, 15)

        self.overview_canvas.coords("overview_lens", lens_start, 1, lens_end, 14)
        self.overview_canvas.itemconfigure(
            "overview_lens",
            fill="#0369a1" if self.zoom_level > 1.0 else "#0c4a6e"
        )

        cx = (lens_start + lens_end) / 2.0
        if lens_w >= 28:
            self.overview_canvas.coords("overview_grip_l", cx - 4, 4, cx - 4, 11)
            self.overview_canvas.coords("overview_grip_c", cx, 4, cx, 11)
            self.overview_canvas.coords("overview_grip_r", cx + 4, 4, cx + 4, 11)
        else:
            self.overview_canvas.coords("overview_grip_l", -10, 4, -10, 11)
            self.overview_canvas.coords("overview_grip_c", cx, 4, cx, 11)
            self.overview_canvas.coords("overview_grip_r", -10, 4, -10, 11)

        self.overview_canvas.tag_raise("overview_lens")
        self.overview_canvas.tag_raise("overview_grip_l")
        self.overview_canvas.tag_raise("overview_grip_c")
        self.overview_canvas.tag_raise("overview_grip_r")
        self.overview_canvas.tag_raise("overview_needle")

    def refresh_i18n(self):
        self._render_overview_minimap()
        self.redraw()

    def set_selection(self, start_sec: float, end_sec: float):
        """Highlights an edit selection range directly on the Master Oscilloscope."""
        self.sel_start = max(0.0, float(start_sec))
        self.sel_end = max(self.sel_start, float(end_sec))
        self._draw_selection_overlay()

    def clear_selection(self):
        self.sel_start = 0.0
        self.sel_end = 0.0
        self.canvas.delete("editor_sel")

    def _draw_selection_overlay(self):
        self.canvas.delete("editor_sel")
        s = getattr(self, "sel_start", 0.0)
        e = getattr(self, "sel_end", 0.0)
        if self.duration <= 0 or e <= s:
            return
        w = max(1, self.canvas.winfo_width())
        h = max(1, self.canvas.winfo_height())
        vis_dur = self.duration / max(1.0, self.zoom_level)
        x1 = ((s - self.view_offset) / vis_dur) * w
        x2 = ((e - self.view_offset) / vis_dur) * w
        if x2 < 0 or x1 > w:
            return
        x1c = max(0, min(w, x1))
        x2c = max(0, min(w, x2))
        if x2c > x1c:
            self.canvas.create_rectangle(
                x1c, 0, x2c, h,
                fill="#0ea5e9", stipple="gray12", outline="", tags="editor_sel"
            )
            self.canvas.create_line(x1c, 0, x1c, h, fill="#22d3ee", width=2, tags="editor_sel")
            self.canvas.create_line(x2c, 0, x2c, h, fill="#f59e0b", width=2, tags="editor_sel")
            self.canvas.tag_lower("editor_sel")

    def _render_waveform_bars(self, w: int, h: int):
        """Vectorized NumPy slice + bar coordinate update (zero canvas item recreation)."""
        cy = h / 2.0
        self.canvas.delete("empty_prompt")

        if self.audio_raw is None or len(self.audio_raw) == 0 or self.duration <= 0:
            for p_id, r_id in zip(self.bar_items_peak, self.bar_items_rms):
                self.canvas.coords(p_id, -10, 0, -10, 0)
                self.canvas.coords(r_id, -10, 0, -10, 0)
            self.canvas.coords("playhead_glow", -20, 0, -20, h)
            self.canvas.coords("playhead", -20, 0, -20, h)
            self.canvas.coords("playhead_cap_top", -30, 0, -20, 0, -25, 8)
            self.canvas.coords("playhead_cap_bottom", -30, h, -20, h, -25, h - 8)

            box_hw = min(300, max(180, w // 2 - 30))
            box_hh = min(36, max(25, h // 2 - 10))
            self.canvas.create_rectangle(
                w / 2 - box_hw, cy - box_hh, w / 2 + box_hw, cy + box_hh,
                outline="#1e293b", width=1, fill="#070d1a", tags="empty_prompt"
            )
            self.canvas.create_text(
                w / 2, cy - 10,
                text=_t("osc_idle_title", "● MASTER AUDIO OSCILLOSCOPE • READY FOR AUDIO INPUT"),
                fill=Theme.COLOR_CYAN, font=("Inter", 9, "bold"), tags="empty_prompt"
            )
            self.canvas.create_text(
                w / 2, cy + 10,
                text=_t("osc_idle_hint", "📥 DRAG & DROP ANY AUDIO FILE HERE  •  or click '📁 Open Audio...'"),
                fill="#94a3b8", font=("Inter", 8, "bold"), tags="empty_prompt"
            )
            return

        vis_dur = self.duration / self.zoom_level
        num_bars = len(self.bar_items_peak)
        if num_bars == 0:
            return

        base_gain = 0.85 / max(0.15, self._max_sig) if self._max_sig < 0.75 else 0.88
        gain = base_gain * getattr(self, "amp_scale", 1.0)

        # Use coarse cache when zoomed out on large files, else exact raw samples
        use_coarse = (
            self._coarse_peaks is not None
            and (vis_dur / self.duration) * self._coarse_len >= num_bars * 1.5
        )
        if use_coarse:
            c_sr = self._coarse_len / self.duration
            s_idx = max(0, min(self._coarse_len - 1, int(self.view_offset * c_sr)))
            e_idx = max(s_idx + 1, min(self._coarse_len, int((self.view_offset + vis_dur) * c_sr)))
            vis_p = self._coarse_peaks[s_idx:e_idx]
            vis_r = self._coarse_rms[s_idx:e_idx]
            step = len(vis_p) // num_bars
            if step >= 1:
                peaks = np.max(vis_p[: num_bars * step].reshape(num_bars, step), axis=1) * gain
                rms_vals = np.mean(vis_r[: num_bars * step].reshape(num_bars, step), axis=1) * gain
                valid_bars = num_bars
            else:
                idx = np.linspace(0, len(vis_p) - 1, num_bars).astype(int)
                peaks = vis_p[idx] * gain
                rms_vals = vis_r[idx] * gain
                valid_bars = num_bars
        else:
            total_len = len(self.audio_raw)
            sr = total_len / self.duration
            start_samp = max(0, min(total_len - 1, int(self.view_offset * sr)))
            end_samp = max(start_samp + 1, min(total_len, int((self.view_offset + vis_dur) * sr)))
            vis = self.audio_raw[start_samp:end_samp]
            v_len = len(vis)
            step = v_len // num_bars
            if step >= 1:
                trimmed = vis[: num_bars * step].reshape(num_bars, step)
                peaks = np.max(np.abs(trimmed), axis=1) * gain
                rms_vals = np.sqrt(np.mean(trimmed * trimmed, axis=1)) * gain
                valid_bars = num_bars
            else:
                # Deep microscopic zoom: interpolate sample amplitudes smoothly across all bars
                xp = np.arange(v_len, dtype=np.float32)
                x_new = np.linspace(0, max(0, v_len - 1), num_bars, dtype=np.float32)
                interp_vals = np.abs(np.interp(x_new, xp, vis)) * gain
                peaks = interp_vals
                rms_vals = interp_vals * 0.72
                valid_bars = num_bars

        peak_hs = np.maximum(2.0, np.minimum(h - 4.0, peaks * h))
        rms_hs = np.maximum(1.0, np.minimum(h - 8.0, rms_vals * h))

        split_x = self._time_to_canvas_x(self.current_sec)
        if split_x < 0:
            target_idx = -1
        elif split_x >= w:
            target_idx = valid_bars - 1
        else:
            target_idx = max(0, min(valid_bars - 1, int((split_x / max(1.0, float(w))) * valid_bars)))

        p_hs_list = (peak_hs / 2.0).tolist()
        r_hs_list = (rms_hs / 2.0).tolist()

        for i in range(num_bars):
            p_id = self.bar_items_peak[i]
            r_id = self.bar_items_rms[i]
            if i < valid_bars:
                x = self.bar_x_coords[i]
                ph = p_hs_list[i]
                rh = r_hs_list[i]
                self.canvas.coords(p_id, x, cy - ph, x, cy + ph)
                self.canvas.coords(r_id, x, cy - rh, x, cy + rh)
                is_played = (i <= target_idx)
                self.canvas.itemconfigure(p_id, fill="#00f2fe" if is_played else "#0369a1")
                self.canvas.itemconfigure(r_id, fill="#38bdf8" if is_played else "#075985")
            else:
                self.canvas.coords(p_id, -10, 0, -10, 0)
                self.canvas.coords(r_id, -10, 0, -10, 0)

        self.last_highlight_idx = target_idx
        self._active_pulse_idx = -1

        # Restore playhead colors & position
        self.canvas.itemconfigure("playhead_glow", fill="#0284c7")
        self.canvas.itemconfigure("playhead", fill="#ffffff")
        self.canvas.itemconfigure("playhead_cap_top", fill="#00f2fe")
        self.canvas.itemconfigure("playhead_cap_bottom", fill="#00f2fe")
        self._update_playhead_and_highlights()
        self._draw_selection_overlay()
