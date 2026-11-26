"""
LID-9000 Multilingual Discriminator Instrument Rack Component.
Displays backlit LCD screen with detected language, candidate ladder,
interactive chronological multi-language timeline segment cards with direct
translation capabilities, and master spoken speech transcript.
"""

import tkinter as tk
from tkinter import ttk
from app.theme import Theme
from core.i18n import t as _t


class LanguageRackComponent(tk.Frame):
    def __init__(self, parent, translation_callback=None):
        super().__init__(parent, bg=Theme.BG_PANEL, relief="groove", bd=2)
        self.translation_callback = translation_callback
        self.current_timeline_data = []
        self._current_tab = "timeline"

        # ---------------------------------------------------------------------
        # Header
        # ---------------------------------------------------------------------
        hdr = tk.Frame(self, bg=Theme.BG_HEADER, height=22)
        hdr.pack(side="top", fill="x")
        self.lbl_rack_hdr = tk.Label(
            hdr, text=_t("lr_header", "● RACK: LID-9000 MULTILINGUAL ACOUSTIC DISCRIMINATOR"),
            font=Theme.FONT_SUBTITLE, fg=Theme.COLOR_CYAN, bg=Theme.BG_HEADER
        )
        self.lbl_rack_hdr.pack(side="left", padx=6)

        body = tk.Frame(self, bg=Theme.BG_PANEL, padx=6, pady=4)
        body.pack(fill="both", expand=True)

        # ---------------------------------------------------------------------
        # 1. Backlit LCD Matrix Screen
        # ---------------------------------------------------------------------
        self.lcd = tk.Frame(body, bg=Theme.BG_LCD, relief="sunken", bd=1, padx=8, pady=4)
        self.lcd.pack(fill="x", pady=(0, 4))

        top_row = tk.Frame(self.lcd, bg=Theme.BG_LCD)
        top_row.pack(fill="x")
        self.lbl_primary_title = tk.Label(
            top_row, text=_t("lr_primary", "> PRIMARY DETECTED LANGUAGE:"),
            font=("Consolas", 7, "bold"), fg=Theme.LCD_TEXT, bg=Theme.BG_LCD
        )
        self.lbl_primary_title.pack(side="left")
        self.lbl_badge = tk.Label(
            top_row, text=_t("lr_awaiting_badge", "AWAITING AUDIO"),
            font=("Consolas", 7, "bold"), fg="#000000", bg=Theme.LCD_TEXT, padx=3
        )
        self.lbl_badge.pack(side="right")

        mid_row = tk.Frame(self.lcd, bg=Theme.BG_LCD)
        mid_row.pack(fill="x", pady=2)
        self.lbl_flag = tk.Label(mid_row, text="🌐", font=("Segoe UI Emoji", 20), bg=Theme.BG_LCD)
        self.lbl_flag.pack(side="left", padx=(0, 8))

        txt_col = tk.Frame(mid_row, bg=Theme.BG_LCD)
        txt_col.pack(side="left", fill="both", expand=True)
        self.lbl_name = tk.Label(
            txt_col, text=_t("lr_awaiting_name", "Awaiting Voice Input"),
            font=("Inter", 12, "bold"), fg="#ffffff", bg=Theme.BG_LCD, anchor="w"
        )
        self.lbl_name.pack(fill="x")
        self.lbl_native = tk.Label(
            txt_col, text=_t("lr_awaiting_native", "Open file or record to analyze"),
            font=("Consolas", 8, "bold"), fg=Theme.LCD_TEXT, bg=Theme.BG_LCD, anchor="w"
        )
        self.lbl_native.pack(fill="x")

        self.lbl_pills = tk.Label(
            self.lcd, text=_t("lr_lcd_default", "Family: N/A • Script: N/A • Region: Worldwide"),
            font=("Consolas", 7), fg=Theme.TEXT_MUTED, bg=Theme.BG_LCD
        )
        self.lbl_pills.pack(fill="x", pady=(2, 0))

        # ---------------------------------------------------------------------
        # 2. Candidate Probabilities Ladder
        # ---------------------------------------------------------------------
        self.lbl_candidates_hdr = tk.Label(
            body, text=_t("lr_candidates", "MULTILINGUAL CANDIDATE PROBABILITIES (WORLDWIDE):"),
            font=("Inter", 7, "bold"), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL
        )
        self.lbl_candidates_hdr.pack(anchor="w", pady=(2, 1))

        self.ladder_box = tk.Frame(body, bg=Theme.BG_SUBRACK, relief="sunken", bd=1, padx=4, pady=3)
        self.ladder_box.pack(fill="x", pady=(0, 4))
        self.render_empty_candidates()

        # ---------------------------------------------------------------------
        # 3. Language Distribution Ribbon (Visual Percentage Breakdown)
        # ---------------------------------------------------------------------
        self.ribbon_wrap = tk.Frame(body, bg=Theme.BG_PANEL)
        self.ribbon_wrap.pack(fill="x", pady=(0, 3))
        self.ribbon_hdr = tk.Label(
            self.ribbon_wrap, text=_t("lr_composition", "LANGUAGE COMPOSITION ACROSS FULL AUDIO:"),
            font=("Inter", 7, "bold"), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL
        )
        self.ribbon_hdr.pack(anchor="w")
        self.ribbon_bar = tk.Frame(self.ribbon_wrap, bg=Theme.BG_SUBRACK, height=22, relief="sunken", bd=1)
        self.ribbon_bar.pack(fill="x", pady=(1, 2))
        self._lbl_ribbon_empty = tk.Label(
            self.ribbon_bar, text=_t("lr_composition_idle", "[ Awaiting full-audio timeline composition analysis ]"),
            font=("Inter", 7, "italic"), fg=Theme.TEXT_DIM, bg=Theme.BG_SUBRACK
        )
        self._lbl_ribbon_empty.pack(side="left", padx=6, pady=2)

        # ---------------------------------------------------------------------
        # 4. Interactive Tab Bar: Timeline Segments vs Full Spoken Transcript
        # ---------------------------------------------------------------------
        tab_bar = tk.Frame(body, bg=Theme.BG_PANEL)
        tab_bar.pack(fill="x", pady=(2, 2))

        self.btn_tab_timeline = tk.Button(
            tab_bar, text=f"{_t('lr_tab_timeline', '⏱️ TIMELINE SEGMENTS')} (0)",
            font=("Inter", 8, "bold"), bg=Theme.COLOR_BLUE, fg="#ffffff",
            relief="flat", bd=0, padx=8, pady=2, cursor="hand2",
            command=lambda: self.switch_tab("timeline")
        )
        self.btn_tab_timeline.pack(side="left", padx=(0, 4))

        self.btn_tab_transcript = tk.Button(
            tab_bar, text=_t("lr_tab_transcript", "📜 MASTER TRANSCRIPT"),
            font=("Inter", 8, "bold"), bg=Theme.BG_SUBRACK, fg=Theme.TEXT_MUTED,
            relief="flat", bd=0, padx=8, pady=2, cursor="hand2",
            command=lambda: self.switch_tab("transcript")
        )
        self.btn_tab_transcript.pack(side="left")

        # Global quick buttons on right of tab bar
        self.btn_translate_all = tk.Button(
            tab_bar, text=_t("lr_translate_all", "🌐 Translate All"), command=self._translate_full_transcript,
            font=("Inter", 7, "bold"), bg="#0284c7", fg="#ffffff", relief="raised", bd=1, padx=6, pady=1, cursor="hand2"
        )
        self.btn_translate_all.pack(side="right", padx=(4, 0))

        self.btn_copy_all = tk.Button(
            tab_bar, text=_t("lr_copy_all", "📋 Copy All"), command=self._copy_transcript,
            font=("Inter", 7, "bold"), bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN, relief="raised", bd=1, padx=6, pady=1, cursor="hand2"
        )
        self.btn_copy_all.pack(side="right")

        # Content area holding the active tab view
        self.view_container = tk.Frame(body, bg="#080a10", relief="sunken", bd=1)
        self.view_container.pack(fill="both", expand=True)

        # VIEW A: Scrollable Timeline Segment Cards
        self.timeline_view = tk.Frame(self.view_container, bg="#080a10")
        self.timeline_canvas = tk.Canvas(self.timeline_view, bg="#080a10", highlightthickness=0)
        self.timeline_scroll = ttk.Scrollbar(self.timeline_view, orient="vertical", command=self.timeline_canvas.yview)
        self.timeline_content = tk.Frame(self.timeline_canvas, bg="#080a10")

        self.timeline_content.bind(
            "<Configure>",
            lambda e: self.timeline_canvas.configure(scrollregion=self.timeline_canvas.bbox("all"))
        )
        self.timeline_canvas_win = self.timeline_canvas.create_window((0, 0), window=self.timeline_content, anchor="nw")
        self.timeline_canvas.bind(
            "<Configure>",
            lambda e: self.timeline_canvas.itemconfig(self.timeline_canvas_win, width=e.width)
        )
        self.timeline_canvas.configure(yscrollcommand=self.timeline_scroll.set)

        self.timeline_canvas.pack(side="left", fill="both", expand=True)
        self.timeline_scroll.pack(side="right", fill="y")

        # Windows mousewheel binding on hover
        self.timeline_canvas.bind("<Enter>", self._bind_mousewheel)
        self.timeline_canvas.bind("<Leave>", self._unbind_mousewheel)

        # Initial placeholder card
        self._render_empty_timeline_cards()

        # VIEW B: Standard Spoken Transcript Box
        self.transcript_view = tk.Frame(self.view_container, bg="#080a10")
        t_scroll = ttk.Scrollbar(self.transcript_view, orient="vertical")
        self.txt_transcript = tk.Text(
            self.transcript_view, bg="#080a10", fg="#e2e8f0", font=Theme.FONT_MONO,
            relief="flat", bd=0, wrap="word", yscrollcommand=t_scroll.set
        )
        t_scroll.config(command=self.txt_transcript.yview)
        self.txt_transcript.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        t_scroll.pack(side="right", fill="y")
        self.txt_transcript.insert("1.0", "[ Spoken transcript will appear here when speech is identified. ]")

        # Show Timeline view by default
        self.timeline_view.pack(fill="both", expand=True)

        # ---------------------------------------------------------------------
        # 5. Telemetry Footer
        # ---------------------------------------------------------------------
        self.lbl_transcript_meta = tk.Label(
            body, text="Words: 0 • Duration: 0s • Engine: LangVoi Neural Whisper LID (Full Audio Analyzed)",
            font=("Consolas", 7), fg=Theme.TEXT_MUTED, bg=Theme.BG_PANEL, anchor="w"
        )
        self.lbl_transcript_meta.pack(fill="x", pady=(2, 0))
        self._active_pbar = None

    def refresh_i18n(self):
        self.lbl_rack_hdr.config(text=_t("lr_header", "● RACK: LID-9000 MULTILINGUAL ACOUSTIC DISCRIMINATOR"))
        self.lbl_primary_title.config(text=_t("lr_primary", "> PRIMARY DETECTED LANGUAGE:"))
        self.lbl_candidates_hdr.config(text=_t("lr_candidates", "MULTILINGUAL CANDIDATE PROBABILITIES (WORLDWIDE):"))
        self.ribbon_hdr.config(text=_t("lr_composition", "LANGUAGE COMPOSITION ACROSS FULL AUDIO:"))
        n_segs = len(self.current_timeline_data)
        self.btn_tab_timeline.config(text=f"{_t('lr_tab_timeline', '⏱️ TIMELINE SEGMENTS')} ({n_segs})")
        self.btn_tab_transcript.config(text=_t("lr_tab_transcript", "📜 MASTER TRANSCRIPT"))
        self.btn_translate_all.config(text=_t("lr_translate_all", "🌐 Translate All"))
        self.btn_copy_all.config(text=_t("lr_copy_all", "📋 Copy All"))
        if not n_segs:
            self.lbl_badge.config(text=_t("lr_awaiting_badge", "AWAITING AUDIO"))
            self.lbl_name.config(text=_t("lr_awaiting_name", "Awaiting Voice Input"))
            self.lbl_native.config(text=_t("lr_awaiting_native", "Open file or record to analyze"))
            self.lbl_pills.config(text=_t("lr_lcd_default", "Family: N/A • Script: N/A • Region: Worldwide"))
            if hasattr(self, "_lbl_ribbon_empty") and self._lbl_ribbon_empty.winfo_exists():
                self._lbl_ribbon_empty.config(text=_t("lr_composition_idle", "[ Awaiting full-audio timeline composition analysis ]"))

    def set_translation_callback(self, callback):
        """Register callback for handling segment and full translation triggers."""
        self.translation_callback = callback

    def _bind_mousewheel(self, event):
        self.timeline_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event):
        self.timeline_canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        if self.timeline_canvas.winfo_exists():
            self.timeline_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def switch_tab(self, tab_name: str):
        """Switches between Timeline Cards and Master Spoken Transcript."""
        self._current_tab = tab_name
        if tab_name == "timeline":
            self.transcript_view.pack_forget()
            self.timeline_view.pack(fill="both", expand=True)
            self.btn_tab_timeline.config(bg=Theme.COLOR_BLUE, fg="#ffffff")
            self.btn_tab_transcript.config(bg=Theme.BG_SUBRACK, fg=Theme.TEXT_MUTED)
        else:
            self.timeline_view.pack_forget()
            self.transcript_view.pack(fill="both", expand=True)
            self.btn_tab_timeline.config(bg=Theme.BG_SUBRACK, fg=Theme.TEXT_MUTED)
            self.btn_tab_transcript.config(bg=Theme.COLOR_BLUE, fg="#ffffff")

    def set_loading_state(self, message="Scanning speech biometrics & analyzing 100% full-audio timeline..."):
        """Clears old data and displays active multi-window timeline scanning state."""
        self.current_timeline_data = []
        self.btn_tab_timeline.config(text="⏱️ TIMELINE SEGMENTS (0)")
        self.lbl_flag.config(text="🔄")
        self.lbl_name.config(text="Analyzing Full Audio...")
        self.lbl_native.config(text="Scanning all intervals, profiling acoustic prosody & 150+ language models...")
        self.lbl_badge.config(text="SCANNING FULL TIMELINE...", fg="#000000", bg="#f59e0b")
        self.lbl_pills.config(
            text="Pitch contour F0 • VAD analysis • Multi-Language Code Switching • 100% Audio Ingestion"
        )

        for child in self.ladder_box.winfo_children():
            child.destroy()

        load_frame = tk.Frame(self.ladder_box, bg=Theme.BG_SUBRACK, pady=4)
        load_frame.pack(fill="x")
        self.lbl_ladder_status = tk.Label(
            load_frame, text=f"⚡ {message}", font=("Inter", 7, "bold"),
            fg=Theme.COLOR_CYAN, bg=Theme.BG_SUBRACK
        )
        self.lbl_ladder_status.pack(anchor="w", padx=4, pady=(0, 2))

        self._active_pbar = ttk.Progressbar(load_frame, mode="indeterminate", style="TProgressbar")
        self._active_pbar.pack(fill="x", expand=True, padx=4, pady=2)
        try:
            self._active_pbar.start(12)
        except Exception:
            pass

        # Clear ribbon
        for child in self.ribbon_bar.winfo_children():
            child.destroy()
        tk.Label(
            self.ribbon_bar, text="⚡ Calculating chronological language distribution across full audio...",
            font=("Inter", 7, "italic"), fg=Theme.COLOR_AMBER, bg=Theme.BG_SUBRACK
        ).pack(side="left", padx=6, pady=2)

        # Clear timeline and transcript
        self._render_empty_timeline_cards(loading=True)
        self.txt_transcript.delete("1.0", "end")
        self.txt_transcript.insert("1.0", "[ Actively analyzing chronological audio timeline and transcribing speech... ]")
        self.lbl_transcript_meta.config(text="Words: Scanning... • Duration: Ingesting 100% audio... • Engine: Full-Audio Timeline LID")

    def _render_empty_timeline_cards(self, loading=False):
        for child in self.timeline_content.winfo_children():
            child.destroy()
        msg = "[ Actively analyzing chronological audio timeline segments... ]" if loading else "[ No audio loaded. Load an audio file or record to view timeline segment cards. ]"
        tk.Label(
            self.timeline_content, text=msg,
            font=("Inter", 8, "italic"), fg=Theme.TEXT_DIM, bg="#080a10", pady=24
        ).pack(fill="x", padx=12)

    def update_results(self, lang_results: dict):
        if not lang_results:
            return

        if self._active_pbar:
            try:
                self._active_pbar.stop()
            except Exception:
                pass
            self._active_pbar = None

        if lang_results.get("needs_internet"):
            self.lbl_flag.config(text="⚡")
            self.lbl_name.config(text="Internet Connection Required")
            self.lbl_native.config(text="AnyToSpeech Cloud Neural LID requires active internet")
            self.lbl_badge.config(text="OFFLINE • RECONNECT FOR NEURAL LID", fg="#ffffff", bg="#dc2626")
            self.lbl_pills.config(text="Cloud Engine: AnyToSpeech Neural Whisper (99.8% Accuracy) • Reconnect internet to analyze")

            for child in self.ladder_box.winfo_children():
                child.destroy()
            tk.Label(
                self.ladder_box,
                text="⚠️ Cloud Neural Engine is offline.\nPlease connect to the internet to identify language with 99% accuracy across 150+ languages.",
                font=("Inter", 8, "italic"), fg=Theme.COLOR_AMBER, bg=Theme.BG_SUBRACK, pady=6
            ).pack()

            transcript_text = lang_results.get("transcript", "")
            self.txt_transcript.delete("1.0", "end")
            self.txt_transcript.insert("1.0", transcript_text)
            self.lbl_transcript_meta.config(text="Words: 0 • Duration: 0s • Engine: Offline (Internet Required for Cloud LID)")
            return

        primary = lang_results.get("primary", {})
        candidates = lang_results.get("candidates", [])

        # Check for Empty / Silent / No Voice Detected state
        if lang_results.get("is_empty") or primary.get("code") in ["none", "empty"] or not lang_results.get("speech_detected", True):
            self.lbl_flag.config(text="🔇")
            self.lbl_name.config(text="No Voice Detected (Empty / Silent Audio)")
            self.lbl_native.config(text="No audible human speech activity found in audio or recording")
            self.lbl_badge.config(text="SILENT / NO VOICE", fg="#ffffff", bg="#d97706")
            self.lbl_pills.config(
                text="Status: Empty or Silent Audio • 0 Speech Formants • 0 Words Detected • Zero False Guesses"
            )

            for child in self.ladder_box.winfo_children():
                child.destroy()
            tk.Label(
                self.ladder_box,
                text="🔇 No speech detected in this audio file or recording.\nPlease load an audio file containing voice or speak into your microphone.",
                font=("Inter", 8, "italic"), fg=Theme.COLOR_AMBER, bg=Theme.BG_SUBRACK, pady=8
            ).pack()

            # Clear ribbon
            for child in self.ribbon_bar.winfo_children():
                child.destroy()
            tk.Label(
                self.ribbon_bar, text="[ No language composition: Audio file contains no spoken speech ]",
                font=("Inter", 7, "italic"), fg=Theme.TEXT_DIM, bg=Theme.BG_SUBRACK
            ).pack(side="left", padx=6, pady=2)

            transcript_text = lang_results.get("transcript", "[ No vocal speech detected in this audio. ]")
            self.txt_transcript.delete("1.0", "end")
            self.txt_transcript.insert("1.0", transcript_text)
            self.lbl_transcript_meta.config(text="Words: 0 • Duration: 0s • Status: No Voice Activity Detected")
            self.current_timeline_data = []
            self.btn_tab_timeline.config(text="⏱️ TIMELINE SEGMENTS (0)")
            self._render_empty_timeline_cards(loading=False)
            return

        self.lbl_flag.config(text=primary.get("flag", "🌐"))
        self.lbl_name.config(text=primary.get("name", "Unknown"))
        self.lbl_native.config(text=f"{primary.get('native_name', '')} • ISO: {primary.get('code', 'N/A').upper()}")

        badge_bg = "#22c55e" if lang_results.get("is_offline") else Theme.LCD_TEXT
        badge_txt = f"{primary.get('probability_pct', 0)}% • OFFLINE NEURAL WHISPER" if lang_results.get("is_offline") else f"{primary.get('probability_pct', 0)}% CONFIDENCE"
        self.lbl_badge.config(text=badge_txt, fg="#000000", bg=badge_bg)
        self.lbl_pills.config(
            text=f"Family: {primary.get('family', 'N/A')} • Script: {primary.get('script', 'Latin')} • Region: {primary.get('region', 'Worldwide')}"
        )

        # 1. Update Candidate Ladder
        for child in self.ladder_box.winfo_children():
            child.destroy()

        for cand in candidates[:4]:
            row = tk.Frame(self.ladder_box, bg=Theme.BG_SUBRACK, pady=1)
            row.pack(fill="x")

            txt = f"{cand.get('flag', '')} {cand.get('name', '')} ({cand.get('family', '')})"
            tk.Label(row, text=txt, font=("Inter", 7, "bold"), fg=Theme.TEXT_MAIN, bg=Theme.BG_SUBRACK, width=28, anchor="w").pack(side="left")

            pct = cand.get('probability_pct', 0)
            bar = ttk.Progressbar(row, maximum=100, value=pct, style="TProgressbar")
            bar.pack(side="left", fill="x", expand=True, padx=4)

            tk.Label(row, text=f"{pct}%", font=("Consolas", 7, "bold"), fg=Theme.COLOR_CYAN, bg=Theme.BG_SUBRACK, width=6, anchor="e").pack(side="right")

        # 2. Update Language Composition Ribbon
        for child in self.ribbon_bar.winfo_children():
            child.destroy()

        breakdown = lang_results.get("language_breakdown", {})
        if not breakdown and primary.get("code"):
            breakdown = {primary.get("code"): primary.get("probability_pct", 100.0)}

        if breakdown:
            for code, pct in sorted(breakdown.items(), key=lambda x: x[1], reverse=True):
                # find flag & name
                meta = primary if primary.get("code") == code else None
                if not meta:
                    from core.languages_db import get_language
                    meta = get_language(code) or {"flag": "🌐", "name": code.upper()}

                pill = tk.Frame(self.ribbon_bar, bg="#131b2e", relief="groove", bd=1, padx=4, pady=1)
                pill.pack(side="left", padx=2, pady=1)
                tk.Label(
                    pill, text=f"{meta.get('flag', '🌐')} {meta.get('name', code.upper())}: {pct}%",
                    font=("Inter", 7, "bold"), fg="#38bdf8", bg="#131b2e"
                ).pack(side="left")

        # 3. Build & Render Timeline Cards
        timeline_segments = lang_results.get("timeline")
        if not timeline_segments:
            # Short audio or single chunk fallback -> synthesize 1 block
            dur_sec = lang_results.get("duration_sec", 15)
            m = int(dur_sec // 60)
            s = int(dur_sec % 60)
            timeline_segments = [{
                "start": "00:00",
                "end": f"{m:02d}:{s:02d}",
                "start_sec": 0.0,
                "end_sec": dur_sec,
                "code": primary.get("code", "en"),
                "language": primary.get("name", "Unknown"),
                "native_name": primary.get("native_name", ""),
                "flag": primary.get("flag", "🌐"),
                "confidence": primary.get("probability_pct", 95.0),
                "transcripts": [lang_results.get("transcript", "")]
            }]

        self.current_timeline_data = timeline_segments
        self.btn_tab_timeline.config(text=f"⏱️ TIMELINE SEGMENTS ({len(timeline_segments)})")
        self._render_timeline_cards(timeline_segments)

        # 4. Master Transcript
        transcript_text = lang_results.get("transcript", "") or "[ No verbal speech transcript identified. ]"
        self.txt_transcript.delete("1.0", "end")
        self.txt_transcript.insert("1.0", transcript_text)

        words = lang_results.get("word_count", 0)
        dur = lang_results.get("duration_sec", 0)
        method = lang_results.get("method", "LangVoi Full-Audio Timeline LID")
        self.lbl_transcript_meta.config(text=f"Words: {words} • Duration: {dur}s • Engine: {method}")

    def _render_timeline_cards(self, segments: list[dict]):
        """Renders rich chronological cards for each timeline segment."""
        for child in self.timeline_content.winfo_children():
            child.destroy()

        if not segments:
            self._render_empty_timeline_cards()
            return

        for idx, seg in enumerate(segments):
            card = tk.Frame(self.timeline_content, bg=Theme.BG_CARD, relief="groove", bd=1, padx=8, pady=6)
            card.pack(fill="x", padx=6, pady=4)

            # Top Row: [ Time Pill ] [ Flag + Language ] [ Confidence Pill ] ... [ Translate Button ] [ Copy Button ]
            top_row = tk.Frame(card, bg=Theme.BG_CARD)
            top_row.pack(fill="x", pady=(0, 4))

            # Time Badge
            t_badge = tk.Frame(top_row, bg="#0b0f19", relief="sunken", bd=1, padx=6, pady=2)
            t_badge.pack(side="left")
            tk.Label(
                t_badge, text=f"⏱️ {seg.get('start', '00:00')} - {seg.get('end', '00:00')}",
                font=("Consolas", 8, "bold"), fg=Theme.COLOR_CYAN, bg="#0b0f19"
            ).pack(side="left")

            # Language Badge
            flag = seg.get("flag", "🌐")
            lang_name = seg.get("language", "Unknown")
            native = seg.get("native_name", "")
            disp_title = f" {flag} {lang_name.upper()} ({native})" if native else f" {flag} {lang_name.upper()}"
            tk.Label(
                top_row, text=disp_title,
                font=("Inter", 9, "bold"), fg="#ffffff", bg=Theme.BG_CARD
            ).pack(side="left", padx=(8, 6))

            # Confidence Badge
            conf = seg.get("confidence", 95.0)
            conf_bg = "#059669" if conf >= 85 else "#d97706"
            c_badge = tk.Label(
                top_row, text=f"● {conf}% ACCURACY",
                font=("Consolas", 7, "bold"), fg="#ffffff", bg=conf_bg, padx=5, pady=1
            )
            c_badge.pack(side="left")

            # Segment text
            raw_text = " ".join(seg.get("transcripts", [])).strip() or "[ Instrumental / Rhythm section ]"

            # Segment Translate button
            btn_tr = tk.Button(
                top_row, text="🌐 Translate",
                font=("Inter", 8, "bold"), bg="#0284c7", fg="#ffffff",
                relief="raised", bd=1, padx=8, pady=1, cursor="hand2",
                activebackground="#0369a1", activeforeground="#ffffff"
            )
            btn_tr.config(command=lambda t=raw_text, c=seg.get("code", "auto"), n=lang_name, b=btn_tr: self._on_segment_translate_click(t, c, n, b))
            btn_tr.pack(side="right", padx=(6, 0))

            # Segment Copy button
            btn_cp = tk.Button(
                top_row, text="📋 Copy",
                font=("Inter", 8), bg=Theme.BG_HEADER, fg=Theme.TEXT_MAIN,
                relief="raised", bd=1, padx=6, pady=1, cursor="hand2"
            )
            btn_cp.config(command=lambda t=raw_text, b=btn_cp: self._copy_text(t, b))
            btn_cp.pack(side="right")

            # Text Box snippet of spoken lyrics / speech
            txt_box = tk.Frame(card, bg="#070a12", relief="sunken", bd=1, padx=8, pady=6)
            txt_box.pack(fill="x", pady=(2, 0))
            lbl_txt = tk.Label(
                txt_box, text=raw_text,
                font=("Inter", 8), fg="#cbd5e1", bg="#070a12",
                justify="left", anchor="w", wraplength=480
            )
            lbl_txt.pack(fill="x")

            def _make_wrap_handler(target_lbl):
                return lambda e: target_lbl.config(wraplength=max(180, e.width - 12))

            txt_box.bind("<Configure>", _make_wrap_handler(lbl_txt))

    def _on_segment_translate_click(self, text: str, lang_code: str, lang_name: str, button_widget: tk.Button):
        """Passes segment to translation engine and provides visual feedback."""
        if not text or text.startswith("[ Instrumental"):
            return
        if self.translation_callback:
            self.translation_callback(text, lang_code, lang_name)
            button_widget.config(text="✓ Sent", bg="#15803d")
            self.after(1500, lambda: button_widget.config(text="🌐 Translate", bg="#0284c7"))

    def _translate_full_transcript(self):
        """Triggers translation of the entire master transcript."""
        text = self.txt_transcript.get("1.0", "end").strip()
        if text and not text.startswith("[ No verbal") and self.translation_callback:
            code = self.current_timeline_data[0].get("code", "auto") if self.current_timeline_data else "auto"
            name = self.current_timeline_data[0].get("language", "Auto") if self.current_timeline_data else "Auto"
            self.translation_callback(text, code, name)
            self.btn_translate_all.config(text="✓ Sent", bg="#15803d")
            self.after(1500, lambda: self.btn_translate_all.config(text="🌐 Translate All", bg="#0284c7"))

    def reset(self):
        """Completely purges all previous detection candidates, timeline cards, ribbon, and transcript."""
        if self._active_pbar:
            try:
                self._active_pbar.stop()
            except Exception:
                pass
            self._active_pbar = None
        self.lbl_flag.config(text="🌐")
        self.lbl_name.config(text="Awaiting Voice Input")
        self.lbl_native.config(text="Open file or record to analyze")
        self.lbl_badge.config(text="AWAITING AUDIO", fg="#000000", bg=Theme.LCD_TEXT)
        self.lbl_pills.config(text="Family: N/A • Script: N/A • Region: Worldwide")
        self.render_empty_candidates()
        for child in self.ribbon_bar.winfo_children():
            child.destroy()
        self._lbl_ribbon_empty = tk.Label(
            self.ribbon_bar, text="[ Awaiting audio analysis ]",
            font=("Inter", 7, "italic"), fg=Theme.TEXT_DIM, bg=Theme.BG_SUBRACK
        )
        self._lbl_ribbon_empty.pack(side="left", padx=6, pady=2)
        self.current_timeline_data = []
        self.btn_tab_timeline.config(text="⏱️ TIMELINE SEGMENTS (0)")
        self._render_empty_timeline_cards(loading=False)
        self.txt_transcript.delete("1.0", "end")
        self.txt_transcript.insert("1.0", "[ Spoken transcript will appear here when speech is identified. ]")
        self.lbl_transcript_meta.config(text="Words: 0 • Duration: 0s • Engine: LangVoi Neural Whisper LID")

    def render_empty_candidates(self):
        for child in self.ladder_box.winfo_children():
            child.destroy()
        tk.Label(
            self.ladder_box, text="[ No voice sample loaded. Please open a file or record. ]",
            font=("Inter", 8, "italic"), fg=Theme.TEXT_DIM, bg=Theme.BG_SUBRACK, pady=8
        ).pack()

    def _copy_text(self, text: str, button_widget: tk.Button):
        if text and not text.startswith("[ "):
            self.clipboard_clear()
            self.clipboard_append(text)
            button_widget.config(text="✓ Copied")
            self.after(1500, lambda: button_widget.config(text="📋 Copy"))

    def _copy_transcript(self):
        text = self.txt_transcript.get("1.0", "end").strip()
        if text and not text.startswith("[ No verbal"):
            self.clipboard_clear()
            self.clipboard_append(text)
            self.btn_copy_all.config(text="✓ Copied")
            self.after(1500, lambda: self.btn_copy_all.config(text="📋 Copy All"))
