"""
Text-to-Speech (TTS) Dubbing & Read-Aloud Engine for LangVoi v2.3.0.0.
Uses native Windows SAPI (System.Speech) with zero external dependencies,
and macOS `say` / Linux `espeak` fallbacks.
"""

import sys
import subprocess
import threading


def speak_text(text: str, rate: int = 0, async_mode: bool = True, on_done=None) -> bool:
    """Speaks text aloud using the OS native speech synthesizer."""
    clean = (text or "").strip()
    if not clean:
        return False

    def _run():
        try:
            if sys.platform == "win32":
                # Escape single quotes for PowerShell single-quoted string
                safe = clean.replace("'", "''")
                ps_cmd = (
                    "Add-Type -AssemblyName System.Speech; "
                    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    f"$s.Rate = {max(-10, min(10, int(rate)))}; "
                    f"$s.Speak('{safe}')"
                )
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    creationflags=creation_flags,
                    timeout=60,
                    check=False,
                )
            elif sys.platform == "darwin":
                subprocess.run(["say", clean], timeout=60, check=False)
            else:
                subprocess.run(["espeak", clean], timeout=60, check=False)
        except Exception:
            pass
        finally:
            if on_done:
                try:
                    on_done()
                except Exception:
                    pass

    if async_mode:
        threading.Thread(target=_run, daemon=True).start()
    else:
        _run()
    return True
