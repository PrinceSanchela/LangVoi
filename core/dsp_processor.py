"""
Pure-NumPy Real-Time DSP Mastering & Noise Reduction Engine for LangVoi v2.3.0.0.
Provides high-pass rumble removal, spectral noise gating, and -14 LUFS loudness normalization.
"""

import numpy as np


def highpass_filter(audio: np.ndarray, sr: int, cutoff_hz: float = 80.0) -> np.ndarray:
    """Applies a fast FFT-based high-pass filter to remove sub-80Hz mic rumble and DC offset."""
    if audio is None or len(audio) < 16 or sr <= 0:
        return audio
    x = audio.astype(np.float32, copy=False)
    if x.ndim == 1:
        freqs = np.fft.rfftfreq(len(x), d=1.0 / sr)
        spec = np.fft.rfft(x)
        # Smooth transition around cutoff
        mask = np.clip((freqs - cutoff_hz * 0.7) / max(1.0, cutoff_hz * 0.6), 0.0, 1.0)
        return np.fft.irfft(spec * mask, n=len(x)).astype(np.float32)

    channels = [highpass_filter(x[:, ch], sr, cutoff_hz=cutoff_hz) for ch in range(x.shape[1])]
    return np.stack(channels, axis=1).astype(np.float32)


def spectral_noise_gate(audio: np.ndarray, sr: int, reduction_strength: float = 0.75) -> np.ndarray:
    """Reduces stationary background hiss/fan noise using adaptive frame-level spectral gating."""
    if audio is None or len(audio) < 1024 or sr <= 0:
        return audio
    if audio.ndim > 1:
        channels = [spectral_noise_gate(audio[:, ch], sr, reduction_strength) for ch in range(audio.shape[1])]
        return np.stack(channels, axis=1).astype(np.float32)

    x = audio.astype(np.float32, copy=False)
    n_fft = 1024
    hop = 256
    win = np.hanning(n_fft).astype(np.float32)

    pad_len = (hop - (len(x) - n_fft) % hop) % hop if len(x) >= n_fft else (n_fft - len(x))
    x_pad = np.pad(x, (0, pad_len), mode="constant")
    n_frames = 1 + (len(x_pad) - n_fft) // hop
    if n_frames <= 1:
        return x

    frames = np.lib.stride_tricks.as_strided(
        x_pad,
        shape=(n_frames, n_fft),
        strides=(x_pad.strides[0] * hop, x_pad.strides[0]),
    ) * win

    spec = np.fft.rfft(frames, axis=1)
    mag = np.abs(spec)
    # Estimate noise floor from quietest 15% of frames
    frame_energy = np.mean(mag ** 2, axis=1)
    quiet_count = max(1, int(n_frames * 0.15))
    quiet_idx = np.argsort(frame_energy)[:quiet_count]
    noise_floor = np.median(mag[quiet_idx], axis=0, keepdims=True) * 1.35

    gain = np.clip((mag - reduction_strength * noise_floor) / (mag + 1e-8), 0.12, 1.0)
    clean_frames = np.fft.irfft(spec * gain, n=n_fft, axis=1) * win

    out = np.zeros(len(x_pad), dtype=np.float32)
    norm = np.zeros(len(x_pad), dtype=np.float32)
    win_sq = win ** 2
    for i in range(n_frames):
        pos = i * hop
        out[pos:pos + n_fft] += clean_frames[i]
        norm[pos:pos + n_fft] += win_sq

    out = out / np.maximum(norm, 1e-6)
    return out[:len(x)].astype(np.float32)


def transparent_peak_limit(audio: np.ndarray, ceiling: float = 0.96, hop: int = 128) -> np.ndarray:
    """Transparent lookahead envelope peak limiter without waveshaping harmonic distortion."""
    if audio is None or len(audio) == 0:
        return audio
    y = np.asarray(audio, dtype=np.float32)
    abs_y = np.abs(y)
    if float(np.max(abs_y)) <= ceiling:
        return np.ascontiguousarray(y, dtype=np.float32)

    n = len(abs_y)
    if n < hop * 2:
        gain = min(1.0, ceiling / max(1e-7, float(np.max(abs_y))))
        return np.ascontiguousarray(np.clip(y * gain, -ceiling, ceiling), dtype=np.float32)

    pad = (-n) % hop
    padded = np.pad(abs_y, (0, pad), mode="edge") if pad else abs_y
    blk_max = np.max(padded.reshape(-1, hop), axis=1).astype(np.float64)
    # Smooth lookahead attack + natural release envelope across ~15-20ms
    for _ in range(5):
        blk_max[1:] = np.maximum(blk_max[1:], blk_max[:-1] * 0.88)
        blk_max[:-1] = np.maximum(blk_max[:-1], blk_max[1:] * 0.72)

    blk_centers = np.arange(len(blk_max), dtype=np.float64) * hop + (hop * 0.5)
    env = np.maximum(abs_y, np.interp(np.arange(n, dtype=np.float64), blk_centers, blk_max))
    gain_env = np.minimum(1.0, float(ceiling) / np.maximum(1e-7, env)).astype(np.float32)
    return np.ascontiguousarray(np.clip(y * gain_env, -1.0, 1.0), dtype=np.float32)


