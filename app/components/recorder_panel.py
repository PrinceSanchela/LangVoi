"""
Studio Audio I/O & Microphone Recorder Subrack Component.
Manages automatic system detection & manual selection of:
- Microphone Input (with Auto-Detect Default)
- Speaker / Headphone Output (with Auto-Detect Default)
- Live recording controls and stopwatch timer.
- Zero-clipping dark-glass Menubutton & Menu selectors with active radio indicators.
"""

import tkinter as tk
from app.theme import Theme
from core.audio_engine import AudioEngine
from core.i18n import t as _t


class RecorderPanelComponent(tk.Frame):
    def __init__(self, parent, on_toggle_rec_callback=None, on_output_change_callback=None, on_input_change_callback=None):
        super().__init__(parent, bg=Theme.BG_SUBRACK, relief="flat", bd=0, padx=2, pady=1)
        self.on_toggle = on_toggle_rec_callback
        self.on_output_change = on_output_change_callback
        self.on_input_change = on_input_change_callback

        self.selected_input_id = None   # None = Auto-detect system default
        self.selected_output_id = None  # None = Auto-detect system default

        self.mic_var = tk.StringVar(value="auto")
        self.spk_var = tk.StringVar(value="auto")

        row = tk.Frame(self, bg=Theme.BG_SUBRACK)
        row.pack(fill="x")

        # 1. Microphone Input Device Selector (Auto-detect + Manual with zero clipping & radio checkmarks)
        self.mb_mic = tk.Menubutton(
            row, text=_t("rec_mic_auto", "🎙️ Mic: Auto Default ▾"),
            font=("Segoe UI", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg=Theme.COLOR_CYAN, activeforeground="#ffffff",
            relief="solid", bd=1, padx=8, pady=3, cursor="hand2"
        )
        self.mb_mic.pack(side="left", padx=(0, 6))

        self.menu_mic = tk.Menu(
            self.mb_mic, tearoff=0, bg="#0f172a", fg="#f8fafc",
            activebackground="#2563eb", activeforeground="#ffffff",
            font=("Segoe UI", 9), bd=1, relief="solid"
        )
        self.mb_mic["menu"] = self.menu_mic

        # 2. Speaker Output Device Selector (Auto-detect + Manual with zero clipping & radio checkmarks)
        self.mb_spk = tk.Menubutton(
            row, text=_t("rec_spk_auto", "🔊 Spk: Auto Default ▾"),
            font=("Segoe UI", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg=Theme.COLOR_CYAN, activeforeground="#ffffff",
            relief="solid", bd=1, padx=8, pady=3, cursor="hand2"
        )
        self.mb_spk.pack(side="left", padx=(0, 8))

        self.menu_spk = tk.Menu(
            self.mb_spk, tearoff=0, bg="#0f172a", fg="#f8fafc",
            activebackground="#2563eb", activeforeground="#ffffff",
            font=("Segoe UI", 9), bd=1, relief="solid"
        )
        self.mb_spk["menu"] = self.menu_spk

        # 3. Record Button
        self.btn_rec = tk.Button(
            row, text=_t("rec_btn", "● Record"), command=self._on_click,
            font=Theme.FONT_SUBTITLE, bg="#991b1b", activebackground="#dc2626",
            fg="#ffffff", relief="flat", bd=0, padx=10, pady=3, cursor="hand2"
        )
        self.btn_rec.pack(side="left", padx=3)

        # 4. Timer
        self.lbl_timer = tk.Label(
            row, text="00:00.00", font=("Consolas", 10, "bold"),
            fg=Theme.COLOR_RED, bg=Theme.BG_SUBRACK
        )
        self.lbl_timer.pack(side="left", padx=(5, 2))

        self.populate_devices()

    def refresh_i18n(self):
        if self.mic_var.get() == "auto":
            self.mb_mic.config(text=_t("rec_mic_auto", "🎙️ Mic: Auto Default ▾"))
        if self.spk_var.get() == "auto":
            self.mb_spk.config(text=_t("rec_spk_auto", "🔊 Spk: Auto Default ▾"))
        if self.btn_rec.cget("bg") == "#991b1b":
            self.btn_rec.config(text=_t("rec_btn", "● Record"))
        else:
            self.btn_rec.config(text=_t("rec_stop", "■ Stop"))

    def populate_devices(self):
        """Populates microphones and speakers menus with verified physical devices and smart auto-detection."""
        # 1. Microphones
        self.menu_mic.delete(0, "end")
        in_devs = AudioEngine.get_input_devices()
        def_mic = next((d for d in in_devs if d.get("is_recommended")), None)
        if not def_mic:
            def_mic = next((d for d in in_devs if d.get("is_default")), in_devs[0] if in_devs else None)
        self.cached_def_mic_badge = def_mic.get("badge_name", "Default") if def_mic else "Default"

        self.menu_mic.add_radiobutton(
            label=f"⚡ Auto: Recommended [{self.cached_def_mic_badge}]",
            variable=self.mic_var,
            value="auto",
            command=lambda: self._select_input(None, f"Auto [{self.cached_def_mic_badge}]")
        )
        self.menu_mic.add_separator()

        for d in in_devs:
            dev_id = d["id"]
            name = d.get("clean_name", d["name"])
            badge = d.get("badge_name", name[:16])
            is_rec = d.get("is_recommended", False)
            is_def = d.get("is_default", False)
            is_virt = d.get("is_virtual", False)

            icon = "📹" if is_virt else "🎙️"
            if is_rec:
                mark = " [Active Physical Mic ★]"
            elif is_def:
                mark = " [System Default]"
            elif is_virt:
                mark = " [Virtual Stream]"
            else:
                mark = ""
            label_text = f"{icon} {name}{mark}"
            self.menu_mic.add_radiobutton(
                label=label_text,
                variable=self.mic_var,
                value=str(dev_id),
                command=lambda did=dev_id, b=badge: self._select_input(did, b)
            )

        self.menu_mic.add_separator()
        self.menu_mic.add_command(
            label="🔄 Rescan Audio Hardware...",
            command=self.rescan_devices
        )

        if self.selected_input_id is None:
            self.mb_mic.config(text=f"🎙️ Mic: Auto [{self.cached_def_mic_badge}] ▾")

        # 2. Speakers
        self.menu_spk.delete(0, "end")
        out_devs = AudioEngine.get_output_devices()
        def_spk = next((d for d in out_devs if d.get("is_default")), out_devs[0] if out_devs else None)
        self.cached_def_spk_badge = def_spk.get("badge_name", "Default") if def_spk else "Default"

        self.menu_spk.add_radiobutton(
            label=f"⚡ Auto: System Default [{self.cached_def_spk_badge}] (Recommended)",
            variable=self.spk_var,
            value="auto",
            command=lambda: self._select_output(None, f"Auto [{self.cached_def_spk_badge}]")
        )
        self.menu_spk.add_separator()

        for d in out_devs:
            dev_id = d["id"]
            name = d.get("clean_name", d["name"])
            badge = d.get("badge_name", name[:16])
            is_def = d.get("is_default", False)
            mark = " [System Default ★]" if is_def else ""
            label_text = f"🔊 {name}{mark}"
            self.menu_spk.add_radiobutton(
                label=label_text,
                variable=self.spk_var,
                value=str(dev_id),
                command=lambda did=dev_id, b=badge: self._select_output(did, b)
            )

        self.menu_spk.add_separator()
        self.menu_spk.add_command(
            label="🔄 Rescan Audio Hardware...",
            command=self.rescan_devices
        )

        if self.selected_output_id is None:
            self.mb_spk.config(text=f"🔊 Spk: Auto [{self.cached_def_spk_badge}] ▾")

    def rescan_devices(self):
        """Refreshes hardware audio device lists from the operating system in real-time."""
        self.populate_devices()

    def refresh_i18n(self):
        if self.mic_var.get() == "auto":
            self.mb_mic.config(text=_t("rec_mic_auto", "🎙️ Mic: Auto Default ▾"))
        if self.spk_var.get() == "auto":
            self.mb_spk.config(text=_t("rec_spk_auto", "🔊 Spk: Auto Default ▾"))
        if self.btn_rec.cget("bg") == "#991b1b":
            self.btn_rec.config(text=_t("rec_btn", "● Record"))
        else:
            self.btn_rec.config(text=_t("rec_stop", "■ Stop"))

    def _select_input(self, dev_id, display_name):
        self.selected_input_id = dev_id
        self.mic_var.set(str(dev_id) if dev_id is not None else "auto")
        def_badge = getattr(self, "cached_def_mic_badge", "Default")
        prefix = f"Auto [{def_badge}]" if dev_id is None else display_name
        self.mb_mic.config(text=f"🎙️ Mic: {prefix} ▾")
        if self.on_input_change:
            self.on_input_change(dev_id)

    def _select_output(self, dev_id, display_name):
        self.selected_output_id = dev_id
        self.spk_var.set(str(dev_id) if dev_id is not None else "auto")
        def_badge = getattr(self, "cached_def_spk_badge", "Default")
        prefix = f"Auto [{def_badge}]" if dev_id is None else display_name
        self.mb_spk.config(text=f"🔊 Spk: {prefix} ▾")
        if self.on_output_change:
            self.on_output_change(dev_id)

    def get_selected_device_id(self):
        """Returns input microphone ID as integer (None = Auto-detect system default)."""
        val = self.selected_input_id
        if val is None or val == "auto" or str(val).lower() == "none":
            return None
        try:
            return int(val)
        except Exception:
            return None

    def get_selected_output_device_id(self):
        """Returns output speaker ID as integer (None = Auto-detect system default)."""
        val = self.selected_output_id
        if val is None or val == "auto" or str(val).lower() == "none":
            return None
        try:
            return int(val)
        except Exception:
            return None

    def _on_click(self):
        if self.on_toggle:
            self.on_toggle()

    def set_recording_state(self, is_recording: bool):
        if is_recording:
            self.btn_rec.config(text="⏹ Stop Rec", bg="#dc2626", activebackground="#b91c1c")
            self.lbl_timer.config(fg="#ef4444")
        else:
            self.btn_rec.config(text="● Record", bg="#991b1b", activebackground="#dc2626")
            self.lbl_timer.config(fg=Theme.COLOR_RED)

    def update_timer(self, seconds: float):
        seconds = max(0.0, float(seconds))
        m = int(seconds // 60)
        s = int(seconds % 60)
        cs = int((seconds % 1) * 100)
        self.lbl_timer.config(text=f"{m:02d}:{s:02d}.{cs:02d}")
