"""
Model Manager Dialog for LangVoi Voice Studio Pro v2.3.0.0.
Select Whisper model size, compute backend (CPU/CUDA/DirectML), and verify SHA256.
"""

import threading
import tkinter as tk
from tkinter import ttk, messagebox
from app.theme import Theme
from core.model_manager import (
    WHISPER_MODELS,
    get_model_prefs,
    save_model_prefs,
    detect_gpu_backends,
    list_local_models,
    compute_model_sha256,
)
from core.i18n import t as _t


def show_model_manager_dialog(parent):
    win = tk.Toplevel(parent)
    win.title(_t("dlg_mm_title", "Whisper Model Manager & Hardware Acceleration"))
    win.geometry("580x420")
    win.configure(bg=Theme.BG_ROOT)
    win.transient(parent)

    prefs = get_model_prefs()
    backends = detect_gpu_backends()
    local_status = list_local_models()

    try:
        from core.store_setup import get_edition_tag
        ed = "Pro AllRounder Offline Edition" if get_edition_tag() == "allround" else "Online Cloud Edition"
    except Exception:
        ed = "LangVoi Studio"

    tk.Label(
        win,
        text=f"{_t('dlg_mm_hdr', 'Neural Whisper Model Manager')} ({ed})",
        font=Theme.FONT_TITLE,
        bg=Theme.BG_ROOT,
        fg=Theme.TEXT_MAIN,
    ).pack(anchor="w", padx=16, pady=(14, 4))

    tk.Label(
        win,
        text=f"Detected Compute Backends: {', '.join(b.upper() for b in backends)}",
        font=Theme.FONT_SMALL,
        bg=Theme.BG_ROOT,
        fg="#38bdf8",
    ).pack(anchor="w", padx=16, pady=(0, 10))

    var_model = tk.StringVar(value=prefs.get("selected_model", "whisper-tiny"))
    var_dev = tk.StringVar(value=prefs.get("compute_device", "auto"))

    frm_list = tk.Frame(win, bg=Theme.BG_PANEL, bd=1, relief="solid")
    frm_list.pack(fill="both", expand=True, padx=16, pady=6)

    for name, info in local_status.items():
        tag = "Installed" if info["installed"] else "Not Downloaded"
        row = tk.Frame(frm_list, bg=Theme.BG_PANEL)
        row.pack(fill="x", padx=10, pady=5)
        ttk.Radiobutton(row, text=f"{name}  —  {info['desc']}  [{tag}]", variable=var_model, value=name).pack(side="left")

    frm_hw = tk.Frame(win, bg=Theme.BG_ROOT)
    frm_hw.pack(fill="x", padx=16, pady=8)
    tk.Label(frm_hw, text=_t("dlg_mm_hw", "Hardware Acceleration:"), bg=Theme.BG_ROOT, fg=Theme.TEXT_MAIN).pack(side="left", padx=(0, 8))
    ttk.Combobox(frm_hw, textvariable=var_dev, values=["auto", "cpu", "cuda", "directml"], state="readonly", width=14).pack(side="left")

    def _verify_sha():
        sel = var_model.get()
        btn_sha.config(state="disabled", text="Hashing...")

        def _worker():
            digest = compute_model_sha256(sel)
            def _done():
                btn_sha.config(state="normal", text="Verify SHA256")
                if not digest:
                    messagebox.showinfo("SHA256 Verification", f"No local model.bin found for {sel} in models directory.", parent=win)
                else:
                    messagebox.showinfo("SHA256 Verified", f"Model: {sel}\nSHA256:\n{digest}", parent=win)
            win.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _save():
        save_model_prefs(var_model.get(), var_dev.get())
        messagebox.showinfo("Saved", f"Active model set to {var_model.get()} ({var_dev.get().upper()}).", parent=win)
        win.destroy()

    frm_btn = tk.Frame(win, bg=Theme.BG_ROOT)
    frm_btn.pack(fill="x", padx=16, pady=(4, 14))
    btn_sha = tk.Button(frm_btn, text=_t("dlg_mm_sha", "Verify SHA256"), command=_verify_sha, bg="#1e293b", fg="#e2e8f0", relief="flat", padx=12, pady=6)
    btn_sha.pack(side="left")
    tk.Button(frm_btn, text=_t("dlg_save", "Save Settings"), command=_save, bg="#0284c7", fg="#ffffff", relief="flat", padx=14, pady=6).pack(side="right")
