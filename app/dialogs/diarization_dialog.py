"""
Speaker Diarization & Code-Switching Timeline Dialog for LangVoi v2.3.0.0.
Displays color-coded speaker turns, per-segment language tags, and export actions.
"""

import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from app.theme import Theme
from core.diarizer import diarize_segments, summarize_code_switching
from core.exporter import save_subtitles
from core.i18n import t as _t


SPEAKER_COLORS = ["#38bdf8", "#a78bfa", "#34d399", "#fbbf24"]


def show_diarization_dialog(parent, audio, sr: int, latest_analysis: dict = None):
    if audio is None or len(audio) == 0:
        messagebox.showinfo(_t("dlg_diar_hdr", "Speaker Diarization"), _t("dlg_diar_empty", "Please open or record audio first."), parent=parent)
        return

    win = tk.Toplevel(parent)
    win.title(_t("dlg_diar_title", "Speaker Diarization & Code-Switching Timeline"))
    win.geometry("760x480")
    win.configure(bg=Theme.BG_ROOT)
    win.transient(parent)

    segs = (latest_analysis or {}).get("timeline_segments")
    primary_lang = ((latest_analysis or {}).get("primary") or {}).get("name") or ""
    primary_code = ((latest_analysis or {}).get("primary") or {}).get("code") or ""
    full_tx = ((latest_analysis or {}).get("transcript") or "").strip()

    hdr = tk.Frame(win, bg=Theme.BG_PANEL, bd=1, relief="solid")
    hdr.pack(fill="x", padx=14, pady=(12, 8))
    tk.Label(
        hdr,
        text=_t("dlg_diar_hdr", "Speaker Diarization & Multilingual Code-Switching"),
        font=Theme.FONT_TITLE,
        bg=Theme.BG_PANEL,
        fg=Theme.TEXT_MAIN,
    ).pack(anchor="w", padx=12, pady=(8, 2))
    lbl_sub = tk.Label(
        hdr,
        text=_t("dlg_diar_analyzing", "Analyzing speaker turns..."),
        font=Theme.FONT_SMALL,
        bg=Theme.BG_PANEL,
        fg="#38bdf8",
    )
    lbl_sub.pack(anchor="w", padx=12, pady=(0, 8))

    txt = tk.Text(
        win,
        bg="#0b1120",
        fg=Theme.TEXT_MAIN,
        font=("Consolas", 10),
        wrap="word",
        relief="flat",
        padx=10,
        pady=8,
    )
    txt.pack(fill="both", expand=True, padx=14, pady=4)

    for idx, col in enumerate(SPEAKER_COLORS, 1):
        txt.tag_configure(f"spk_{idx}", foreground=col, font=("Consolas", 10, "bold"))
    txt.tag_configure("lang", foreground="#fbbf24")
    txt.tag_configure("time", foreground="#94a3b8")

    plain_lines = []
    diarized_ref = []

    def _populate(diarized, cs):
        if not win.winfo_exists():
            return
        diarized_ref[:] = diarized
        lbl_sub.config(
            text=f"{cs.get('summary', '')}  •  Segments: {len(diarized)}",
            fg="#38bdf8" if cs.get("is_multilingual") else "#a7f3d0",
        )
        txt.config(state="normal")
        txt.delete("1.0", "end")
        plain_lines.clear()
        for i, s in enumerate(diarized):
            spk = s.get("speaker", "Speaker 1")
            try:
                spk_num = int(spk.split()[-1])
            except Exception:
                spk_num = 1
            tag_name = f"spk_{((spk_num - 1) % len(SPEAKER_COLORS)) + 1}"
            t_str = f"[{s.get('start_sec', 0):.1f}s - {s.get('end_sec', 0):.1f}s] "
            lang_label = s.get("language") or s.get("code") or primary_lang or primary_code or "Speech"
            l_str = f"({lang_label}) "
            body = (s.get("transcript") or "").strip()
            if not body and full_tx and len(diarized) > 0:
                words = full_tx.split()
                chunk_sz = max(1, len(words) // len(diarized))
                w_start = i * chunk_sz
                w_end = len(words) if i == len(diarized) - 1 else (i + 1) * chunk_sz
                body = " ".join(words[w_start:w_end])
            if not body:
                body = "(Active speech segment)"

            txt.insert("end", t_str, "time")
            txt.insert("end", f"{spk} ", tag_name)
            txt.insert("end", l_str, "lang")
            txt.insert("end", f"{body}\n")
            plain_lines.append(f"{t_str}{spk} {l_str}{body}")
        txt.config(state="disabled")

    def _worker():
        diarized = diarize_segments(audio, sr, timeline_segments=segs)
        cs = summarize_code_switching(diarized)
        win.after(0, lambda: _populate(diarized, cs))

    threading.Thread(target=_worker, daemon=True).start()

    def _copy():
        win.clipboard_clear()
        win.clipboard_append("\n".join(plain_lines))
        messagebox.showinfo("Copied", "Diarization timeline copied to clipboard.", parent=win)

    def _export_srt():
        path = filedialog.asksaveasfilename(
            parent=win,
            title="Export Diarized Subtitles",
            defaultextension=".srt",
            filetypes=[("SubRip (*.srt)", "*.srt"), ("WebVTT (*.vtt)", "*.vtt"), ("JSON (*.json)", "*.json")],
        )
        if not path:
            return
        payload = dict(latest_analysis or {})
        payload["timeline_segments"] = [
            {**s, "transcript": f"[{s.get('speaker', 'Speaker 1')}] {(s.get('transcript') or '').strip()}"}
            for s in diarized_ref
        ]
        save_subtitles(path, payload)
        messagebox.showinfo("Exported", f"Saved diarized timeline to:\n{path}", parent=win)

    btns = tk.Frame(win, bg=Theme.BG_ROOT)
    btns.pack(fill="x", padx=14, pady=(6, 12))
    tk.Button(btns, text="Copy Timeline", command=_copy, bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6).pack(side="left")
    tk.Button(btns, text="Export SRT / VTT / JSON", command=_export_srt, bg="#0284c7", fg="#ffffff", relief="flat", padx=12, pady=6).pack(side="left", padx=8)
    tk.Button(btns, text="Close", command=win.destroy, bg="#334155", fg="#f8fafc", relief="flat", padx=14, pady=6).pack(side="right")
