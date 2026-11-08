"""
Pure-NumPy Global Audio Editing Engine for LangVoi Voice Studio Pro v2.3.0.0.
Supports non-destructive Undo-ready audio editing across all editions:
- Trim (keep range) and Cut (remove range)
- Merge / Append multiple audio or video-extracted tracks (with auto-resampling)
- Volume Gain / Boost (e.g., 50% to 400%, including 200% boost with soft-clipping)
- Fade In / Fade Out, Trim Silence, Peak Normalize, Speed Change, and Reverse
"""

import numpy as np


def _to_mono_f32(audio: np.ndarray) -> np.ndarray:
    if audio is None or len(audio) == 0:
        return np.zeros(0, dtype=np.float32)
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim > 1:
        x = np.mean(x, axis=1)
    return np.ascontiguousarray(x, dtype=np.float32)


def trim_audio(audio: np.ndarray, sr: int, start_sec: float, end_sec: float) -> np.ndarray:
    """Keeps only the audio segment between start_sec and end_sec."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0:
        return x
    s = max(0, min(len(x) - 1, int(round(float(start_sec) * sr))))
    e = max(s + 1, min(len(x), int(round(float(end_sec) * sr))))
    return np.ascontiguousarray(x[s:e], dtype=np.float32)


def cut_range(audio: np.ndarray, sr: int, start_sec: float, end_sec: float) -> np.ndarray:
    """Removes the audio segment between start_sec and end_sec and joins the rest."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0:
        return x
    s = max(0, min(len(x), int(round(float(start_sec) * sr))))
    e = max(s, min(len(x), int(round(float(end_sec) * sr))))
    if s >= e:
        return x
    left = x[:s]
    right = x[e:]
    if len(left) == 0:
        return np.ascontiguousarray(right, dtype=np.float32)
    if len(right) == 0:
        return np.ascontiguousarray(left, dtype=np.float32)
    return np.ascontiguousarray(np.concatenate([left, right]), dtype=np.float32)


def silence_range(audio: np.ndarray, sr: int, start_sec: float, end_sec: float) -> np.ndarray:
    """Mutes (zeros out) the audio segment between start_sec and end_sec without changing duration."""
    x = _to_mono_f32(audio).copy()
    if len(x) == 0 or sr <= 0:
        return x
    s = max(0, min(len(x), int(round(float(start_sec) * sr))))
    e = max(s, min(len(x), int(round(float(end_sec) * sr))))
    if e > s:
        x[s:e] = 0.0
    return np.ascontiguousarray(x, dtype=np.float32)


