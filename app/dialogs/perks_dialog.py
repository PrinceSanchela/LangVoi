"""
LangVoi Studio - Creator Perks Hub & Partner Deals Dialog.
High-converting, trustworthy, aesthetic creator dashboard featuring:
- Free VSTs, plugins & sound tools (Adsterra Smartlink)
- Studio vocal microphones & gear (Amazon India affiliate)
- 24-bit audio interfaces (Amazon India affiliate)
- Commercial studio license upgrade (Gumroad)
Designed for Prince Sanchela.
"""

import os
import json
import webbrowser
import tkinter as tk
from tkinter import ttk
from app.theme import Theme
from core.i18n import t as _t


def show_perks_dialog(parent):
    """Opens the sleek, high-trust Creator Perks Hub & Exclusive Partner Deals dialog."""
    dlg = tk.Toplevel(parent)
    dlg.title(_t("dlg_perks_title", "LangVoi — Creator Perks Hub & Partner Deals"))

    # Responsive screen sizing
    screen_w = dlg.winfo_screenwidth()
    screen_h = dlg.winfo_screenheight()
    target_w = min(880, max(760, int(screen_w * 0.68)))
    target_h = min(720, max(560, int(screen_h * 0.75)))
    pos_x = (screen_w - target_w) // 2
    pos_y = (screen_h - target_h) // 2 - 20
    dlg.geometry(f"{target_w}x{target_h}+{pos_x}+{pos_y}")
    dlg.minsize(720, 500)
    dlg.configure(bg=Theme.BG_ROOT)
    dlg.transient(parent)

    # 1. Header Banner
    hdr = tk.Frame(dlg, bg="#131926", padx=18, pady=14, relief="ridge", bd=1)
    hdr.pack(fill="x")

    top_badge_row = tk.Frame(hdr, bg="#131926")
    top_badge_row.pack(fill="x")

    tk.Label(
        top_badge_row,
        text=_t("dlg_perks_hdr", "🎁 LANGVOI CREATOR PERKS & PARTNER HUB"),
        font=("Inter", 12, "bold"),
        fg="#fbbf24",
        bg="#131926"
    ).pack(side="left")

    tk.Label(
        top_badge_row,
        text="⚡ Curated for Audio Engineers & Creators",
        font=("Inter", 8, "bold"),
        fg="#34d399",
        bg="#131926"
    ).pack(side="right")

    tk.Label(
        hdr,
        text="Special sponsor perks, free audio software, verified studio hardware, and commercial licenses to elevate your sound.",
        font=("Inter", 9),
        fg="#94a3b8",
        bg="#131926"
    ).pack(anchor="w", pady=(4, 0))

    # 2. Main Scrollable Container
    container = tk.Frame(dlg, bg=Theme.BG_ROOT)
    container.pack(fill="both", expand=True, padx=14, pady=12)

    canvas = tk.Canvas(container, bg=Theme.BG_ROOT, highlightthickness=0)
    scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg=Theme.BG_ROOT)

    scroll_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    def _on_canvas_configure(event):
        canvas.itemconfig(canvas_window, width=event.width)
    canvas.bind("<Configure>", _on_canvas_configure)

    canvas.configure(xscrollcommand=scrollbar.set, yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    dlg.protocol("WM_DELETE_WINDOW", lambda: (_unbind_mousewheel(canvas), dlg.destroy()))

    def _unbind_mousewheel(c):
        try:
            c.unbind_all("<MouseWheel>")
        except Exception:
            pass

    # Load links
    cfg_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "config",
        "monetization_config.json"
    )
    gumroad_url = "https://codeprince.gumroad.com/l/langvoi"
    coffee_url = "https://buymeacoffee.com/princesanchela"
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                cl = data.get("creator_links", {})
                gumroad_url = cl.get("gumroad_commercial", gumroad_url)
                coffee_url = cl.get("buymeacoffee", coffee_url)
        except Exception:
            pass

    # =========================================================================
    # CARD 1: STUDIO VOCAL MICROPHONES (AMAZON INDIA)
    # =========================================================================
    c2 = tk.Frame(scroll_frame, bg="#0f1923", relief="groove", bd=1, padx=16, pady=12)
    c2.pack(fill="x", expand=True, pady=6)

    c2_top = tk.Frame(c2, bg="#0f1923")
    c2_top.pack(fill="x")

    tk.Label(
        c2_top,
        text="🎙️ STUDIO HARDWARE LAB",
        font=("Inter", 8, "bold"),
        fg="#34d399",
        bg="#064e3b",
        padx=8,
        pady=2,
        relief="groove",
        bd=1
    ).pack(side="left")

    tk.Label(
        c2_top,
        text="Amazon.in Verified",
        font=("Inter", 8),
        fg="#94a3b8",
        bg="#0f1923"
    ).pack(side="right")

    tk.Label(
        c2,
        text="High-SNR Vocal Microphones (Shure SM7B, Audio-Technica, Elgato)",
        font=("Inter", 11, "bold"),
        fg="#ffffff",
        bg="#0f1923"
    ).pack(anchor="w", pady=(6, 2))

    tk.Label(
        c2,
        text="Eliminate background room noise and flutter echo in speech recordings with industry-standard dynamic broadcast microphones.",
        font=("Inter", 9),
        fg="#94a3b8",
        bg="#0f1923",
        wraplength=660,
        justify="left"
    ).pack(anchor="w", pady=(0, 8))

    btn_c2 = tk.Button(
        c2,
        text="🎙️ Explore Recommended Microphones (Storefront) →",
        font=("Inter", 9, "bold"),
        bg="#059669",
        fg="#ffffff",
        activebackground="#10b981",
        activeforeground="#ffffff",
        relief="flat",
        padx=14,
        pady=6,
        cursor="hand2",
        command=lambda: (_open_gear(parent, dlg))
    )
    btn_c2.pack(anchor="w")
    btn_c2.bind("<Enter>", lambda e: btn_c2.config(bg="#10b981"))
    btn_c2.bind("<Leave>", lambda e: btn_c2.config(bg="#059669"))

    # =========================================================================
    # CARD 3: 24-BIT AUDIO INTERFACES (AMAZON INDIA)
    # =========================================================================
    c3 = tk.Frame(scroll_frame, bg="#0d1b2a", relief="groove", bd=1, padx=16, pady=12)
    c3.pack(fill="x", expand=True, pady=6)

    c3_top = tk.Frame(c3, bg="#0d1b2a")
    c3_top.pack(fill="x")

    tk.Label(
        c3_top,
        text="🎧 AUDIO INTERFACES & PREAMPS",
        font=("Inter", 8, "bold"),
        fg="#38bdf8",
        bg="#0c4a6e",
        padx=8,
        pady=2,
        relief="groove",
        bd=1
    ).pack(side="left")

    tk.Label(
        c3_top,
        text="Amazon.in Verified",
        font=("Inter", 8),
        fg="#94a3b8",
        bg="#0d1b2a"
    ).pack(side="right")

    tk.Label(
        c3,
        text="Focusrite Scarlett & Studio 192kHz Acoustic Preamps",
        font=("Inter", 11, "bold"),
        fg="#ffffff",
        bg="#0d1b2a"
    ).pack(anchor="w", pady=(6, 2))

    tk.Label(
        c3,
        text="Crystal-clear 24-bit studio audio capture with 120dB dynamic range for maximum acoustic biometric precision.",
        font=("Inter", 9),
        fg="#94a3b8",
        bg="#0d1b2a",
        wraplength=660,
        justify="left"
    ).pack(anchor="w", pady=(0, 8))

    btn_c3 = tk.Button(
        c3,
        text="🎧 View Tested Audio Interfaces →",
        font=("Inter", 9, "bold"),
        bg="#0284c7",
        fg="#ffffff",
        activebackground="#38bdf8",
        activeforeground="#ffffff",
        relief="flat",
        padx=14,
        pady=6,
        cursor="hand2",
        command=lambda: (_open_gear(parent, dlg))
    )
    btn_c3.pack(anchor="w")
    btn_c3.bind("<Enter>", lambda e: btn_c3.config(bg="#38bdf8"))
    btn_c3.bind("<Leave>", lambda e: btn_c3.config(bg="#0284c7"))

    # =========================================================================
    # CARD 4: COMMERCIAL GUMROAD LICENSE
    # =========================================================================
    c4 = tk.Frame(scroll_frame, bg="#1a102a", relief="groove", bd=1, padx=16, pady=12)
    c4.pack(fill="x", expand=True, pady=6)

    c4_top = tk.Frame(c4, bg="#1a102a")
    c4_top.pack(fill="x")

    tk.Label(
        c4_top,
        text="💎 COMMERCIAL STUDIO LICENSE",
        font=("Inter", 8, "bold"),
        fg="#c084fc",
        bg="#3b0764",
        padx=8,
        pady=2,
        relief="groove",
        bd=1
    ).pack(side="left")

    tk.Label(
        c4_top,
        text="Gumroad Secure ($15 Lifetime)",
        font=("Inter", 8),
        fg="#94a3b8",
        bg="#1a102a"
    ).pack(side="right")

    tk.Label(
        c4,
        text="LangVoi Voice Studio Pro - Lifetime Commercial Rights",
        font=("Inter", 11, "bold"),
        fg="#ffffff",
        bg="#1a102a"
    ).pack(anchor="w", pady=(6, 2))

    tk.Label(
        c4,
        text="Use all voice biometrics, timeline transcription, and multi-language detection outputs in commercial client work, YouTube monetization, games, and podcasts.",
        font=("Inter", 9),
        fg="#94a3b8",
        bg="#1a102a",
        wraplength=660,
        justify="left"
    ).pack(anchor="w", pady=(0, 8))

    btn_c4 = tk.Button(
        c4,
        text="💎 Unlock Lifetime Commercial License ($15) →",
        font=("Inter", 9, "bold"),
        bg="#7c3aed",
        fg="#ffffff",
        activebackground="#8b5cf6",
        activeforeground="#ffffff",
        relief="flat",
        padx=14,
        pady=6,
        cursor="hand2",
        command=lambda: webbrowser.open(gumroad_url)
    )
    btn_c4.pack(anchor="w")
    btn_c4.bind("<Enter>", lambda e: btn_c4.config(bg="#8b5cf6"))
    btn_c4.bind("<Leave>", lambda e: btn_c4.config(bg="#7c3aed"))


def _open_gear(parent, current_dlg):
    current_dlg.destroy()
    from app.dialogs.gear_dialog import show_gear_dialog
    show_gear_dialog(parent)
