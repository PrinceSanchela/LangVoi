"""
LangVoi Voice Studio Pro - Core DSP & Linguistic Engine Package.
"""
from .languages_db import LANGUAGES, get_language, get_all_languages_list
from .voice_analyzer import VoiceAnalyzer
from .language_detector import LanguageDetector
from .audio_engine import AudioEngine
from .audio_loader import AudioLoader
from .exporter import export_subtitles, save_subtitles, save_docx_transcript, batch_analyze_folder, save_batch_report
from .dsp_processor import master_voice_audio, normalize_loudness, spectral_noise_gate, highpass_filter, deess_filter, export_mastered_audio
from .i18n import t, get_language as get_ui_language, set_language as set_ui_language, SUPPORTED_UI_LANGUAGES
from .updater import check_for_updates
from .diarizer import diarize_segments, summarize_code_switching
from .tts_engine import speak_text
from .romanizer import romanize_text
from .coach import compare_pronunciation
from .presets import list_presets, save_preset
from .model_manager import WHISPER_MODELS, get_model_prefs, save_model_prefs, detect_gpu_backends

__all__ = [
    "LANGUAGES",
    "get_language",
    "get_all_languages_list",
    "VoiceAnalyzer",
    "LanguageDetector",
    "AudioEngine",
    "AudioLoader",
    "export_subtitles",
    "save_subtitles",
    "batch_analyze_folder",
    "save_batch_report",
    "master_voice_audio",
    "normalize_loudness",
    "spectral_noise_gate",
    "highpass_filter",
    "t",
    "get_ui_language",
    "set_ui_language",
    "SUPPORTED_UI_LANGUAGES",
    "check_for_updates",
]
