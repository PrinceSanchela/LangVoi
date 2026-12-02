"""
LangVoi Voice Studio Pro - Dialog Modules.
"""
from .languages_dialog import show_languages_dialog
from .export_dialog import show_export_dialog
from .about_dialog import show_about_dialog, show_manual_dialog, show_license_dialog
from .help_dialog import show_help_dialog
from .telemetry_dialog import show_telemetry_consent_dialog
from .gear_dialog import show_gear_dialog
from .perks_dialog import show_perks_dialog
from .review_dialog import show_review_dialog, open_store_review, review_manager
from .store_setup_dialog import show_store_setup_dialog
from .model_manager_dialog import show_model_manager_dialog
from .live_captions_dialog import show_live_captions_overlay
from .diarization_dialog import show_diarization_dialog
from .coach_dialog import show_coach_dialog
from .romanizer_dialog import show_romanizer_dialog
from .audio_editor_dialog import show_audio_editor_dialog

__all__ = [
    "show_languages_dialog",
    "show_export_dialog",
    "show_about_dialog",
    "show_manual_dialog",
    "show_license_dialog",
    "show_help_dialog",
    "show_telemetry_consent_dialog",
    "show_gear_dialog",
    "show_perks_dialog",
    "show_review_dialog",
    "open_store_review",
    "review_manager",
    "show_store_setup_dialog",
    "show_model_manager_dialog",
    "show_live_captions_overlay",
    "show_diarization_dialog",
    "show_coach_dialog",
    "show_romanizer_dialog",
    "show_audio_editor_dialog",
]
