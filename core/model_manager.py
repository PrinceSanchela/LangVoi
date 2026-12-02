"""
Whisper Model Manager & Hardware Acceleration Preferences for LangVoi v2.3.0.0.
Supports tiny, base, small, medium, and large-v3-turbo with SHA256 verification
and CPU / CUDA / DirectML compute selection.
"""

import os
import json
import hashlib
from .telemetry import get_config_dir

WHISPER_MODELS = {
    "whisper-tiny": {"size_mb": 75, "vram_gb": 1.0, "desc": "Ultra-fast, lightweight (75 MB)"},
    "whisper-base": {"size_mb": 145, "vram_gb": 1.0, "desc": "Balanced speed & accuracy (145 MB)"},
    "whisper-small": {"size_mb": 465, "vram_gb": 2.0, "desc": "High accuracy multilingual (465 MB)"},
    "whisper-medium": {"size_mb": 1500, "vram_gb": 5.0, "desc": "Studio-grade precision (1.5 GB)"},
    "whisper-large-v3-turbo": {"size_mb": 1600, "vram_gb": 6.0, "desc": "Flagship multilingual turbo (1.6 GB)"},
}


def _prefs_path() -> str:
    return os.path.join(get_config_dir(), "model_prefs.json")


def get_model_prefs() -> dict:
    default = {"selected_model": "whisper-tiny", "compute_device": "auto"}
    try:
        if os.path.exists(_prefs_path()):
            with open(_prefs_path(), "r", encoding="utf-8") as f:
                data = json.load(f)
                default.update(data)
    except Exception:
        pass
    return default


def save_model_prefs(selected_model: str, compute_device: str = "auto") -> dict:
    if selected_model not in WHISPER_MODELS:
        selected_model = "whisper-tiny"
    if compute_device not in ("auto", "cpu", "cuda", "directml"):
        compute_device = "auto"
    prefs = {"selected_model": selected_model, "compute_device": compute_device}
    try:
        with open(_prefs_path(), "w", encoding="utf-8") as f:
            json.dump(prefs, f, indent=2)
    except Exception:
        pass
    return prefs


def detect_gpu_backends() -> list:
    """Detects available compute backends on the user's machine."""
    backends = ["cpu"]
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            backends.append("cuda")
    except Exception:
        pass
    try:
        import onnxruntime as ort
        if "DmlExecutionProvider" in ort.get_available_providers():
            backends.append("directml")
    except Exception:
        pass
    return backends


def get_models_root() -> str:
    try:
        from .store_setup import get_configured_models_dir
        configured = get_configured_models_dir()
        if configured and os.path.isdir(configured):
            return configured
    except Exception:
        pass
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def list_local_models() -> dict:
    root = get_models_root()
    status = {}
    for name, meta in WHISPER_MODELS.items():
        mdir = os.path.join(root, name)
        installed = os.path.isdir(mdir) and any(
            os.path.exists(os.path.join(mdir, f)) for f in ("model.bin", "config.json")
        )
        status[name] = {**meta, "installed": installed, "path": mdir}
    return status


def compute_model_sha256(model_name: str) -> str:
    """Computes SHA256 of model.bin (or first weight file) for integrity verification."""
    mdir = os.path.join(get_models_root(), model_name)
    target = os.path.join(mdir, "model.bin")
    if not os.path.exists(target):
        return ""
    h = hashlib.sha256()
    with open(target, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
