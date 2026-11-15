"""
Pronunciation & Accent Coaching Dialog for LangVoi v2.3.0.0.
Compares spoken transcript & acoustic biometrics against a target phrase.
"""

import tkinter as tk
from tkinter import messagebox
from app.theme import Theme
from core.coach import compare_pronunciation
from core.i18n import t as _t


def show_coach_dialog(parent, latest_metrics: dict, latest_analysis: dict):
    if not latest_metrics or not latest_analysis:
        messagebox.showinfo(_t("dlg_coach_hdr", "Pronunciation & Prosody Coach"), _t("dlg_coach_empty", "Please open or record your spoken audio first."), parent=parent)
        return

    win = tk.Toplevel(parent)
    win.title(_t("dlg_coach_title", "Pronunciation & Accent Coaching Studio"))
    win.geometry("620x430")
    win.configure(bg=Theme.BG_ROOT)
    win.transient(parent)

    tk.Label(
        win,
        text=_t("dlg_coach_hdr", "Pronunciation & Prosody Coach"),
        font=Theme.FONT_TITLE,
        bg=Theme.BG_ROOT,
        fg=Theme.TEXT_MAIN,
    ).pack(anchor="w", padx=16, pady=(14, 4))

    detected_txt = (latest_analysis.get("transcript") or "").strip()
    tk.Label(
        win,
        text=f"Your Spoken Transcript: {detected_txt[:140] or '(No transcript)'}",
        font=Theme.FONT_SMALL,
        bg=Theme.BG_ROOT,
        fg="#94a3b8",
        wraplength=580,
        justify="left",
    ).pack(anchor="w", padx=16, pady=(0, 8))

    frm_in = tk.Frame(win, bg=Theme.BG_ROOT)
    frm_in.pack(fill="x", padx=16, pady=4)
    tk.Label(frm_in, text=_t("dlg_coach_target", "Target Reference Phrase:"), bg=Theme.BG_ROOT, fg=Theme.TEXT_MAIN).pack(anchor="w")
    ent = tk.Entry(frm_in, bg="#0f172a", fg="#f8fafc", insertbackground="#f8fafc", font=("Segoe UI", 11), relief="flat")
    ent.pack(fill="x", pady=(4, 6), ipady=6)
    if detected_txt:
        ent.insert(0, detected_txt)

    res_box = tk.Text(win, bg="#0b1120", fg="#e2e8f0", font=("Segoe UI", 10), relief="flat", wrap="word", height=11, padx=12, pady=10)
    res_box.pack(fill="both", expand=True, padx=16, pady=8)

    def _evaluate():
        ref = ent.get().strip()
        if not ref:
            messagebox.showinfo("Input Required", "Please enter a target phrase to evaluate.", parent=win)
            return
        res = compare_pronunciation(
            latest_metrics,
            learner_transcript=detected_txt,
            reference_transcript=ref,
        )
        res_box.config(state="normal")
        res_box.delete("1.0", "end")
        res_box.insert("end", f"OVERALL SCORE: {res['overall_score']} / 100\n\n")
        res_box.insert("end", f"• Lexical Match:   {res['lexical_score']}%\n")
        res_box.insert("end", f"• Signal Clarity:  {res['clarity_score']}%\n")
        res_box.insert("end", f"• Your Avg Pitch:  {latest_metrics.get('avg_pitch_hz', 0)} Hz ({latest_metrics.get('musical_note', 'N/A')})\n")
        res_box.insert("end", f"• Speaking Tempo:  {latest_metrics.get('tempo_wpm', 0)} WPM\n\n")
        res_box.insert("end", "Coaching Feedback:\n")
        for tip in res["feedback"]:
            res_box.insert("end", f"  → {tip}\n")
        res_box.config(state="disabled")

    btns = tk.Frame(win, bg=Theme.BG_ROOT)
    btns.pack(fill="x", padx=16, pady=(0, 14))
    tk.Button(btns, text=_t("dlg_coach_eval", "Evaluate Pronunciation"), command=_evaluate, bg="#0284c7", fg="#ffffff", relief="flat", padx=14, pady=6).pack(side="left")
    tk.Button(btns, text=_t("dlg_close", "Close"), command=win.destroy, bg="#334155", fg="#f8fafc", relief="flat", padx=14, pady=6).pack(side="right")

    _evaluate()
