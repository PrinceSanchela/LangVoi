"""
Pronunciation & Accent Coaching Engine for LangVoi v2.3.0.0.
Compares learner speech against a reference audio or target transcript using
F0 pitch contour similarity, speaking rate alignment, and clarity scoring.
"""

import difflib
import numpy as np


def compare_pronunciation(
    learner_metrics: dict,
    reference_metrics: dict = None,
    learner_transcript: str = "",
    reference_transcript: str = "",
) -> dict:
    """Computes a 0-100 pronunciation & prosody match score with actionable feedback."""
    scores = []
    feedback = []

    # 1. Transcript / lexical accuracy
    if learner_transcript and reference_transcript:
        ratio = difflib.SequenceMatcher(
            None, learner_transcript.strip().lower(), reference_transcript.strip().lower()
        ).ratio()
        lex_score = round(ratio * 100.0, 1)
        scores.append(lex_score)
        if lex_score < 75.0:
            feedback.append("Articulate target words more clearly to improve recognition match.")
    else:
        lex_score = None

    # 2. Pitch (F0) & Register alignment
    l_pitch = float((learner_metrics or {}).get("avg_pitch_hz", 0.0) or 0.0)
    r_pitch = float((reference_metrics or {}).get("avg_pitch_hz", 0.0) or 0.0)
    if l_pitch > 0 and r_pitch > 0:
        diff_pct = abs(l_pitch - r_pitch) / max(1.0, r_pitch)
        pitch_score = round(max(0.0, 100.0 - diff_pct * 100.0), 1)
        scores.append(pitch_score)
        if diff_pct > 0.20:
            direction = "higher" if l_pitch < r_pitch else "lower"
            feedback.append(f"Try shifting intonation slightly {direction} (Your F0: {l_pitch:.0f} Hz vs Ref: {r_pitch:.0f} Hz).")
    else:
        pitch_score = None

    # 3. Tempo / Rhythm alignment
    l_wpm = float((learner_metrics or {}).get("tempo_wpm", 0.0) or 0.0)
    r_wpm = float((reference_metrics or {}).get("tempo_wpm", 0.0) or 0.0)
    if l_wpm > 0 and r_wpm > 0:
        wpm_diff = abs(l_wpm - r_wpm) / max(1.0, r_wpm)
        rhythm_score = round(max(0.0, 100.0 - wpm_diff * 85.0), 1)
        scores.append(rhythm_score)
        if wpm_diff > 0.25:
            pace = "faster" if l_wpm < r_wpm else "slower"
            feedback.append(f"Adjust speaking pace slightly {pace} ({l_wpm:.0f} vs {r_wpm:.0f} WPM).")
    else:
        rhythm_score = None

    # 4. Signal clarity (SNR)
    snr = float((learner_metrics or {}).get("snr_db", 20.0) or 20.0)
    clarity_score = round(float(np.clip((snr / 30.0) * 100.0, 20.0, 100.0)), 1)
    scores.append(clarity_score)

    overall = round(sum(scores) / len(scores), 1) if scores else clarity_score
    if not feedback:
        feedback.append("Great prosody, clarity, and vocal pacing!")

    return {
        "overall_score": overall,
        "lexical_score": lex_score,
        "pitch_score": pitch_score,
        "rhythm_score": rhythm_score,
        "clarity_score": clarity_score,
        "feedback": feedback,
    }
