"""
LangVoi Studio - Smart Rotating Pop-up Toast Component.
Shows a high-attention creator ad/perk card for 2-3 seconds,
automatically closes it, and re-appears every 20-30 seconds with a different campaign.
Designed for Prince Sanchela.
"""

import os
import json
import webbrowser
import tkinter as tk
from app.theme import Theme


class AdToastManager:
    """Manages dynamic toast timing:
    - Adsterra Smartlink (type == 'cpc'): visible for 3 seconds (brief impression/click, then auto-close)
    - Reputable Hardware / Store / License / Perks: visible for 10 seconds (gives users ample time to read)
    - Re-appears every 20-30 seconds (default 25s) with a different rotating campaign.
    """

    def __init__(self, root, on_open_gear=None, on_open_perks=None, display_duration_sec=None, interval_sec=25):
        self.root = root
        self.on_open_gear = on_open_gear
        self.on_open_perks = on_open_perks
        self.display_duration_sec = display_duration_sec  # None for auto/dynamic (3s for Adsterra, 10s for reputable gear/store)
        self.interval_sec = interval_sec
        self.current_idx = 0
        self.campaigns = []
        self.active_frame = None
        self.cycle_timer = None
        self.countdown_timer = None
        self.is_active = True

        self._load_campaigns()

        # Start initial popup after a short 1.5s delay on launch
        self.cycle_timer = self.root.after(1500, self._show_popup)

    def _load_campaigns(self):
        cfg_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "config",
            "monetization_config.json"
        )
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.campaigns = data.get("default_campaigns", [])
                    rot = data.get("rotation_interval_seconds", 25)
                    self.interval_sec = int(rot)
            except Exception:
                pass

        if not self.campaigns:
            self.campaigns = [
                {
                    "id": "cpc_smartlink",
                    "type": "cpc",
                    "badge": "🎁 EXCLUSIVE CREATOR PERK",
                    "badge_color": "#fbbf24",
                    "badge_bg": "#292524",
                    "title": "Claim Free Audio Plugins, Sound Packs & Creator Tools",
                    "highlight": "Curated Free Downloads & Software Perks for LangVoi Users",
                    "cta": "🎁 Claim Free Deals Now →",
                    "cta_color": "#d97706",
                    "cta_hover": "#f59e0b",
                    "target_url": "https://asiafilm.org/4/a43c41d0174f09404e2a9172ae9cd6f2"
                },
                {
                    "id": "gear_shure_sm7b",
                    "type": "affiliate",
                    "badge": "🎙️ RECOMMENDED VOCAL GEAR",
                    "badge_color": "#34d399",
                    "badge_bg": "#064e3b",
                    "title": "Low Mic SNR or Room Noise in Voice Recordings?",
                    "highlight": "Upgrade to Tested Vocal Dynamic Microphones on Amazon.in",
                    "cta": "🎙️ View Tested Mics →",
                    "cta_color": "#059669",
                    "cta_hover": "#10b981",
                    "target_url": "action:open_gear_dialog"
                },
                {
                    "id": "gumroad_pro",
                    "type": "commercial",
                    "badge": "💎 STUDIO COMMERCIAL LICENSE",
                    "badge_color": "#c084fc",
                    "badge_bg": "#3b0764",
                    "title": "Using LangVoi for Commercial YouTube, Podcasts, or Games?",
                    "highlight": "Unlock Lifetime Commercial Rights & Neural Processing ($15)",
                    "cta": "💎 Unlock Commercial License →",
                    "cta_color": "#7c3aed",
                    "cta_hover": "#8b5cf6",
                    "target_url": "https://codeprince.gumroad.com/l/langvoi"
                },
                {
                    "id": "gear_interface",
                    "type": "affiliate",
                    "badge": "🎧 24-BIT AUDIO INTERFACES",
                    "badge_color": "#38bdf8",
                    "badge_bg": "#0c4a6e",
                    "title": "Maximize Voice SNR with 24-Bit / 192kHz Studio Clarity",
                    "highlight": "Focusrite Scarlett, PreSonus & MOTU Verified Hardware (Amazon.in)",
                    "cta": "🎧 View Audio Interfaces →",
                    "cta_color": "#0284c7",
                    "cta_hover": "#38bdf8",
                    "target_url": "action:open_gear_dialog"
                }
            ]

    def _show_popup(self):
        """Displays the popup:
        - 3 seconds for Adsterra smartlinks (high-attention impression/click without user frustration)
        - 10 seconds for reputable hardware, store, and creator perks
        Then cleanly auto-closes and schedules the next campaign after 20-30s.
        """
        if not self.is_active or not self.root.winfo_exists():
            return

        self._destroy_active()

        camp = self.campaigns[self.current_idx % len(self.campaigns)]

        # Dynamic duration per ad type:
        # Adsterra CPC smartlink -> 3s
        # Reputable store / hardware / license -> 10s
        is_adsterra = (
            camp.get("type") == "cpc"
            or "asiafilm.org" in camp.get("target_url", "")
            or camp.get("id") == "cpc_smartlink"
        )
        duration = 3 if is_adsterra else 10

        self.active_frame = self._build_card(camp, duration)
        self.active_frame.place(relx=0.98, rely=0.93, anchor="se")

        # Start countdown
        self._countdown(duration)

    def _countdown(self, seconds_left):
        if not self.active_frame or not self.active_frame.winfo_exists():
            return

        if seconds_left > 0:
            if hasattr(self, "lbl_timer") and self.lbl_timer.winfo_exists():
                self.lbl_timer.config(text=f"⏱ Auto-closing in {seconds_left}s...")
            self.countdown_timer = self.root.after(1000, lambda: self._countdown(seconds_left - 1))
        else:
            self._close_popup()

    def _close_popup(self):
        """Closes the popup and schedules the next different ad after 25 seconds."""
        self._destroy_active()

        # Advance to next different ad campaign
        self.current_idx += 1

        # Schedule re-appearance after 20-30 seconds (default 25s)
        if self.is_active and self.root.winfo_exists():
            self.cycle_timer = self.root.after(self.interval_sec * 1000, self._show_popup)

    def _destroy_active(self):
        if self.countdown_timer:
            try:
                self.root.after_cancel(self.countdown_timer)
            except Exception:
                pass
            self.countdown_timer = None

        if self.active_frame:
            try:
                self.active_frame.place_forget()
                self.active_frame.destroy()
            except Exception:
                pass
            self.active_frame = None

    def _build_card(self, camp, duration=10):
        card = tk.Frame(
            self.root,
            bg="#141822",
            relief="ridge",
            bd=2,
            highlightbackground=camp.get("badge_color", "#f59e0b"),
            highlightthickness=1
        )

        # Header Row
        top_row = tk.Frame(card, bg="#141822")
        top_row.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(
            top_row,
            text=camp.get("badge", "🎁 SPECIAL CREATOR PERK"),
            font=("Inter", 8, "bold"),
            fg=camp.get("badge_color", "#fbbf24"),
            bg=camp.get("badge_bg", "#292524"),
            padx=8,
            pady=2,
            relief="groove",
            bd=1
        ).pack(side="left")

        self.lbl_timer = tk.Label(
            top_row,
            text=f"⏱ Auto-closing in {duration}s...",
            font=("Inter", 7),
            fg="#94a3b8",
            bg="#141822"
        )
        self.lbl_timer.pack(side="left", padx=(10, 0))

        btn_close = tk.Button(
            top_row,
            text="✕",
            font=("Inter", 8, "bold"),
            bg="#1f2430",
            fg="#94a3b8",
            activebackground="#ef4444",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            padx=5,
            pady=1,
            cursor="hand2",
            command=self._close_popup
        )
        btn_close.pack(side="right")

        # Body text
        body = tk.Frame(card, bg="#141822")
        body.pack(fill="x", padx=12, pady=2)

        tk.Label(
            body,
            text=camp.get("title", ""),
            font=("Inter", 10, "bold"),
            fg="#ffffff",
            bg="#141822"
        ).pack(anchor="w")

        tk.Label(
            body,
            text=camp.get("highlight", ""),
            font=("Inter", 8),
            fg="#cbd5e1",
            bg="#141822"
        ).pack(anchor="w", pady=(2, 8))

        # Button row
        btn_row = tk.Frame(card, bg="#141822")
        btn_row.pack(fill="x", padx=12, pady=(0, 10))

        cta_bg = camp.get("cta_color", "#d97706")
        cta_hover = camp.get("cta_hover", "#f59e0b")

        btn_cta = tk.Button(
            btn_row,
            text=camp.get("cta", "Claim Deals →"),
            font=("Inter", 9, "bold"),
            bg=cta_bg,
            fg="#ffffff",
            activebackground=cta_hover,
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=4,
            cursor="hand2",
            command=lambda: self._on_cta_click(camp)
        )
        btn_cta.pack(side="left", padx=(0, 8))
        btn_cta.bind("<Enter>", lambda e, h=cta_hover: btn_cta.config(bg=h))
        btn_cta.bind("<Leave>", lambda e, b=cta_bg: btn_cta.config(bg=b))

        btn_dismiss = tk.Button(
            btn_row,
            text="Dismiss",
            font=("Inter", 8),
            bg="#1f2430",
            fg="#94a3b8",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._close_popup
        )
        btn_dismiss.pack(side="left")

        return card

    def _on_cta_click(self, camp):
        target = camp.get("target_url", "")
        if target == "action:open_gear_dialog":
            if self.on_open_gear:
                self.on_open_gear()
            else:
                from app.dialogs.gear_dialog import show_gear_dialog
                show_gear_dialog(self.root)
        elif target.startswith("http://") or target.startswith("https://") or target.startswith("mailto:"):
            webbrowser.open(target)

        self._close_popup()

    def destroy(self):
        self.is_active = False
        if self.cycle_timer:
            try:
                self.root.after_cancel(self.cycle_timer)
            except Exception:
                pass
            self.cycle_timer = None
        self._destroy_active()
