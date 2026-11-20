"""
Phonetic & Script Romanization Dialog for LangVoi v2.3.0.0.
Displays original script alongside Romanized pronunciation with Copy & TTS Speak buttons.
"""

import tkinter as tk
from tkinter import messagebox
from app.theme import Theme
from core.romanizer import romanize_text
from core.tts_engine import speak_text
from core.i18n import t as _t


def show_romanizer_dialog(parent, latest_analysis: dict):
    txt = (latest_analysis or {}).get("transcript", "").strip()
    if not txt:
        messagebox.showinfo(_t("dlg_rom_title", "Phonetic / Romanization"), _t("dlg_rom_empty", "No transcript available yet. Please open or record audio first."), parent=parent)
        return

    rom = romanize_text(txt)

    win = tk.Toplevel(parent)
    win.title(_t("dlg_rom_title", "Phonetic & Romanized Script View"))
    win.geometry("640x400")
    win.configure(bg=Theme.BG_ROOT)
    win.transient(parent)

    tk.Label(win, text=_t("dlg_rom_orig", "Original Script"), font=Theme.FONT_SUBTITLE, bg=Theme.BG_ROOT, fg="#38bdf8").pack(anchor="w", padx=16, pady=(12, 2))
    box_orig = tk.Text(win, height=5, bg="#0b1120", fg="#f8fafc", font=("Segoe UI", 11), wrap="word", relief="flat", padx=10, pady=8)
    box_orig.pack(fill="both", expand=True, padx=16, pady=(0, 8))
    box_orig.insert("1.0", txt)
    box_orig.config(state="disabled")

    tk.Label(win, text=_t("dlg_rom_phon", "Phonetic / Romanized Pronunciation"), font=Theme.FONT_SUBTITLE, bg=Theme.BG_ROOT, fg="#34d399").pack(anchor="w", padx=16, pady=(4, 2))
    box_rom = tk.Text(win, height=5, bg="#0b1120", fg="#a7f3d0", font=("Segoe UI", 11), wrap="word", relief="flat", padx=10, pady=8)
    box_rom.pack(fill="both", expand=True, padx=16, pady=(0, 10))
    box_rom.insert("1.0", rom)
    box_rom.config(state="disabled")

    def _copy():
        win.clipboard_clear()
        win.clipboard_append(rom)
        messagebox.showinfo(_t("dlg_copied", "Copied"), "Romanized text copied to clipboard.", parent=win)

    btns = tk.Frame(win, bg=Theme.BG_ROOT)
    btns.pack(fill="x", padx=16, pady=(0, 12))
    tk.Button(btns, text=_t("dlg_rom_copy", "Copy Romanized"), command=_copy, bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6).pack(side="left")
    tk.Button(btns, text=_t("dlg_rom_speak", "Speak Aloud (TTS)"), command=lambda: speak_text(txt), bg="#0284c7", fg="#ffffff", relief="flat", padx=12, pady=6).pack(side="left", padx=8)
    tk.Button(btns, text=_t("dlg_close", "Close"), command=win.destroy, bg="#334155", fg="#f8fafc", relief="flat", padx=14, pady=6).pack(side="right")
