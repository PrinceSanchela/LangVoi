"""
LangVoi Voice Studio Pro - Creator Experience & Transparency Consent Dialog.
High-Trust, Beautiful Dark-Glass Studio Modal (Fully Responsive & High-DPI Calibrated).
Architect: Prince Sanchela.
"""

import tkinter as tk
from app.theme import Theme
from core.telemetry import telemetry
from core.i18n import t as _t


def show_telemetry_consent_dialog(parent, on_complete=None, force_show=False, edition="Online Edition"):
    """
    Displays the Creator Experience & Analytics consent dialog.
    Only shows if the user has not been prompted yet, unless force_show=True.
    """
    if not force_show and telemetry.has_prompted:
        if on_complete:
            on_complete()
        return

    dialog = tk.Toplevel(parent)
    dialog.title(_t("dlg_tel_title", "LangVoi Creator Experience & Privacy Transparency"))
    dialog.geometry("820x680")
    dialog.minsize(800, 640)
    dialog.configure(bg=Theme.BG_ROOT)
    dialog.transient(parent)
    dialog.grab_set()

    # Center on parent window
    try:
        dialog.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        dx = px + max(0, (pw - 820) // 2)
        dy = py + max(0, (ph - 680) // 2)
        dialog.geometry(f"+{dx}+{dy}")
    except Exception:
        pass

    # Master Container with Generous Padding
    main_frame = tk.Frame(dialog, bg=Theme.BG_ROOT, padx=28, pady=20)
    main_frame.pack(fill="both", expand=True)

    # 1. Header with Badge & Title
    badge_lbl = tk.Label(
        main_frame,
        text="● PRIVACY-FIRST TELEMETRY & DIAGNOSTICS",
        font=("Segoe UI", 8, "bold"),
        fg=Theme.COLOR_CYAN,
        bg=Theme.BG_PANEL,
        padx=12,
        pady=4
    )
    badge_lbl.pack(anchor="w", pady=(0, 8))

    title_lbl = tk.Label(
        main_frame,
        text=_t("dlg_tel_hdr", "Welcome to LangVoi Voice Studio Pro"),
        font=("Segoe UI", 16, "bold"),
        fg=Theme.TEXT_MAIN,
        bg=Theme.BG_ROOT
    )
    title_lbl.pack(anchor="w")

    subtitle_lbl = tk.Label(
        main_frame,
        text="Help us deliver flawless audio intelligence and stability by sharing anonymous diagnostics.",
        font=("Segoe UI", 9),
        fg=Theme.TEXT_MUTED,
        bg=Theme.BG_ROOT,
        wraplength=760,
        justify="left"
    )
    subtitle_lbl.pack(anchor="w", pady=(4, 16))

    # 2. Side-by-Side Trust Cards Container (Grid-based 50/50 split)
    cards_frame = tk.Frame(main_frame, bg=Theme.BG_ROOT)
    cards_frame.pack(fill="x", pady=(0, 16))
    cards_frame.columnconfigure(0, weight=1, uniform="trust_cards")
    cards_frame.columnconfigure(1, weight=1, uniform="trust_cards")

    # Card A: What We Analyze (Green Card)
    card_a = tk.Frame(cards_frame, bg=Theme.BG_PANEL, highlightthickness=1, highlightbackground=Theme.BORDER_LIGHT, padx=16, pady=14)
    card_a.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)

    ca_title = tk.Label(card_a, text="🟢 What We Analyze (Opt-In)", font=("Segoe UI", 10, "bold"), fg=Theme.COLOR_GREEN, bg=Theme.BG_PANEL)
    ca_title.pack(anchor="w", pady=(0, 8))

    bullets_a = [
        "✓ App Version & Edition (Online vs Offline)",
        "✓ OS Platform & CPU Architecture",
        "✓ Anonymous Session Duration & Crashes",
        "✓ Country/Region (Inferred via server IP)"
    ]
    for b in bullets_a:
        lbl = tk.Label(card_a, text=b, font=("Segoe UI", 9), fg=Theme.TEXT_MAIN, bg=Theme.BG_PANEL, anchor="w", justify="left", wraplength=340)
        lbl.pack(fill="x", pady=2)

    # Card B: What NEVER Leaves Your PC (Red/Shield Card)
    card_b = tk.Frame(cards_frame, bg=Theme.BG_PANEL, highlightthickness=1, highlightbackground=Theme.BORDER_LIGHT, padx=16, pady=14)
    card_b.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=0)

    cb_title = tk.Label(card_b, text="🔒 What NEVER Leaves Your PC", font=("Segoe UI", 10, "bold"), fg=Theme.COLOR_AMBER, bg=Theme.BG_PANEL)
    cb_title.pack(anchor="w", pady=(0, 8))

    bullets_b = [
        "✗ Audio files, waveforms & voice recordings",
        "✗ Transcripts, speech text & translations",
        "✗ Personal files, passwords & identity",
        "✗ Zero audio cloud storage or eavesdropping"
    ]
    for b in bullets_b:
        lbl = tk.Label(card_b, text=b, font=("Segoe UI", 9), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL, anchor="w", justify="left", wraplength=340)
        lbl.pack(fill="x", pady=2)

    # 3. Optional Creator Email Registration Box
    reg_frame = tk.Frame(main_frame, bg=Theme.BG_SUBRACK, highlightthickness=1, highlightbackground=Theme.BORDER_SUBTLE, padx=18, pady=14)
    reg_frame.pack(fill="x", pady=(0, 18))

    reg_title = tk.Label(
        reg_frame,
        text="📧 Creator Email & Feature Updates (Optional)",
        font=("Segoe UI", 9, "bold"),
        fg=Theme.TEXT_MAIN,
        bg=Theme.BG_SUBRACK
    )
    reg_title.pack(anchor="w")

    reg_desc = tk.Label(
        reg_frame,
        text="Receive notification when new neural language models and studio updates drop.",
        font=("Segoe UI", 8),
        fg=Theme.TEXT_MUTED,
        bg=Theme.BG_SUBRACK
    )
    reg_desc.pack(anchor="w", pady=(2, 8))

    email_entry = tk.Entry(
        reg_frame,
        font=("Segoe UI", 10),
        bg=Theme.BG_ROOT,
        fg=Theme.COLOR_CYAN,
        insertbackground=Theme.COLOR_CYAN,
        relief="flat",
        highlightthickness=1,
        highlightbackground=Theme.BORDER_LIGHT,
        highlightcolor=Theme.COLOR_CYAN
    )
    email_entry.pack(fill="x", ipady=6)
    if telemetry.user_email:
        email_entry.insert(0, telemetry.user_email)

    # 4. Action Buttons (60/40 Split for Perfect Label Legibility Across All DPIs)
    btn_frame = tk.Frame(main_frame, bg=Theme.BG_ROOT)
    btn_frame.pack(fill="x", pady=(0, 10))
    btn_frame.columnconfigure(0, weight=3)
    btn_frame.columnconfigure(1, weight=2)

    def on_accept():
        email = email_entry.get().strip()
        telemetry.set_consent(granted=True, email=email, edition=edition)
        dialog.destroy()
        if on_complete:
            on_complete()

    def on_decline():
        telemetry.set_consent(granted=False, email="", edition=edition)
        dialog.destroy()
        if on_complete:
            on_complete()

    accept_btn = tk.Button(
        btn_frame,
        text="✨  Allow Diagnostics & Continue",
        font=("Segoe UI", 10, "bold"),
        bg=Theme.COLOR_BLUE,
        fg="#ffffff",
        activebackground=Theme.COLOR_CYAN,
        activeforeground="#ffffff",
        relief="flat",
        cursor="hand2",
        pady=11,
        command=on_accept
    )
    accept_btn.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=0)

    decline_btn = tk.Button(
        btn_frame,
        text="🔒  Keep 100% Offline",
        font=("Segoe UI", 9),
        bg=Theme.BG_PANEL,
        fg=Theme.TEXT_MUTED,
        activebackground=Theme.BG_HEADER,
        activeforeground=Theme.TEXT_MAIN,
        relief="flat",
        cursor="hand2",
        pady=11,
        command=on_decline
    )
    decline_btn.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=0)

    # 5. Footer Security & Compliance Notice
    footer_lbl = tk.Label(
        main_frame,
        text="🔒 ISO/GDPR compliant. No personal audio is ever harvested. You can toggle this anytime in Settings.",
        font=("Segoe UI", 8),
        fg=Theme.TEXT_DIM,
        bg=Theme.BG_ROOT,
        wraplength=760,
        justify="center"
    )
    footer_lbl.pack(pady=(8, 0))

    dialog.protocol("WM_DELETE_WINDOW", on_decline)
    dialog.wait_window()
