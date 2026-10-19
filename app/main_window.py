"""
LangVoi Voice Studio Pro - Master Native Application Window.
Fully Responsive, High-Definition (HD) Scrollable Workbench with Native Windows Controls.
"""

import sys
import os
import time
import threading
import wave
import webbrowser
import numpy as np

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from app.theme import Theme
from app.components import (
    OscilloscopeComponent,
    VUMetersComponent,
    LanguageRackComponent,
    TelemetryRackComponent,
    SpectralLabComponent,
    RecorderPanelComponent,
    ToolbarComponent,
    StatusBarComponent,
    EmbeddedLanguagesConsole
)
from app.components.translation_panel import TranslationPanel
from app.dialogs import (
    show_languages_dialog,
    show_export_dialog,
    show_about_dialog,
    show_manual_dialog,
    show_license_dialog,
    show_help_dialog,
    show_gear_dialog,
    show_perks_dialog,
    show_review_dialog,
    open_store_review,
    review_manager
)
from core.audio_engine import AudioEngine
from core.voice_analyzer import VoiceAnalyzer
from core.language_detector import LanguageDetector
from core.drag_drop import enable_drag_and_drop


class LangVoiMainWindow:
    """Master High-Definition Responsive & Scrollable Desktop Studio Window."""

    def __init__(self, root: tk.Tk):
        self.root = root
        # Support custom software title if configured by user
        custom_title = None
        cfg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "app_config.json")
        if os.path.exists(cfg_path):
            try:
                import json
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    custom_title = cfg.get("software_name") or cfg.get("window_title")
            except Exception:
                pass
        self.root.title(custom_title or "LangVoi Voice Studio Pro - Native Desktop Audio Workstation")
        
        # Dynamically scale initial window size based on screen dimensions for a professional DAW appearance
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        init_w = min(1440, max(1240, int(screen_w * 0.90)))
        init_h = min(920, max(760, int(screen_h * 0.88)))
        self.root.geometry(f"{init_w}x{init_h}")
        self.root.minsize(1050, 680)
        self.root.configure(bg=Theme.BG_ROOT)

        # Window & Taskbar Icon
        self._apply_app_icon()
        self.root.after(250, self._apply_app_icon)

        # Core State
        self.current_filename = "No file loaded"
        self.latest_metrics = None
        self.latest_analysis = None
        self.seek_step_sec = 5.0  # User-customizable jump interval (1s, 2s, 5s, 10s, 30s, etc.)

        # Audio & Detection Engines
        self.audio_engine = AudioEngine()
        self.detector = LanguageDetector()

        # Panel Layout State (Resizable, Removable & Addable)
        self.var_show_oscilloscope = tk.BooleanVar(value=True)
        self.var_show_lang_rack = tk.BooleanVar(value=True)
        self.var_show_telemetry = tk.BooleanVar(value=True)
        self.var_show_translation = tk.BooleanVar(value=True)

        # Build UI Architecture
        self._setup_ttk_styles()
        self._build_menu_bar()
        self._build_toolbar()
        self._build_status_bar()
        self._build_workbench()

        # Keyboard Bindings
        self._setup_shortcuts()

        # Native OS Drag & Drop for Audio Files
        self._setup_dnd()

        # Start Real-time UI refresh loop (VU meters, playhead, timer)
        self._ui_refresh_loop()

        # Wire up clean window close handler
        self.root.protocol("WM_DELETE_WINDOW", self._on_app_closing)

        # Launch session telemetry & check for first-time transparency consent prompt
        self._init_telemetry()

        # Microsoft Store / MSIX first-run Workspace & Desktop Shortcut setup
        self.root.after(350, self._check_microsoft_store_first_run)

    def _apply_app_icon(self):
        """Applies high-resolution minimal classic icon to window and Windows taskbar."""
        import ctypes
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
        ico_path = os.path.join(assets_dir, "app_icon.ico")
        png_path = os.path.join(assets_dir, "app_icon_256.png")

        # 1. Tkinter standard iconbitmap
        if os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
            except Exception:
                try:
                    self.root.iconbitmap(default=ico_path)
                except Exception:
                    pass

        # 2. Tkinter iconphoto (High-res for Taskbar & Alt-Tab)
        if os.path.exists(png_path):
            try:
                from PIL import ImageTk, Image
                pil_img = Image.open(png_path)
                self._icon_photo = ImageTk.PhotoImage(pil_img)
                self.root.iconphoto(True, self._icon_photo)
            except Exception:
                try:
                    self._icon_photo = tk.PhotoImage(file=png_path)
                    self.root.iconphoto(True, self._icon_photo)
                except Exception:
                    pass

        # 3. Direct Win32 HWND WM_SETICON injection (Guarantees Taskbar & Title Bar icon in Windows 10/11)
        if sys.platform == "win32" and os.path.exists(ico_path):
            try:
                self.root.update_idletasks()
                w_id = self.root.winfo_id()
                hwnds = [w_id]
                try:
                    raw_frame = self.root.wm_frame()
                    h_top = int(raw_frame, 16) if raw_frame.startswith("0x") else int(raw_frame)
                    if h_top:
                        hwnds.append(h_top)
                except Exception:
                    pass
                try:
                    h_anc = ctypes.windll.user32.GetAncestor(w_id, 2)  # GA_ROOT = 2
                    if h_anc:
                        hwnds.append(h_anc)
                except Exception:
                    pass

                LR_LOADFROMFILE = 0x00000010
                IMAGE_ICON = 1
                WM_SETICON = 0x0080
                ICON_SMALL = 0
                ICON_BIG = 1

                hicon_small = ctypes.windll.user32.LoadImageW(None, ico_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                hicon_big = ctypes.windll.user32.LoadImageW(None, ico_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)

                for h in set(hwnds):
                    if hicon_small:
                        ctypes.windll.user32.SendMessageW(h, WM_SETICON, ICON_SMALL, hicon_small)
                    if hicon_big:
                        ctypes.windll.user32.SendMessageW(h, WM_SETICON, ICON_BIG, hicon_big)
            except Exception:
                pass

    def _setup_ttk_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except:
            pass
        style.configure("TProgressbar", thickness=6, troughcolor="#0b0e14", background="#0284c7")
        style.configure("TNotebook", background=Theme.BG_ROOT, borderwidth=0)
        style.configure("TNotebook.Tab", background=Theme.BG_HEADER, foreground="#cbd5e1", padding=[10, 4], font=Theme.FONT_SUBTITLE)
        style.map("TNotebook.Tab", background=[("selected", Theme.COLOR_BLUE)], foreground=[("selected", "#ffffff")])

    # =========================================================================
    # 1. NATIVE MENU BAR
    # =========================================================================
    def _build_menu_bar(self):
        mb = tk.Menu(self.root, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff", bd=1)

        # File
        m_file = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_file.add_command(label="Open Voice Audio File...", command=self.open_audio_file, accelerator="Ctrl+O")
        m_file.add_separator()
        m_file.add_command(label="Load Sample: English (Male)", command=lambda: self.load_sample("sample_english_male.wav"))
        m_file.add_command(label="Load Sample: Spanish (Female)", command=lambda: self.load_sample("sample_spanish_female.wav"))
        m_file.add_command(label="Load Sample: Tonal Mandarin", command=lambda: self.load_sample("sample_tonal_mandarin.wav"))
        m_file.add_separator()
        m_file.add_command(label="Export Laboratory Report...", command=self.export_report, accelerator="Ctrl+P")
        try:
            from core.store_setup import is_microsoft_store_edition
            if is_microsoft_store_edition():
                m_file.add_command(label="Workspace & Desktop Shortcut Setup...", command=self.open_store_setup)
        except Exception:
            pass
        m_file.add_separator()
        m_file.add_command(label="Exit LangVoi Studio", command=self._on_app_closing, accelerator="Alt+F4")
        mb.add_cascade(label="File", menu=m_file)

        # Edit
        m_edit = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_edit.add_command(label="Copy Spoken Transcript", command=self.copy_transcript, accelerator="Ctrl+C")
        m_edit.add_separator()
        m_edit.add_command(label="Clear Audio & Reset", command=self.clear_audio)
        mb.add_cascade(label="Edit", menu=m_edit)

        # View (Studio Workspaces & Zen Modes)
        m_view = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_view.add_command(label="🌐 Timeline & Speech Workspace", command=lambda: self.switch_workspace("timeline"), accelerator="1")
        m_view.add_command(label="🗣️ Speech Translator Workspace", command=lambda: self.switch_workspace("translator"), accelerator="2")
        m_view.add_command(label="📊 Voice Telemetry & Spectrum Workspace", command=lambda: self.switch_workspace("telemetry"), accelerator="3")
        m_view.add_command(label="🌍 158 World Languages Directory", command=lambda: self.switch_workspace("languages"), accelerator="4")
        m_view.add_separator()
        m_view.add_command(label="⛶ Toggle Waveform Stage (Zen Focus)", command=self.toggle_stage_expand, accelerator="F11")
        m_view.add_command(label="↺ Reset Default Studio Workspace", command=self.reset_default_layout)
        mb.add_cascade(label="View", menu=m_view)

        # Transport
        m_trans = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_trans.add_command(label="Play / Pause", command=self.toggle_playback, accelerator="Space")
        m_trans.add_command(label="Stop & Rewind", command=self.stop_playback)
        m_trans.add_command(label="Start Microphone Recording", command=self.toggle_recording)
        m_trans.add_separator()
        m_trans.add_command(label="Toggle Loop Playback", command=self.toggle_loop)
        mb.add_cascade(label="Transport", menu=m_trans)

        # Analysis
        m_analysis = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_analysis.add_command(label="Run Full Acoustic Profiling", command=self.run_analysis, accelerator="F5")
        mb.add_cascade(label="Analysis", menu=m_analysis)

        # Languages
        m_lang = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_lang.add_command(label="Open World Languages Directory (150+)...", command=self.open_languages_directory)
        mb.add_cascade(label="Languages", menu=m_lang)

        # Hardware & Pro Store
        m_store = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_store.add_command(label="🎁 Open Creator Perks & Free Deals Hub...", command=self.open_perks_hub)
        m_store.add_command(label="⚡ Claim Free Audio Plugins & VSTs (Partner)...", command=lambda: webbrowser.open("https://asiafilm.org/4/a43c41d0174f09404e2a9172ae9cd6f2"))
        m_store.add_separator()
        m_store.add_command(label="🎙️ Recommended Studio Microphones & Audio Gear...", command=self.open_gear_dialog)
        m_store.add_separator()
        m_store.add_command(label="💎 Upgrade to Pro / Commercial License (Gumroad)...", command=lambda: webbrowser.open("https://codeprince.gumroad.com/l/langvoi"))
        m_store.add_command(label="☕ Buy the Lead Architect a Coffee...", command=lambda: webbrowser.open("https://buymeacoffee.com/princesanchela"))
        m_store.add_separator()
        m_store.add_command(label="⭐ Rate & Review on Microsoft Store...", command=self.open_store_review)
        mb.add_cascade(label="Hardware & Store", menu=m_store)

        # Help
        m_help = tk.Menu(mb, tearoff=0, bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff")
        m_help.add_command(label="📖 Complete User Manual & Documentation...", command=lambda: self.open_help_tab(0), accelerator="F1")
        m_help.add_command(label="🚀 Quick Start & Studio Overview...", command=lambda: self.open_help_tab(0))
        m_help.add_command(label="🌐 LangVoi Neural Whisper LID Guide...", command=lambda: self.open_help_tab(1))
        m_help.add_command(label="📊 Acoustic Biometrics Reference Manual...", command=lambda: self.open_help_tab(2))
        m_help.add_command(label="🎛️ Studio Hardware Racks Guide...", command=lambda: self.open_help_tab(3))
        m_help.add_command(label="⌨️ Keyboard Shortcuts Reference...", command=lambda: self.open_help_tab(4))
        m_help.add_command(label="📜 End-User License Agreement (EULA)...", command=lambda: self.open_help_tab(5))
        m_help.add_command(label="ℹ️ About LangVoi Voice Studio Pro...", command=lambda: self.open_help_tab(6))
        m_help.add_command(label="❓ Frequently Asked Questions (FAQ)...", command=lambda: self.open_help_tab(7))
        m_help.add_separator()
        m_help.add_command(label="⭐ Rate & Review on Microsoft Store...", command=self.open_store_review)
        m_help.add_separator()
        m_help.add_command(label="🛡️ Creator Experience & Privacy Settings...", command=self.open_telemetry_settings)
        mb.add_cascade(label="Help", menu=m_help)

        self.root.config(menu=mb)

    def open_gear_dialog(self):
        """Opens the studio hardware & microphone recommendations dialog."""
        show_gear_dialog(self.root)

    def open_perks_hub(self):
        """Opens the creator perks & partner hub dialog."""
        show_perks_dialog(self.root)

    def open_store_review(self):
        """Opens the official Microsoft Store review & rating dialog."""
        show_review_dialog(self.root)

    # =========================================================================
    # 2. EMBOSSED TOOLBAR
    # =========================================================================
    def _build_toolbar(self):
        actions = {
            "open": self.open_audio_file,
            "record": self.toggle_recording,
            "export": self.export_report,
            "play": self.play_audio,
            "pause": self.pause_audio,
            "stop": self.stop_playback,
            "loop": self.toggle_loop,
            "load_sample": self.load_sample,
            "open_languages": lambda: self.switch_workspace("languages"),
            "open_help": lambda: self.open_help_tab(0),
            "open_perks": self.open_perks_hub,
            "open_gear": self.open_gear_dialog,
            "open_review": self.open_store_review
        }
        self.toolbar = ToolbarComponent(self.root, actions)
        self.toolbar.pack(side="top", fill="x")

    # =========================================================================
    # 3. 100% RESPONSIVE WORKBENCH (RESIZABLE & CUSTOMIZABLE PANED DAW WORKSTATION)
    # =========================================================================
    # =========================================================================
    # 3. STUDIO ZEN & STAGE DECK WORKBENCH (UNCLUTTERED, PROFESSIONAL & CLASSIC)
    # =========================================================================
    def _build_workbench(self):
        """Builds the uncluttered, professional Studio Zen & Stage Deck architecture."""
        self.workbench = tk.Frame(self.root, bg=Theme.BG_ROOT, padx=6, pady=4)
        self.workbench.pack(side="top", fill="both", expand=True)

        # ---------------------------------------------------------------------
        # HERO STAGE: MASTER DUAL-TONE OSCILLOSCOPE, AUDIO I/O & TRANSPORT
        # ---------------------------------------------------------------------
        self.stage_frame = tk.Frame(self.workbench, bg=Theme.BG_PANEL, relief="flat", bd=1)
        self.stage_frame.pack(side="top", fill="x", pady=(0, 4))

        # Header Bar
        hdr = tk.Frame(self.stage_frame, bg=Theme.BG_HEADER, height=24)
        hdr.pack(side="top", fill="x")
        
        tk.Label(
            hdr, text="● MASTER AUDIO OSCILLOSCOPE",
            font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER
        ).pack(side="left", padx=8)

        # Tactile Zoom & Waveform Shift Strip in Stage Header
        zoom_strip = tk.Frame(hdr, bg=Theme.BG_HEADER)
        zoom_strip.pack(side="left", padx=10)

        self.btn_zoom_out = tk.Button(
            zoom_strip, text="🔍-", command=self._on_zoom_out,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_zoom_out.pack(side="left", padx=1)

        self.mb_zoom = tk.Menubutton(
            zoom_strip, text="🔍 100% ▾",
            font=("Consolas", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg=Theme.COLOR_CYAN, activeforeground="#ffffff",
            relief="ridge", bd=1, padx=6, pady=1, cursor="hand2"
        )
        self.mb_zoom.pack(side="left", padx=2)

        self.menu_zoom = tk.Menu(
            self.mb_zoom, tearoff=0, bg="#111827", fg="#f8fafc",
            activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff",
            font=("Inter", 8), bd=1, relief="ridge"
        )
        self.mb_zoom["menu"] = self.menu_zoom

        for z_label, z_val in [
            ("⚡ Fit All (100% / 1.0x)", 1.0),
            ("⚡ 2.0x (200% Zoom)", 2.0),
            ("⚡ 4.0x (400% Zoom)", 4.0),
            ("⚡ 8.0x (800% Detail)", 8.0),
            ("⚡ 16.0x (Sub-second Analysis)", 16.0),
            ("⚡ 32.0x (Phoneme Micro-Inspection)", 32.0),
        ]:
            self.menu_zoom.add_command(
                label=z_label,
                command=lambda zv=z_val: self._set_zoom_level(zv)
            )

        self.btn_zoom_in = tk.Button(
            zoom_strip, text="🔍+", command=self._on_zoom_in,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_zoom_in.pack(side="left", padx=1)

        # Waveform Shifting Buttons (◀ Shift Left / Shift Right ▶ / ✋ Move Mode)
        tk.Frame(zoom_strip, width=1, bg="#334155").pack(side="left", fill="y", padx=5, pady=2)

        self.btn_shift_left = tk.Button(
            zoom_strip, text="◀ Shift", command=self._on_shift_left,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_shift_left.pack(side="left", padx=1)

        self.btn_shift_right = tk.Button(
            zoom_strip, text="Shift ▶", command=self._on_shift_right,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_shift_right.pack(side="left", padx=1)

        self.btn_hand_tool = tk.Button(
            zoom_strip, text="✋ Move", command=self._toggle_hand_tool,
            font=("Inter", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=6, pady=1, cursor="hand2"
        )
        self.btn_hand_tool.pack(side="left", padx=2)

        # Vertical Amplitude Boost Menubutton (Big Peak Scaling)
        self.mb_amp = tk.Menubutton(
            zoom_strip, text="dB 1.0x ▾",
            font=("Consolas", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg="#38bdf8", activeforeground="#ffffff",
            relief="ridge", bd=1, padx=5, pady=1, cursor="hand2"
        )
        self.mb_amp.pack(side="left", padx=2)

        self.menu_amp = tk.Menu(
            self.mb_amp, tearoff=0, bg="#111827", fg="#f8fafc",
            activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff",
            font=("Inter", 8), bd=1, relief="ridge"
        )
        self.mb_amp["menu"] = self.menu_amp

        for a_label, a_val in [
            ("⚡ 0.5x (-6dB Pad)", 0.5),
            ("⚡ 1.0x (Standard Unity)", 1.0),
            ("⚡ 1.5x (+3dB Boost)", 1.5),
            ("⚡ 2.0x (+6dB Tall Peaks)", 2.0),
            ("⚡ 3.0x (+10dB Giant Peaks)", 3.0),
            ("⚡ 5.0x (Micro-Sound Amplifier)", 5.0),
        ]:
            self.menu_amp.add_command(label=a_label, command=lambda av=a_val: self._set_amp_scale(av))

        tk.Label(
            zoom_strip, text="[Drag Overview Rail • Shift+Wheel: Shift • Hand: Move]",
            font=("Inter", 7), fg="#475569", bg=Theme.BG_HEADER
        ).pack(side="left", padx=6)

        # Waveform Height & Maximize Controls (View Big & Full Studio Maximize)
        size_strip = tk.Frame(hdr, bg=Theme.BG_HEADER)
        size_strip.pack(side="right", padx=(2, 6), pady=1)

        self.btn_wf_maximize = tk.Button(
            size_strip, text="⛶ Maximize Waveform", command=self.toggle_waveform_maximize,
            font=("Inter", 8, "bold"), bg="#1e293b", activebackground=Theme.COLOR_BLUE,
            fg="#38bdf8", activeforeground="#ffffff", relief="flat", bd=0, padx=8, pady=1, cursor="hand2"
        )
        self.btn_wf_maximize.pack(side="right", padx=2)

        self.btn_wf_taller = tk.Button(
            size_strip, text="⬍+", command=self._increase_wf_height,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_wf_taller.pack(side="right", padx=1)

        self.mb_wf_height = tk.Menubutton(
            size_strip, text="⬍ 170px ▾",
            font=("Consolas", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg=Theme.COLOR_CYAN, activeforeground="#ffffff",
            relief="ridge", bd=1, padx=6, pady=1, cursor="hand2"
        )
        self.mb_wf_height.pack(side="right", padx=2)

        self.menu_wf_height = tk.Menu(
            self.mb_wf_height, tearoff=0, bg="#111827", fg="#f8fafc",
            activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff",
            font=("Inter", 8), bd=1, relief="ridge"
        )
        self.mb_wf_height["menu"] = self.menu_wf_height

        for h_label, h_val in [
            ("⚡ Compact (130px)", 130),
            ("⚡ Standard Studio (170px)", 168),
            ("⚡ Medium (250px)", 250),
            ("⚡ Large (360px - Big View)", 360),
            ("⚡ Giant Studio (500px - Massive View)", 500),
            ("⚡ ⛶ Full Window Maximize", "max"),
        ]:
            if h_val == "max":
                self.menu_wf_height.add_command(label=h_label, command=self.toggle_waveform_maximize)
            else:
                self.menu_wf_height.add_command(label=h_label, command=lambda hv=h_val: self.set_waveform_height(hv))

        self.btn_wf_smaller = tk.Button(
            size_strip, text="⬍-", command=self._decrease_wf_height,
            font=("Consolas", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg="#94a3b8", activeforeground="#ffffff", relief="flat", bd=0, padx=5, pady=1, cursor="hand2"
        )
        self.btn_wf_smaller.pack(side="right", padx=1)

        self.btn_stage_minimize = self.btn_wf_maximize

        self.lbl_rack_specs = tk.Label(
            hdr, text="44,100 Hz • 16-BIT • MONO",
            font=Theme.FONT_MONO, fg=Theme.TEXT_MUTED, bg=Theme.BG_HEADER
        )
        self.lbl_rack_specs.pack(side="right", padx=8)

        # Unified Audio Input Ribbon (Open Audio & Live Microphone)
        input_ribbon = tk.Frame(self.stage_frame, bg=Theme.BG_SUBRACK, pady=3, padx=6)
        input_ribbon.pack(side="top", fill="x", padx=4, pady=(2, 2))

        left_input = tk.Frame(input_ribbon, bg=Theme.BG_SUBRACK)
        left_input.pack(side="left", fill="x", expand=True)

        tk.Button(
            left_input, text="📁 Open Audio...", command=self.open_audio_file,
            font=Theme.FONT_SUBTITLE, bg=Theme.COLOR_BLUE, activebackground="#0284c7",
            fg="#ffffff", relief="flat", bd=0, padx=10, pady=2, cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Label(
            left_input, text="[Drag & Drop 📥]", font=("Inter", 7, "bold"),
            fg="#0284c7", bg=Theme.BG_SUBRACK
        ).pack(side="left", padx=(0, 8))

        tk.Label(left_input, text="VOICE:", font=Theme.FONT_LABEL, fg=Theme.TEXT_MUTED, bg=Theme.BG_SUBRACK).pack(side="left", padx=(0, 4))
        
        self.lbl_loaded_name = tk.Label(
            left_input, text="No voice file loaded. Open audio or record.",
            font=Theme.FONT_MONO_BOLD, fg=Theme.COLOR_CYAN, bg=Theme.BG_SUBRACK,
            anchor="w"
        )
        self.lbl_loaded_name.pack(side="left", fill="x", expand=True)

        self.recorder_panel = RecorderPanelComponent(
            input_ribbon,
            on_toggle_rec_callback=self.toggle_recording,
            on_output_change_callback=self._on_speaker_change,
            on_input_change_callback=self._on_mic_change
        )
        self.recorder_panel.pack(side="right", padx=(6, 0))

        # Oscilloscope & VU Meters (Height calibrated for expansive waveform visibility & overview slider)
        self.waveform_height = 168
        self.is_waveform_maximized = False
        wf_assembly = tk.Frame(self.stage_frame, bg=Theme.BG_OSCILLOSCOPE, relief="flat", bd=1, height=self.waveform_height)
        wf_assembly.pack(side="top", fill="x", padx=4, pady=2)
        wf_assembly.pack_propagate(False)
        self.wf_assembly = wf_assembly

        self.oscilloscope = OscilloscopeComponent(
            wf_assembly,
            on_seek_callback=self._on_user_seek,
            on_zoom_callback=self._on_oscilloscope_zoom,
            on_shift_callback=self._on_oscilloscope_shift
        )
        self.oscilloscope.pack(side="left", fill="both", expand=True)

        self.vu_meters = VUMetersComponent(wf_assembly)
        self.vu_meters.pack(side="right", fill="y", padx=2, pady=2)

        # Modern Studio Transport Bar (with Music Player ⏪ Rewind & ⏩ Forward Controls)
        trans_bar = tk.Frame(self.stage_frame, bg=Theme.BG_PANEL, height=32, relief="flat", bd=0)
        trans_bar.pack(side="top", fill="x", padx=4, pady=(2, 4))

        self.btn_rw = tk.Button(
            trans_bar, text="⏪ -5s", command=self.rewind_step,
            font=("Inter", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=8, pady=3, cursor="hand2"
        )
        self.btn_rw.pack(side="left", padx=(3, 2), pady=2)

        self.btn_play_main = tk.Button(
            trans_bar, text="▶ PLAY", command=self.play_audio,
            font=("Inter", 8, "bold"), bg=Theme.COLOR_BLUE, activebackground="#0ea5e9",
            fg="#ffffff", relief="flat", bd=0, padx=12, pady=3, cursor="hand2"
        )
        self.btn_play_main.pack(side="left", padx=2, pady=2)

        self.btn_pause_main = tk.Button(
            trans_bar, text="⏸ PAUSE", command=self.pause_audio,
            font=("Inter", 8), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=8, pady=3, cursor="hand2"
        )
        self.btn_pause_main.pack(side="left", padx=2, pady=2)

        self.btn_stop_main = tk.Button(
            trans_bar, text="⏹ STOP", command=self.stop_playback,
            font=("Inter", 8), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=8, pady=3, cursor="hand2"
        )
        self.btn_stop_main.pack(side="left", padx=2, pady=2)

        self.btn_ff = tk.Button(
            trans_bar, text="⏩ +5s", command=self.forward_step,
            font=("Inter", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=8, pady=3, cursor="hand2"
        )
        self.btn_ff.pack(side="left", padx=2, pady=2)

        # Customizable Jump Interval Selector Menubutton
        self.mb_step = tk.Menubutton(
            trans_bar, text="⏱ 5s ▾",
            font=("Consolas", 8, "bold"), bg="#151d2a", activebackground="#1e293b",
            fg=Theme.COLOR_CYAN, activeforeground="#ffffff",
            relief="flat", bd=0, padx=6, pady=3, cursor="hand2"
        )
        self.mb_step.pack(side="left", padx=(2, 6), pady=2)

        self.menu_step = tk.Menu(
            self.mb_step, tearoff=0, bg="#111827", fg="#f8fafc",
            activebackground=Theme.COLOR_BLUE, activeforeground="#ffffff",
            font=("Inter", 8), bd=1, relief="ridge"
        )
        self.mb_step["menu"] = self.menu_step

        for label, val in [
            ("⚡ 1 Second (Fine scrub)", 1.0),
            ("⚡ 2 Seconds", 2.0),
            ("⚡ 3 Seconds", 3.0),
            ("⚡ 5 Seconds (Default)", 5.0),
            ("⚡ 10 Seconds (Standard)", 10.0),
            ("⚡ 15 Seconds", 15.0),
            ("⚡ 30 Seconds", 30.0),
            ("⚡ 60 Seconds (1 Minute)", 60.0),
        ]:
            self.menu_step.add_command(
                label=label,
                command=lambda v=val: self.set_seek_step(v)
            )

        self.btn_loop_main = tk.Button(
            trans_bar, text="🔁 LOOP", command=self.toggle_loop,
            font=("Inter", 8), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=8, pady=3, cursor="hand2"
        )
        self.btn_loop_main.pack(side="left", padx=(2, 8), pady=2)

        # Segmented Speed Control Strip
        speed_frame = tk.Frame(trans_bar, bg="#0f172a", relief="flat", bd=1)
        speed_frame.pack(side="left", padx=(4, 4), pady=2)
        
        tk.Label(speed_frame, text=" SPD ", font=("Consolas", 8, "bold"), fg=Theme.TEXT_MUTED, bg="#0f172a").pack(side="left")
        self.speed_btns = {}
        for spd in [0.5, 1.0, 1.25, 1.5, 2.0]:
            btn = tk.Button(
                speed_frame, text=f"{spd}x", command=lambda s=spd: self.set_speed(s),
                font=("Consolas", 8, "bold"), bg="#1e293b", fg=Theme.TEXT_MUTED,
                relief="flat", bd=0, padx=5, pady=2, cursor="hand2"
            )
            btn.pack(side="left", padx=1)
            self.speed_btns[spd] = btn
        self.speed_btns[1.0].config(bg=Theme.COLOR_BLUE, fg="#ffffff")

        # Volume slider with Mute button
        self.btn_mute = tk.Button(
            trans_bar, text="🔊", command=self.toggle_mute,
            font=("Inter", 9), bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN,
            relief="flat", bd=0, padx=4, cursor="hand2"
        )
        self.btn_mute.pack(side="right", padx=(2, 6))

        self.lbl_vol_val = tk.Label(trans_bar, text="100%", font=Theme.FONT_MONO_BOLD, fg=Theme.COLOR_CYAN, bg=Theme.BG_PANEL, width=4)
        self.lbl_vol_val.pack(side="right")

        self.slider_vol = tk.Scale(
            trans_bar, from_=0, to=100, orient="horizontal", command=self._on_vol_change,
            bg=Theme.BG_PANEL, fg=Theme.TEXT_MAIN, highlightthickness=0, length=75, showvalue=0
        )
        self.slider_vol.set(100)
        self.slider_vol.pack(side="right", padx=2)

        tk.Label(trans_bar, text="VOL:", font=Theme.FONT_LABEL, fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL).pack(side="right", padx=(6, 2))

        # ---------------------------------------------------------------------
        # STUDIO DECK RIBBON (4 Clean Dedicated Workspaces)
        # ---------------------------------------------------------------------
        self.deck_ribbon = tk.Frame(self.workbench, bg=Theme.BG_HEADER, height=34, relief="flat", bd=0)
        self.deck_ribbon.pack(side="top", fill="x", pady=(0, 4))

        tk.Label(
            self.deck_ribbon, text="⚡ WORKSPACE:",
            font=("Inter", 8, "bold"), fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER
        ).pack(side="left", padx=(8, 8))

        self.btn_ws_timeline = tk.Button(
            self.deck_ribbon, text="🌐 Timeline [1]",
            command=lambda: self.switch_workspace("timeline"),
            font=("Inter", 8, "bold"), bg="#0284c7", activebackground="#0ea5e9",
            fg="#ffffff", relief="flat", bd=0, padx=12, pady=4, cursor="hand2"
        )
        self.btn_ws_timeline.pack(side="left", padx=3, pady=3)

        self.btn_ws_trans = tk.Button(
            self.deck_ribbon, text="🗣️ Translator [2]",
            command=lambda: self.switch_workspace("translator"),
            font=("Inter", 8, "bold"), bg="#111827", activebackground="#1f2937",
            fg="#94a3b8", relief="flat", bd=0, padx=12, pady=4, cursor="hand2"
        )
        self.btn_ws_trans.pack(side="left", padx=3, pady=3)

        self.btn_ws_tele = tk.Button(
            self.deck_ribbon, text="📊 Telemetry [3]",
            command=lambda: self.switch_workspace("telemetry"),
            font=("Inter", 8, "bold"), bg="#111827", activebackground="#1f2937",
            fg="#94a3b8", relief="flat", bd=0, padx=12, pady=4, cursor="hand2"
        )
        self.btn_ws_tele.pack(side="left", padx=3, pady=3)

        self.btn_ws_langs = tk.Button(
            self.deck_ribbon, text="🌍 158 Languages [4]",
            command=lambda: self.switch_workspace("languages"),
            font=("Inter", 8, "bold"), bg="#111827", activebackground="#1f2937",
            fg="#94a3b8", relief="flat", bd=0, padx=12, pady=4, cursor="hand2"
        )
        self.btn_ws_langs.pack(side="left", padx=3, pady=3)

        self.btn_stage_toggle = tk.Button(
            self.deck_ribbon, text="⛶ Zen Focus",
            command=self.toggle_stage_expand,
            font=("Inter", 8, "bold"), bg="#1e293b", activebackground="#334155",
            fg=Theme.TEXT_MAIN, relief="flat", bd=0, padx=10, pady=4, cursor="hand2"
        )
        self.btn_stage_toggle.pack(side="right", padx=(2, 8), pady=3)

        # ---------------------------------------------------------------------
        # DEDICATED WORKSPACE CONTAINERS (Spacious, Breathable, Full-Height)
        # ---------------------------------------------------------------------
        self.deck_container = tk.Frame(self.workbench, bg=Theme.BG_ROOT)
        self.deck_container.pack(side="top", fill="both", expand=True)

        # Workspace 1: Multilingual Timeline & Speech Segments
        self.ws_timeline = tk.Frame(self.deck_container, bg=Theme.BG_ROOT)
        self.lang_rack = LanguageRackComponent(self.ws_timeline, translation_callback=self._on_translate_segment_request)
        self.lang_rack.pack(fill="both", expand=True)

        # Workspace 2: Speech Translation Engine (All 158 Languages)
        self.ws_translator = tk.Frame(self.deck_container, bg=Theme.BG_ROOT)
        self.translation_panel = TranslationPanel(self.ws_translator, root_window=self.root)
        self.translation_panel.pack(fill="both", expand=True)

        # Workspace 3: Acoustic Telemetry & High-Res Spectrogram
        self.ws_telemetry = tk.Frame(self.deck_container, bg=Theme.BG_ROOT)
        self.tele_paned = tk.PanedWindow(self.ws_telemetry, orient="horizontal", bg=Theme.BG_ROOT, sashwidth=6, sashrelief="ridge", opaqueresize=True)
        self.tele_paned.pack(fill="both", expand=True)
        self.telemetry_rack = TelemetryRackComponent(self.tele_paned)
        self.spectral_lab = SpectralLabComponent(self.tele_paned)
        self.tele_paned.add(self.telemetry_rack, minsize=320)
        self.tele_paned.add(self.spectral_lab, minsize=420)

        # Workspace 4: 158 World Languages Intelligence Directory & Search
        self.ws_languages = tk.Frame(self.deck_container, bg=Theme.BG_ROOT)
        self.languages_console = EmbeddedLanguagesConsole(self.ws_languages)
        self.languages_console.pack(fill="both", expand=True)

        # Default Workspace: Timeline
        self.current_workspace = "timeline"
        self.ws_timeline.pack(fill="both", expand=True)

    def switch_workspace(self, mode: str):
        """Switches the active studio workspace cleanly with 100% full height and width."""
        self.current_workspace = mode
        
        # Hide all workspace views
        for ws in [self.ws_timeline, self.ws_translator, self.ws_telemetry, self.ws_languages]:
            ws.pack_forget()

        # Update button highlights
        btn_map = {
            "timeline": self.btn_ws_timeline,
            "translator": self.btn_ws_trans,
            "telemetry": self.btn_ws_tele,
            "languages": self.btn_ws_langs
        }
        for k, btn in btn_map.items():
            if k == mode:
                btn.config(bg="#0284c7", fg="#ffffff", relief="flat")
            else:
                btn.config(bg="#111827", fg="#94a3b8", relief="flat")

        # Show selected workspace
        if mode == "timeline":
            self.ws_timeline.pack(fill="both", expand=True)
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("Studio Workspace: 🌐 Multilingual Timeline & Speech Segments [1]")
        elif mode == "translator":
            self.ws_translator.pack(fill="both", expand=True)
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("Studio Workspace: 🗣️ Real-Time Speech Translator [2]")
        elif mode == "telemetry":
            self.ws_telemetry.pack(fill="both", expand=True)
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("Studio Workspace: 📊 Voice Telemetry Matrix & Spectral Lab [3]")
        elif mode == "languages":
            self.ws_languages.pack(fill="both", expand=True)
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("Studio Workspace: 🌍 158 World Languages Intelligence Directory [4]")

    def set_waveform_height(self, new_h: int):
        """Sets the vertical pixel height of the master oscilloscope (Big View)."""
        if getattr(self, "is_waveform_maximized", False):
            self._restore_from_maximized()
        self.waveform_height = max(110, min(800, int(new_h)))
        if hasattr(self, "wf_assembly"):
            self.wf_assembly.config(height=self.waveform_height)
            self.wf_assembly.pack_propagate(False)
        if hasattr(self, "mb_wf_height"):
            self.mb_wf_height.config(text=f"⬍ {self.waveform_height}px ▾")
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.redraw()
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Waveform vertical size set to {self.waveform_height}px (Big View)")

    def _increase_wf_height(self):
        """Steps up the waveform vertical size."""
        steps = [130, 168, 250, 360, 500, 650]
        curr = getattr(self, "waveform_height", 168)
        for s in steps:
            if s > curr + 10:
                self.set_waveform_height(s)
                return
        self.set_waveform_height(curr + 80)

    def _decrease_wf_height(self):
        """Steps down the waveform vertical size."""
        steps = [650, 500, 360, 250, 168, 130]
        curr = getattr(self, "waveform_height", 168)
        for s in steps:
            if s < curr - 10:
                self.set_waveform_height(s)
                return
        self.set_waveform_height(max(110, curr - 60))

    def _set_amp_scale(self, scale: float):
        """Sets vertical amplitude zoom multiplier on waveform peaks."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.set_amp_scale(scale)
        if hasattr(self, "mb_amp"):
            self.mb_amp.config(text=f"dB {scale}x ▾")
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Waveform amplitude vertical scaling set to {scale}x")

    def toggle_waveform_maximize(self):
        """Maximizes the waveform oscilloscope to fill the full window, or restores standard view."""
        if not getattr(self, "is_waveform_maximized", False):
            # 1. Maximize Waveform
            self.is_waveform_maximized = True
            self._prev_wf_height = getattr(self, "waveform_height", 168)
            # Hide bottom decks to grant 100% space to waveform
            if hasattr(self, "deck_ribbon"):
                self.deck_ribbon.pack_forget()
            if hasattr(self, "deck_container"):
                self.deck_container.pack_forget()
            # Expand stage & assembly to fill entire window
            if hasattr(self, "stage_frame"):
                self.stage_frame.pack_configure(side="top", fill="both", expand=True)
            if hasattr(self, "wf_assembly"):
                self.wf_assembly.pack_configure(side="top", fill="both", expand=True)
                self.wf_assembly.pack_propagate(True)
            if hasattr(self, "btn_wf_maximize"):
                self.btn_wf_maximize.config(
                    text="🗗 Restore Waveform", bg="#0284c7", activebackground="#0369a1", fg="#ffffff"
                )
            if hasattr(self, "mb_wf_height"):
                self.mb_wf_height.config(text="⬍ Full Max ▾")
            if hasattr(self, "oscilloscope"):
                self.oscilloscope.redraw()
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("⛶ Master Waveform Maximized to Full Screen Studio View. Click 'Restore Waveform' or press F11 to return.")
        else:
            self._restore_from_maximized()

    def _restore_from_maximized(self):
        """Restores normal workbench layout from maximized waveform."""
        if getattr(self, "is_waveform_maximized", False):
            self.is_waveform_maximized = False
            # Restore stage frame and repack deck ribbon & deck container
            if hasattr(self, "stage_frame"):
                self.stage_frame.pack_configure(side="top", fill="x", pady=(0, 4))
            if hasattr(self, "deck_ribbon"):
                self.deck_ribbon.pack(side="top", fill="x", pady=(0, 2))
            if hasattr(self, "deck_container"):
                self.deck_container.pack(side="top", fill="both", expand=True)
            # Restore wf_assembly height
            target_h = getattr(self, "_prev_wf_height", 168)
            self.waveform_height = target_h
            if hasattr(self, "wf_assembly"):
                self.wf_assembly.pack_configure(side="top", fill="x", padx=4, pady=2)
                self.wf_assembly.config(height=target_h)
                self.wf_assembly.pack_propagate(False)
            if hasattr(self, "btn_wf_maximize"):
                self.btn_wf_maximize.config(
                    text="⛶ Maximize Waveform", bg="#1e293b", activebackground=Theme.COLOR_BLUE, fg="#38bdf8"
                )
            if hasattr(self, "mb_wf_height"):
                self.mb_wf_height.config(text=f"⬍ {target_h}px ▾")
            if hasattr(self, "oscilloscope"):
                self.oscilloscope.redraw()
            if hasattr(self, "status_bar"):
                self.status_bar.set_status("Standard Studio Layout restored.")

    # Retain alias for menu accelerators & legacy buttons
    toggle_stage_expand = toggle_waveform_maximize

    def toggle_oscilloscope_panel(self):
        self.toggle_stage_expand()

    def toggle_lang_rack_panel(self):
        self.switch_workspace("timeline")

    def toggle_telemetry_panel(self):
        self.switch_workspace("telemetry")

    def toggle_translation_panel(self):
        self.switch_workspace("translator")

    def reset_default_layout(self):
        if hasattr(self, "stage_frame") and not self.stage_frame.winfo_ismapped():
            self.toggle_stage_expand()
        self.switch_workspace("timeline")

    def layout_focus_mode(self):
        self.switch_workspace("timeline")

    def layout_translation_mode(self):
        self.switch_workspace("translator")

    def _on_translate_segment_request(self, text: str, lang_code: str, lang_name: str):
        """Dispatches timeline segment translation request and transitions to translator deck."""
        if hasattr(self, "translation_panel") and self.translation_panel:
            self.translation_panel.translate_segment(text, lang_code, lang_name, auto_trigger=True)
            if hasattr(self, "status_bar") and self.status_bar:
                self.status_bar.set_status(f"Translating {lang_name} timeline segment...")
        self.switch_workspace("translator")

    # =========================================================================
    # 4. MULTI-PANE STATUS BAR
    # =========================================================================
    def _build_status_bar(self):
        self.status_bar = StatusBarComponent(self.root)
        self.status_bar.pack(side="bottom", fill="x")

    def set_seek_step(self, val: float):
        """Allows user to customize the audio forward/rewind jump interval."""
        self.seek_step_sec = float(val)
        tag = f"{int(val)}s" if val.is_integer() else f"{val}s"
        if hasattr(self, "btn_rw"):
            self.btn_rw.config(text=f"⏪ -{tag}")
        if hasattr(self, "btn_ff"):
            self.btn_ff.config(text=f"⏩ +{tag}")
        if hasattr(self, "mb_step"):
            self.mb_step.config(text=f"⏱ {tag} ▾")
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Navigation jump step set to: ±{tag} (Hotkeys: ← / →)")

    def rewind_step(self, delta: float = None):
        """Rewinds audio position by user-selected step interval."""
        step = delta if delta is not None else getattr(self, "seek_step_sec", 5.0)
        new_time = self.audio_engine.step_backward(step)
        self.oscilloscope.update_playhead(new_time)
        self.toolbar.update_timecode(new_time)
        tag = f"{int(step)}s" if step.is_integer() else f"{step}s"
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Rewind {tag} • Position: {new_time:.1f}s")

    def forward_step(self, delta: float = None):
        """Forwards audio position by user-selected step interval."""
        step = delta if delta is not None else getattr(self, "seek_step_sec", 5.0)
        new_time = self.audio_engine.step_forward(step)
        self.oscilloscope.update_playhead(new_time)
        self.toolbar.update_timecode(new_time)
        tag = f"{int(step)}s" if step.is_integer() else f"{step}s"
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Forward {tag} • Position: {new_time:.1f}s")

    def rewind_5s(self):
        self.rewind_step()

    def forward_5s(self):
        self.forward_step()

    def _on_speaker_change(self, dev_id):
        """Switches audio playback speaker/headphone output in real time."""
        self.audio_engine.set_output_device(dev_id)
        dev_name = "Auto: System Default" if dev_id is None else f"Device #{dev_id}"
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Speaker output updated: {dev_name}")

    def _on_mic_change(self, dev_id):
        """Switches microphone input recording device."""
        self.audio_engine.set_input_device(dev_id)
        dev_name = "Auto: System Default" if dev_id is None else f"Device #{dev_id}"
        if hasattr(self, "status_bar"):
            self.status_bar.set_status(f"Microphone input updated: {dev_name}")

    def _on_zoom_in(self):
        """Zoom into master oscilloscope waveform."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.zoom_in()

    def _on_zoom_out(self):
        """Zoom out of master oscilloscope waveform."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.zoom_out()

    def _set_zoom_level(self, level: float):
        """Sets an exact zoom magnification level."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.set_zoom(level)

    def _on_oscilloscope_zoom(self, zoom_level: float):
        """Callback from oscilloscope when zoom level changes via wheel, drag, or button."""
        pct = int(round(zoom_level * 100))
        if hasattr(self, "mb_zoom"):
            self.mb_zoom.config(text=f"🔍 {pct}% ▾")

    def _on_shift_left(self):
        """Shifts visible zoomed waveform to the left."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.shift_left(0.25)

    def _on_shift_right(self):
        """Shifts visible zoomed waveform to the right."""
        if hasattr(self, "oscilloscope"):
            self.oscilloscope.shift_right(0.25)

    def _toggle_hand_tool(self):
        """Toggles between pointer scrub tool and hand waveform shift tool."""
        if not hasattr(self, "oscilloscope"):
            return
        new_mode = self.oscilloscope.toggle_tool_mode()
        if hasattr(self, "btn_hand_tool"):
            if new_mode == "hand":
                self.btn_hand_tool.config(
                    text="✋ Moving ON", bg=Theme.COLOR_CYAN, fg="#0b0f19",
                    activebackground="#38bdf8", activeforeground="#0b0f19"
                )
                if hasattr(self, "status_bar"):
                    self.status_bar.set_status("✋ Waveform Move/Shift Tool Active: Left-click and drag waveform to pan")
            else:
                self.btn_hand_tool.config(
                    text="✋ Move", bg="#1e293b", fg="#94a3b8",
                    activebackground="#334155", activeforeground="#ffffff"
                )
                if hasattr(self, "status_bar"):
                    self.status_bar.set_status("🎯 Pointer Scrub Tool Active: Left-click jumps playhead / scrubs audio")

    def _on_oscilloscope_shift(self, offset_sec: float):
        """Callback from oscilloscope when visible window shifts."""
        if hasattr(self, "status_bar") and hasattr(self, "oscilloscope"):
            vis = self.oscilloscope.duration / max(0.001, self.oscilloscope.zoom_level)
            self.status_bar.set_status(f"Waveform View: {offset_sec:.2f}s - {offset_sec + vis:.2f}s ({self.oscilloscope.zoom_level:.1f}x)")

    def _safe_arrow_nav(self, direction: str, delta: float = None, event=None):
        if event and event.widget:
            try:
                w_class = event.widget.winfo_class()
                if w_class in ("Entry", "Text", "TEntry", "ScrolledText"):
                    return
            except Exception:
                pass
        step = delta if delta is not None else getattr(self, "seek_step_sec", 5.0)
        if direction == "left":
            self.rewind_step(step)
        elif direction == "right":
            self.forward_step(step)

    def _safe_key_workspace(self, mode: str, event=None):
        """Switches workspace via 1, 2, 3, 4 without interrupting text entry in input fields."""
        if event and event.widget:
            try:
                w_class = event.widget.winfo_class()
                if w_class in ("Entry", "Text", "TEntry", "ScrolledText"):
                    return
            except Exception:
                pass
        self.switch_workspace(mode)

    def _setup_shortcuts(self):
        self.root.bind("<space>", lambda e: self.toggle_playback())
        self.root.bind("<Left>", lambda e: self._safe_arrow_nav("left", None, e))
        self.root.bind("<Right>", lambda e: self._safe_arrow_nav("right", None, e))
        self.root.bind("<Shift-Left>", lambda e: self._safe_arrow_nav("left", 1.0, e))
        self.root.bind("<Shift-Right>", lambda e: self._safe_arrow_nav("right", 1.0, e))
        self.root.bind("<Control-o>", lambda e: self.open_audio_file())
        self.root.bind("<Control-O>", lambda e: self.open_audio_file())
        self.root.bind("<Control-p>", lambda e: self.export_report())
        self.root.bind("<Control-P>", lambda e: self.export_report())
        self.root.bind("<Control-l>", lambda e: self.switch_workspace("languages"))
        self.root.bind("<Control-L>", lambda e: self.switch_workspace("languages"))
        self.root.bind("<Key-1>", lambda e: self._safe_key_workspace("timeline", e))
        self.root.bind("<Key-2>", lambda e: self._safe_key_workspace("translator", e))
        self.root.bind("<Key-3>", lambda e: self._safe_key_workspace("telemetry", e))
        self.root.bind("<Key-4>", lambda e: self._safe_key_workspace("languages", e))
        self.root.bind("<Control-Key-1>", lambda e: self.switch_workspace("timeline"))
        self.root.bind("<Control-Key-2>", lambda e: self.switch_workspace("translator"))
        self.root.bind("<Control-Key-3>", lambda e: self.switch_workspace("telemetry"))
        self.root.bind("<Control-Key-4>", lambda e: self.switch_workspace("languages"))
        self.root.bind("<F11>", lambda e: self.toggle_stage_expand())
        self.root.bind("<F1>", lambda e: self.open_help_tab(0))
        self.root.bind("<F5>", lambda e: self.run_analysis())
        self.root.bind("<Escape>", lambda e: self.stop_playback())
        self.root.bind("<Home>", lambda e: self.seek_home())

    def _setup_dnd(self):
        """Initializes native OS Drag & Drop for audio files onto window and oscilloscope."""
        try:
            self.root.update_idletasks()
            enable_drag_and_drop(self.root, self._on_files_dropped)
            if hasattr(self, "stage_frame"):
                enable_drag_and_drop(self.stage_frame, self._on_files_dropped)
            if hasattr(self, "oscilloscope"):
                enable_drag_and_drop(self.oscilloscope, self._on_files_dropped)
                if hasattr(self.oscilloscope, "canvas"):
                    enable_drag_and_drop(self.oscilloscope.canvas, self._on_files_dropped)
        except Exception as e:
            print(f"[DND INIT NOTE] {e}")

    def _on_files_dropped(self, file_paths):
        """Processes audio files dropped from Windows Explorer / Desktop."""
        if not file_paths:
            return
        audio_extensions = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac", ".wma", ".aiff", ".webm"}
        audio_file = None
        for path in file_paths:
            ext = os.path.splitext(path)[1].lower()
            if ext in audio_extensions:
                audio_file = path
                break

        if audio_file and os.path.exists(audio_file):
            self.load_file(audio_file)
            if hasattr(self, "status_bar"):
                self.status_bar.set_status(f"📂 Audio File Loaded via Drag & Drop: {os.path.basename(audio_file)}")
        else:
            first_name = os.path.basename(file_paths[0])
            messagebox.showwarning(
                "Unsupported File Format",
                f"File '{first_name}' is not a recognized audio file.\n\nPlease drag and drop an audio file (.wav, .mp3, .m4a, .flac, .ogg, .aac, .webm)."
            )

    def open_help_tab(self, tab_index=0):
        from app.dialogs.help_dialog import show_help_dialog
        show_help_dialog(self.root, default_tab=tab_index)

    def seek_home(self):
        self.audio_engine.seek(0.0)
        self.oscilloscope.update_playhead(0.0)
        self.toolbar.update_timecode(0.0)

    # =========================================================================
    # AUDIO ACTIONS & PIPELINE
    # =========================================================================
    def open_audio_file(self):
        path = filedialog.askopenfilename(
            title="Open Voice Audio File",
            filetypes=[("Audio Files", "*.wav *.mp3 *.m4a *.flac *.ogg *.aac *.webm"), ("WAV Audio", "*.wav"), ("All Files", "*.*")]
        )
        if path:
            self.load_file(path)

    def load_sample(self, sample_filename: str):
        sample_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples", sample_filename)
        if os.path.exists(sample_path):
            self.load_file(sample_path)
        else:
            messagebox.showerror("Sample Not Found", f"Sample file not found at: {sample_path}")

    def reset_audio_state(self, clear_filename: bool = False):
        """Thoroughly purges all previous audio metrics, analysis, spectral cache, and timeline cards."""
        self.latest_metrics = None
        self.latest_analysis = None
        if clear_filename:
            self.current_filename = "No file loaded"
            self.lbl_rack_specs.config(text="44,100 Hz • 16-BIT • MONO")
            self.lbl_loaded_name.config(text="No voice file loaded. Open audio or record.")
            self.oscilloscope.set_audio(np.array([]), 0.0)
            self.status_bar.set_format("44,100 Hz | 16-Bit | MONO")

        self.lang_rack.reset()
        self.telemetry_rack.reset()
        self.spectral_lab.clear()
        self.translation_panel.set_loading_state()

    def load_file(self, filepath: str):
        try:
            self.audio_engine.stop_playback()
            self.reset_audio_state(clear_filename=False)
            self.status_bar.set_status(f"Loading {os.path.basename(filepath)}...")
            self.current_filename = os.path.basename(filepath)

            # Universal multi-format loader (MP3, M4A, AAC, WAV, FLAC, OGG, WMA, AIFF, WebM, etc.)
            audio, sr = VoiceAnalyzer.parse_audio(filepath)

            # Ensure mono audio for analysis and playback
            if audio.ndim > 1:
                mono_audio = np.mean(audio, axis=1).astype(np.float32)
                ch_text = f"{audio.shape[1]}-CH (STEREO)"
            else:
                mono_audio = audio.astype(np.float32)
                ch_text = "MONO"

            self.audio_engine.set_audio_data(mono_audio, sr)

            dur = self.audio_engine.duration
            ext = os.path.splitext(self.current_filename)[1].replace(".", "").upper() or "AUDIO"
            self.lbl_rack_specs.config(text=f"{ext} • {sr:,} Hz • {ch_text} • {dur:.1f}s")
            disp_name = self.current_filename if len(self.current_filename) <= 32 else (self.current_filename[:29] + "...")
            self.lbl_loaded_name.config(text=f"{disp_name} ({dur:.1f}s)")
            self.status_bar.set_format(f"{sr:,} Hz | 16-Bit | {ch_text}")

            # Update waveform
            self.oscilloscope.set_audio(mono_audio, dur)

            # Run Full Analysis
            self.run_analysis()

        except Exception as e:
            messagebox.showerror("Error Loading Audio", f"Could not load audio file:\n{str(e)}")
            self.status_bar.set_status("Error loading audio file.")

    def run_analysis(self):
        if self.audio_engine.audio_raw is None or len(self.audio_engine.audio_raw) == 0:
            messagebox.showinfo("No Audio", "Please open or record an audio file first.")
            return

        # Wipe previous metrics and analysis immediately before running new scan
        self.latest_metrics = None
        self.latest_analysis = None

        # 1. Immediately enter live scanning state and clear old results
        disp_name = getattr(self, "current_filename", "Audio File")
        self.lang_rack.set_loading_state(f"Scanning {disp_name} across 150+ languages...")
        self.telemetry_rack.set_loading_state()
        self.translation_panel.set_loading_state()
        self.spectral_lab.set_data(self.audio_engine.audio_raw, self.audio_engine.duration, {})
        self.status_bar.set_status("Analyzing voice acoustics & identifying spoken language...")
        self.root.update_idletasks()

        def _worker():
            try:
                # Step 1: Acoustic metrics
                self.root.after(0, lambda: self.status_bar.set_status("Step 1/3: Profiling acoustic biometrics, pitch & formants..."))
                metrics = VoiceAnalyzer.analyze_audio(self.audio_engine.audio_raw, self.audio_engine.sr)
                self.latest_metrics = metrics
                self.root.after(0, lambda: self.telemetry_rack.update_metrics(metrics))

                # Step 2: Speech-to-text and multilingual identification
                self.root.after(0, lambda: self.status_bar.set_status("Step 2/3: Transcribing speech & matching multilingual models..."))
                lang_res = self.detector.identify_language(
                    b'', metrics, audio_raw=self.audio_engine.audio_raw, sr_rate=self.audio_engine.sr
                )
                self.latest_analysis = lang_res

                # Step 3: Render final results
                self.root.after(0, lambda: self.status_bar.set_status("Step 3/3: Finalizing linguistic probabilities & report..."))
                self.root.after(0, self._render_results)
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.root.after(0, lambda: self.status_bar.set_status(f"Analysis error: {str(e)}"))

        threading.Thread(target=_worker, daemon=True).start()

    def _render_results(self):
        if not self.latest_metrics or not self.latest_analysis:
            return

        # Update language rack
        self.lang_rack.update_results(self.latest_analysis)

        # Update telemetry rack
        self.telemetry_rack.update_metrics(self.latest_metrics)

        # Update spectral lab
        self.spectral_lab.set_data(self.audio_engine.audio_raw, self.audio_engine.duration, self.latest_metrics)

        primary = self.latest_analysis.get("primary", {})
        transcript = self.latest_analysis.get("transcript", "")

        # Handle empty / silent / no-voice audio
        if self.latest_analysis.get("is_empty") or primary.get("code") in ["none", "empty"] or not self.latest_analysis.get("speech_detected", True):
            self.status_bar.set_status("Analysis complete: No vocal speech detected in audio (Empty / Silent).")
            self.translation_panel.set_source("none", "No Voice", "[ No speech detected in audio. ]")
            return

        if self.latest_analysis.get("needs_internet"):
            self.status_bar.set_status("⚠️ Offline Mode: Internet connection required for AnyToSpeech Cloud Neural LID.")
            self.translation_panel.set_source("offline", "Internet Required", "[ Connect to the internet for speech translation & neural LID. ]")
            messagebox.showwarning(
                "Internet Connection Required",
                "LangVoi Voice Studio Pro uses the AnyToSpeech Neural Whisper cloud engine for 99% accuracy across 150+ languages.\n\n"
                "No active internet connection was detected on this PC.\n\n"
                "Please connect to the internet to run speech language identification, or use the Offline Edition with bundled local neural models."
            )
            return

        # Update translation panel with detected source language and clean spoken transcript
        clean_transcript = self.latest_analysis.get("plain_transcript") or transcript
        if self.latest_analysis.get("is_multilingual"):
            src_code = "auto"
            src_name = f"Multilingual ({primary.get('name', 'Auto')})"
        else:
            src_code = primary.get("code", "auto")
            src_name = primary.get("name", "Unknown")

        self.translation_panel.set_source(
            src_code,
            src_name,
            clean_transcript
        )

        engine_mode = " [Offline Local Whisper]" if self.latest_analysis.get("is_offline") else " [Cloud Neural LID]"
        self.status_bar.set_status(f"Analysis complete. Detected Language: {primary.get('name')} ({primary.get('probability_pct')}% confidence){engine_mode}.")

        # Auto review visit prompt after user uses the software
        try:
            review_manager.record_usage_and_check(self.root)
        except Exception:
            pass

    # =========================================================================
    # TRANSPORT & PLAYBACK
    # =========================================================================
    def toggle_playback(self):
        if self.audio_engine.is_playing:
            self.pause_audio()
        else:
            self.play_audio()

    def play_audio(self):
        if self.audio_engine.audio_raw is None or len(self.audio_engine.audio_raw) == 0:
            return
        self.audio_engine.play(on_ended_callback=self._on_playback_ended)
        self.btn_play_main.config(bg="#15803d", fg="#ffffff", text="▶ PLAYING")
        self.btn_pause_main.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text="⏸ PAUSE")
        self.toolbar.set_play_state(True, False)
        self.status_bar.set_status("Playing audio...")

    def pause_audio(self):
        self.audio_engine.pause()
        self.btn_play_main.config(bg=Theme.COLOR_BLUE, fg="#ffffff", text="▶ PLAY")
        self.btn_pause_main.config(bg=Theme.COLOR_AMBER, fg="#ffffff", text="⏸ PAUSED")
        self.toolbar.set_play_state(False, True)
        self.status_bar.set_status("Playback paused.")

    def stop_playback(self):
        self.audio_engine.stop_playback()
        self.btn_play_main.config(bg=Theme.COLOR_BLUE, fg="#ffffff", text="▶ PLAY")
        self.btn_pause_main.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text="⏸ PAUSE")
        self.toolbar.set_play_state(False, False)
        self.oscilloscope.set_playhead_time(0.0)
        self.toolbar.update_timecode(0.0)
        self.vu_meters.update_peaks(0.0, 0.0)
        self.status_bar.set_status("Playback stopped.")

    def toggle_loop(self):
        self.audio_engine.is_looping = not self.audio_engine.is_looping
        self.toolbar.set_loop_state(self.audio_engine.is_looping)
        if self.audio_engine.is_looping:
            self.btn_loop_main.config(bg=Theme.COLOR_BLUE, fg="#ffffff", text="🔁 LOOP ON")
        else:
            self.btn_loop_main.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text="🔁 LOOP")

    def toggle_mute(self):
        self.audio_engine.is_muted = not self.audio_engine.is_muted
        if self.audio_engine.is_muted:
            self.btn_mute.config(text="🔇", fg=Theme.COLOR_RED)
        else:
            self.btn_mute.config(text="🔊", fg=Theme.TEXT_MAIN)

    def set_speed(self, speed: float):
        self.audio_engine.set_speed(speed)
        for s, btn in self.speed_btns.items():
            if s == speed:
                btn.config(bg=Theme.COLOR_BLUE, fg="#ffffff")
            else:
                btn.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN)

    def _on_vol_change(self, val):
        vol = float(val) / 100.0
        self.audio_engine.set_volume(vol)
        self.lbl_vol_val.config(text=f"{int(val)}%")
        if vol > 0 and self.audio_engine.is_muted:
            self.audio_engine.is_muted = False
            self.btn_mute.config(text="🔊", fg=Theme.TEXT_MAIN)

    def _on_user_seek(self, seconds: float, start_play: bool = False):
        """Called when user clicks or scrubs on the waveform visualizer."""
        self.audio_engine.seek(seconds, start_play=start_play)
        self.toolbar.update_timecode(seconds)
        if start_play:
            self.btn_play_main.config(bg="#15803d", fg="#ffffff", text="▶ PLAYING")
            self.btn_pause_main.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text="⏸ PAUSE")
            self.toolbar.set_play_state(True, False)

    def _on_playback_ended(self):
        """Called by audio engine worker when stream reaches the end."""
        def _reset_gui():
            self.btn_play_main.config(bg=Theme.COLOR_BLUE, fg="#ffffff", text="▶ PLAY")
            self.btn_pause_main.config(bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, text="⏸ PAUSE")
            self.toolbar.set_play_state(False, False)
            self.oscilloscope.set_playhead_time(0.0)
            self.toolbar.update_timecode(0.0)
            self.vu_meters.update_peaks(0.0, 0.0)
            self.status_bar.set_status("Playback ended.")
        self.root.after(0, _reset_gui)

    # =========================================================================
    # RECORDING
    # =========================================================================
    def toggle_recording(self):
        if self.audio_engine.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        self.reset_audio_state(clear_filename=True)
        dev_id = self.recorder_panel.get_selected_device_id()
        self.recorder_panel.set_recording_state(True)
        self._rec_wave_idx = 0
        self.oscilloscope.begin_recording()
        self.status_bar.set_status("Microphone recording active... speak into your microphone.")
        self.audio_engine.start_recording(device_id=dev_id)

    def stop_recording(self):
        self.recorder_panel.set_recording_state(False)
        self.vu_meters.update_peaks(0.0, 0.0)
        self.oscilloscope.end_recording()
        audio, sr = self.audio_engine.stop_recording()
        if audio is not None and len(audio) > 0:
            peak = float(np.max(np.abs(audio)))
            if peak < 0.0001:
                messagebox.showwarning(
                    "Silent Audio Detected",
                    "The recording captured near-zero audio level (silence).\n\n"
                    "Tip: If using 'Iriun Webcam', ensure your mobile device is connected and transmitting, or select your physical 'Microphone Array (Realtek Audio)'."
                )
            self.current_filename = f"Live_Record_{int(time.time())}.wav"
            dur = self.audio_engine.duration
            self.lbl_rack_specs.config(text=f"WAV • {sr:,} Hz • MONO • {dur:.1f}s")
            self.lbl_loaded_name.config(text=f"{self.current_filename} ({dur:.1f}s)")
            self.oscilloscope.set_audio(audio, dur)
            self.run_analysis()
        else:
            self.oscilloscope.set_audio(np.array([]), 0.0)
            self.status_bar.set_status("Recording stopped (No audio captured).")
            messagebox.showwarning(
                "Recording Incomplete",
                "No audio frames were captured from the selected microphone.\n"
                "Please verify your microphone is enabled in Windows Settings."
            )

    # =========================================================================
    # DIALOG ACTIONS
    # =========================================================================
    def export_report(self):
        show_export_dialog(self.root, self.current_filename, self.latest_metrics, self.latest_analysis)

    def open_languages_directory(self):
        self.switch_workspace("languages")

    def copy_transcript(self):
        self.lang_rack._copy_transcript()

    def clear_audio(self):
        self.audio_engine.stop_playback()
        self.audio_engine.audio_raw = None
        self.audio_engine.duration = 0.0
        self.reset_audio_state(clear_filename=True)
        self.status_bar.set_status("Audio cleared.")

    # =========================================================================
    # REAL-TIME UI REFRESH LOOP (40 FPS Smooth Playhead & Peak Meters)
    # =========================================================================
    def _ui_refresh_loop(self):
        delay_ms = 120
        try:
            if self.audio_engine.is_playing:
                delay_ms = 25
                cur_sec = self.audio_engine.get_current_time()
                self.oscilloscope.set_playhead_time(cur_sec)
                self.toolbar.update_timecode(cur_sec)

                p_l, p_r = self.audio_engine.get_playback_peaks()
                self.vu_meters.update_peaks(p_l, p_r)

            elif self.audio_engine.is_recording:
                delay_ms = 25
                elapsed = time.time() - self.audio_engine.rec_start_time
                self.recorder_panel.update_timer(elapsed)
                rec_p = self.audio_engine.get_recording_peak()
                self.vu_meters.update_peaks(rec_p, rec_p * 0.94)
                new_buckets, new_idx, rec_dur = self.audio_engine.get_recording_waveform_delta(
                    getattr(self, "_rec_wave_idx", 0)
                )
                self._rec_wave_idx = new_idx
                self.oscilloscope.update_recording_waveform(
                    new_buckets, rec_dur if rec_dur > 0 else elapsed
                )
        except tk.TclError:
            return
        except Exception:
            pass

        try:
            self.root.after(delay_ms, self._ui_refresh_loop)
        except tk.TclError:
            pass

    # =========================================================================
    # OPT-IN TRANSPARENT CREATOR EXPERIENCE & TELEMETRY
    # =========================================================================
    def _init_telemetry(self):
        """Initializes session telemetry and checks for first-run consent prompt."""
        try:
            from core.telemetry import telemetry
            curr_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            edition_name = "Online Edition" if "Online" in os.path.basename(curr_dir) else "All-Round Offline Edition"
            telemetry.record_session_start(edition=edition_name)

            if not telemetry.has_prompted:
                from app.dialogs.telemetry_dialog import show_telemetry_consent_dialog
                self.root.after(600, lambda: show_telemetry_consent_dialog(self.root, force_show=False, edition=edition_name))
        except Exception:
            pass

    def _on_app_closing(self):
        """Handles clean application exit and logs session termination."""
        try:
            from core.telemetry import telemetry
            curr_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            edition_name = "Online Edition" if "Online" in os.path.basename(curr_dir) else "All-Round Offline Edition"
            telemetry.record_session_end(edition=edition_name)
        except Exception:
            pass
        try:
            self.audio_engine.cleanup()
        except Exception:
            pass
        self.root.destroy()

    def open_telemetry_settings(self):
        """Opens the transparency and telemetry consent preferences dialog."""
        try:
            from app.dialogs.telemetry_dialog import show_telemetry_consent_dialog
            curr_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            edition_name = "Online Edition" if "Online" in os.path.basename(curr_dir) else "All-Round Offline Edition"
            show_telemetry_consent_dialog(self.root, force_show=True, edition=edition_name)
        except Exception:
            pass

    def _check_microsoft_store_first_run(self):
        """Shows first-run Workspace/Output/Models & Desktop Shortcut setup only in Microsoft Store editions."""
        try:
            from core.store_setup import is_microsoft_store_edition, has_completed_store_setup
            if is_microsoft_store_edition() and not has_completed_store_setup():
                from app.dialogs.store_setup_dialog import show_store_setup_dialog
                show_store_setup_dialog(self.root, is_first_run=True)
        except Exception:
            pass

    def open_store_setup(self):
        """Opens the Microsoft Store Workspace & Desktop Shortcut setup dialog."""
        try:
            from app.dialogs.store_setup_dialog import show_store_setup_dialog
            show_store_setup_dialog(self.root, is_first_run=False)
        except Exception:
            pass
