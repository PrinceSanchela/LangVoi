"""
Command-Line Interface (CLI) for LangVoi Voice Studio Pro v2.3.0.0.
Usage:
  langvoi-cli analyze <file_or_folder> --export csv|json|srt|vtt|docx --out <output_path>
"""

import os
import sys
import json
import argparse
from .audio_loader import AudioLoader
from .voice_analyzer import VoiceAnalyzer
from .language_detector import LanguageDetector
from .exporter import save_subtitles, batch_analyze_folder, save_batch_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="langvoi-cli", description="LangVoi Voice Studio Pro v2.3.0.0 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="Analyze an audio/video file or folder")
    p_an.add_argument("target", help="Path to media file or folder")
    p_an.add_argument("--export", choices=["json", "csv", "srt", "vtt", "txt", "lrc", "docx"], default="json")
    p_an.add_argument("--out", default="", help="Optional output file path")

    args = parser.parse_args(argv)
    detector = LanguageDetector()

    if args.command == "analyze":
        target = args.target
        if os.path.isdir(target):
            rows = batch_analyze_folder(target, detector, VoiceAnalyzer, AudioLoader)
            out_path = args.out or os.path.join(target, f"langvoi_batch.{args.export if args.export in ('csv', 'json') else 'csv'}")
            save_batch_report(out_path, rows)
            print(f"Batch complete ({len(rows)} files) -> {out_path}")
            return 0

        if not os.path.exists(target):
            print(f"Error: File not found: {target}", file=sys.stderr)
            return 1

        audio, sr = AudioLoader.load(target)
        metrics = VoiceAnalyzer.analyze_audio(audio, sr)
        lang = detector.identify_language(voice_metrics=metrics, audio_raw=audio, sr_rate=sr)

        if args.out:
            if args.export in ("srt", "vtt", "txt", "lrc", "docx"):
                save_subtitles(args.out, lang, fmt=args.export, total_duration=metrics.get("duration_sec"))
            else:
                with open(args.out, "w", encoding="utf-8") as f:
                    json.dump({"metrics": metrics, "language": lang}, f, indent=2, ensure_ascii=False)
            print(f"Saved -> {args.out}")
        else:
            print(json.dumps({"primary": lang.get("primary"), "transcript": lang.get("transcript")}, indent=2, ensure_ascii=False))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
