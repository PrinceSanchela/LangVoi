"""Unit tests for OscilloscopeComponent zoom, scroll, playhead, and live recording."""

import time
import unittest
import tkinter as tk
import numpy as np

from app.components.oscilloscope import OscilloscopeComponent
from core.audio_engine import AudioEngine


class TestOscilloscopeComponent(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        self.root.withdraw()
        self.osc = OscilloscopeComponent(self.root)
        self.osc.pack(fill="both", expand=True)
        self.root.geometry("800x200")
        self.root.update_idletasks()

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_set_audio_and_fast_zoom_pan(self):
        sr = 44100
        dur = 10.0
        t = np.linspace(0, dur, int(sr * dur), dtype=np.float32)
        audio = 0.6 * np.sin(2 * np.pi * 440.0 * t)

        self.osc.set_audio(audio, dur)
        self.assertEqual(self.osc.zoom_level, 1.0)
        self.assertEqual(self.osc.view_offset, 0.0)
        self.assertIsNotNone(self.osc._overview_peaks)
        self.assertGreater(len(self.osc.bar_items_peak), 0)

        # Benchmark rapid zoom + shift operations
        t0 = time.perf_counter()
        self.osc.set_zoom(8.0)
        self.root.update_idletasks()
        self.osc.shift_right(0.25)
        self.root.update_idletasks()
        self.osc.shift_left(0.10)
        self.root.update_idletasks()
        self.osc.set_zoom(64.0)
        self.root.update_idletasks()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        self.assertAlmostEqual(self.osc.zoom_level, 64.0, places=2)
        self.assertGreaterEqual(self.osc.view_offset, 0.0)
        self.assertLess(elapsed_ms, 1500.0)

    def test_playhead_highlight_and_auto_follow(self):
        sr = 16000
        dur = 4.0
        audio = np.random.uniform(-0.5, 0.5, int(sr * dur)).astype(np.float32)
        self.osc.set_audio(audio, dur)

        # Playhead line must exist on canvas
        self.assertTrue(len(self.osc.canvas.find_withtag("playhead")) > 0)

        # Advance playhead and verify highlight index advances
        self.osc.set_playhead_time(2.0)
        idx_mid = self.osc.last_highlight_idx
        self.assertGreater(idx_mid, 0)

        # Rewind playhead and verify highlight index rewinds cleanly
        self.osc.set_playhead_time(0.2)
        self.assertLess(self.osc.last_highlight_idx, idx_mid)

        # Zoomed auto-follow
        self.osc.set_zoom(4.0)
        self.osc.view_offset = 0.0
        self.osc.set_playhead_time(3.0)
        self.assertGreater(self.osc.view_offset, 0.0)

    def test_live_recording_waveform(self):
        self.osc.begin_recording()
        self.assertTrue(self.osc._is_recording)

        buckets = [(0.2, 0.1), (0.6, 0.35), (0.9, 0.5)] * 10
        self.osc.update_recording_waveform(buckets, 0.6)
        self.assertEqual(len(self.osc._rec_buckets), 30)
        self.assertAlmostEqual(self.osc._rec_duration, 0.6, places=2)

        self.osc.end_recording()
        self.assertFalse(self.osc._is_recording)

    def test_audio_engine_recording_delta(self):
        eng = AudioEngine()
        with eng._rec_lock:
            eng.rec_sr = 16000
            eng.rec_live_envelope = [(0.1, 0.05), (0.4, 0.2), (0.8, 0.5)]
            eng.rec_total_samples = 16000

        delta1, idx1, dur1 = eng.get_recording_waveform_delta(0)
        self.assertEqual(len(delta1), 3)
        self.assertEqual(idx1, 3)
        self.assertAlmostEqual(dur1, 1.0, places=3)

        delta2, idx2, _ = eng.get_recording_waveform_delta(idx1)
        self.assertEqual(delta2, [])
        self.assertEqual(idx2, 3)

    def test_audio_engine_playback_peaks_float_frame(self):
        eng = AudioEngine()
        eng.set_audio_data(np.ones(44100, dtype=np.float32) * 0.5, 44100)
        eng.is_playing = True
        eng.current_frame = 940.8  # Float frame from 44.1kHz -> 48kHz ratio
        p_l, p_r = eng.get_playback_peaks()
        self.assertAlmostEqual(p_l, 0.5, places=3)
        self.assertGreater(p_r, 0.0)


if __name__ == "__main__":
    unittest.main()
