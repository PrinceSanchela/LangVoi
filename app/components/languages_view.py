"""
Embedded World Languages Intelligence Console Component for LangVoi Voice Studio Pro.
Provides native, zero-popup embedded exploration of all 158 world languages.
Features live search, resizable split view, and deep acoustic/typographic profiling.
"""

import tkinter as tk
from tkinter import ttk
from app.theme import Theme
from core.languages_db import get_all_languages_list, get_language
from core.i18n import t as _t


class EmbeddedLanguagesConsole(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=Theme.BG_ROOT)

        # Header Search & Filter Bar
        s_frame = tk.Frame(self, bg=Theme.BG_HEADER, padx=10, pady=6, relief="groove", bd=1)
        s_frame.pack(fill="x", padx=6, pady=(4, 4))

        self.lbl_search_title = tk.Label(
            s_frame, text=_t("lv_search", "🔍 Instant Search / Filter 158 Languages:"),
            font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER
        )
        self.lbl_search_title.pack(side="left", padx=(0, 8))

        self.ent_search = tk.Entry(
            s_frame, font=("Consolas", 10), bg="#080a10", fg="#38bdf8",
            insertbackground="#ffffff", relief="sunken", bd=1
        )
        self.ent_search.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=3)

        self.btn_clear = tk.Button(
            s_frame, text=_t("lv_clear", "Clear"), command=self._clear_filter,
            font=Theme.FONT_LABEL, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN,
            relief="raised", bd=1, padx=8, pady=1
        )
        self.btn_clear.pack(side="right", padx=(6, 0))

        self.lbl_count = tk.Label(
            s_frame, text=f"{_t('lv_showing', 'Showing:')} 0",
            font=Theme.FONT_MONO, fg=Theme.TEXT_MUTED, bg=Theme.BG_HEADER
        )
        self.lbl_count.pack(side="right", padx=(8, 6))

        # Resizable Split Pane (Table on left, Inspector on right)
        self.paned = tk.PanedWindow(self, orient="horizontal", bg=Theme.BG_ROOT, sashwidth=6, sashrelief="ridge", opaqueresize=True)
        self.paned.pack(fill="both", expand=True, padx=6, pady=(0, 4))

        # Left: Treeview
        tree_frame = tk.Frame(self.paned, bg=Theme.BG_ROOT)
        columns = ("flag", "name", "native", "code", "family", "speakers")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("flag", text=_t("lv_col_flag", "Flag"))
        self.tree.heading("name", text=_t("lv_col_name", "Language Name"))
        self.tree.heading("native", text=_t("lv_col_native", "Native Script"))
        self.tree.heading("code", text=_t("lv_col_code", "ISO Code"))
        self.tree.heading("family", text=_t("lv_col_family", "Linguistic Family"))
        self.tree.heading("speakers", text=_t("lv_col_speakers", "Est. Speakers"))

        self.tree.column("flag", width=55, minwidth=45, anchor="center", stretch=False)
        self.tree.column("name", width=180, minwidth=130, anchor="w", stretch=True)
        self.tree.column("native", width=160, minwidth=120, anchor="w", stretch=True)
        self.tree.column("code", width=75, minwidth=60, anchor="center", stretch=False)
        self.tree.column("family", width=200, minwidth=150, anchor="w", stretch=True)
        self.tree.column("speakers", width=130, minwidth=100, anchor="e", stretch=False)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self.paned.add(tree_frame, minsize=400)

        # Right: Inspector Card
        self.inspector_frame = tk.Frame(self.paned, bg=Theme.BG_PANEL, relief="groove", bd=2, width=340)
        self._build_inspector(self.inspector_frame)
        self.paned.add(self.inspector_frame, minsize=280)

        # Load data
        self.all_langs = get_all_languages_list()
        self._populate()

        # Bindings
        self.ent_search.bind("<KeyRelease>", lambda e: self._populate(self.ent_search.get()))
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Select first
        first_item = self.tree.get_children()
        if first_item:
            self.tree.selection_set(first_item[0])
            self.tree.focus(first_item[0])
            self._update_inspector_by_code(self.all_langs[0].get("code", "en"))

    def refresh_i18n(self):
        self.lbl_search_title.config(text=_t("lv_search", "🔍 Instant Search / Filter 158 Languages:"))
        self.btn_clear.config(text=_t("lv_clear", "Clear"))
        self.tree.heading("flag", text=_t("lv_col_flag", "Flag"))
        self.tree.heading("name", text=_t("lv_col_name", "Language Name"))
        self.tree.heading("native", text=_t("lv_col_native", "Native Script"))
        self.tree.heading("code", text=_t("lv_col_code", "ISO Code"))
        self.tree.heading("family", text=_t("lv_col_family", "Linguistic Family"))
        self.tree.heading("speakers", text=_t("lv_col_speakers", "Est. Speakers"))
        self.lbl_insp_hdr.config(text=_t("lv_inspector", "🔬 LANGUAGE INTELLIGENCE INSPECTOR"))

    def _build_inspector(self, parent):
        hdr = tk.Frame(parent, bg=Theme.BG_HEADER, height=24)
        hdr.pack(side="top", fill="x")
        self.lbl_insp_hdr = tk.Label(hdr, text=_t("lv_inspector", "🔬 LANGUAGE INTELLIGENCE INSPECTOR"), font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER)
        self.lbl_insp_hdr.pack(side="left", padx=6)

        content = tk.Frame(parent, bg=Theme.BG_PANEL, padx=8, pady=8)
        content.pack(fill="both", expand=True)

        top_card = tk.Frame(content, bg=Theme.BG_SUBRACK, relief="sunken", bd=1, padx=8, pady=6)
        top_card.pack(fill="x", pady=(0, 8))

        self.lbl_insp_flag = tk.Label(top_card, text="🌐", font=("Segoe UI Emoji", 26), bg=Theme.BG_SUBRACK)
        self.lbl_insp_flag.pack(side="left", padx=(0, 8))

        sub_top = tk.Frame(top_card, bg=Theme.BG_SUBRACK)
        sub_top.pack(side="left", fill="x", expand=True)

        self.lbl_insp_name = tk.Label(sub_top, text="Select Language", font=("Inter", 12, "bold"), fg="#ffffff", bg=Theme.BG_SUBRACK, anchor="w")
        self.lbl_insp_name.pack(fill="x")

        self.lbl_insp_native = tk.Label(sub_top, text="Native Script", font=("Inter", 10), fg="#38bdf8", bg=Theme.BG_SUBRACK, anchor="w")
        self.lbl_insp_native.pack(fill="x")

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

        for label_txt, key in fields:
            row = tk.Frame(grid_frame, bg=Theme.BG_PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=label_txt, font=("Inter", 8), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL, width=22, anchor="w").pack(side="left")
            val_lbl = tk.Label(row, text="—", font=("Inter", 8, "bold"), fg=Theme.TEXT_MAIN, bg=Theme.BG_PANEL, anchor="w")
            val_lbl.pack(side="left", fill="x", expand=True)
            self.insp_fields[key] = val_lbl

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
