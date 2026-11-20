"""
Subtitle, Transcript & Batch Report Exporter for LangVoi Voice Studio Pro v2.3.0.0.
Supports SRT, WebVTT (VTT), LRC, TXT, and Batch CSV/JSON exports.
"""

import os
import re
import csv
import json


def _format_timestamp_srt(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int(round((seconds - int(seconds)) * 1000))
    if ms >= 1000:
        ms = 999
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _format_timestamp_vtt(seconds: float) -> str:
    return _format_timestamp_srt(seconds).replace(",", ".")


def _format_timestamp_lrc(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    mins = int(seconds // 60)
    secs = seconds % 60
    return f"[{mins:02d}:{secs:05.2f}]"


def _build_cue_list(lang_results: dict, total_duration: float = None) -> list:
    """Builds normalized (start_sec, end_sec, text) cues from detection results."""
    if not lang_results:
        return []

    segments = lang_results.get("timeline_segments") or []
    cues = []
    for seg in segments:
        txt = (seg.get("transcript") or seg.get("text") or "").strip()
        if not txt:
            continue
        start = float(seg.get("start_sec", 0.0))
        end = float(seg.get("end_sec", start + float(seg.get("duration_sec", 4.0))))
        if end <= start:
            end = start + 3.0
        cues.append((start, end, txt))

    if cues:
        return cues

    transcript = (lang_results.get("transcript") or "").strip()
    if not transcript or transcript.startswith("[ Offline Notice"):
        return []

    # Split transcript into readable subtitle cues
    sentences = [s.strip() for s in re.split(r'(?<=[.!?।。！？])\s+', transcript) if s.strip()]
    if not sentences:
        sentences = [transcript]

    dur = float(total_duration or lang_results.get("duration_sec") or max(4.0, len(transcript) * 0.08))
    total_chars = sum(len(s) for s in sentences) or 1
    cursor = 0.0
    for s in sentences:
        slice_dur = max(1.2, (len(s) / total_chars) * dur)
        end = min(dur, cursor + slice_dur) if cursor + slice_dur <= dur else cursor + slice_dur
        cues.append((cursor, end, s))
        cursor = end
    return cues


def export_subtitles(lang_results: dict, fmt: str = "srt", total_duration: float = None) -> str:
    """Formats language detection transcript into SRT, VTT, LRC, or TXT."""
    fmt = fmt.lower().lstrip(".")
    cues = _build_cue_list(lang_results, total_duration=total_duration)
    if not cues:
        return ""

    if fmt == "json":
        payload = {
            "primary_language": lang_results.get("primary", {}),
            "transcript": lang_results.get("transcript", ""),
            "cues": [
                {"start_sec": round(s, 3), "end_sec": round(e, 3), "text": text}
                for s, e, text in cues
            ],
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)

    if fmt == "txt":
        return "\n".join(text for _, _, text in cues) + "\n"

    if fmt == "lrc":
        return "\n".join(f"{_format_timestamp_lrc(s)}{text}" for s, _, text in cues) + "\n"

    if fmt == "vtt":
        lines = ["WEBVTT", ""]
        for i, (s, e, text) in enumerate(cues, 1):
            lines.append(f"{i}")
            lines.append(f"{_format_timestamp_vtt(s)} --> {_format_timestamp_vtt(e)}")
            lines.append(text)
            lines.append("")
        return "\n".join(lines)

    # Default: SRT
    lines = []
    for i, (s, e, text) in enumerate(cues, 1):
        lines.append(f"{i}")
        lines.append(f"{_format_timestamp_srt(s)} --> {_format_timestamp_srt(e)}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def save_subtitles(path: str, lang_results: dict, fmt: str = None, total_duration: float = None) -> str:
    """Exports subtitles/transcript to disk as UTF-8 (supports srt, vtt, lrc, txt, json, docx)."""
    if not fmt:
        fmt = os.path.splitext(path)[1].lstrip(".") or "srt"
    if fmt.lower() == "docx":
        return save_docx_transcript(path, lang_results, total_duration=total_duration)
    content = export_subtitles(lang_results, fmt=fmt, total_duration=total_duration)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def save_docx_transcript(path: str, lang_results: dict, total_duration: float = None, title: str = "LangVoi Transcript") -> str:
    """Writes a valid, dependency-free Word (.docx) transcript document."""
    import zipfile
    import xml.sax.saxutils as saxutils

    cues = _build_cue_list(lang_results, total_duration=total_duration)
    primary = (lang_results or {}).get("primary", {})
    lang_label = f"{primary.get('name', 'Unknown')} ({primary.get('probability_pct', 0)}%)"

    paragraphs = [title, f"Detected Language: {lang_label}", ""]
    for s, e, txt in cues:
        paragraphs.append(f"[{_format_timestamp_vtt(s)} -> {_format_timestamp_vtt(e)}] {txt}")
    if not cues:
        paragraphs.append((lang_results or {}).get("transcript") or "No transcript available.")

    body_xml = "".join(
        f"<w:p><w:r><w:t xml:space=\"preserve\">{saxutils.escape(p)}</w:t></w:r></w:p>"
        for p in paragraphs
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
    return path


MEDIA_EXTENSIONS = {
    ".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma", ".aiff", ".webm",
    ".mp4", ".mkv", ".mov", ".avi", ".m4v",
}


def batch_analyze_folder(folder_path: str, detector, analyzer, loader, progress_cb=None) -> list:
    """Analyzes all supported audio/video files in a folder and returns summary rows."""
    if not os.path.isdir(folder_path):
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    files = sorted(
        os.path.join(folder_path, name)
        for name in os.listdir(folder_path)
        if os.path.splitext(name)[1].lower() in MEDIA_EXTENSIONS
    )
    results = []
    total = len(files)
    for idx, fpath in enumerate(files, 1):
        if progress_cb:
            progress_cb(idx, total, os.path.basename(fpath))
        try:
            audio, sr = loader.load(fpath)
            metrics = analyzer.analyze_audio(audio, sr)
            if "error" in metrics:
                results.append({"file": os.path.basename(fpath), "error": metrics["error"]})
                continue
            lang = detector.identify_language(voice_metrics=metrics, audio_raw=audio, sr_rate=sr)
            primary = lang.get("primary", {})
            results.append({
                "file": os.path.basename(fpath),
                "duration_sec": metrics.get("duration_sec", 0),
                "language": primary.get("name", "Unknown"),
                "code": primary.get("code", ""),
                "confidence_pct": primary.get("probability_pct", 0.0),
                "avg_pitch_hz": metrics.get("avg_pitch_hz", 0),
                "snr_db": metrics.get("snr_db", 0),
                "transcript": (lang.get("transcript") or "")[:300],
            })
        except Exception as e:
            results.append({"file": os.path.basename(fpath), "error": str(e)})
    return results


def save_batch_report(path: str, rows: list):
    """Saves batch analysis results as CSV or JSON."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        return
    fieldnames = ["file", "duration_sec", "language", "code", "confidence_pct", "avg_pitch_hz", "snr_db", "transcript", "error"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
