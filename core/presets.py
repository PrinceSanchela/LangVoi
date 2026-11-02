"""
DSP & Studio Preset System for LangVoi Voice Studio Pro v2.3.0.0.
Allows saving, loading, and sharing custom DSP/FFT configurations.
"""

import os
import json
from .telemetry import get_config_dir

BUILTIN_PRESETS = {
    "YouTube Studio (-14 LUFS)": {"denoise": True, "highpass": True, "deess": True, "target_lufs": -14.0},
    "Podcast Voice (-16 LUFS)": {"denoise": True, "highpass": True, "deess": True, "target_lufs": -16.0},
    "Forensic Speech": {"denoise": True, "highpass": True, "deess": False, "target_lufs": -18.0},
    "Singing Pitch Lab": {"denoise": False, "highpass": False, "deess": True, "target_lufs": -14.0},
}


def _presets_dir() -> str:
    d = os.path.join(get_config_dir(), "presets")
    os.makedirs(d, exist_ok=True)
    return d


def list_presets() -> dict:
    """Returns built-in presets merged with user-saved JSON presets."""
    presets = dict(BUILTIN_PRESETS)
    try:
        pdir = _presets_dir()
        for fname in os.listdir(pdir):
            if fname.endswith(".json"):
                try:
                    with open(os.path.join(pdir, fname), "r", encoding="utf-8") as f:
                        data = json.load(f)
                    name = data.get("name") or os.path.splitext(fname)[0]
                    presets[name] = data
                except Exception:
                    pass
    except Exception:
        pass
    return presets


def save_preset(name: str, config: dict) -> str:
    """Saves a custom DSP preset as a shareable JSON file."""
    safe = "".join(c if c.isalnum() or c in ("-", "_", " ") else "_" for c in name).strip() or "custom_preset"
    path = os.path.join(_presets_dir(), f"{safe}.json")
    payload = dict(config)
    payload["name"] = name
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return path
