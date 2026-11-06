"""
Professional DAW Audio Editing Studio Dialog for LangVoi Voice Studio Pro v2.3.0.0.
Features:
- Interactive Waveform Canvas with click-and-drag region selection & time ruler
- Drag & Drop audio/video file merging onto the editor stage
- Live Preview Playback (Play All / Play Selection / Stop)
- Cut, Trim, Silence, Merge (with configurable crossfade), Volume Gain (10%-400% + dB + Soft Clip),
  Fade In/Out, Trim Silence, Normalize, Speed/Time, Reverse, High-Pass, Denoise, De-Ess
- Full Undo (Ctrl+Z) / Redo (Ctrl+Y), Export (Ctrl+S), and complete keyboard shortcuts
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np

from app.theme import Theme
from core.i18n import t as _t
from core.audio_loader import AudioLoader
from core.drag_drop import enable_drag_and_drop
from core.dsp_processor import highpass_filter, spectral_noise_gate, deess_filter, master_voice_audio, export_mastered_audio
from core.audio_editor import (
    trim_audio,
    cut_range,
    silence_range,
    merge_audio,
    adjust_volume,
    fade_audio,
    reverse_audio,
    normalize_peak,
    trim_silence,
    change_speed,
)


def show_audio_editor_dialog(parent, get_audio_cb, apply_audio_cb, undo_cb=None, redo_cb=None):
    """
    Opens the professional DAW Audio Editing Studio dialog.
    - get_audio_cb() -> (audio_np, sr, duration)
    - apply_audio_cb(new_audio_np, sr, status_msg)
    - undo_cb() -> bool
    - redo_cb() -> bool
    """
    audio, sr, dur = get_audio_cb()
    if audio is None or len(audio) == 0:
        messagebox.showinfo(_t("ed_title", "Audio Editing Studio"), _t("ed_no_audio", "Please open or record audio first."), parent=parent)
        return

    win = tk.Toplevel(parent)
    win.title(_t("ed_title", "Audio Editing Studio — Cut, Merge & Volume"))
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    tw = min(1040, max(860, int(screen_w * 0.72)))
    th = min(760, max(620, int(screen_h * 0.78)))
    px = max(10, (screen_w - tw) // 2)
    py = max(10, (screen_h - th) // 2 - 20)
    win.geometry(f"{tw}x{th}+{px}+{py}")
    win.minsize(820, 580)
    win.configure(bg=Theme.BG_ROOT)
    win.transient(parent)

    state = {"sel_start": 0.0, "sel_end": float(dur), "dragging": False, "drag_anchor": 0.0, "playing": False}

    # =========================================================================
    # 1. TOP STUDIO HEADER & LIVE TELEMETRY STRIP
    # =========================================================================
    hdr = tk.Frame(win, bg=Theme.BG_HEADER, pady=8, padx=14, relief="raised", bd=1)
    hdr.pack(fill="x")
    tk.Label(
        hdr,
        text=f"✂️ {_t('ed_title', 'Audio Editing Studio')}",
        font=Theme.FONT_TITLE,
        fg=Theme.COLOR_CYAN,
        bg=Theme.BG_HEADER,
    ).pack(side="left")

    lbl_drag_badge = tk.Label(
        hdr,
        text="📥 Drag & Drop Audio/Video Here to Merge",
        font=("Inter", 8, "bold"),
        fg="#34d399",
        bg="#0f172a",
        padx=8,
        pady=2,
        relief="ridge",
        bd=1,
    )
    lbl_drag_badge.pack(side="left", padx=14)

    lbl_stats = tk.Label(
        hdr,
        text=f"DUR: {dur:.2f}s  |  {sr} Hz  |  PEAK: 0.0 dBFS  |  RMS: -inf dBFS",
        font=Theme.FONT_MONO_BOLD,
        fg="#cbd5e1",
        bg=Theme.BG_HEADER,
    )
    lbl_stats.pack(side="right")

    # =========================================================================
    # 2. DAW QUICK ACTION TOOLBAR
    # =========================================================================
    tb = tk.Frame(win, bg=Theme.BG_PANEL, pady=5, padx=10, relief="raised", bd=1)
    tb.pack(fill="x")

    def _tb_btn(text, cmd, bg="#1e293b", fg="#f8fafc"):
        b = tk.Button(
            tb, text=text, command=cmd, bg=bg, fg=fg,
            activebackground="#334155", activeforeground="#ffffff",
            font=("Inter", 8, "bold"), relief="raised", bd=1, padx=8, pady=3, cursor="hand2"
        )
        b.pack(side="left", padx=2)
        return b

    # =========================================================================
    # 3. INTERACTIVE WAVEFORM CANVAS (WITH SELECTION & TIME RULER)
    # =========================================================================
    wf_wrap = tk.Frame(win, bg="#050811", relief="sunken", bd=2, padx=4, pady=4)
    wf_wrap.pack(fill="x", padx=12, pady=(8, 4))

    canvas = tk.Canvas(wf_wrap, bg="#070b14", height=165, highlightthickness=0, cursor="xterm")
    canvas.pack(fill="x", expand=True)

    sel_bar = tk.Frame(wf_wrap, bg="#0f172a", pady=3, padx=8)
    sel_bar.pack(fill="x", pady=(3, 0))

    var_start = tk.StringVar(value="0.00")
    var_end = tk.StringVar(value=f"{dur:.2f}")
    lbl_sel_dur = tk.Label(sel_bar, text=f"Selection: {dur:.2f}s", font=Theme.FONT_MONO_BOLD, fg="#fbbf24", bg="#0f172a")
    lbl_sel_dur.pack(side="left")

    lbl_editor_status = tk.Label(sel_bar, text="Tip: Drag across waveform to select a region • Drop file to merge", font=("Inter", 8), fg="#94a3b8", bg="#0f172a")
    lbl_editor_status.pack(side="right")

    def _update_stats_and_vars():
        cur, cur_sr, cur_dur = get_audio_cb()
        if cur is not None and len(cur) > 0:
            pk = float(np.max(np.abs(cur)))
            rms = float(np.sqrt(np.mean(cur * cur)))
            pk_db = 20.0 * np.log10(max(1e-7, pk))
            rms_db = 20.0 * np.log10(max(1e-7, rms))
            lbl_stats.config(text=f"DUR: {cur_dur:.2f}s  |  {cur_sr} Hz  |  PEAK: {pk_db:.1f} dBFS  |  RMS: {rms_db:.1f} dBFS")
        else:
            lbl_stats.config(text="DUR: 0.00s")
        state["sel_start"] = max(0.0, min(state["sel_start"], cur_dur))
        state["sel_end"] = max(state["sel_start"], min(state["sel_end"], cur_dur))
        if state["sel_end"] <= state["sel_start"]:
            state["sel_start"] = 0.0
            state["sel_end"] = cur_dur
        var_start.set(f"{state['sel_start']:.2f}")
        var_end.set(f"{state['sel_end']:.2f}")
        lbl_sel_dur.config(text=f"Selection: {max(0.0, state['sel_end'] - state['sel_start']):.2f}s ({state['sel_start']:.2f}s → {state['sel_end']:.2f}s)")
        _draw_waveform()

    def _draw_waveform(_evt=None):
        canvas.delete("all")
        w = max(200, canvas.winfo_width())
        h = max(100, canvas.winfo_height())
        ruler_h = 20
        wf_h = h - ruler_h
        cy = ruler_h + wf_h / 2.0

        # Time ruler
        canvas.create_rectangle(0, 0, w, ruler_h, fill="#0f172a", outline="#1e293b")
        cur, _, cur_dur = get_audio_cb()
        if cur is None or len(cur) == 0 or cur_dur <= 0:
            return

        ticks = 8
        for i in range(ticks + 1):
            tx = int((i / ticks) * (w - 1))
            t_val = (i / ticks) * cur_dur
            canvas.create_line(tx, ruler_h - 5, tx, h, fill="#162033", width=1)
            anchor = "w" if i == 0 else ("e" if i == ticks else "center")
            canvas.create_text(tx + (2 if i == 0 else (-2 if i == ticks else 0)), 10, text=f"{t_val:.1f}s", fill="#64748b", font=("Consolas", 7), anchor=anchor)

        # Selection highlight
        sx1 = int((state["sel_start"] / cur_dur) * w)
        sx2 = int((state["sel_end"] / cur_dur) * w)
        if sx2 > sx1:
            canvas.create_rectangle(sx1, ruler_h, sx2, h, fill="#0c2d48", stipple="gray25", outline="")

        # Center line
        canvas.create_line(0, cy, w, cy, fill="#1e293b", width=1)

        # Waveform bars (fast NumPy bucket peak)
        n_bars = max(40, w // 2)
        step = max(1, len(cur) // n_bars)
        trimmed = cur[: n_bars * step]
        if len(trimmed) >= step:
            reshaped = trimmed.reshape(-1, step)
            peaks = np.max(np.abs(reshaped), axis=1)
            rmss = np.sqrt(np.mean(reshaped * reshaped, axis=1))
        else:
            peaks = np.abs(cur)
            rmss = peaks

        bar_w = w / float(len(peaks))
        amp_h = (wf_h / 2.0) * 0.90
        for idx, (pk, rm) in enumerate(zip(peaks, rmss)):
            bx = idx * bar_w
            in_sel = sx1 <= bx <= sx2
            col_pk = "#0284c7" if in_sel else "#1e3a5f"
            col_rm = "#38bdf8" if in_sel else "#334155"
            ph = max(1.0, float(pk) * amp_h)
            rh = max(1.0, float(rm) * amp_h)
            canvas.create_line(bx, cy - ph, bx, cy + ph, fill=col_pk, width=1.5)
            canvas.create_line(bx, cy - rh, bx, cy + rh, fill=col_rm, width=1.5)

        # Selection boundary handles
        if sx2 > sx1:
            canvas.create_line(sx1, ruler_h, sx1, h, fill="#22d3ee", width=2)
            canvas.create_line(sx2, ruler_h, sx2, h, fill="#f59e0b", width=2)

    def _x_to_sec(x_px):
        _, _, cur_dur = get_audio_cb()
        w = max(1, canvas.winfo_width())
        return max(0.0, min(cur_dur, (x_px / float(w)) * cur_dur))

    def _on_press(evt):
        t = _x_to_sec(evt.x)
        state["dragging"] = True
        state["drag_anchor"] = t
        state["sel_start"] = t
        state["sel_end"] = t
        _update_stats_and_vars()

    def _on_drag(evt):
        if not state["dragging"]:
            return
        t = _x_to_sec(evt.x)
        state["sel_start"] = min(state["drag_anchor"], t)
        state["sel_end"] = max(state["drag_anchor"], t)
        _update_stats_and_vars()

    def _on_release(evt):
        state["dragging"] = False
        if abs(state["sel_end"] - state["sel_start"]) < 0.05:
            _, _, cur_dur = get_audio_cb()
            state["sel_start"] = 0.0
            state["sel_end"] = cur_dur
        _update_stats_and_vars()

    canvas.bind("<Configure>", _draw_waveform)
    canvas.bind("<Button-1>", _on_press)
    canvas.bind("<B1-Motion>", _on_drag)
    canvas.bind("<ButtonRelease-1>", _on_release)

    # =========================================================================
    # 4. PREVIEW PLAYBACK & EDITING OPERATIONS
    # =========================================================================
    def _stop_preview():
        state["playing"] = False
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass
        lbl_editor_status.config(text="Preview stopped.")

    def _play_preview(selection_only=False):
        _stop_preview()
        cur, cur_sr, cur_dur = get_audio_cb()
        if cur is None or len(cur) == 0:
            return
        seg = trim_audio(cur, cur_sr, state["sel_start"], state["sel_end"]) if selection_only else cur
        state["playing"] = True
        lbl_editor_status.config(text=f"Playing {'selection' if selection_only else 'full audio'}...")

        def _play_worker():
            try:
                import sounddevice as sd
                sd.play(seg, cur_sr)
                sd.wait()
            except Exception:
                pass
            finally:
                state["playing"] = False
                if win.winfo_exists():
                    win.after(0, lambda: lbl_editor_status.config(text="Ready."))

        threading.Thread(target=_play_worker, daemon=True).start()

    def _commit(new_audio, new_sr, msg):
        apply_audio_cb(new_audio, new_sr, msg)
        _, _, new_dur = get_audio_cb()
        state["sel_start"] = 0.0
        state["sel_end"] = new_dur
        lbl_editor_status.config(text=msg)
        _update_stats_and_vars()

    def _parse_range():
        try:
            s = float(var_start.get())
            e = float(var_end.get())
            return s, e
        except ValueError:
            messagebox.showwarning("Invalid Range", "Enter numeric start and end times in seconds.", parent=win)
            return None, None

    def _do_trim():
        cur, cur_sr, _ = get_audio_cb()
        s, e = _parse_range()
        if s is None:
            return
        _commit(trim_audio(cur, cur_sr, s, e), cur_sr, f"Trimmed audio to {s:.2f}s - {e:.2f}s")

    def _do_cut():
        cur, cur_sr, _ = get_audio_cb()
        s, e = _parse_range()
        if s is None:
            return
        _commit(cut_range(cur, cur_sr, s, e), cur_sr, f"Cut range {s:.2f}s - {e:.2f}s")

    def _do_silence():
        cur, cur_sr, _ = get_audio_cb()
        s, e = _parse_range()
        if s is None:
            return
        _commit(silence_range(cur, cur_sr, s, e), cur_sr, f"Muted range {s:.2f}s - {e:.2f}s")

    def _merge_path(path):
        cur, cur_sr, _ = get_audio_cb()
        try:
            b_audio, b_sr = AudioLoader.load(path)
            cf = float(var_crossfade.get())
            merged = merge_audio(cur, cur_sr, b_audio, b_sr, crossfade_ms=cf)
            _commit(merged, cur_sr, f"Merged: {os.path.basename(path)} ({cf:.0f}ms crossfade)")
        except Exception as exc:
            messagebox.showerror("Merge Error", str(exc), parent=win)

    def _do_merge():
        path = filedialog.askopenfilename(
            parent=win,
            title=_t("ed_btn_merge", "Select Audio / Video File to Merge"),
            filetypes=[("Media Files", "*.wav *.mp3 *.flac *.ogg *.m4a *.aac *.wma *.opus *.webm *.mp4 *.mkv *.mov *.avi *.m4v"), ("All Files", "*.*")],
        )
        if path:
            _merge_path(path)

    def _do_select_all():
        _, _, cur_dur = get_audio_cb()
        state["sel_start"] = 0.0
        state["sel_end"] = cur_dur
        _update_stats_and_vars()

    def _do_undo():
        if undo_cb and undo_cb():
            _, _, cur_dur = get_audio_cb()
            state["sel_start"] = 0.0
            state["sel_end"] = cur_dur
            lbl_editor_status.config(text="Undid last edit.")
            _update_stats_and_vars()
        else:
            lbl_editor_status.config(text="Nothing to undo.")

    def _do_redo():
        if redo_cb and redo_cb():
            _, _, cur_dur = get_audio_cb()
            state["sel_start"] = 0.0
            state["sel_end"] = cur_dur
            lbl_editor_status.config(text="Redid edit.")
            _update_stats_and_vars()
        else:
            lbl_editor_status.config(text="Nothing to redo.")

    def _do_export():
        cur, cur_sr, _ = get_audio_cb()
        if cur is None or len(cur) == 0:
            return
        path = filedialog.asksaveasfilename(
            parent=win,
            title="Export Edited Audio",
            defaultextension=".wav",
            filetypes=[("WAV Audio (*.wav)", "*.wav"), ("FLAC Lossless (*.flac)", "*.flac"), ("MP3 Audio (*.mp3)", "*.mp3")],
        )
        if path:
            try:
                export_mastered_audio(path, cur, cur_sr)
                lbl_editor_status.config(text=f"Saved: {os.path.basename(path)}")
                messagebox.showinfo("Export Success", f"Edited audio saved:\n{path}", parent=win)
            except Exception as exc:
                messagebox.showerror("Export Error", str(exc), parent=win)

    # Populate Top Toolbar
    _tb_btn("▶ Play All", lambda: _play_preview(False), bg="#0284c7")
    _tb_btn("▶ Play Sel", lambda: _play_preview(True), bg="#0369a1")
    _tb_btn("⏹ Stop", _stop_preview)
    tk.Frame(tb, width=2, bg="#334155").pack(side="left", fill="y", padx=4)
    _tb_btn("✂️ Trim", _do_trim, bg="#0f766e")
    _tb_btn("🗑️ Cut", _do_cut, bg="#b91c1c")
    _tb_btn("🔇 Mute", _do_silence)
    _tb_btn("➕ Merge", _do_merge, bg="#059669")
    tk.Frame(tb, width=2, bg="#334155").pack(side="left", fill="y", padx=4)
    _tb_btn("↩ Undo", _do_undo)
    _tb_btn("↪ Redo", _do_redo)
    _tb_btn("💾 Export", _do_export, bg="#1d4ed8")

    # =========================================================================
    # 5. TABBED PRO SETTINGS & EFFECTS RACK
    # =========================================================================
    nb = ttk.Notebook(win)
    nb.pack(fill="both", expand=True, padx=12, pady=6)

    tab_cut = tk.Frame(nb, bg=Theme.BG_PANEL, padx=14, pady=10)
    tab_vol = tk.Frame(nb, bg=Theme.BG_PANEL, padx=14, pady=10)
    tab_fx = tk.Frame(nb, bg=Theme.BG_PANEL, padx=14, pady=10)
    tab_keys = tk.Frame(nb, bg=Theme.BG_PANEL, padx=14, pady=10)

    nb.add(tab_cut, text=f" ✂️ {_t('ed_sec_cut', 'Cut, Trim & Merge')} ")
    nb.add(tab_vol, text=f" 🔊 {_t('ed_sec_vol', 'Gain, Fade & Normalize')} ")
    nb.add(tab_fx, text=f" 🎛️ {_t('ed_sec_fx', 'Time, Denoise & FX')} ")
    nb.add(tab_keys, text=" ⌨️ Shortcuts & Drag-Drop ")

    # --- TAB 1: Cut, Trim & Merge ---
    r1 = tk.Frame(tab_cut, bg=Theme.BG_PANEL)
    r1.pack(fill="x", pady=(0, 8))
    tk.Label(r1, text=_t("ed_start_sec", "Start (sec):"), bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
    tk.Entry(r1, textvariable=var_start, width=10, bg="#080a10", fg="#22d3ee", insertbackground="#ffffff", font=Theme.FONT_MONO_BOLD).pack(side="left", padx=(6, 16))
    tk.Label(r1, text=_t("ed_end_sec", "End (sec):"), bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
    tk.Entry(r1, textvariable=var_end, width=10, bg="#080a10", fg="#fbbf24", insertbackground="#ffffff", font=Theme.FONT_MONO_BOLD).pack(side="left", padx=(6, 16))
    tk.Button(r1, text="Select All (Ctrl+A)", command=_do_select_all, bg="#1e293b", fg="#cbd5e1", relief="flat", padx=10, pady=3, cursor="hand2").pack(side="left")

    r2 = tk.Frame(tab_cut, bg=Theme.BG_PANEL)
    r2.pack(fill="x", pady=6)
    tk.Button(r2, text=f"✂️ {_t('ed_btn_trim', 'Keep Selection (Trim)')}  [Ctrl+T]", command=_do_trim, bg="#0284c7", fg="#ffffff", font=Theme.FONT_SUBTITLE, relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=(0, 8))
    tk.Button(r2, text=f"🗑️ {_t('ed_btn_cut', 'Cut Out Selection')}  [Del]", command=_do_cut, bg="#dc2626", fg="#ffffff", font=Theme.FONT_SUBTITLE, relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=(0, 8))
    tk.Button(r2, text="🔇 Mute Selection", command=_do_silence, bg="#475569", fg="#ffffff", font=Theme.FONT_SUBTITLE, relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left")

    ttk.Separator(tab_cut, orient="horizontal").pack(fill="x", pady=10)
    r3 = tk.Frame(tab_cut, bg=Theme.BG_PANEL)
    r3.pack(fill="x")
    var_crossfade = tk.DoubleVar(value=15.0)
    tk.Label(r3, text="Merge Crossfade (ms):", bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN).pack(side="left")
    tk.Scale(r3, from_=0, to=200, orient="horizontal", variable=var_crossfade, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, highlightthickness=0, length=160).pack(side="left", padx=8)
    tk.Button(r3, text=f"{_t('ed_btn_merge', '➕ Append / Merge Audio File...')}  [Ctrl+M]", command=_do_merge, bg="#059669", fg="#ffffff", font=Theme.FONT_SUBTITLE, relief="flat", padx=14, pady=6, cursor="hand2").pack(side="right")

    # --- TAB 2: Gain, Fade & Normalize ---
    var_gain = tk.IntVar(value=200)
    var_softclip = tk.BooleanVar(value=True)
    lbl_db_eq = tk.Label(tab_vol, text="+6.0 dB", font=Theme.FONT_MONO_BOLD, fg="#34d399", bg=Theme.BG_PANEL)

    def _on_gain_slide(_v=None):
        pct = max(1, var_gain.get())
        db = 20.0 * np.log10(pct / 100.0)
        lbl_db_eq.config(text=f"{db:+.1f} dB")

    def _apply_gain(pct=None):
        cur, cur_sr, _ = get_audio_cb()
        val = pct if pct is not None else var_gain.get()
        var_gain.set(int(val))
        _on_gain_slide()
        _commit(adjust_volume(cur, val, soft_clip=var_softclip.get()), cur_sr, f"Applied volume gain: {val}%")

    gv_row = tk.Frame(tab_vol, bg=Theme.BG_PANEL)
    gv_row.pack(fill="x", pady=(0, 6))
    tk.Label(gv_row, text="Volume Gain (%):", bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
    tk.Scale(gv_row, from_=10, to=400, orient="horizontal", variable=var_gain, command=_on_gain_slide, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, highlightthickness=0, length=300).pack(side="left", padx=8, fill="x", expand=True)
    tk.Label(gv_row, textvariable=var_gain, width=4, bg=Theme.BG_PANEL, fg="#38bdf8", font=Theme.FONT_MONO_BOLD).pack(side="left")
    lbl_db_eq.pack(side="left", padx=(2, 10))
    tk.Button(gv_row, text=_t("ed_btn_apply_vol", "Apply Gain"), command=_apply_gain, bg="#0284c7", fg="#ffffff", font=Theme.FONT_SUBTITLE, relief="flat", padx=12, pady=4, cursor="hand2").pack(side="right")

    gp_row = tk.Frame(tab_vol, bg=Theme.BG_PANEL)
    gp_row.pack(fill="x", pady=(0, 10))
    for pct in (50, 100, 150, 200, 300, 400):
        tk.Button(gp_row, text=f"{pct}%", command=lambda p=pct: _apply_gain(p), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=10, pady=3, cursor="hand2").pack(side="left", padx=2)
    tk.Checkbutton(gp_row, text="Soft-Clip Limiter (Prevent Distortion)", variable=var_softclip, bg=Theme.BG_PANEL, fg="#cbd5e1", selectcolor="#0f172a", activebackground=Theme.BG_PANEL).pack(side="right")

    ttk.Separator(tab_vol, orient="horizontal").pack(fill="x", pady=8)
    fd_row = tk.Frame(tab_vol, bg=Theme.BG_PANEL)
    fd_row.pack(fill="x", pady=4)
    var_fin = tk.DoubleVar(value=0.5)
    var_fout = tk.DoubleVar(value=0.5)
    tk.Label(fd_row, text="Fade In (s):", bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN).pack(side="left")
    tk.Entry(fd_row, textvariable=var_fin, width=6, bg="#080a10", fg="#38bdf8", font=Theme.FONT_MONO).pack(side="left", padx=(4, 12))
    tk.Label(fd_row, text="Fade Out (s):", bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN).pack(side="left")
    tk.Entry(fd_row, textvariable=var_fout, width=6, bg="#080a10", fg="#38bdf8", font=Theme.FONT_MONO).pack(side="left", padx=(4, 12))
    tk.Button(fd_row, text=_t("ed_btn_fade", "Apply Fade In/Out"), command=lambda: _commit(fade_audio(get_audio_cb()[0], get_audio_cb()[1], var_fin.get(), var_fout.get()), get_audio_cb()[1], f"Applied Fade In {var_fin.get()}s / Out {var_fout.get()}s"), bg="#0284c7", fg="#ffffff", relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left", padx=4)

    nm_row = tk.Frame(tab_vol, bg=Theme.BG_PANEL)
    nm_row.pack(fill="x", pady=6)
    tk.Button(nm_row, text=_t("ed_btn_norm", "Normalize (-1 dB)"), command=lambda: _commit(normalize_peak(get_audio_cb()[0], -1.0), get_audio_cb()[1], "Normalized peak to -1.0 dBFS"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left", padx=2)
    tk.Button(nm_row, text=_t("ed_btn_silence", "Trim Silence (-40 dB)"), command=lambda: _commit(trim_silence(get_audio_cb()[0], get_audio_cb()[1], -40.0), get_audio_cb()[1], "Trimmed silence (-40 dB)"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left", padx=2)
    tk.Button(nm_row, text="⚡ Master Voice (-14 LUFS)", command=lambda: _commit(master_voice_audio(get_audio_cb()[0], get_audio_cb()[1], denoise=True, highpass=True, target_lufs=-14.0), get_audio_cb()[1], "Mastered voice (-14 LUFS)"), bg="#059669", fg="#ffffff", relief="flat", padx=10, pady=4, cursor="hand2").pack(side="left", padx=4)

    # --- TAB 3: Time, Denoise & FX ---
    var_spd = tk.DoubleVar(value=1.0)
    sp_row = tk.Frame(tab_fx, bg=Theme.BG_PANEL)
    sp_row.pack(fill="x", pady=(0, 10))
    tk.Label(sp_row, text="Playback / Tempo Speed:", bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, font=Theme.FONT_SUBTITLE).pack(side="left")
    tk.Scale(sp_row, from_=0.5, to=2.0, resolution=0.05, orient="horizontal", variable=var_spd, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, highlightthickness=0, length=260).pack(side="left", padx=8, fill="x", expand=True)
    tk.Label(sp_row, textvariable=var_spd, width=5, bg=Theme.BG_PANEL, fg="#38bdf8", font=Theme.FONT_MONO_BOLD).pack(side="left")
    tk.Button(sp_row, text="Apply Speed", command=lambda: _commit(change_speed(get_audio_cb()[0], var_spd.get()), get_audio_cb()[1], f"Changed speed to {var_spd.get():.2f}x"), bg="#0284c7", fg="#ffffff", relief="flat", padx=10, pady=4, cursor="hand2").pack(side="right")

    fx_btns = tk.Frame(tab_fx, bg=Theme.BG_PANEL)
    fx_btns.pack(fill="x", pady=6)
    tk.Button(fx_btns, text=f"⏪ {_t('ed_btn_rev', 'Reverse Audio')}", command=lambda: _commit(reverse_audio(get_audio_cb()[0]), get_audio_cb()[1], "Reversed audio"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=4)
    tk.Button(fx_btns, text="🔇 High-Pass Rumble Filter (80 Hz)", command=lambda: _commit(highpass_filter(get_audio_cb()[0], get_audio_cb()[1], 80.0), get_audio_cb()[1], "Applied 80 Hz High-Pass Filter"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=4)
    tk.Button(fx_btns, text="✨ Spectral Noise Gate", command=lambda: _commit(spectral_noise_gate(get_audio_cb()[0], get_audio_cb()[1]), get_audio_cb()[1], "Applied Spectral Noise Gate"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=4)
    tk.Button(fx_btns, text="🎙️ De-Esser", command=lambda: _commit(deess_filter(get_audio_cb()[0], get_audio_cb()[1]), get_audio_cb()[1], "Applied De-Esser"), bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6, cursor="hand2").pack(side="left", padx=4)

    # --- TAB 4: Shortcuts & Drag-Drop Guide ---
    shortcuts_info = [
        ("Drag across waveform", "Select exact time range (Start → End) for Trim, Cut, Mute, or Preview"),
        ("Drag & Drop any file", "Drop WAV, MP3, FLAC, M4A, MP4, MKV onto the editor to merge/append it"),
        ("Space", "Play / Stop full audio preview"),
        ("Ctrl + T", "Keep Selection (Trim)"),
        ("Delete", "Cut Out Selection"),
        ("Ctrl + M", "Merge / Append Audio File"),
        ("Ctrl + Z / Ctrl + Y", "Undo / Redo Edit"),
        ("Ctrl + A", "Select Entire Audio"),
        ("Ctrl + S", "Export Edited Audio (WAV / FLAC / MP3)"),
    ]
    for k, desc in shortcuts_info:
        sr_row = tk.Frame(tab_keys, bg=Theme.BG_PANEL)
        sr_row.pack(fill="x", pady=2)
        tk.Label(sr_row, text=k, width=22, anchor="w", font=("Consolas", 9, "bold"), fg="#38bdf8", bg="#0f172a", padx=6, pady=2).pack(side="left", padx=(0, 10))
        tk.Label(sr_row, text=desc, anchor="w", font=Theme.FONT_SMALL, fg=Theme.TEXT_MAIN, bg=Theme.BG_PANEL).pack(side="left", fill="x", expand=True)

    # =========================================================================
    # 6. BOTTOM BAR & KEYBOARD SHORTCUTS + DRAG-AND-DROP
    # =========================================================================
    bot = tk.Frame(win, bg=Theme.BG_ROOT, padx=12, pady=8)
    bot.pack(fill="x")
    tk.Button(bot, text=f"↩ {_t('ed_btn_undo', 'Undo Last Edit')} (Ctrl+Z)", command=_do_undo, bg="#334155", fg="#f8fafc", relief="flat", padx=12, pady=5, cursor="hand2").pack(side="left", padx=(0, 6))
    tk.Button(bot, text="↪ Redo (Ctrl+Y)", command=_do_redo, bg="#334155", fg="#f8fafc", relief="flat", padx=12, pady=5, cursor="hand2").pack(side="left")
    tk.Button(bot, text=_t("dlg_close", "Close"), command=lambda: (_stop_preview(), win.destroy()), bg="#0284c7", fg="#ffffff", relief="flat", padx=18, pady=5, cursor="hand2").pack(side="right")

    win.bind("<space>", lambda e: _stop_preview() if state["playing"] else _play_preview(False))
    win.bind("<Control-t>", lambda e: _do_trim())
    win.bind("<Control-T>", lambda e: _do_trim())
    win.bind("<Delete>", lambda e: _do_cut())
    win.bind("<Control-m>", lambda e: _do_merge())
    win.bind("<Control-M>", lambda e: _do_merge())
    win.bind("<Control-z>", lambda e: _do_undo())
    win.bind("<Control-Z>", lambda e: _do_undo())
    win.bind("<Control-y>", lambda e: _do_redo())
    win.bind("<Control-Y>", lambda e: _do_redo())
    win.bind("<Control-a>", lambda e: _do_select_all())
    win.bind("<Control-A>", lambda e: _do_select_all())
    win.bind("<Control-s>", lambda e: _do_export())
    win.bind("<Control-S>", lambda e: _do_export())
    win.protocol("WM_DELETE_WINDOW", lambda: (_stop_preview(), win.destroy()))

    try:
        enable_drag_and_drop(win, lambda files: _merge_path(files[0]) if files else None)
    except Exception:
        pass

    _update_stats_and_vars()
