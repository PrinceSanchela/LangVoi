"""
LangVoi Voice Studio Pro - Microsoft Store Rating & Review Interactive Architecture.
Provides an active 5-star rating interface, quick feedback chips, 1-click clipboard copy,
local review storage, native Windows Store protocol launching (ms-windows-store://review),
and an interactive Microsoft Partner Center Product ID setup guide.

Lead Architect & Publisher: Prince Sanchela
Organization: LangVoi Technologies
Contact: contact.princesanchela@gmail.com
"""

import os
import json
import webbrowser
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
from app.theme import Theme

DEFAULT_STORE_SEARCH_URL = "https://apps.microsoft.com/search?query=LangVoi"
PROJECT_URL = "https://github.com/PrinceSanchela/LangVoi"


def get_store_config():
    """Retrieves current Microsoft Store Product ID and target URLs from app_config.json with resilient fallbacks."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg_path = os.path.join(base_dir, "config", "app_config.json")
    prod_id = ""
    store_url = DEFAULT_STORE_SEARCH_URL
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                prod_id = data.get("microsoft_store_product_id", "").strip()
                store_url = data.get("microsoft_store_url", DEFAULT_STORE_SEARCH_URL)
        except Exception:
            pass

    # Resilient fallback: ensure valid Store Product ID for each edition
    if not prod_id or len(prod_id) < 5 or "xxx" in prod_id.lower() or "xpdl" in prod_id.lower():
        dir_name = os.path.basename(base_dir).lower()
        if "online" in dir_name or "online" in store_url.lower():
            prod_id = "9NPJ4TT5MRV1"
            store_url = "https://apps.microsoft.com/detail/9NPJ4TT5MRV1"
        else:
            prod_id = "9NM774D2CC9W"
            store_url = "https://apps.microsoft.com/detail/9NM774D2CC9W"

    return prod_id, store_url, cfg_path


def open_store_review(product_id: str = None):
    """Opens official Microsoft Store review page via Windows Store protocol or Web fallback."""
    p_id, s_url, _ = get_store_config()
    target_id = (product_id or p_id).strip()

    if not target_id or len(target_id) < 5 or "xxx" in target_id.lower() or "xpdl" in target_id.lower():
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if "online" in base_dir.lower():
            target_id = "9NPJ4TT5MRV1"
        else:
            target_id = "9NM774D2CC9W"

    protocol_review = f"ms-windows-store://review/?ProductId={target_id}"
    protocol_pdp = f"ms-windows-store://pdp/?ProductId={target_id}"
    web_url = f"https://apps.microsoft.com/detail/{target_id}"

    # 1. Native Windows ShellExecute protocol launch (zero cmd flicker)
    if os.name == "nt":
        try:
            os.startfile(protocol_review)
            return True
        except Exception:
            try:
                os.startfile(protocol_pdp)
                return True
            except Exception:
                pass

    # 2. Web browser fallback directly to Microsoft Store App page
    try:
        webbrowser.open(web_url)
        return True
    except Exception:
        try:
            webbrowser.open(DEFAULT_STORE_SEARCH_URL)
            return True
        except Exception:
            return False


class StoreReviewManager:
    """Manages Microsoft Store review state, usage tracking, and intelligent auto-prompting."""

    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.state_file = os.path.join(base_dir, "config", "review_state.json")
        self.reviews_log = os.path.join(base_dir, "config", "user_reviews.json")
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "usage_count": 0,
            "has_reviewed": False,
            "snoozed_until": 0,
            "prompt_shown_count": 0,
            "user_rating": 5,
            "user_feedback": ""
        }

    def _save_state(self):
        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            with open(self.state_file, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2)
        except Exception:
            pass

    def mark_reviewed(self, rating: int = 5, feedback: str = ""):
        self.state["has_reviewed"] = True
        self.state["user_rating"] = rating
        self.state["user_feedback"] = feedback
        self._save_state()

        # Log review to user_reviews.json
        try:
            reviews = []
            if os.path.exists(self.reviews_log):
                with open(self.reviews_log, "r", encoding="utf-8") as f:
                    reviews = json.load(f)
            import time
            reviews.append({
                "timestamp": int(time.time()),
                "date": time.strftime("%Y-%m-%d %H:%M:%S"),
                "rating": rating,
                "feedback": feedback
            })
            with open(self.reviews_log, "w", encoding="utf-8") as f:
                json.dump(reviews, f, indent=2)
        except Exception:
            pass

    def snooze(self, additional_uses: int = 3):
        self.state["snoozed_until"] = self.state.get("usage_count", 0) + additional_uses
        self._save_state()

    def dismiss_permanently(self):
        self.state["has_reviewed"] = True
        self._save_state()

    def record_usage_and_check(self, parent_widget, delay_ms: int = 1500):
        """Records user workflow and schedules auto-review dialog if eligible."""
        self.state["usage_count"] = self.state.get("usage_count", 0) + 1
        self._save_state()

        if self.state.get("has_reviewed", False):
            return

        usage = self.state.get("usage_count", 1)
        snooze_target = self.state.get("snoozed_until", 0)

        # Prompt after 1st usage, then politely snooze
        if usage >= 1 and usage >= snooze_target:
            self.state["prompt_shown_count"] = self.state.get("prompt_shown_count", 0) + 1
            self.snooze(additional_uses=4)
            if parent_widget:
                try:
                    parent_widget.after(delay_ms, lambda: show_review_dialog(parent_widget, auto_triggered=True))
                except Exception:
                    pass


review_manager = StoreReviewManager()


def show_review_dialog(parent, auto_triggered: bool = False):
    """Displays a fully active, interactive, high-trust Microsoft Store Review & Rating Dialog."""
    dlg = tk.Toplevel(parent)

    _, _, cfg_path = get_store_config()
    sw_name = "LangVoi Voice Studio Pro"
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg_data = json.load(f)
                sw_name = cfg_data.get("software_name", sw_name)
        except Exception:
            pass

    dlg.title(f"{sw_name} — Microsoft Store Review & Rating")

    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets")
    ico_path = os.path.join(assets_dir, "app_icon.ico")
    if os.path.exists(ico_path):
        try:
            dlg.iconbitmap(ico_path)
        except Exception:
            pass

    screen_w = dlg.winfo_screenwidth()
    screen_h = dlg.winfo_screenheight()
    target_w = min(680, max(640, int(screen_w * 0.55)))
    target_h = min(540, max(490, int(screen_h * 0.65)))
    pos_x = max(20, (screen_w - target_w) // 2)
    pos_y = max(20, (screen_h - target_h) // 2 - 20)
    dlg.geometry(f"{target_w}x{target_h}+{pos_x}+{pos_y}")
    dlg.minsize(620, 480)
    dlg.configure(bg="#0b0e14")

    # Ensure window is frontmost, focused, and active
    dlg.transient(parent)
    dlg.attributes("-topmost", True)
    dlg.deiconify()
    dlg.lift()
    dlg.focus_force()
    dlg.after(200, lambda: dlg.attributes("-topmost", False))

    # 1. Header Banner
    hdr = tk.Frame(dlg, bg="#131926", padx=20, pady=10, relief="ridge", bd=1)
    hdr.pack(fill="x", side="top")

    badge_row = tk.Frame(hdr, bg="#131926")
    badge_row.pack(fill="x")

    tk.Label(
        badge_row,
        text="⭐ MICROSOFT STORE CERTIFIED WORKSTATION",
        font=("Segoe UI", 8, "bold"),
        fg="#fbbf24",
        bg="#131926"
    ).pack(side="left")

    tk.Label(
        badge_row,
        text="PUBLISHER: PRINCE SANCHELA",
        font=("Consolas", 8, "bold"),
        fg="#94a3b8",
        bg="#131926"
    ).pack(side="right")

    tk.Label(
        hdr,
        text=f"Rate & Review {sw_name}",
        font=("Segoe UI", 13, "bold"),
        fg="#f8fafc",
        bg="#131926"
    ).pack(anchor="w", pady=(3, 1))

    lbl_sub = tk.Label(
        hdr,
        text="Your rating and feedback directly fuel open neural model updates and acoustic DSP research.",
        font=("Segoe UI", 8),
        fg="#94a3b8",
        bg="#131926",
        wraplength=620,
        justify="left"
    )
    lbl_sub.pack(anchor="w")

    # 2. Interactive Star Rating Selector
    rating_var = tk.IntVar(value=5)
    star_btns = []

    star_frame = tk.Frame(dlg, bg="#0b0e14", pady=6)
    star_frame.pack(fill="x", side="top")

    star_box = tk.Frame(star_frame, bg="#0b0e14")
    star_box.pack()

    lbl_rating_text = tk.Label(
        star_frame,
        text="★★★★★ (5/5 - Outstanding Studio Grade!)",
        font=("Segoe UI", 10, "bold"),
        fg="#fbbf24",
        bg="#0b0e14"
    )

    rating_descriptions = {
        1: "★☆☆☆☆ (1/5 - Needs Improvement)",
        2: "★★☆☆☆ (2/5 - Fair)",
        3: "★★★☆☆ (3/5 - Good Workstation)",
        4: "★★★★☆ (4/5 - Very Good Audio Tool)",
        5: "★★★★★ (5/5 - Outstanding Studio Grade!)"
    }

    def set_rating(stars: int):
        rating_var.set(stars)
        for i, b in enumerate(star_btns, start=1):
            if i <= stars:
                b.config(text="★", fg="#fbbf24")
            else:
                b.config(text="☆", fg="#64748b")
        lbl_rating_text.config(text=rating_descriptions.get(stars, f"{stars}/5 Stars"))

    for s in range(1, 6):
        btn_star = tk.Button(
            star_box,
            text="★",
            font=("Segoe UI Symbol", 22, "bold"),
            fg="#fbbf24",
            bg="#0b0e14",
            activebackground="#0b0e14",
            activeforeground="#f59e0b",
            relief="flat",
            bd=0,
            padx=4,
            pady=0,
            cursor="hand2",
            command=lambda val=s: set_rating(val)
        )
        btn_star.pack(side="left")
        star_btns.append(btn_star)

    lbl_rating_text.pack(pady=(2, 0))

    # 3. Quick Compliment Chips
    chip_row = tk.Frame(dlg, bg="#0b0e14", padx=20)
    chip_row.pack(fill="x", side="top", pady=(0, 6))

    tk.Label(
        chip_row,
        text="Quick Add:",
        font=("Segoe UI", 8, "bold"),
        fg="#64748b",
        bg="#0b0e14"
    ).pack(side="left", padx=(0, 6))

    preset_chips = [
        "⚡ Zero Latency",
        "🎙️ Crisp Audio I/O",
        "🌐 150+ Languages",
        "💎 Pro Dark UI",
        "🔒 100% Offline"
    ]

    for chip in preset_chips:
        tk.Button(
            chip_row,
            text=chip,
            command=lambda c=chip: add_chip(c),
            font=("Segoe UI", 8),
            bg="#1e293b",
            fg="#94a3b8",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            padx=6,
            pady=2,
            cursor="hand2"
        ).pack(side="left", padx=2)

    # 4. CRITICAL: Pack Bottom Button Box FIRST with side="bottom" so it is ALWAYS 100% visible
    btn_box = tk.Frame(dlg, bg="#0b0e14", padx=20, pady=12)
    btn_box.pack(side="bottom", fill="x")

    def on_submit():
        user_text = txt_feedback.get("1.0", "end").strip()
        stars = rating_var.get()
        pid, _, _ = get_store_config()

        # Save state & local review log
        review_manager.mark_reviewed(stars, user_text)

        # Copy feedback text to Windows clipboard
        try:
            dlg.clipboard_clear()
            dlg.clipboard_append(user_text)
        except Exception:
            pass

        # Launch Microsoft Store review
        has_pid = bool(pid and len(pid) >= 5 and "xxx" not in pid.lower())
        open_store_review(pid if has_pid else None)

        msg = (
            f"Thank you for rating LangVoi {stars} Stars!\n\n"
            "Your review text has been copied to your clipboard.\n"
            "The Microsoft Store is opening now — simply press Ctrl+V to paste your feedback!"
        )

        messagebox.showinfo("Review Submitted", msg)
        dlg.destroy()

    def on_save_in_app():
        user_text = txt_feedback.get("1.0", "end").strip()
        stars = rating_var.get()
        review_manager.mark_reviewed(stars, user_text)
        messagebox.showinfo(
            "Review Recorded",
            f"Thank you! Your {stars}-star rating and feedback have been recorded into LangVoi."
        )
        dlg.destroy()

    def on_remind_later():
        review_manager.snooze(additional_uses=4)
        dlg.destroy()

    def on_dismiss():
        review_manager.dismiss_permanently()
        dlg.destroy()

    # Left cluster (primary actions)
    left_btns = tk.Frame(btn_box, bg="#0b0e14")
    left_btns.pack(side="left")

    btn_submit = tk.Button(
        left_btns,
        text="⭐ Submit & Open MS Store Review",
        command=on_submit,
        font=("Segoe UI", 9, "bold"),
        bg="#0284c7",
        activebackground="#0369a1",
        fg="#ffffff",
        relief="raised",
        bd=1,
        padx=12,
        pady=6,
        cursor="hand2"
    )
    btn_submit.pack(side="left", padx=(0, 6))

    btn_in_app = tk.Button(
        left_btns,
        text="💾 Save In-App Only",
        command=on_save_in_app,
        font=("Segoe UI", 8, "bold"),
        bg="#1e293b",
        activebackground="#334155",
        fg="#e2e8f0",
        relief="raised",
        bd=1,
        padx=10,
        pady=6,
        cursor="hand2"
    )
    btn_in_app.pack(side="left")

    # Right cluster (secondary / close)
    right_btns = tk.Frame(btn_box, bg="#0b0e14")
    right_btns.pack(side="right")

    btn_close = tk.Button(
        right_btns,
        text="✕ Close",
        command=on_dismiss,
        font=("Segoe UI", 8),
        bg="#0b0e14",
        activebackground="#1e293b",
        fg="#64748b",
        relief="flat",
        padx=8,
        pady=6,
        cursor="hand2"
    )
    btn_close.pack(side="right")

    btn_remind = tk.Button(
        right_btns,
        text="Remind Later",
        command=on_remind_later,
        font=("Segoe UI", 8),
        bg="#0b0e14",
        activebackground="#1e293b",
        fg="#94a3b8",
        relief="flat",
        padx=8,
        pady=6,
        cursor="hand2"
    )
    btn_remind.pack(side="right", padx=(0, 6))

    # 5. Middle Content Frame (User Review / Feedback Box)
    content_frame = tk.Frame(dlg, bg="#0b0e14", padx=20)
    content_frame.pack(fill="both", expand=True, side="top")

    lbl_fb_title = tk.Label(
        content_frame,
        text="Your Review & Feedback (Automatically copied to Windows clipboard on submission):",
        font=("Segoe UI", 8, "bold"),
        fg="#cbd5e1",
        bg="#0b0e14",
        wraplength=620,
        justify="left"
    )
    lbl_fb_title.pack(anchor="w", pady=(0, 4))

    txt_feedback = tk.Text(
        content_frame,
        height=4,
        font=("Segoe UI", 9),
        bg="#151d2a",
        fg="#f8fafc",
        insertbackground="#ffffff",
        relief="solid",
        bd=1,
        padx=10,
        pady=8,
        wrap="word"
    )
    txt_feedback.pack(fill="both", expand=True, pady=(0, 4))
    txt_feedback.insert(
        "1.0",
        "LangVoi Voice Studio Pro provides outstanding multilingual speech recognition, laboratory-grade voice biometrics, and zero-latency audio recording!"
    )

    def add_chip(text):
        cur = txt_feedback.get("1.0", "end").strip()
        if cur:
            txt_feedback.delete("1.0", "end")
            txt_feedback.insert("1.0", f"{cur} • {text}")
        else:
            txt_feedback.insert("1.0", text)

    # Responsive resize handler
    def _on_dlg_configure(event):
        if event.widget == dlg:
            cur_w = dlg.winfo_width()
            lbl_sub.config(wraplength=max(300, cur_w - 50))
            lbl_fb_title.config(wraplength=max(300, cur_w - 50))
    dlg.bind("<Configure>", _on_dlg_configure)
