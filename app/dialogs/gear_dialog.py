"""
LangVoi Studio Hardware & Creator Gear Storefront Dialog.
High-trust, aesthetic pro-audio gear recommendations with live Amazon.in links.
Direct NEFT INR Payout Integration (princesanchel-21).
Designed for Prince Sanchela.
"""

import os
import json
import webbrowser
import tkinter as tk
from tkinter import ttk
from app.theme import Theme
from core.i18n import t as _t


def show_gear_dialog(parent):
    """Opens the sleek, high-trust studio hardware & gear recommendations dialog."""
    dlg = tk.Toplevel(parent)
    dlg.title(_t("dlg_gear_title", "LangVoi — Recommended Studio Hardware & Microphones"))
    
    # Screen-aware responsive sizing
    screen_w = dlg.winfo_screenwidth()
    screen_h = dlg.winfo_screenheight()
    target_w = min(840, max(740, int(screen_w * 0.65)))
    target_h = min(680, max(540, int(screen_h * 0.70)))
    pos_x = (screen_w - target_w) // 2
    pos_y = (screen_h - target_h) // 2 - 20
    dlg.geometry(f"{target_w}x{target_h}+{pos_x}+{pos_y}")
    dlg.minsize(680, 480)
    dlg.configure(bg=Theme.BG_ROOT)
    dlg.transient(parent)

    # 1. Header Banner
    hdr = tk.Frame(dlg, bg=Theme.BG_HEADER, padx=16, pady=12, relief="ridge", bd=1)
    hdr.pack(fill="x")
    
    tk.Label(
        hdr, 
        text=_t("dlg_gear_hdr", "🎙️ STUDIO HARDWARE & CREATOR GEAR STOREFRONT"), 
        font=("Inter", 12, "bold"), 
        fg=Theme.COLOR_GREEN, 
        bg=Theme.BG_HEADER
    ).pack(anchor="w")
    
    tk.Label(
        hdr, 
        text="Tested and verified microphones, interfaces, and acoustic tools to maximize Signal-to-Noise Ratio (SNR) and voice clarity.", 
        font=("Inter", 9), 
        fg=Theme.TEXT_MUTED, 
        bg=Theme.BG_HEADER
    ).pack(anchor="w", pady=(2, 0))

    # 2. Main Scrollable Container
    container = tk.Frame(dlg, bg=Theme.BG_ROOT)
    container.pack(fill="both", expand=True, padx=12, pady=10)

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

    # Mousewheel scrolling
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    dlg.protocol("WM_DELETE_WINDOW", lambda: (_unbind_mousewheel(canvas), dlg.destroy()))

    def _unbind_mousewheel(c):
        try:
            c.unbind_all("<MouseWheel>")
        except Exception:
            pass

    # 3. Load Products from Config
    cfg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", "monetization_config.json")
    products = []
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                products = data.get("affiliate_products", [])
        except Exception:
            pass

    for prod in products:
        card = tk.Frame(scroll_frame, bg=Theme.BG_PANEL, relief="groove", bd=1, padx=14, pady=10)
        card.pack(fill="x", expand=True, pady=6, padx=4)

        # Header Row
        row_top = tk.Frame(card, bg=Theme.BG_PANEL)
        row_top.pack(fill="x")
        
        tk.Label(
            row_top, 
            text=f"[{prod.get('category', 'Audio Gear')}]", 
            font=("Inter", 8, "bold"), 
            fg=Theme.COLOR_BLUE, 
            bg=Theme.BG_PANEL
        ).pack(side="left")

        price_rating = f"{prod.get('rating', '')}  |  {prod.get('price', '')}"
        tk.Label(
            row_top, 
            text=price_rating, 
            font=("Consolas", 9, "bold"), 
            fg=Theme.COLOR_GREEN, 
            bg=Theme.BG_PANEL
        ).pack(side="right")

        # Name
        tk.Label(
            card, 
            text=prod.get("name", ""), 
            font=("Inter", 11, "bold"), 
            fg=Theme.TEXT_MAIN, 
            bg=Theme.BG_PANEL
        ).pack(anchor="w", pady=(3, 3))

        # Description
        tk.Label(
            card, 
            text=prod.get("description", ""), 
            font=("Inter", 9), 
            fg=Theme.TEXT_MUTED, 
            bg=Theme.BG_PANEL, 
            wraplength=620, 
            justify="left"
        ).pack(anchor="w")

        # Action Buttons (Clean Single Amazon.in Button)
        btn_bar = tk.Frame(card, bg=Theme.BG_PANEL)
        btn_bar.pack(fill="x", pady=(8, 0))

        tk.Label(
            btn_bar, 
            text="● Prime Delivery & Studio Warranty", 
            font=("Inter", 8), 
            fg=Theme.TEXT_DIM, 
            bg=Theme.BG_PANEL
        ).pack(side="left")

        url = prod.get("url", "https://amazon.in")

        # Single High-Converting Amazon.in Button
        btn = tk.Button(
            btn_bar,
            text="🛒 View on Amazon.in (Check Live Price) →",
            font=("Inter", 9, "bold"),
            bg=Theme.COLOR_BLUE,
            fg="#ffffff",
            activebackground=Theme.COLOR_GREEN,
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=4,
            cursor="hand2",
            command=lambda u=url: webbrowser.open(u)
        )
        btn.pack(side="right")

    # 4. Footer Note
    footer = tk.Frame(dlg, bg=Theme.BG_PANEL, padx=12, pady=6, relief="sunken", bd=1)
    footer.pack(fill="x")
    tk.Label(
        footer,
        text="Affiliate Disclosure: Purchases through verified creator links support ongoing open-source research and free software development at zero extra cost to you.",
        font=("Inter", 7),
        fg=Theme.TEXT_DIM,
        bg=Theme.BG_PANEL
    ).pack(side="left")

    tk.Button(
        footer,
        text="Close",
        font=("Inter", 8, "bold"),
        bg=Theme.BG_HEADER,
        fg=Theme.TEXT_MAIN,
        padx=10,
        pady=2,
        relief="raised",
        command=dlg.destroy
    ).pack(side="right")
