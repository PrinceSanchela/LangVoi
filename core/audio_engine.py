"""
Audio Engine for LangVoi Voice Studio Pro.
High-Performance Real-Time Streaming Audio I/O Engine using SoundDevice.
Provides instant volume changes, sub-millisecond seeking, frame-accurate
playhead tracking, and live microphone capture streams.
"""

import time
import threading
import re
import numpy as np
import sounddevice as sd


class AudioEngine:
    """Core native high-performance audio streaming engine."""

    def __init__(self):
        # Playback State
        self.audio_raw = None
        self.sr = 44100
        self.duration = 0.0
        self.is_playing = False
        self.is_looping = False
        self.current_frame = 0
        self.playback_rate = 1.0
        self.volume = 1.0
        self.is_muted = False
        self.output_device_id = None  # None = Auto-detect system default speaker

        self.out_stream = None
        self.stream_lock = threading.Lock()
        self.on_ended_cb = None

        # Recording State
        self.is_recording = False
        self.is_rec_paused = False
        self.rec_frames = []
        self.rec_live_envelope = []
        self.rec_total_samples = 0
        self._rec_lock = threading.Lock()
        self.rec_stream = None
        self.rec_start_time = 0.0
        self.on_live_peak_cb = None
        self.input_device_id = None  # None = Auto-detect system default microphone
        self.live_rec_peak = 0.0

    def set_audio_data(self, audio: np.ndarray, sr: int):
        """Set new audio data and reset playhead."""
        self.stop_playback()
        with self.stream_lock:
            # Flatten to 1D mono if needed
            if audio.ndim > 1:
                audio = np.mean(audio, axis=1)
            self.audio_raw = np.ascontiguousarray(audio, dtype=np.float32)
            self.sr = int(sr)
            self.duration = float(len(self.audio_raw)) / float(self.sr)
            self.current_frame = 0

    def play(self, on_ended_callback=None):
        """Start or resume real-time audio playback."""
        if self.audio_raw is None or len(self.audio_raw) == 0:
            return

        if on_ended_callback:
            self.on_ended_cb = on_ended_callback

        with self.stream_lock:
            if self.current_frame >= len(self.audio_raw):
                self.current_frame = 0

            if self.is_playing and self.out_stream and self.out_stream.active:
                return

            self.is_playing = True
            self._start_stream()

    def _start_stream(self):
        """Helper to create and activate output stream with auto/manual speaker device support."""
        if self.out_stream:
            try:
                self.out_stream.stop()
                self.out_stream.close()
            except Exception:
                pass
            self.out_stream = None

        dev = self.output_device_id
        if dev is None or dev == "auto" or str(dev).lower() == "none":
            try:
                def_dev = self.get_default_output_device()
                dev = def_dev["id"] if def_dev else None
            except Exception:
                dev = None
        else:
            try:
                dev = int(dev)
            except Exception:
                dev = None

        # Determine native supported sample rate for output device
        stream_sr = 48000
        if dev is not None:
            try:
                d_info = sd.query_devices(dev)
                stream_sr = int(d_info.get("default_samplerate", 48000))
            except Exception:
                stream_sr = 48000
        else:
            try:
                def_out_idx = sd.default.device[1]
                if def_out_idx >= 0:
                    d_info = sd.query_devices(def_out_idx)
                    stream_sr = int(d_info.get("default_samplerate", 48000))
            except Exception:
                stream_sr = 48000

        self.stream_sr = stream_sr

        # Output channel count (1 or 2)
        out_ch = 1
        try:
            sd.check_output_settings(device=dev, channels=1, samplerate=stream_sr)
        except Exception:
            try:
                sd.check_output_settings(device=dev, channels=2, samplerate=stream_sr)
                out_ch = 2
            except Exception:
                out_ch = 1

        self.out_ch = out_ch

        try:
            self.out_stream = sd.OutputStream(
                device=dev,
                samplerate=stream_sr,
                channels=out_ch,
                dtype="float32",
                blocksize=1024,
                callback=self._audio_callback
            )
            self.out_stream.start()
        except Exception:
            try:
                self.out_stream = sd.OutputStream(
                    samplerate=stream_sr,
                    channels=out_ch,
                    dtype="float32",
                    blocksize=1024,
                    callback=self._audio_callback
                )
                self.out_stream.start()
            except Exception:
                pass

    def set_output_device(self, device_id):
        """Sets the audio output device (speaker/headphones). None = Auto-detect system default."""
        self.output_device_id = device_id
        with self.stream_lock:
            if self.is_playing:
                self._start_stream()

    def set_input_device(self, device_id):
        """Sets the audio recording input device (microphone). None = Auto-detect system default."""
        self.input_device_id = device_id

    def step_forward(self, delta: float = 5.0) -> float:
        """Navigates audio forward by delta seconds (music player control)."""
        cur = self.get_current_time()
        target = min(self.duration, cur + delta)
        self.seek(target, start_play=self.is_playing)
        return target

    def step_backward(self, delta: float = 5.0) -> float:
        """Navigates audio backward by delta seconds (music player control)."""
        cur = self.get_current_time()
        target = max(0.0, cur - delta)
        self.seek(target, start_play=self.is_playing)
        return target

    def _audio_callback(self, outdata, frames, time_info, status):
        """Low-latency real-time callback with vector-accelerated sample rate matching."""
        with self.stream_lock:
            if not self.is_playing or self.audio_raw is None:
                outdata.fill(0)
                return

            cf = self.current_frame
            total = len(self.audio_raw)

            if cf >= total:
                if self.is_looping:
                    self.current_frame = 0
                    cf = 0
                else:
                    outdata.fill(0)
                    self.is_playing = False
                    self.current_frame = 0
                    if self.on_ended_cb:
                        threading.Thread(target=self.on_ended_cb, daemon=True).start()
                    return

            stream_sr = getattr(self, "stream_sr", 48000)
            ratio = (float(self.sr) * self.playback_rate) / float(stream_sr) if stream_sr > 0 else 1.0

            avail = int((total - cf) / ratio) if ratio > 0 else 0
            take = min(frames, max(0, avail))
            vol = 0.0 if self.is_muted else self.volume

            if take > 0:
                if abs(ratio - 1.0) < 0.001:
                    src_chunk = self.audio_raw[int(cf) : int(cf) + take] * vol
                    if getattr(self, "out_ch", 1) == 2:
                        outdata[:take, 0] = src_chunk
                        outdata[:take, 1] = src_chunk
                    else:
                        outdata[:take, 0] = src_chunk
                    self.current_frame += take
                else:
                    i_start = int(cf)
                    i_end = min(total, int(cf + take * ratio) + 2)
                    seg = self.audio_raw[i_start:i_end]
                    if len(seg) > 1:
                        local_indices = (cf - i_start) + np.arange(take, dtype="float32") * ratio
                        src_chunk = np.interp(local_indices, np.arange(len(seg), dtype="float32"), seg) * vol
                    elif len(seg) == 1:
                        src_chunk = np.full(take, float(seg[0]) * vol, dtype="float32")
                    else:
                        src_chunk = np.zeros(take, dtype="float32")
                    if getattr(self, "out_ch", 1) == 2:
                        outdata[:take, 0] = src_chunk
                        outdata[:take, 1] = src_chunk
                    else:
                        outdata[:take, 0] = src_chunk
                    self.current_frame += take * ratio

            if take < frames:
                outdata[take:].fill(0)
                if self.is_looping:
                    self.current_frame = 0
                else:
                    self.is_playing = False
                    self.current_frame = 0
                    if self.on_ended_cb:
                        threading.Thread(target=self.on_ended_cb, daemon=True).start()

    def pause(self):
        """Pause playback without resetting frame position."""
        with self.stream_lock:
            self.is_playing = False
            if self.out_stream:
                try:
                    self.out_stream.stop()
                    self.out_stream.close()
                except Exception:
                    pass
                self.out_stream = None

    def stop_playback(self):
        """Stop playback and rewind to beginning."""
        with self.stream_lock:
            self.is_playing = False
            self.current_frame = 0
            if self.out_stream:
                try:
                    self.out_stream.stop()
                    self.out_stream.close()
                except Exception:
                    pass
                self.out_stream = None

    def seek(self, seconds: float, start_play: bool = False):
        """Instantaneously seek to requested seconds."""
        if self.audio_raw is None or len(self.audio_raw) == 0:
            return

        target_frame = int(seconds * self.sr)
        with self.stream_lock:
            self.current_frame = max(0, min(len(self.audio_raw) - 1, target_frame))

        if start_play and not self.is_playing:
            self.play(self.on_ended_cb)

    def set_volume(self, val: float):
        """Instantly update volume multiplier (0.0 to 1.0)."""
        self.volume = max(0.0, min(1.0, float(val)))

    def set_speed(self, speed: float):
        """Change playback speed seamlessly."""
        self.playback_rate = max(0.25, min(4.0, float(speed)))
        with self.stream_lock:
            if self.is_playing:
                self._start_stream()

    def get_current_time(self) -> float:
        """Return frame-accurate audio position in seconds."""
        if self.sr <= 0:
            return 0.0
        with self.stream_lock:
            return min(self.duration, float(self.current_frame) / float(self.sr))

    def get_playback_peaks(self) -> tuple[float, float]:
        """Return real-time stereo VU peaks."""
        if not self.is_playing or self.audio_raw is None:
            return 0.0, 0.0

        with self.stream_lock:
            cf = int(self.current_frame)
            total = len(self.audio_raw)
            if 0 <= cf < total:
                chunk = self.audio_raw[cf : min(total, cf + 1024)]
                if len(chunk) > 0:
                    vol = 0.0 if self.is_muted else self.volume
                    p = float(np.max(np.abs(chunk))) * vol
                    return p, p * 0.94
        return 0.0, 0.0

    # =========================================================================
    # RECORDING
    # =========================================================================
    def start_recording(self, device_id=None, live_peak_callback=None):
        self.stop_playback()
        self.is_recording = True
        self.is_rec_paused = False
        self.rec_frames = []
        with self._rec_lock:
            self.rec_live_envelope = []
            self.rec_total_samples = 0
        self.live_rec_peak = 0.0
        self.rec_start_time = time.time()
        self.on_live_peak_cb = live_peak_callback

        target_dev = device_id if device_id is not None else self.input_device_id
        if target_dev is None or target_dev == "auto" or str(target_dev).lower() == "none":
            try:
                def_dev = self.get_default_input_device()
                target_dev = def_dev["id"] if def_dev else None
            except Exception:
                target_dev = None
        else:
            try:
                target_dev = int(target_dev)
            except Exception:
                target_dev = None

        # Determine native supported sample rate for input device
        rec_sr = 48000
        if target_dev is not None:
            try:
                d_info = sd.query_devices(target_dev)
                rec_sr = int(d_info.get("default_samplerate", 48000))
            except Exception:
                rec_sr = 48000
        else:
            try:
                def_in_idx = sd.default.device[0]
                if def_in_idx >= 0:
                    d_info = sd.query_devices(def_in_idx)
                    rec_sr = int(d_info.get("default_samplerate", 48000))
            except Exception:
                rec_sr = 48000

        self.rec_sr = rec_sr

        # Determine channel count (1 or 2) supported by device
        rec_ch = 1
        try:
            sd.check_input_settings(device=target_dev, channels=1, samplerate=rec_sr)
        except Exception:
            try:
                sd.check_input_settings(device=target_dev, channels=2, samplerate=rec_sr)
                rec_ch = 2
            except Exception:
                rec_ch = 1

        self.rec_ch = rec_ch

        def _callback(indata, frames, time_info, status):
            if self.is_recording and not self.is_rec_paused:
                if rec_ch > 1 and indata.shape[1] > 1:
                    mono = np.mean(indata, axis=1, keepdims=True)
                else:
                    mono = indata
                self.rec_frames.append(mono.copy())
                flat = mono.reshape(-1)
                peak = float(np.max(np.abs(flat))) if len(flat) > 0 else 0.0
                self.live_rec_peak = peak

                # Subdivide block into ~20ms buckets for crisp live waveform rendering
                sr_cur = max(1, getattr(self, "rec_sr", 48000))
                bucket_sz = max(256, int(sr_cur * 0.02))
                n_samples = len(flat)
                buckets = []
                if n_samples > 0:
                    if n_samples <= bucket_sz:
                        rm = float(np.sqrt(np.mean(flat * flat)))
                        buckets.append((peak, rm))
                    else:
                        n_b = n_samples // bucket_sz
                        trimmed = flat[: n_b * bucket_sz].reshape(n_b, bucket_sz)
                        pks = np.max(np.abs(trimmed), axis=1)
                        rms_arr = np.sqrt(np.mean(trimmed * trimmed, axis=1))
                        buckets = list(zip(pks.tolist(), rms_arr.tolist()))
                with self._rec_lock:
                    self.rec_live_envelope.extend(buckets)
                    self.rec_total_samples += n_samples

                if self.on_live_peak_cb:
                    try:
                        self.on_live_peak_cb(peak, flat)
                    except Exception:
                        pass

        # Try waterfall stream initialization for rock-solid hardware compatibility
        stream_opened = False
        candidates_to_try = [
            (target_dev, rec_ch, rec_sr),
            (target_dev, 1, rec_sr),
            (target_dev, 1, 48000),
            (target_dev, 1, 44100),
            (None, 1, rec_sr),
            (None, 1, 48000),
            (None, 1, 44100)
        ]
        for c_dev, c_ch, c_sr in candidates_to_try:
            try:
                self.rec_stream = sd.InputStream(
                    device=c_dev, channels=c_ch, samplerate=c_sr, dtype="float32", callback=_callback
                )
                self.rec_stream.start()
                self.rec_sr = c_sr
                self.rec_ch = c_ch
                stream_opened = True
                break
            except Exception:
                continue

        if not stream_opened:
            self.is_recording = False

    def get_recording_peak(self) -> float:
        """Returns the latest microphone live peak amplitude (0.0 to 1.0)."""
        return getattr(self, "live_rec_peak", 0.0)

    def get_recording_waveform_delta(self, since_idx: int = 0) -> tuple[list, int, float]:
        """Thread-safely returns new (peak, rms) buckets since since_idx, total count, and duration."""
        with self._rec_lock:
            sr = max(1, getattr(self, "rec_sr", 48000))
            dur = float(self.rec_total_samples) / float(sr)
            total = len(self.rec_live_envelope)
            if since_idx < total:
                return self.rec_live_envelope[since_idx:], total, dur
            return [], total, dur

    def stop_recording(self) -> tuple[np.ndarray, int]:
        if not self.is_recording:
            return None, getattr(self, "rec_sr", 48000)
        self.is_recording = False
        if self.rec_stream:
            try:
                self.rec_stream.stop()
                self.rec_stream.close()
            except Exception:
                pass
            self.rec_stream = None

        rec_sr = getattr(self, "rec_sr", 48000)
        if self.rec_frames:
            recorded = np.concatenate(self.rec_frames, axis=0).flatten()
            self.set_audio_data(recorded, rec_sr)
            return recorded, rec_sr
        return None, rec_sr

    def discard_recording(self):
        self.is_recording = False
        if self.rec_stream:
            try:
                self.rec_stream.stop()
                self.rec_stream.close()
            except Exception:
                pass
            self.rec_stream = None
        self.rec_frames = []

    @staticmethod
    def _clean_device_name(raw_name: str) -> str:
        """Removes low-level driver noise, trademarks, and host API tags from device names."""
        if not raw_name:
            return "Audio Device"
        name = raw_name
        for token in ["(R)", "(TM)", "High Definition Audio", "Windows WDM-KS", "DirectSound", "WASAPI", "MME"]:
            name = name.replace(token, "")
        name = re.sub(r"\s+", " ", name).strip()
        return name

    @staticmethod
    def _extract_badge_name(name: str, kind: str = "mic") -> str:
        """Extracts a clean, professional DAW hardware badge name for UI buttons."""
        if not name or "auto" in name.lower():
            return "Auto Default"
        lower = name.lower()
        if "iriun" in lower:
            return "Iriun Webcam"
        elif "realtek" in lower and ("array" in lower or "mic" in lower):
            return "Realtek Mic"
        elif "realtek" in lower and ("speaker" in lower or "output" in lower):
            return "Realtek Spk"
        elif "shure" in lower:
            return "Shure Mic"
        elif "focusrite" in lower or "scarlett" in lower:
            return "Scarlett"
        elif "elgato" in lower:
            return "Elgato Wave"
        elif "rode" in lower or "røde" in lower:
            return "Røde Mic"
        elif "yeti" in lower:
            return "Blue Yeti"
        elif "hyperx" in lower:
            return "HyperX Mic"
        elif "headset" in lower:
            return "Headset"
        elif "headphone" in lower:
            return "Headphones"
        elif "speaker" in lower:
            return "Speakers"
        elif "mic" in lower:
            return "Microphone"
        cleaned = re.sub(r"^(Microphone|Speakers)\s*\((.*?)\)$", r"\2", name).strip()
        return cleaned[:16] if len(cleaned) > 16 else cleaned

    @classmethod
    def get_input_devices(cls):
        """Returns verified, active, workable physical microphone hardware on user's system.
        Strictly excludes disconnected Bluetooth drivers, WDM-KS kernel streaming,
        internal SST DSP pins, MIDI, unplugged jacks, and dummy sound mappers."""
        devices = []
        try:
            dev_list = sd.query_devices()
            host_apis = sd.query_hostapis()
            
            filter_patterns = [
                r"microsoft sound mapper",
                r"primary sound",
                r"stereo mix",
                r"what u hear",
                r"wave out mix",
                r"loopback",
                r"@system32",
                r"\.sys",
                r"bthhfenum",
                r"drivers",
                r"with sst",
                r"frontmic",
                r"midi",
                r"input\s*\(\s*\)",
                r"output\s*\(\s*\)",
                r"pc speaker"
            ]

            # Prefer Windows WASAPI: the only Windows API that queries MMDeviceAPI for active endpoints
            wasapi_api = next((h for h in host_apis if "WASAPI" in h["name"]), None)
            if wasapi_api and wasapi_api.get("devices"):
                target_api_ids = [wasapi_api["devices"]] if isinstance(wasapi_api["devices"], int) else wasapi_api["devices"]
                def_idx = wasapi_api.get("default_input_device", -1)
            else:
                target_api_ids = list(range(len(dev_list)))
                def_idx = sd.default.device[0]

            candidates = []
            for idx in target_api_ids:
                if idx < 0 or idx >= len(dev_list):
                    continue
                dev = dev_list[idx]
                api_name = host_apis[dev["hostapi"]]["name"]

                # Never allow WDM-KS kernel filter pins
                if "WDM-KS" in api_name:
                    continue

                chans = dev.get("max_input_channels", 0)
                if chans <= 0:
                    continue

                raw_name = dev.get("name", "").strip()
                name_lower = raw_name.lower()
                if any(re.search(pat, name_lower) for pat in filter_patterns):
                    continue

                # Actively verify hardware is functional and operable
                sr = int(dev.get("default_samplerate", 44100))
                try:
                    sd.check_input_settings(device=idx, channels=1, samplerate=sr)
                except Exception:
                    continue

                clean = cls._clean_device_name(raw_name)
                is_virtual = any(v in name_lower for v in ["iriun", "droidcam", "cable", "virtual", "obs", "voicemeeter", "vban"])
                type_tag = "Virtual Stream" if is_virtual else "Physical Hardware"
                badge = cls._extract_badge_name(clean, "mic")

                candidates.append({
                    "id": idx,
                    "name": raw_name,
                    "clean_name": clean,
                    "badge_name": badge,
                    "type_tag": type_tag,
                    "is_virtual": is_virtual,
                    "hostapi": api_name,
                    "channels": chans,
                    "default_samplerate": sr,
                    "is_default": (idx == def_idx),
                    "is_recommended": False
                })

            # If default is virtual (like Iriun webcam when phone is offline), prioritize physical hardware!
            physical_devs = [c for c in candidates if not c.get("is_virtual")]
            if physical_devs:
                for c in candidates:
                    c["is_recommended"] = (c["id"] == physical_devs[0]["id"])
            elif candidates:
                candidates[0]["is_recommended"] = True

            candidates.sort(key=lambda x: (not x.get("is_recommended", False), x.get("is_virtual", False), x["clean_name"]))
            devices = candidates
        except Exception:
            devices = [{
                "id": None, "name": "Default Microphone", "clean_name": "Default Microphone",
                "badge_name": "Auto Default", "hostapi": "System", "channels": 1,
                "default_samplerate": 48000, "is_default": True, "is_recommended": True,
                "is_virtual": False, "type_tag": "Physical Hardware"
            }]
        return devices

    @classmethod
    def get_output_devices(cls):
        """Returns verified, active, workable physical speaker/headphone hardware on user's system.
        Strictly excludes disconnected Bluetooth drivers, WDM-KS kernel streaming,
        internal SST DSP pins, MIDI, unplugged jacks, and dummy sound mappers."""
        devices = []
        try:
            dev_list = sd.query_devices()
            host_apis = sd.query_hostapis()

            filter_patterns = [
                r"microsoft sound mapper",
                r"primary sound",
                r"stereo mix",
                r"what u hear",
                r"wave out mix",
                r"loopback",
                r"@system32",
                r"\.sys",
                r"bthhfenum",
                r"drivers",
                r"with sst",
                r"frontmic",
                r"midi",
                r"input\s*\(\s*\)",
                r"output\s*\(\s*\)",
                r"pc speaker"
            ]

            # Prefer Windows WASAPI: the only Windows API that queries MMDeviceAPI for active endpoints
            wasapi_api = next((h for h in host_apis if "WASAPI" in h["name"]), None)
            if wasapi_api and wasapi_api.get("devices"):
                target_api_ids = [wasapi_api["devices"]] if isinstance(wasapi_api["devices"], int) else wasapi_api["devices"]
                def_idx = wasapi_api.get("default_output_device", -1)
            else:
                target_api_ids = list(range(len(dev_list)))
                def_idx = sd.default.device[1]

            candidates = []
            for idx in target_api_ids:
                if idx < 0 or idx >= len(dev_list):
                    continue
                dev = dev_list[idx]
                api_name = host_apis[dev["hostapi"]]["name"]

                # Never allow WDM-KS kernel filter pins
                if "WDM-KS" in api_name:
                    continue

                chans = dev.get("max_output_channels", 0)
                if chans <= 0:
                    continue

                raw_name = dev.get("name", "").strip()
                name_lower = raw_name.lower()
                if any(re.search(pat, name_lower) for pat in filter_patterns):
                    continue

                # Actively verify hardware is functional and operable
                sr = int(dev.get("default_samplerate", 44100))
                try:
                    sd.check_output_settings(device=idx, channels=min(2, chans), samplerate=sr)
                except Exception:
                    continue

                clean = cls._clean_device_name(raw_name)
                candidates.append({
                    "id": idx,
                    "name": raw_name,
                    "clean_name": clean,
                    "badge_name": cls._extract_badge_name(clean, "spk"),
                    "hostapi": api_name,
                    "channels": chans,
                    "default_samplerate": sr,
                    "is_default": (idx == def_idx)
                })

            if candidates and not any(c["is_default"] for c in candidates):
                candidates[0]["is_default"] = True

            candidates.sort(key=lambda x: (not x["is_default"], x["clean_name"]))
            devices = candidates
        except Exception:
            devices = [{
                "id": None, "name": "Default Speaker", "clean_name": "Default Speaker",
                "badge_name": "Auto Default", "hostapi": "System", "channels": 2,
                "default_samplerate": 44100, "is_default": True
            }]
        return devices

    @classmethod
    def get_default_input_device(cls):
        """Returns the detected default microphone device dictionary (prefers active physical hardware)."""
        devs = cls.get_input_devices()
        for d in devs:
            if d.get("is_recommended"):
                return d
        for d in devs:
            if d.get("is_default"):
                return d
        return devs[0] if devs else None

    @classmethod
    def get_default_output_device(cls):
        """Returns the detected default speaker/headphones device dictionary."""
        devs = cls.get_output_devices()
        for d in devs:
            if d.get("is_default"):
                return d
        return devs[0] if devs else None