def resample_linear(audio: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """Resamples 1D float32 audio from src_sr to dst_sr using linear interpolation."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or src_sr <= 0 or dst_sr <= 0 or src_sr == dst_sr:
        return x
    new_len = max(1, int(round(len(x) * (float(dst_sr) / float(src_sr)))))
    old_idx = np.linspace(0.0, len(x) - 1, num=len(x), dtype=np.float64)
    new_idx = np.linspace(0.0, len(x) - 1, num=new_len, dtype=np.float64)
    return np.ascontiguousarray(np.interp(new_idx, old_idx, x), dtype=np.float32)


def merge_audio(
    audio_a: np.ndarray,
    sr_a: int,
    audio_b: np.ndarray,
    sr_b: int,
    crossfade_ms: float = 15.0,
) -> np.ndarray:
    """Appends audio_b onto audio_a, auto-resampling audio_b to sr_a if needed."""
    a = _to_mono_f32(audio_a)
    b = _to_mono_f32(audio_b)
    if len(a) == 0:
        return resample_linear(b, sr_b, sr_a) if sr_b != sr_a else b
    if len(b) == 0:
        return a
    if sr_b != sr_a:
        b = resample_linear(b, sr_b, sr_a)

    cf_samples = min(len(a), len(b), max(0, int(round((crossfade_ms / 1000.0) * sr_a))))
    if cf_samples >= 4:
        fade_out = np.linspace(1.0, 0.0, cf_samples, dtype=np.float32)
        fade_in = np.linspace(0.0, 1.0, cf_samples, dtype=np.float32)
        overlap = a[-cf_samples:] * fade_out + b[:cf_samples] * fade_in
        merged = np.concatenate([a[:-cf_samples], overlap, b[cf_samples:]])
    else:
        merged = np.concatenate([a, b])
    return np.ascontiguousarray(np.clip(merged, -1.0, 1.0), dtype=np.float32)


def adjust_volume(audio: np.ndarray, gain_pct: float = 100.0, soft_clip: bool = True) -> np.ndarray:
    """Scales audio volume cleanly by gain_pct (e.g., 200.0 for 200%) with transparent lookahead limiting."""
    from core.dsp_processor import transparent_peak_limit

    x = _to_mono_f32(audio)
    if len(x) == 0:
        return x
    factor = max(0.0, float(gain_pct) / 100.0)
    y = x * factor
    if soft_clip and np.max(np.abs(y)) > 0.96:
        return transparent_peak_limit(y, ceiling=0.96)
    return np.ascontiguousarray(np.clip(y, -1.0, 1.0), dtype=np.float32)


def fade_audio(audio: np.ndarray, sr: int, fade_in_sec: float = 0.0, fade_out_sec: float = 0.0) -> np.ndarray:
    """Applies smooth fade-in and/or fade-out ramps."""
    x = _to_mono_f32(audio).copy()
    if len(x) == 0 or sr <= 0:
        return x
    n_in = min(len(x), max(0, int(round(float(fade_in_sec) * sr))))
    if n_in > 1:
        x[:n_in] *= np.linspace(0.0, 1.0, n_in, dtype=np.float32)
    n_out = min(len(x), max(0, int(round(float(fade_out_sec) * sr))))
    if n_out > 1:
        x[-n_out:] *= np.linspace(1.0, 0.0, n_out, dtype=np.float32)
    return np.ascontiguousarray(x, dtype=np.float32)


def reverse_audio(audio: np.ndarray) -> np.ndarray:
    """Reverses the audio waveform."""
    x = _to_mono_f32(audio)
    if len(x) == 0:
        return x
    return np.ascontiguousarray(x[::-1], dtype=np.float32)


def normalize_peak(audio: np.ndarray, target_db: float = -1.0) -> np.ndarray:
    """Normalizes peak amplitude to target_db (default -1.0 dBFS)."""
    x = _to_mono_f32(audio)
    if len(x) == 0:
        return x
    peak = float(np.max(np.abs(x)))
    if peak < 1e-7:
        return x
    target_amp = 10.0 ** (float(target_db) / 20.0)
    return np.ascontiguousarray(np.clip(x * (target_amp / peak), -1.0, 1.0), dtype=np.float32)


def trim_silence(audio: np.ndarray, sr: int, threshold_db: float = -40.0, pad_ms: float = 50.0) -> np.ndarray:
    """Trims leading and trailing silence below threshold_db while keeping pad_ms."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0:
        return x
    thresh = 10.0 ** (float(threshold_db) / 20.0)
    active = np.where(np.abs(x) >= thresh)[0]
    if len(active) == 0:
        return x
    pad = int(round((pad_ms / 1000.0) * sr))
    start = max(0, int(active[0]) - pad)
    end = min(len(x), int(active[-1]) + 1 + pad)
    return np.ascontiguousarray(x[start:end], dtype=np.float32)


def change_speed(audio: np.ndarray, speed_factor: float = 1.0) -> np.ndarray:
    """Changes playback speed (0.5x to 2.0x) by resampling."""
    x = _to_mono_f32(audio)
    spd = max(0.25, min(4.0, float(speed_factor)))
    if len(x) < 2 or abs(spd - 1.0) < 1e-4:
        return x
    new_len = max(1, int(round(len(x) / spd)))
    old_idx = np.linspace(0.0, len(x) - 1, num=len(x), dtype=np.float64)
    new_idx = np.linspace(0.0, len(x) - 1, num=new_len, dtype=np.float64)
    return np.ascontiguousarray(np.interp(new_idx, old_idx, x), dtype=np.float32)


def duplicate_range(audio: np.ndarray, sr: int, start_sec: float, end_sec: float) -> np.ndarray:
    """Duplicates the selected [start_sec, end_sec] segment immediately after end_sec."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0:
        return x
    s = max(0, min(len(x), int(round(start_sec * sr))))
    e = max(s, min(len(x), int(round(end_sec * sr))))
    if e <= s:
        return x
    seg = x[s:e]
    return np.ascontiguousarray(np.concatenate([x[:e], seg, x[e:]]), dtype=np.float32)


EQ_BANDS_HZ = (80.0, 250.0, 1000.0, 3500.0, 10000.0)


def apply_eq_5band(audio: np.ndarray, sr: int, band_gains_db) -> np.ndarray:
    """Applies a smooth phase-linear 5-band FFT voice equalizer (-12 dB to +12 dB per band)."""
    x = _to_mono_f32(audio)
    if len(x) < 16 or sr <= 0:
        return x
    gains = [max(-12.0, min(12.0, float(g))) for g in band_gains_db[:5]]
    while len(gains) < 5:
        gains.append(0.0)
    if all(abs(g) < 0.05 for g in gains):
        return x

    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=1.0 / float(sr))
    log_bands = np.log10(np.array(EQ_BANDS_HZ, dtype=np.float64))
    log_freqs = np.log10(np.maximum(20.0, freqs))

    # Smooth piecewise-cosine interpolation in log-frequency space
    db_curve = np.interp(log_freqs, log_bands, gains)
    lin_curve = np.power(10.0, db_curve / 20.0)
    from core.dsp_processor import transparent_peak_limit

    out = np.fft.irfft(spec * lin_curve, n=len(x))
    return transparent_peak_limit(out.astype(np.float32), ceiling=0.96)


def insert_silence(audio: np.ndarray, sr: int, at_sec: float, silence_sec: float = 0.5) -> np.ndarray:
    """Inserts clean digital silence of silence_sec duration at at_sec."""
    x = _to_mono_f32(audio)
    if sr <= 0 or silence_sec <= 0.0:
        return x
    idx = max(0, min(len(x), int(round(float(at_sec) * sr))))
    gap = np.zeros(max(1, int(round(float(silence_sec) * sr))), dtype=np.float32)
    if len(x) == 0:
        return gap
    return np.ascontiguousarray(np.concatenate([x[:idx], gap, x[idx:]]), dtype=np.float32)


def shift_pitch(audio: np.ndarray, sr: int, semitones: float = 0.0) -> np.ndarray:
    """Shifts vocal pitch by semitones (-12 to +12) while preserving original duration."""
    x = _to_mono_f32(audio)
    st = max(-12.0, min(12.0, float(semitones)))
    if len(x) < 512 or sr <= 0 or abs(st) < 0.05:
        return x

    pitch_factor = 2.0 ** (st / 12.0)
    # 1. Time-stretch by pitch_factor via Hann-windowed OLA so resampling restores original length
    win_len = min(2048, max(256, (len(x) // 8) | 1))
    if win_len % 2 == 1:
        win_len += 1
    hop_in = win_len // 4
    hop_out = max(16, int(round(hop_in * pitch_factor)))
    hann = np.hanning(win_len).astype(np.float32)

    n_frames = max(1, (len(x) - win_len) // hop_in + 1)
    stretched_len = (n_frames - 1) * hop_out + win_len
    stretched = np.zeros(stretched_len, dtype=np.float32)
    norm = np.zeros(stretched_len, dtype=np.float32)

    for i in range(n_frames):
        s_in = i * hop_in
        s_out = i * hop_out
        frame = x[s_in : s_in + win_len]
        if len(frame) < win_len:
            frame = np.pad(frame, (0, win_len - len(frame)))
        stretched[s_out : s_out + win_len] += frame * hann
        norm[s_out : s_out + win_len] += hann * hann

    valid = norm > 1e-6
    stretched[valid] /= norm[valid]

    # 2. Resample stretched signal back to exact original len(x)
    old_idx = np.linspace(0.0, len(stretched) - 1, num=len(stretched), dtype=np.float64)
    new_idx = np.linspace(0.0, len(stretched) - 1, num=len(x), dtype=np.float64)
    out = np.interp(new_idx, old_idx, stretched).astype(np.float32)
    from core.dsp_processor import transparent_peak_limit
    return transparent_peak_limit(out, ceiling=0.96)


def apply_reverb_echo(audio: np.ndarray, sr: int, delay_ms: float = 85.0, decay: float = 0.35, wet: float = 0.25) -> np.ndarray:
    """Applies multi-tap studio room reverb & echo without muddying vocal clarity."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0 or wet <= 0.01:
        return x
    wet_clamped = max(0.0, min(0.85, float(wet)))
    dec = max(0.05, min(0.85, float(decay)))
    base_d = max(12.0, min(400.0, float(delay_ms)))

    # 4 prime-spaced studio room taps for smooth ambience
    tap_ratios = (1.0, 1.47, 2.13, 3.07)
    wet_sig = np.zeros_like(x)
    for idx, r in enumerate(tap_ratios):
        d_samp = int(round(((base_d * r) / 1000.0) * sr))
        if 0 < d_samp < len(x):
            gain = dec ** (idx + 1)
            wet_sig[d_samp:] += x[:-d_samp] * gain

    out = (1.0 - wet_clamped * 0.45) * x + wet_clamped * wet_sig
    from core.dsp_processor import transparent_peak_limit
    return transparent_peak_limit(out.astype(np.float32), ceiling=0.96)


def apply_to_selection(audio: np.ndarray, sr: int, start_sec: float, end_sec: float, fn, crossfade_ms: float = 12.0) -> np.ndarray:
    """Applies fn(segment, sr) only to [start_sec, end_sec] with smooth edge crossfades."""
    x = _to_mono_f32(audio)
    if len(x) == 0 or sr <= 0:
        return x
    s = max(0, min(len(x), int(round(start_sec * sr))))
    e = max(s, min(len(x), int(round(end_sec * sr))))
    if e - s < 16 or (s == 0 and e == len(x)):
        return fn(x, sr)

    proc = _to_mono_f32(fn(x[s:e], sr))
    cf = min(len(proc) // 4, int(round((crossfade_ms / 1000.0) * sr)))
    if cf >= 4 and len(proc) == (e - s):
        ramp = np.linspace(0.0, 1.0, cf, dtype=np.float32)
        proc[:cf] = x[s : s + cf] * (1.0 - ramp) + proc[:cf] * ramp
        proc[-cf:] = proc[-cf:] * (1.0 - ramp) + x[e - cf : e] * ramp
    return np.ascontiguousarray(np.concatenate([x[:s], proc, x[e:]]), dtype=np.float32)
