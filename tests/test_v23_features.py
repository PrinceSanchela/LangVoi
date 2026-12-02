"""
Automated Unit Tests for LangVoi v2.3.0.0 Features:
- Subtitle/Transcript Exporter (SRT, VTT, LRC, TXT)
- Pure-NumPy DSP Mastering & Noise Reduction (-14 LUFS)
- Multilingual UI Localization (i18n)
- Strict Opt-In Telemetry Privacy
- Translator Caching & Chunking
- Updater Version Parsing
"""

import os
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from core.exporter import export_subtitles, save_subtitles
from core.dsp_processor import highpass_filter, spectral_noise_gate, normalize_loudness, deess_filter, master_voice_audio
from core.i18n import t, set_language, get_language, SUPPORTED_UI_LANGUAGES
from core.telemetry import TelemetryManager
from core.translator import Translator
from core.updater import parse_version
from core.diarizer import diarize_segments, summarize_code_switching
from core.romanizer import romanize_text
from core.coach import compare_pronunciation
from core.presets import list_presets
from core.model_manager import WHISPER_MODELS, detect_gpu_backends
from core.cli import main as cli_main


class TestV23Features(unittest.TestCase):

    def test_exporter_srt_vtt_txt_lrc(self):
        lang_res = {
            "transcript": "Hello world. Welcome to LangVoi Voice Studio Pro.",
            "duration_sec": 6.0,
        }
        srt = export_subtitles(lang_res, fmt="srt", total_duration=6.0)
        self.assertIn("1\n00:00:00,000 -->", srt)
        self.assertIn("Hello world.", srt)

        vtt = export_subtitles(lang_res, fmt="vtt", total_duration=6.0)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:00.000 -->", vtt)

        lrc = export_subtitles(lang_res, fmt="lrc", total_duration=6.0)
        self.assertIn("[00:00.00]Hello world.", lrc)

        txt = export_subtitles(lang_res, fmt="txt", total_duration=6.0)
        self.assertIn("Welcome to LangVoi Voice Studio Pro.", txt)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "test.srt")
            save_subtitles(out_path, lang_res)
            self.assertTrue(os.path.exists(out_path))
            with open(out_path, "r", encoding="utf-8") as f:
                self.assertIn("Hello world.", f.read())

    def test_dsp_mastering_pipeline(self):
        sr = 16000
        t_arr = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)
        # Quiet 440 Hz tone + low-frequency 30 Hz rumble + tiny noise
        tone = 0.05 * np.sin(2 * np.pi * 440 * t_arr) + 0.02 * np.sin(2 * np.pi * 30 * t_arr)
        mastered = master_voice_audio(tone, sr, denoise=True, highpass=True, target_lufs=-14.0)
        self.assertEqual(mastered.shape, tone.shape)
        self.assertEqual(mastered.dtype, np.float32)
        self.assertLessEqual(float(np.max(np.abs(mastered))), 1.0)
        # Loudness should be boosted compared to quiet input
        self.assertGreater(float(np.sqrt(np.mean(mastered ** 2))), float(np.sqrt(np.mean(tone ** 2))))

    def test_i18n_switching(self):
        from core.i18n import _TRANSLATIONS
        import tkinter as tk
        from app.main_window import LangVoiMainWindow

        prev = get_language()
        try:
            en_keys = set(_TRANSLATIONS["en"].keys())
            for lang_code in SUPPORTED_UI_LANGUAGES:
                self.assertIn(lang_code, _TRANSLATIONS)
                self.assertEqual(set(_TRANSLATIONS[lang_code].keys()), en_keys)
                for k in en_keys:
                    self.assertTrue(bool(_TRANSLATIONS[lang_code][k].strip()), f"Empty {lang_code}.{k}")

            set_language("es")
            self.assertEqual(t("menu_file"), "Archivo")
            set_language("hi")
            self.assertEqual(t("menu_file"), "फ़ाइल")
            self.assertEqual(t("tb_open"), "📁 फ़ाइल खोलें")
            set_language("gu")
            self.assertIn("gu", SUPPORTED_UI_LANGUAGES)
            self.assertEqual(t("menu_file"), "ફાઇલ")
            self.assertEqual(t("tb_open"), "📁 ફાઇલ ખોલો")
            self.assertEqual(t("dlg_close"), "બંધ કરો")
            set_language("en")
            self.assertEqual(t("menu_file"), "File")

            # Live UI refresh verification across MainWindow + sub-components + native dialogs
            try:
                root = tk.Tk()
            except tk.TclError as exc:
                self.skipTest(f'Tk display unavailable: {exc}')
            root.withdraw()
            try:
                win = LangVoiMainWindow(root)
                win.change_ui_language("hi")
                root.update_idletasks()
                self.assertEqual(win.toolbar.btn_open.cget("text"), "📁 फ़ाइल खोलें")
                self.assertEqual(win.btn_ws_timeline.cget("text"), "🌐 टाइमलाइन [1]")
                self.assertEqual(win.status_bar.lbl_status.cget("text"), "तैयार। बहुभाषी ध्वनि पहचान इंजन सक्रिय है।")
                self.assertEqual(win.lang_rack.lbl_name.cget("text"), "आवाज़ इनपुट की प्रतीक्षा")
                self.assertEqual(win.translation_panel.btn_translate.cget("text"), "🌐 अनुवाद करें")

                win.change_ui_language("gu")
                root.update_idletasks()
                self.assertEqual(win.toolbar.btn_open.cget("text"), "📁 ફાઇલ ખોલો")
                self.assertEqual(win.btn_ws_timeline.cget("text"), "🌐 ટાઇમલાઇન [1]")

                from app.dialogs import show_model_manager_dialog
                from app.dialogs.help_dialog import show_help_dialog
                show_model_manager_dialog(root)
                show_help_dialog(root, default_tab=0)
                root.update_idletasks()
                dlgs = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
                self.assertTrue(any("Whisper" in d.title() for d in dlgs))
                self.assertTrue(any("LangVoi" in d.title() for d in dlgs))
                for d in dlgs:
                    d.destroy()
                win.change_ui_language("en")
            finally:
                root.destroy()
        finally:
            set_language(prev)

    def test_telemetry_strict_opt_in_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(TelemetryManager, "_load_config", lambda self: {
                "anonymous_id": "test-id",
                "has_prompted": False,
                "consent_granted": False,
                "user_email": "",
                "session_count": 0,
            }):
                tm = TelemetryManager()
                self.assertFalse(tm.is_enabled)
                with patch.object(tm, "_post_payload") as mock_post:
                    tm.send_event("session_start")
                    mock_post.assert_not_called()

    def test_translator_chunking_and_cache(self):
        chunks = Translator._split_chunks("First sentence. " * 200)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertLessEqual(len(c), Translator._MAX_CHUNK_CHARS + 50)

    def test_updater_version_parsing(self):
        from core.updater import parse_version, check_for_updates, get_edition_update_target, _extract_store_version
        self.assertGreater(parse_version("v2.3.0.0"), parse_version("2.2.2"))
        self.assertEqual(parse_version("2.3.0"), parse_version("2.3.0.0"))

        # Microsoft DisplayCatalog returns packed uint64 (e.g. 562958543683584 == 2.2.5.0)
        decoded = _extract_store_version({
            "Products": [{"DisplaySkuAvailabilities": [{"Sku": {"Properties": {"Packages": [{"Version": 562958543683584}]}}}]}]
        })
        self.assertEqual(decoded, "2.2.5.0")

        target = get_edition_update_target()
        self.assertIn(target["product_id"], ("9NM774D2CC9W", "9NPJ4TT5MRV1"))

        with patch("core.updater._query_microsoft_store", return_value="2.2.5.0"):
            res = check_for_updates(current_version="2.3.0.0")
            self.assertTrue(res["success"])
            self.assertFalse(res["update_available"])
            self.assertEqual(res["latest_version"], "2.2.5.0")

        with patch("core.updater._query_microsoft_store", return_value="2.4.0.0"):
            res = check_for_updates(current_version="2.3.0.0")
            self.assertTrue(res["success"])
            self.assertTrue(res["update_available"])
            self.assertEqual(res["latest_version"], "2.4.0.0")
            self.assertEqual(res["source"], "Microsoft Store")

    def test_docx_and_json_export(self):
        lang_res = {"primary": {"name": "English", "probability_pct": 99.0}, "transcript": "Hello LangVoi."}
        js = export_subtitles(lang_res, fmt="json", total_duration=2.0)
        self.assertIn("Hello LangVoi.", js)
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = os.path.join(tmp, "out.docx")
            save_subtitles(docx_path, lang_res, fmt="docx", total_duration=2.0)
            self.assertTrue(os.path.exists(docx_path))
            self.assertGreater(os.path.getsize(docx_path), 200)

    def test_diarizer_and_code_switching(self):
        sr = 16000
        t1 = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)
        seg1 = 0.2 * np.sin(2 * np.pi * 120 * t1)
        seg2 = 0.2 * np.sin(2 * np.pi * 240 * t1)
        audio = np.concatenate([seg1, seg2])
        segs = [
            {"start_sec": 0.0, "end_sec": 1.0, "code": "en"},
            {"start_sec": 1.0, "end_sec": 2.0, "code": "hi"},
        ]
        out = diarize_segments(audio, sr, timeline_segments=segs)
        self.assertEqual(len(out), 2)
        self.assertTrue(out[0]["speaker"].startswith("Speaker "))
        self.assertNotEqual(out[0]["speaker"], out[1]["speaker"])
        cs = summarize_code_switching(out)
        self.assertTrue(cs["is_multilingual"])
        self.assertEqual(cs["switches"], 1)

        # Single speaker with slight intonation variation must remain Speaker 1
        single_audio = np.concatenate([
            0.2 * np.sin(2 * np.pi * 125 * np.linspace(0, 3.0, sr * 3, endpoint=False, dtype=np.float32)),
            0.2 * np.sin(2 * np.pi * 135 * np.linspace(0, 3.0, sr * 3, endpoint=False, dtype=np.float32)),
        ])
        single_out = diarize_segments(single_audio, sr)
        self.assertEqual(len({s["speaker"] for s in single_out}), 1)

    def test_romanizer_coach_presets_models_cli(self):
        self.assertIn("n", romanize_text("नमस्ते"))
        self.assertIn("g", romanize_text("ગુજરાતી"))
        self.assertIn("p", romanize_text("привет"))
        coach = compare_pronunciation(
            {"avg_pitch_hz": 130.0, "tempo_wpm": 120.0, "snr_db": 25.0},
            {"avg_pitch_hz": 132.0, "tempo_wpm": 118.0},
            learner_transcript="hello world",
            reference_transcript="hello world",
        )
        self.assertGreater(coach["overall_score"], 85.0)
        self.assertIn("YouTube Studio (-14 LUFS)", list_presets())

    def test_audio_editor_tools(self):
        from core.audio_editor import (
            trim_audio, cut_range, silence_range, merge_audio, adjust_volume,
            fade_audio, reverse_audio, normalize_peak, trim_silence, change_speed,
        )
        import tkinter as tk
        from app.dialogs.audio_editor_dialog import show_audio_editor_dialog

        sr = 16000
        a = np.ones(sr * 4, dtype=np.float32) * 0.25
        self.assertEqual(len(trim_audio(a, sr, 1.0, 3.0)), sr * 2)
        self.assertEqual(len(cut_range(a, sr, 1.0, 2.0)), sr * 3)
        silenced = silence_range(a, sr, 1.0, 2.0)
        self.assertEqual(len(silenced), len(a))
        self.assertAlmostEqual(float(np.max(np.abs(silenced[sr:sr * 2]))), 0.0, places=5)
        merged = merge_audio(a, sr, np.ones(8000, dtype=np.float32) * 0.1, 8000)
        self.assertGreater(len(merged), len(a))
        boosted = adjust_volume(a, 200.0)
        self.assertAlmostEqual(float(np.max(boosted)), 0.5, places=3)
        t = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)
        sine = 0.5 * np.sin(2.0 * np.pi * 440.0 * t).astype(np.float32)
        loud_sine = adjust_volume(sine, 300.0, soft_clip=True)
        self.assertLessEqual(float(np.max(np.abs(loud_sine))), 0.961)
        corr = float(np.corrcoef(sine, loud_sine)[0, 1])
        self.assertGreater(corr, 0.995)
        faded = fade_audio(a, sr, 0.5, 0.5)
        self.assertAlmostEqual(float(faded[0]), 0.0, places=4)
        self.assertAlmostEqual(float(faded[-1]), 0.0, places=4)
        rev = reverse_audio(np.array([0.1, 0.2, 0.3], dtype=np.float32))
        self.assertAlmostEqual(float(rev[0]), 0.3, places=5)
        norm = normalize_peak(a, -1.0)
        self.assertGreater(float(np.max(norm)), 0.85)
        sil = np.concatenate([np.zeros(sr, dtype=np.float32), a[:sr], np.zeros(sr, dtype=np.float32)])
        self.assertLess(len(trim_silence(sil, sr)), len(sil))
        self.assertEqual(len(change_speed(a, 2.0)), sr * 2)

        from core.audio_editor import duplicate_range, apply_eq_5band, insert_silence, shift_pitch, apply_reverb_echo, apply_to_selection
        self.assertEqual(len(duplicate_range(a, sr, 0.5, 1.5)), len(a) + sr)
        eq_out = apply_eq_5band(a, sr, [-3.0, 1.5, 0.5, 4.0, 3.0])
        self.assertEqual(len(eq_out), len(a))
        self.assertEqual(len(insert_silence(a, sr, 1.0, 0.5)), len(a) + sr // 2)
        self.assertEqual(len(shift_pitch(sine, sr, 3.0)), len(sine))
        self.assertEqual(len(apply_reverb_echo(sine, sr, 85.0, 0.35, 0.25)), len(sine))
        scoped = apply_to_selection(a, sr, 1.0, 2.0, lambda seg, s: seg * 2.0)
        self.assertEqual(len(scoped), len(a))

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        root.withdraw()
        try:
            from app.main_window import LangVoiMainWindow
            win = LangVoiMainWindow(root)
            win.audio_engine.set_audio_data(a, sr)
            win.oscilloscope.set_audio(a, 4.0)
            win.switch_workspace("editor")
            for mod in ("cut", "loud", "eq", "fx"):
                win.audio_editor_panel.switch_module(mod)
            win.audio_editor_panel._toggle_scope()
            self.assertTrue(win.audio_editor_panel._selection_only)
            win.audio_editor_panel._toggle_scope()
            root.update_idletasks()
            self.assertEqual(win.current_workspace, "editor")
            self.assertEqual(win.oscilloscope.tool_mode, "select")
            win.audio_editor_panel.set_selection_range(0.5, 2.5)
            self.assertEqual(win.audio_editor_panel.var_start.get(), "0.50")
            self.assertEqual(win.audio_editor_panel.var_end.get(), "2.50")
            win.audio_editor_panel._select_eq_preset("Podcast")
            win.audio_editor_panel._do_zoom_selection()
            self.assertGreater(win.oscilloscope.zoom_level, 1.0)
            win.switch_workspace("timeline")
            self.assertEqual(win.oscilloscope.tool_mode, "pointer")
            show_audio_editor_dialog(root, lambda: (a, sr, 4.0), lambda na, nsr, msg: None)
            root.update_idletasks()
            dlgs = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
            self.assertEqual(len(dlgs), 1)
            dlgs[0].destroy()
        finally:
            root.destroy()
        self.assertIn("whisper-large-v3-turbo", WHISPER_MODELS)
        self.assertIn("cpu", detect_gpu_backends())
        sample_wav = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples", "sample_english_male.wav")
        if os.path.exists(sample_wav):
            with tempfile.TemporaryDirectory() as tmp:
                out_json = os.path.join(tmp, "cli_out.json")
                rc = cli_main(["analyze", sample_wav, "--export", "json", "--out", out_json])
                self.assertEqual(rc, 0)
                self.assertTrue(os.path.exists(out_json))

    def test_studio_dialogs_render_cleanly(self):
        import tkinter as tk
        from app.dialogs import (
            show_diarization_dialog,
            show_coach_dialog,
            show_romanizer_dialog,
            show_model_manager_dialog,
            show_live_captions_overlay,
        )
        from core.language_detector import LanguageDetector

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        root.withdraw()
        try:
            audio = np.zeros(16000, dtype=np.float32)
            metrics = {"avg_pitch_hz": 140.0, "musical_note": "C3", "tempo_wpm": 115.0, "snr_db": 24.0}
            analysis = {
                "transcript": "Hello world नमस्ते",
                "timeline_segments": [{"start_sec": 0.0, "end_sec": 1.0, "code": "en", "language": "English", "transcript": "Hello world"}],
            }
            show_diarization_dialog(root, audio, 16000, analysis)
            show_coach_dialog(root, metrics, analysis)
            show_romanizer_dialog(root, analysis)
            show_model_manager_dialog(root)
            show_live_captions_overlay(root, LanguageDetector())
            root.update_idletasks()
            children = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
            self.assertEqual(len(children), 5)
            for w in children:
                w.destroy()
        finally:
            root.destroy()

    def test_multilingual_single_audio_preserves_all_languages(self):
        from core.language_detector import LanguageDetector
        det = LanguageDetector()
        sr = 16000
        # 12-second audio -> triggers 6s adaptive windows (2 windows)
        audio = np.ones(sr * 12, dtype=np.float32) * 0.1
        responses = [
            {"primary": {"code": "en", "name": "English", "native_name": "English", "flag": "🇺🇸", "probability_pct": 96.0},
             "transcript": "Hello everyone welcome to the studio.", "speech_detected": True},
            {"primary": {"code": "hi", "name": "Hindi", "native_name": "हिन्दी", "flag": "🇮🇳", "probability_pct": 95.0},
             "transcript": "नमस्ते आपका स्वागत है", "speech_detected": True},
        ]
        idx = {"i": 0}
        def _fake_lid(wav_bytes, metrics):
            r = responses[min(idx["i"], 1)]
            idx["i"] += 1
            return r
        with patch.object(det, "check_internet_connection", return_value=True), \
             patch.object(det, "_detect_via_neural_lid", side_effect=_fake_lid):
            res = det.identify_language(audio_raw=audio, sr_rate=sr)
        self.assertIsNotNone(res)
        self.assertTrue(res.get("is_multilingual"))
        codes = [s["code"] for s in res.get("timeline_segments", [])]
        self.assertIn("en", codes)
        self.assertIn("hi", codes)
        self.assertTrue(all("transcript" in s for s in res.get("timeline_segments", [])))

        # Regression: "Hi, my name is Prince. What is your name?" must resolve to 'en', never 'nl'
        en_code, en_conf = det.match_text_to_language("Hi, my name is Prince. What is your name?")
        self.assertEqual(en_code, "en")
        self.assertGreaterEqual(en_conf, 0.70)
        ru_code, ru_conf = det.match_text_to_language("Меня зовут Принц. Как тебя зовут?")
        self.assertEqual(ru_code, "ru")
        self.assertGreaterEqual(ru_conf, 0.90)


if __name__ == "__main__":
    unittest.main()
