"""
Embossed 3D Studio Toolbar Component for LangVoi Voice Studio Pro.
Features action tools, synchronized transport controls, presets,
and glowing high-precision digital timecode readout.
"""

import tkinter as tk
from app.theme import Theme
from core.i18n import t as _t


class ToolbarComponent(tk.Frame):
    def __init__(self, parent, actions: dict):
        super().__init__(parent, bg=Theme.BG_PANEL, relief="raised", bd=1, height=44)
        self.actions = actions

        # Action Buttons
        self.btn_open = self._create_btn(_t("tb_open", "📁 Open File"), actions.get("open"), accent="#0284c7")
        self.btn_record = self._create_btn(_t("tb_record", "🔴 Record"), actions.get("record"), accent="#f43f5e")
        self.btn_export = self._create_btn(_t("tb_export", "📄 Export"), actions.get("export"))

        self._separator()

        # Transport Buttons
        self.btn_play = self._create_btn(_t("tb_play", "▶ Play"), actions.get("play"))
        self.btn_pause = self._create_btn(_t("tb_pause", "⏸ Pause"), actions.get("pause"))
        self.btn_stop = self._create_btn(_t("tb_stop", "⏹ Stop"), actions.get("stop"))
        self.btn_loop = self._create_btn(_t("tb_loop", "🔁 Loop"), actions.get("loop"))

        self._separator()

        # Digital Studio Phosphor LED Timecode Box
        box = tk.Frame(self, bg=Theme.BG_LCD, relief="sunken", bd=2, padx=8, pady=2)
        box.pack(side="left", padx=6, pady=4)
        self.lbl_smpte = tk.Label(box, text=_t("tb_smpte", "SMPTE TIME"), font=("Inter", 7, "bold"), fg="#166534", bg=Theme.BG_LCD)
        self.lbl_smpte.pack(side="left", padx=(0, 6))
        self.lbl_timecode = tk.Label(box, text="00:00:00.000", font=Theme.FONT_DIGITAL_LARGE, fg=Theme.LCD_TEXT, bg=Theme.BG_LCD)
        self.lbl_timecode.pack(side="left")

        self._separator()

        # Presets
        self.lbl_presets = tk.Label(self, text=_t("tb_presets", "PRESETS:"), font=Theme.FONT_LABEL, fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL)
        self.lbl_presets.pack(side="left", padx=4)
        self._create_btn("🇺🇸 EN", lambda: actions.get("load_sample")("sample_english_male.wav"))
        self._create_btn("🇪🇸 ES", lambda: actions.get("load_sample")("sample_spanish_female.wav"))
        self._create_btn("🇨🇳 ZH", lambda: actions.get("load_sample")("sample_tonal_mandarin.wav"))

        self._separator()

        self.btn_world_langs = self._create_btn(_t("tb_world_langs", "🌍 158 World Languages"), actions.get("open_languages"), accent="#0ea5e9")
        self.btn_docs = self._create_btn(_t("tb_docs", "📖 Documentation"), actions.get("open_help"))
        self._separator()
        self.btn_perks = self._create_btn(_t("tb_perks", "🎁 Creator Perks & Store"), actions.get("open_perks"), accent="#d97706")

    def refresh_i18n(self):
        self.btn_open.config(text=_t("tb_open", "📁 Open File"))
        self.btn_record.config(text=_t("tb_record", "🔴 Record"))
        self.btn_export.config(text=_t("tb_export", "📄 Export"))
        self.btn_play.config(text=_t("tb_play", "▶ Play"))
        self.btn_pause.config(text=_t("tb_pause", "⏸ Pause"))
        self.btn_stop.config(text=_t("tb_stop", "⏹ Stop"))
        self.btn_loop.config(text=_t("tb_loop", "🔁 Loop"))
        self.lbl_smpte.config(text=_t("tb_smpte", "SMPTE TIME"))
        self.lbl_presets.config(text=_t("tb_presets", "PRESETS:"))
        self.btn_world_langs.config(text=_t("tb_world_langs", "🌍 158 World Languages"))
        self.btn_docs.config(text=_t("tb_docs", "📖 Documentation"))
        self.btn_perks.config(text=_t("tb_perks", "🎁 Creator Perks & Store"))

    def _create_btn(self, text, command, accent=None):
        bg_col = accent if accent else Theme.BG_HEADER
        fg_col = "#ffffff" if accent else Theme.TEXT_MAIN
        btn = tk.Button(
            self, text=text, command=command, font=Theme.FONT_SUBTITLE,
            bg=bg_col, fg=fg_col, activebackground="#334155", activeforeground="#ffffff",
            relief="raised", bd=1, padx=8, pady=2, cursor="hand2"
        )
        btn.pack(side="left", padx=2, pady=4)
        return btn

    def _separator(self):
        sep = tk.Frame(self, width=2, bg=Theme.BORDER_SUBTLE, relief="sunken", bd=1)
        sep.pack(side="left", fill="y", padx=5, pady=6)

    def set_play_state(self, is_playing: bool, is_paused: bool = False):
        if is_playing:
            self.btn_play.config(bg="#10b981", fg="#ffffff", text=_t("tb_playing", "▶ Playing"))
            self.btn_pause.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text=_t("tb_pause", "⏸ Pause"))
        elif is_paused:
            self.btn_play.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text=_t("tb_play", "▶ Play"))
            self.btn_pause.config(bg=Theme.COLOR_AMBER, fg="#ffffff", text=_t("tb_paused", "⏸ Paused"))
        else:
            self.btn_play.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text=_t("tb_play", "▶ Play"))
            self.btn_pause.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text=_t("tb_pause", "⏸ Pause"))

    def set_loop_state(self, is_looping: bool):
        if is_looping:
            self.btn_loop.config(bg=Theme.COLOR_BLUE, fg="#ffffff", text=_t("tb_loop_on", "🔁 Loop ON"))
        else:
            self.btn_loop.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text=_t("tb_loop", "🔁 Loop"))

    def update_timecode(self, seconds: float):
        seconds = max(0.0, float(seconds))
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds % 1) * 1000)
        self.lbl_timecode.config(text=f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}")
