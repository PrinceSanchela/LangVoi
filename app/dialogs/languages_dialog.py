"""
World Languages Directory Dialog (158 Spoken Languages).
Features:
- Searchable treeview table with flags, native scripts, ISO codes, and families.
- Interactive Resizable & Removable Language Intelligence Inspector Pane (PanedWindow).
- Full Acoustic Metrics & Demographics (Rhythm type, Vocalic ratio, Pitch std, Tonal property).
- Screen-aware responsive geometry, singleton pattern, and proportional column scaling.
"""

import os
import tkinter as tk
from tkinter import ttk
from app.theme import Theme
from core.languages_db import get_all_languages_list, get_language
from core.i18n import t as _t

_languages_instance = None


class LanguagesDialog(tk.Toplevel):
    """Screen-aware, responsive World Languages Directory dialog with resizable inspector."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title(_t("dlg_langs_title", "World Languages Directory (158 Spoken Languages) — LangVoi Studio"))
        self.configure(bg=Theme.BG_ROOT)

        # 1. Screen-Aware Auto-Geometry & Centering
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        target_w = min(1200, max(920, int(screen_w * 0.75)))
        target_h = min(820, max(580, int(screen_h * 0.75)))

        pos_x = max(10, (screen_w - target_w) // 2)
        pos_y = max(10, (screen_h - target_h) // 2 - 20)

        self.geometry(f"{target_w}x{target_h}+{pos_x}+{pos_y}")
        self.minsize(840, 520)

        # Window Icon
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets")
        ico_path = os.path.join(assets_dir, "app_icon.ico")
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(ico_path)
            except Exception:
                pass

        # 2. Branded Header Banner
        banner = tk.Frame(self, bg=Theme.BG_HEADER, height=48, relief="raised", bd=1)
        banner.pack(side="top", fill="x")

        tk.Label(banner, text="🌍", font=("Segoe UI Emoji", 18), bg=Theme.BG_HEADER).pack(side="left", padx=(14, 8))
        hdr_txt = tk.Frame(banner, bg=Theme.BG_HEADER)
        hdr_txt.pack(side="left", fill="both", expand=True, pady=6)
        tk.Label(
            hdr_txt,
            text=_t("dlg_langs_hdr", "WORLD LANGUAGES DIRECTORY & CLASSIFICATION DATABASE"),
            font=Theme.FONT_TITLE,
            fg=Theme.COLOR_CYAN,
            bg=Theme.BG_HEADER,
            anchor="w"
        ).pack(fill="x")
        tk.Label(
            hdr_txt,
            text="Comprehensive 158 Natural Spoken Languages • ISO-639-1 / 639-3 • Scripts & Acoustic Biometrics",
            font=Theme.FONT_MONO,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG_HEADER,
            anchor="w"
        ).pack(fill="x")

        btn_close = tk.Button(
            banner,
            text=f"✕ {_t('dlg_close', 'Close')}",
            command=self._on_close,
            font=Theme.FONT_SUBTITLE,
            bg=Theme.BG_PANEL,
            fg=Theme.TEXT_MAIN,
            activebackground=Theme.COLOR_RED,
            activeforeground="#ffffff",
            relief="raised",
            bd=1,
            padx=12,
            pady=3,
            cursor="hand2"
        )
        btn_close.pack(side="right", padx=14, pady=10)

        # 3. Search & Panel Control Bar
        s_frame = tk.Frame(self, bg=Theme.BG_SUBRACK, padx=12, pady=8, relief="groove", bd=1)
        s_frame.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(s_frame, text="🔍 Search / Filter:", font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_AMBER, bg=Theme.BG_SUBRACK).pack(side="left", padx=(0, 8))

        self.ent_search = tk.Entry(
            s_frame,
            font=("Consolas", 10),
            bg="#080a10",
            fg="#38bdf8",
            insertbackground="#ffffff",
            relief="sunken",
            bd=1
        )
        self.ent_search.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=3)
        self.ent_search.focus_set()

        # Removable / Addable Inspector Toggle
        self.show_inspector = True
        self.btn_toggle_inspector = tk.Button(
            s_frame,
            text="👁️ Hide Details Panel",
            command=self._toggle_inspector,
            font=Theme.FONT_LABEL,
            bg=Theme.BG_PANEL,
            fg=Theme.COLOR_CYAN,
            relief="raised",
            bd=1,
            padx=8,
            pady=1
        )
        self.btn_toggle_inspector.pack(side="right", padx=(8, 0))

        btn_clear = tk.Button(
            s_frame,
            text="Clear",
            command=self._clear_filter,
            font=Theme.FONT_LABEL,
            bg=Theme.BG_PANEL,
            fg=Theme.TEXT_MAIN,
            relief="raised",
            bd=1,
            padx=8,
            pady=1
        )
        btn_clear.pack(side="right", padx=(6, 0))

        self.lbl_count = tk.Label(s_frame, text="Showing: 0 languages", font=Theme.FONT_MONO, fg=Theme.TEXT_MUTED, bg=Theme.BG_SUBRACK)
        self.lbl_count.pack(side="right", padx=(8, 6))

        # 4. Resizable Split Workspace (PanedWindow)
        self.paned = tk.PanedWindow(self, orient="horizontal", bg=Theme.BG_ROOT, sashwidth=6, sashrelief="ridge", opaqueresize=True)
        self.paned.pack(fill="both", expand=True, padx=12, pady=6)

        # Left Pane: Treeview Table
        self.tree_frame = tk.Frame(self.paned, bg=Theme.BG_ROOT)
        columns = ("flag", "name", "native", "code", "family", "speakers")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("flag", text="Flag")
        self.tree.heading("name", text="Language Name", command=lambda: self._sort_by("name"))
        self.tree.heading("native", text="Native Script", command=lambda: self._sort_by("native"))
        self.tree.heading("code", text="ISO Code", command=lambda: self._sort_by("code"))
        self.tree.heading("family", text="Linguistic Family", command=lambda: self._sort_by("family"))
        self.tree.heading("speakers", text="Est. Native Speakers", command=lambda: self._sort_by("speakers"))

        self.tree.column("flag", width=55, minwidth=45, anchor="center", stretch=False)
        self.tree.column("name", width=180, minwidth=130, anchor="w", stretch=True)
        self.tree.column("native", width=160, minwidth=120, anchor="w", stretch=True)
        self.tree.column("code", width=75, minwidth=60, anchor="center", stretch=False)
        self.tree.column("family", width=200, minwidth=150, anchor="w", stretch=True)
        self.tree.column("speakers", width=130, minwidth=100, anchor="e", stretch=False)

        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self.paned.add(self.tree_frame, minsize=400)

        # Right Pane: Resizable & Removable Language Intelligence Inspector
        self.inspector_frame = tk.Frame(self.paned, bg=Theme.BG_PANEL, relief="groove", bd=2, width=340)
        self._build_inspector(self.inspector_frame)
        self.paned.add(self.inspector_frame, minsize=260)

        # Load data
        self.all_langs = get_all_languages_list()
        self._populate()

        # Event bindings
        self.ent_search.bind("<KeyRelease>", lambda e: self._populate(self.ent_search.get()))
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # 5. Bottom Status Bar
        footer = tk.Frame(self, bg=Theme.BG_HEADER, height=26, relief="raised", bd=1)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text=f"Total Indexed: {len(self.all_langs)} World Languages • All 22 Indian Scheduled Languages Included • Resizable Split View",
            font=Theme.FONT_LABEL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG_HEADER
        ).pack(side="left", padx=12, pady=4)

        tk.Button(
            footer,
            text="✓ Close Directory",
            command=self._on_close,
            font=Theme.FONT_SUBTITLE,
            bg=Theme.COLOR_BLUE,
            fg="#ffffff",
            padx=14,
            pady=2,
            relief="raised",
            bd=1
        ).pack(side="right", padx=12, pady=3)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.transient(parent)
        self.lift()

        # Select first language by default
        first_item = self.tree.get_children()
        if first_item:
            self.tree.selection_set(first_item[0])
            self.tree.focus(first_item[0])
            self._update_inspector_by_code(self.all_langs[0].get("code", "en"))

    def _build_inspector(self, parent):
        """Constructs the Language Intelligence & Acoustic Biometrics Inspector."""
        hdr = tk.Frame(parent, bg=Theme.BG_HEADER, height=24)
        hdr.pack(side="top", fill="x")
        tk.Label(hdr, text="🔬 LANGUAGE INTELLIGENCE INSPECTOR", font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER).pack(side="left", padx=6)
        
        btn_hide = tk.Button(
            hdr, text="✕", command=self._toggle_inspector,
            font=("Inter", 8, "bold"), bg=Theme.BG_HEADER, fg=Theme.TEXT_MUTED,
            activeforeground="#ef4444", relief="flat", bd=0, padx=4
        )
        btn_hide.pack(side="right", padx=2)

        content = tk.Frame(parent, bg=Theme.BG_PANEL, padx=8, pady=8)
        content.pack(fill="both", expand=True)

        # Header Card: Flag, Name, Native Script
        top_card = tk.Frame(content, bg=Theme.BG_SUBRACK, relief="sunken", bd=1, padx=8, pady=6)
        top_card.pack(fill="x", pady=(0, 8))

        self.lbl_insp_flag = tk.Label(top_card, text="🌐", font=("Segoe UI Emoji", 26), bg=Theme.BG_SUBRACK)
        self.lbl_insp_flag.pack(side="left", padx=(0, 8))

        sub_top = tk.Frame(top_card, bg=Theme.BG_SUBRACK)
        sub_top.pack(side="left", fill="x", expand=True)

        self.lbl_insp_name = tk.Label(sub_top, text="Select Language", font=("Inter", 12, "bold"), fg="#ffffff", bg=Theme.BG_SUBRACK, anchor="w")
        self.lbl_insp_name.pack(fill="x")

        self.lbl_insp_native = tk.Label(sub_top, text="Native Name / Script", font=("Inter", 10), fg="#38bdf8", bg=Theme.BG_SUBRACK, anchor="w")
        self.lbl_insp_native.pack(fill="x")

        # Linguistic & Metadata Grid
        grid_frame = tk.Frame(content, bg=Theme.BG_PANEL)
        grid_frame.pack(fill="x", pady=(0, 8))

        self.insp_fields = {}
        fields = [
            ("ISO Code (639-1):", "code"),
            ("ISO Code (639-3):", "iso3"),
            ("BCP-47 Tag:", "bcp47"),
            ("Linguistic Family:", "family"),
            ("Writing Script:", "script"),
            ("Geographic Region:", "region"),
            ("Native Speakers:", "speakers"),
            ("Rhythm Metric:", "rhythm"),
            ("Tonal Characteristic:", "tonal"),
            ("Vocalic Ratio (% Vowels):", "vocalic"),
            ("F0 Pitch Std (Normalized):", "pitch_std"),
        ]

        for i, (label_txt, key) in enumerate(fields):
            row = tk.Frame(grid_frame, bg=Theme.BG_PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=label_txt, font=("Inter", 8), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL, width=22, anchor="w").pack(side="left")
            val_lbl = tk.Label(row, text="—", font=("Inter", 8, "bold"), fg=Theme.TEXT_MAIN, bg=Theme.BG_PANEL, anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.insp_fields[key] = val_lbl

        # Tip
        tip_box = tk.Frame(content, bg="#0d1117", relief="sunken", bd=1, padx=6, pady=4)
        tip_box.pack(fill="x", side="bottom")
        tk.Label(
            tip_box,
            text="💡 Tip: Drag the vertical divider bar between the table and this inspector to resize panels.",
            font=("Inter", 7),
            fg="#94a3b8",
            bg="#0d1117",
            wraplength=280,
            justify="left"
        ).pack(fill="x")

    def _toggle_inspector(self):
        """Shows or hides the Language Inspector pane dynamically."""
        if self.show_inspector:
            self.paned.forget(self.inspector_frame)
            self.show_inspector = False
            self.btn_toggle_inspector.config(text="👁️ Show Details Panel", fg=Theme.TEXT_MUTED)
        else:
            self.paned.add(self.inspector_frame, minsize=260)
            self.show_inspector = True
            self.btn_toggle_inspector.config(text="👁️ Hide Details Panel", fg=Theme.COLOR_CYAN)

    def _on_tree_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        if vals and len(vals) >= 4:
            code = vals[3].strip().lower()
            self._update_inspector_by_code(code)

    def _update_inspector_by_code(self, code: str):
        meta = get_language(code)
        if not meta:
            return
        self.lbl_insp_flag.config(text=meta.get("flag", "🌐"))
        self.lbl_insp_name.config(text=meta.get("name", code.upper()))
        self.lbl_insp_native.config(text=meta.get("native_name", meta.get("name", "")))

        self.insp_fields["code"].config(text=meta.get("code", "—").upper())
        self.insp_fields["iso3"].config(text=meta.get("iso3", "—").upper())
        self.insp_fields["bcp47"].config(text=meta.get("bcp47", "—"))
        self.insp_fields["family"].config(text=meta.get("family", "—"))
        self.insp_fields["script"].config(text=meta.get("script", "—"))
        self.insp_fields["region"].config(text=meta.get("region", "—"))
        self.insp_fields["speakers"].config(text=meta.get("speakers", "—"))

        self.insp_fields["rhythm"].config(text=meta.get("rhythm_type", "Stress-timed"))
        is_tonal = meta.get("tonal", False)
        tonal_str = "Tonal (Pitch contours semantic)" if is_tonal else "Non-Tonal"
        self.insp_fields["tonal"].config(text=tonal_str, fg="#f59e0b" if is_tonal else "#10b981")

        voc = meta.get("vocalic_ratio", 0.42)
        self.insp_fields["vocalic"].config(text=f"{voc*100.0:.1f}%")
        p_std = meta.get("pitch_std_norm", 22.0)
        self.insp_fields["pitch_std"].config(text=f"{p_std:.1f} Hz")

    def _clear_filter(self):
        self.ent_search.delete(0, tk.END)
        self._populate("")

    def _populate(self, filter_str=""):
        for row in self.tree.get_children():
            self.tree.delete(row)
        q = filter_str.strip().lower()
        count = 0
        for l in self.all_langs:
            name = l.get("name", "")
            native = l.get("native_name", "")
            code = l.get("code", "")
            fam = l.get("family", "")
            spk = l.get("speakers", "")
            flag = l.get("flag", "🌐")

            if (not q or q in name.lower() or q in native.lower() or q in fam.lower() or q in code.lower()):
                self.tree.insert("", "end", values=(flag, name, native, code.upper(), fam, spk))
                count += 1

        self.lbl_count.config(text=f"Showing: {count} of {len(self.all_langs)} languages")

    def _sort_by(self, col):
        pass

    def _on_close(self):
        global _languages_instance
        _languages_instance = None
        self.destroy()


def show_languages_dialog(parent):
    """Opens or raises the singleton World Languages Directory dialog."""
    global _languages_instance
    if _languages_instance is not None:
        try:
            if _languages_instance.winfo_exists():
                _languages_instance.deiconify()
                _languages_instance.lift()
                _languages_instance.focus_force()
                return _languages_instance
        except Exception:
            _languages_instance = None

    dlg = LanguagesDialog(parent)
    _languages_instance = dlg
    return dlg