def normalize_loudness(audio: np.ndarray, target_lufs: float = -14.0, peak_ceiling_db: float = -1.0) -> np.ndarray:
    """Normalizes audio to target integrated loudness (~LUFS) with a transparent lookahead peak limiter."""
    if audio is None or len(audio) == 0:
        return audio
    x = audio.astype(np.float32, copy=True)
    rms = float(np.sqrt(np.mean(x ** 2)))
    if rms < 1e-7:
        return x

    current_db = 20.0 * np.log10(rms)
    gain_db = np.clip(target_lufs - current_db, -18.0, 24.0)
    x *= float(10.0 ** (gain_db / 20.0))

    ceiling = float(10.0 ** (peak_ceiling_db / 20.0))
    return transparent_peak_limit(x, ceiling=ceiling)


def deess_filter(audio: np.ndarray, sr: int, threshold: float = 0.25) -> np.ndarray:
    """Softly attenuates harsh 5-9 kHz sibilance ('s'/'sh' peaks) without dulling speech."""
    if audio is None or len(audio) < 64 or sr <= 18000:
        return audio
    x = audio.astype(np.float32, copy=False)
    if x.ndim > 1:
        return np.stack([deess_filter(x[:, c], sr, threshold) for c in range(x.shape[1])], axis=1).astype(np.float32)

    freqs = np.fft.rfftfreq(len(x), d=1.0 / sr)
    spec = np.fft.rfft(x)
    sibilant_mask = (freqs >= 5000.0) & (freqs <= 9000.0)
    sib_energy = np.sqrt(np.mean(np.abs(spec[sibilant_mask]) ** 2) + 1e-9)
    total_energy = np.sqrt(np.mean(np.abs(spec) ** 2) + 1e-9)
    if sib_energy > threshold * total_energy:
        spec[sibilant_mask] *= 0.65
        return np.fft.irfft(spec, n=len(x)).astype(np.float32)
    return x


def master_voice_audio(
    audio: np.ndarray,
    sr: int,
    denoise: bool = True,
    highpass: bool = True,
    deess: bool = True,
    target_lufs: float = -14.0,
) -> np.ndarray:
    """Runs the complete 1-click LangVoi voice mastering chain."""
    out = audio.astype(np.float32, copy=True)
    if highpass:
        out = highpass_filter(out, sr, cutoff_hz=80.0)
    if denoise:
        out = spectral_noise_gate(out, sr, reduction_strength=0.75)
    if deess:
        out = deess_filter(out, sr)
    out = normalize_loudness(out, target_lufs=target_lufs)
    return out


def export_mastered_audio(path: str, audio: np.ndarray, sr: int) -> str:
    """Exports mastered float32 audio to WAV, FLAC, or MP3."""
    import os
    ext = os.path.splitext(path)[1].lower()
    if ext in (".wav", ".flac", ".ogg"):
        import soundfile as sf
        sf.write(path, np.clip(audio, -1.0, 1.0), int(sr))
        return path
    if ext == ".mp3":
        import av
        mono = audio if audio.ndim == 1 else np.mean(audio, axis=1)
        pcm = (np.clip(mono, -1.0, 1.0) * 32767.0).astype(np.int16)
        container = av.open(path, mode="w")
        try:
            stream = container.add_stream("mp3", rate=int(sr))
            frame = av.AudioFrame.from_ndarray(pcm.reshape(1, -1), format="s16", layout="mono")
            frame.sample_rate = int(sr)
            for packet in stream.encode(frame):
                container.mux(packet)
            for packet in stream.encode(None):
                container.mux(packet)
        finally:
            container.close()
        return path
    import soundfile as sf
    sf.write(path, np.clip(audio, -1.0, 1.0), int(sr))
    return path
