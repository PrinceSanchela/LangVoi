"""
Live Real-Time Captions & Floating Overlay Bar for LangVoi v2.3.0.0.
Always-on-top compact bar for live speech transcription, instant translation,
and accessibility read-aloud.
"""

import threading
import tkinter as tk
from tkinter import ttk
import numpy as np
import sounddevice as sd

from app.theme import Theme
from core.translator import Translator, TRANSLATION_LANGUAGES
from core.tts_engine import speak_text
from core.i18n import t as _t


def show_live_captions_overlay(parent, detector):
    win = tk.Toplevel(parent)
    win.title(_t("dlg_lc_title", "LangVoi Live Captions (Floating Overlay)"))
    win.geometry("760x165")
    win.configure(bg="#090d16")
    win.attributes("-topmost", True)

    state = {"running": False, "last_tx": ""}

    top = tk.Frame(win, bg="#0f172a")
    top.pack(fill="x", padx=8, pady=(6, 4))

    tk.Label(top, text=_t("dlg_lc_hdr", "LIVE CAPTIONS"), font=("Segoe UI", 9, "bold"), bg="#0f172a", fg="#38bdf8").pack(side="left", padx=(4, 10))

    # Source selector (Default Mic vs System Loopback if available)
    devices = []
    try:
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                devices.append(f"{idx}: {dev['name'][:36]}")
    except Exception:
        devices = ["0: Default Microphone"]

    var_dev = tk.StringVar(value=devices[0] if devices else "0: Default Microphone")
    ttk.Combobox(top, textvariable=var_dev, values=devices, state="readonly", width=28).pack(side="left", padx=4)

    var_target = tk.StringVar(value="en")
    ttk.Combobox(top, textvariable=var_target, values=list(TRANSLATION_LANGUAGES.keys())[:25], state="readonly", width=8).pack(side="left", padx=4)

    lbl_src = tk.Label(win, text=_t("dlg_lc_prompt", "Click 'Start Live' to begin real-time captioning & translation..."), font=("Segoe UI", 12, "bold"), bg="#090d16", fg="#f8fafc", wraplength=730, justify="left")
    lbl_src.pack(anchor="w", padx=12, pady=(4, 2))

    lbl_tx = tk.Label(win, text="", font=("Segoe UI", 11), bg="#090d16", fg="#a7f3d0", wraplength=730, justify="left")
    lbl_tx.pack(anchor="w", padx=12, pady=(0, 6))

    def _capture_loop():
        sr = 16000
        chunk_sec = 4.0
        dev_idx = None
        try:
            dev_idx = int(var_dev.get().split(":")[0])
        except Exception:
            dev_idx = None

        while state["running"]:
            try:
                rec = sd.rec(int(sr * chunk_sec), samplerate=sr, channels=1, dtype="float32", device=dev_idx)
                sd.wait()
                if not state["running"]:
                    break
                audio = rec.flatten()
                if float(np.sqrt(np.mean(audio ** 2))) < 0.008:
                    continue
                res = detector.identify_language(audio_raw=audio, sr_rate=sr)
                transcript = (res.get("transcript") or "").strip()
                if not transcript or transcript.startswith("[ Offline Notice"):
                    continue
                primary = res.get("primary", {})
                src_code = primary.get("code", "auto")
                tgt_code = var_target.get() or "en"
                tx_res = Translator.translate(transcript, source_lang=src_code if src_code != "unknown" else "auto", target_lang=tgt_code)
                tx_text = tx_res.get("translated_text") or ""
                state["last_tx"] = tx_text or transcript
                win.after(0, lambda t1=f"[{primary.get('name', 'Speech')}] {transcript}", t2=tx_text: (
                    lbl_src.config(text=t1),
                    lbl_tx.config(text=f"→ {t2}" if t2 else ""),
                ))
            except Exception:
                break

    def _toggle():
        if not state["running"]:
            state["running"] = True
            btn_toggle.config(text=_t("dlg_lc_stop", "Stop Live"), bg="#dc2626")
            threading.Thread(target=_capture_loop, daemon=True).start()
        else:
            state["running"] = False
            btn_toggle.config(text=_t("dlg_lc_start", "Start Live"), bg="#0284c7")

    btn_toggle = tk.Button(top, text=_t("dlg_lc_start", "Start Live"), command=_toggle, bg="#0284c7", fg="#ffffff", relief="flat", padx=10, pady=2)
    btn_toggle.pack(side="right", padx=4)

    tk.Button(
        top,
        text="Speak",
        command=lambda: speak_text(state.get("last_tx") or lbl_src.cget("text")),
        bg="#1e293b",
        fg="#e2e8f0",
        relief="flat",
        padx=8,
        pady=2,
    ).pack(side="right", padx=4)

    win.protocol("WM_DELETE_WINDOW", lambda: (state.__setitem__("running", False), win.destroy()))
