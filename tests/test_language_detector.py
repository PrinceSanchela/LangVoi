"""
Unit tests for LanguageDetector engine.
"""

import os
import unittest
from core.audio_loader import AudioLoader
from core.voice_analyzer import VoiceAnalyzer
from core.language_detector import LanguageDetector

SAMPLE_FILE = os.path.join(os.path.dirname(__file__), "..", "samples", "sample_english_male.wav")


class TestLanguageDetector(unittest.TestCase):
    def setUp(self):
        self.detector = LanguageDetector()

    def test_detect_script(self):
        self.assertEqual(self.detector.detect_script("Hello world"), "Latin")
        self.assertEqual(self.detector.detect_script("नमस्ते दुनिया"), "Devanagari")
        self.assertEqual(self.detector.detect_script("你好世界"), "Hanzi (Chinese)")
        self.assertEqual(self.detector.detect_script("مرحبا بالعالم"), "Arabic")
        self.assertEqual(self.detector.detect_script("Привет мир"), "Cyrillic")
        self.assertEqual(self.detector.detect_script(""), "Unknown")

    def test_match_text_to_language(self):
        code, conf = self.detector.match_text_to_language("Hello how are you today")
        self.assertEqual(code, "en")
        self.assertGreater(conf, 0.5)

        code_es, conf_es = self.detector.match_text_to_language("Hola como estas amigo gracias")
        self.assertEqual(code_es, "es")
        self.assertGreater(conf_es, 0.5)

    def test_acoustic_fallback_pipeline(self):
        audio, sr = AudioLoader.load(SAMPLE_FILE)
        metrics = VoiceAnalyzer.analyze_audio(audio, sr)
        acoustic = self.detector.acoustic_classifier(metrics)
        self.assertGreater(len(acoustic), 0)
        res = self.detector.identify_language(
            wav_bytes=None,
            voice_metrics=metrics,
            audio_raw=audio,
            sr_rate=sr
        )
        self.assertIsInstance(res, dict)
        self.assertIn("primary", res)
        self.assertIn("candidates", res)
        self.assertIn("method", res)
        if res["primary"].get("code") != "offline":
            self.assertGreater(len(res["candidates"]), 0)

    def test_translator_429_fallback(self):
        from unittest.mock import patch
        from core.translator import Translator

        Translator._cache.clear()
        calls = []

        def fake_get_json(url, params, headers):
            calls.append((url, params.get("client")))
            if params.get("client") == "gtx":
                raise RuntimeError("Client error '429 Too Many Requests'")
            return [["Hello! My name is Prince. What is your name?", "ru"]]

        with patch.object(Translator, "_http_get_json", side_effect=fake_get_json):
            res = Translator.translate("Привет! Меня зовут Принц. Как тебя зовут?", "ru", "en")

        self.assertTrue(res["success"])
        self.assertEqual(res["translated_text"], "Hello! My name is Prince. What is your name?")
        self.assertEqual([c[1] for c in calls], ["gtx", "dict-chrome-ex"])


if __name__ == "__main__":
    unittest.main()
