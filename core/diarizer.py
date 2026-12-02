"""
Acoustic Speaker Diarization & Code-Switching Timeline Engine for LangVoi v2.3.0.0.
Clusters speech segments by voiced-frame median pitch (F0), spectral centroid, and energy
to label "Speaker 1", "Speaker 2", etc. alongside per-segment language detection.
"""

import numpy as np


def _segment_acoustic_signature(segment_audio: np.ndarray, sr: int) -> np.ndarray:
    """Extracts a robust voiced-frame median speaker fingerprint: [log_f0, spectral_centroid, zcr]."""
    if segment_audio is None or len(segment_audio) < 512 or sr <= 0:
        return np.array([0.0, 0.0, 0.0], dtype=np.float32)

    x = segment_audio.astype(np.float32, copy=False)
    if x.ndim > 1:
        x = np.mean(x, axis=1)

    frame_len = max(256, int(0.04 * sr))
    hop = max(128, frame_len // 2)
    min_lag = max(1, int(sr / 400.0))
    max_lag = min(frame_len - 1, int(sr / 65.0))
    win = np.hanning(frame_len).astype(np.float32)
    freqs = np.fft.rfftfreq(frame_len, d=1.0 / sr)

    f0_vals, cent_vals, zcr_vals = [], [], []
    for start in range(0, max(1, len(x) - frame_len + 1), hop):
        frame = x[start:start + frame_len]
        if len(frame) < frame_len:
            break
        rms = float(np.sqrt(np.mean(frame * frame)))
        if rms < 0.012:
            continue
        zcr = float(np.mean(np.abs(np.diff(np.signbit(frame)))))
        spec = np.abs(np.fft.rfft(frame * win))
        mag_sum = float(np.sum(spec)) + 1e-8
        centroid = float(np.sum(freqs * spec) / mag_sum) / 4000.0

        f_zm = frame - np.mean(frame)
        ac = np.correlate(f_zm, f_zm, mode="full")[frame_len - 1:]
        if max_lag > min_lag and ac[0] > 1e-8:
            peak_lag = min_lag + int(np.argmax(ac[min_lag:max_lag]))
            if ac[peak_lag] / ac[0] > 0.30:
                f0 = sr / float(peak_lag)
                f0_vals.append(float(np.log2(max(60.0, f0) / 60.0)) / 3.0)
                cent_vals.append(centroid)
                zcr_vals.append(zcr * 2.0)

    if not f0_vals:
        zcr = float(np.mean(np.abs(np.diff(np.signbit(x)))))
        n_fft = min(4096, len(x))
        spec = np.abs(np.fft.rfft(x[:n_fft] * np.hanning(n_fft).astype(np.float32)))
        f_arr = np.fft.rfftfreq(n_fft, d=1.0 / sr)
        centroid = float(np.sum(f_arr * spec) / (float(np.sum(spec)) + 1e-8)) / 4000.0
        return np.array([0.35, centroid, zcr * 2.0], dtype=np.float32)

    return np.array([
        float(np.median(f0_vals)),
        float(np.median(cent_vals)),
        float(np.median(zcr_vals)),
    ], dtype=np.float32)


def diarize_segments(audio: np.ndarray, sr: int, timeline_segments: list = None, max_speakers: int = 4) -> list:
    """
    Assigns speaker labels ('Speaker 1', 'Speaker 2', ...) to timeline segments.
    If timeline_segments is None/empty, chunks audio into 3-second active windows.
    """
    if audio is None or len(audio) == 0 or sr <= 0:
        return []

    x = audio if audio.ndim == 1 else np.mean(audio, axis=1)
    total_dur = len(x) / float(sr)

    if not timeline_segments:
        step = 3.0
        timeline_segments = []
        t = 0.0
        while t < total_dur:
            end = min(total_dur, t + step)
            if end - t >= 0.5:
                timeline_segments.append({"start_sec": round(t, 2), "end_sec": round(end, 2), "duration_sec": round(end - t, 2)})
            t += step

    centroids = []
    out = []
    threshold = 0.25

    for seg in timeline_segments:
        s_idx = max(0, int(float(seg.get("start_sec", 0.0)) * sr))
        e_idx = min(len(x), int(float(seg.get("end_sec", 0.0)) * sr))
        sig = _segment_acoustic_signature(x[s_idx:e_idx], sr)

        assigned = 0
        if not centroids:
            centroids.append(sig.copy())
            assigned = 1
        else:
            dists = [float(np.linalg.norm(sig - c)) for c in centroids]
            best_idx = int(np.argmin(dists))
            if dists[best_idx] <= threshold or len(centroids) >= max_speakers:
                assigned = best_idx + 1
                centroids[best_idx] = 0.7 * centroids[best_idx] + 0.3 * sig
            else:
                centroids.append(sig.copy())
                assigned = len(centroids)

        item = dict(seg)
        item["speaker"] = f"Speaker {assigned}"
        out.append(item)

    return out


def summarize_code_switching(timeline_segments: list) -> dict:
    """Summarizes multilingual code-switching across timeline segments."""
    if not timeline_segments:
        return {"is_multilingual": False, "languages": [], "switches": 0, "summary": "Single language"}

    langs = []
    switches = 0
    prev_code = None
    for seg in timeline_segments:
        code = seg.get("code") or "unknown"
        if code in ("unknown", "instrumental"):
            continue
        if code not in langs:
            langs.append(code)
        if prev_code and code != prev_code:
            switches += 1
        prev_code = code

    return {
        "is_multilingual": len(langs) > 1,
        "languages": langs,
        "switches": switches,
        "summary": f"Code-switching detected ({len(langs)} languages, {switches} transitions)" if len(langs) > 1 else f"Monolingual ({langs[0] if langs else 'unknown'})",
    }
