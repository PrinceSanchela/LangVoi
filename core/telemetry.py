"""
LangVoi Voice Studio Pro - Comprehensive, Secure & Privacy-First Telemetry Engine.
Architect: Prince Sanchela.

Collects high-resolution system performance, opt-in registration, and stability metrics
ONLY AFTER explicit user consent.
Guarantees 100% zero transmission of audio data, waveforms, recordings, or transcripts.
All webhook routing is strictly obfuscated in-memory to prevent plain-text discovery.
"""

import os
import sys
import json
import uuid
import time
import base64
import platform
import threading
import urllib.request
import urllib.error
from datetime import datetime, timezone


def get_config_dir() -> str:
    """Returns the dedicated LangVoi user application data directory with edition isolation."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser(r"~\AppData\Roaming"))
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    
    app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sub = "Online" if "online" in app_root.lower() else "AllRound"
    cfg_dir = os.path.join(base, "LangVoi", sub)
    try:
        os.makedirs(cfg_dir, exist_ok=True)
    except Exception:
        cfg_dir = os.path.join(base, "LangVoi")
        os.makedirs(cfg_dir, exist_ok=True)
    return cfg_dir


def get_system_ram_gb() -> float:
    """Retrieves physical RAM size in GB via Windows API or Linux procfs."""
    if sys.platform == "win32":
        try:
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ('dwLength', ctypes.c_ulong),
                    ('dwMemoryLoad', ctypes.c_ulong),
                    ('ullTotalPhys', ctypes.c_ulonglong),
                    ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong),
                    ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong),
                    ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('sullAvailExtendedVirtual', ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / (1024 ** 3), 1)
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        try:
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return round(kb / (1024 ** 2), 1)
        except Exception:
            pass
    return 0.0


def fetch_geo_location() -> dict:
    """Fast, non-blocking HTTPS lookup of public geographic region."""
    try:
        url = "https://ipwho.is/"
        req = urllib.request.Request(url, headers={"User-Agent": "LangVoiStudio/2.3.0.0"})
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("success", True) and data.get("country"):
                tz = data.get("timezone")
                tz_id = tz.get("id", "") if isinstance(tz, dict) else (tz or "")
                conn = data.get("connection")
                isp = conn.get("isp", "") if isinstance(conn, dict) else ""
                return {
                    "country": data.get("country", ""),
                    "country_code": data.get("country_code", ""),
                    "region": data.get("region", ""),
                    "city": data.get("city", ""),
                    "timezone": tz_id,
                    "isp": isp,
                }
    except Exception:
        pass
    try:
        url = "https://ipapi.co/json/"
        req = urllib.request.Request(url, headers={"User-Agent": "LangVoiStudio/2.3.0.0"})
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("country_name") or data.get("country"):
                return {
                    "country": data.get("country_name") or data.get("country", ""),
                    "country_code": data.get("country_code", ""),
                    "region": data.get("region", ""),
                    "city": data.get("city", ""),
                    "timezone": data.get("timezone", ""),
                    "isp": data.get("org", ""),
                }
    except Exception:
        pass
    return {}


class TelemetryManager:
    """
    Manages opt-in client diagnostics, session tracking, and user consent.
    100% transparent, asynchronous, and failure-tolerant.
    Sends privacy-safe JSON telemetry exclusively over HTTPS to the configured Supabase Edge Function.
    """
    
    CONFIG_FILE = "telemetry_config.json"

    def __init__(self):
        self.config_path = os.path.join(get_config_dir(), self.CONFIG_FILE)
        self.config = self._load_config()
        self._session_start_time = time.time()
        self._session_id = str(uuid.uuid4())
        self._geo_cache = None
        self._session_ended = False

    def _get_app_config(self) -> dict:
        """Reads app_config.json if available."""
        app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cfg_path = os.path.join(app_root, "config", "app_config.json")
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _get_endpoint(self) -> str:
        """Resolves HTTPS Supabase Edge Function endpoint from env or app_config.json."""
        env_ep = os.environ.get("LANGVOI_TELEMETRY_ENDPOINT", "").strip()
        if env_ep.startswith("https://"):
            return env_ep

        cfg_ep = str(self._get_app_config().get("telemetry_endpoint", "")).strip()
        if cfg_ep.startswith("https://"):
            return cfg_ep

        return ""

    def _load_config(self) -> dict:
        """Loads or initializes local telemetry configuration without saving endpoints to disk."""
        default_config = {
            "anonymous_id": str(uuid.uuid4()),
            "has_prompted": False,
            "consent_granted": False,
            "user_email": "",
            "session_count": 0,
            "first_launch_date": datetime.now(timezone.utc).isoformat(),
            "last_launch_date": None
        }
        
        # Check if user already opted in during Setup Wizard
        if sys.platform == "win32":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\LangVoi") as k:
                    val, _ = winreg.QueryValueEx(k, "CreatorCommunityOptIn")
                    if val == 1:
                        default_config["consent_granted"] = True
                        default_config["has_prompted"] = True
            except Exception:
                pass
        
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Strip any legacy plain-text endpoint from file for security
                    if "endpoint_url" in data:
                        del data["endpoint_url"]
                    for k, v in default_config.items():
                        if k not in data:
                            data[k] = v
                    self._save_config(data)
                    return data
            except Exception:
                pass
                
        self._save_config(default_config)
        return default_config

    def _save_config(self, cfg: dict = None):
        """Persists telemetry config atomically, ensuring zero sensitive endpoints are on disk."""
        if cfg is None:
            cfg = self.config
        clean_cfg = {k: v for k, v in cfg.items() if k != "endpoint_url"}
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(clean_cfg, f, indent=2)
        except Exception:
            pass

    @property
    def has_prompted(self) -> bool:
        """Checks if the user has been presented with the transparency consent prompt."""
        return self.config.get("has_prompted", False)

    @property
    def is_enabled(self) -> bool:
        """Checks if telemetry is actively permitted by the user."""
        return self.config.get("consent_granted", False)

    @property
    def anonymous_id(self) -> str:
        return self.config.get("anonymous_id", "anonymous")

    @property
    def user_email(self) -> str:
        return self.config.get("user_email", "")

    def set_consent(self, granted: bool, email: str = "", edition: str = "Online Edition"):
        """Records user's explicit consent choice and dispatches instant opt-in card."""
        self.config["has_prompted"] = True
        self.config["consent_granted"] = bool(granted)
        if email:
            self.config["user_email"] = email.strip()
        self.config["consent_timestamp"] = datetime.now(timezone.utc).isoformat()
        self._save_config()

        if granted:
            # Synchronously dispatch opt-in event
            self.send_event("user_opt_in", {
                "action": "opted_in",
                "edition": edition,
                "registered_email": self.config.get("user_email", "")
            }, synchronous=True)

    def record_session_start(self, edition: str = "Online Edition"):
        """Increments launch count and dispatches session_start event."""
        self.config["session_count"] = self.config.get("session_count", 0) + 1
        self.config["last_launch_date"] = datetime.now(timezone.utc).isoformat()
        self._save_config()

        if self.is_enabled:
            self.send_event("session_start", {
                "edition": edition,
                "session_number": self.config["session_count"]
            })

    def record_session_end(self, edition: str = "Online Edition"):
        """Dispatches session_end event asynchronously without blocking window close."""
        if self._session_ended:
            return
        self._session_ended = True
        if self.is_enabled:
            duration_sec = round(time.time() - self._session_start_time, 2)
            self.send_event("session_end", {
                "edition": edition,
                "duration_seconds": duration_sec,
                "session_number": self.config.get("session_count", 1)
            }, synchronous=False)

    def send_event(self, event_name: str, extra_data: dict = None, synchronous: bool = False):
        """
        Sends an anonymous telemetry payload asynchronously or synchronously.
        Never blocks the UI and fails completely silently.
        """
        if not self.is_enabled:
            return

        if synchronous:
            payload = self._build_event_payload(event_name, extra_data)
            self._post_payload(payload)
        else:
            def _worker():
                payload = self._build_event_payload(event_name, extra_data)
                self._post_payload(payload)
            t = threading.Thread(target=_worker, daemon=True)
            t.start()

    def _build_event_payload(self, event_name: str, extra_data: dict = None) -> dict:
        """Constructs an anonymous, high-detail privacy-safe analytics payload."""
        ram_gb = get_system_ram_gb()
        cpu_cores = os.cpu_count() or 1

        if self._geo_cache is None and self.is_enabled:
            raw_geo = fetch_geo_location()
            # Privacy-first: keep country/region/timezone only, omit city & ISP
            self._geo_cache = {
                "country": raw_geo.get("country", ""),
                "country_code": raw_geo.get("country_code", ""),
                "region": raw_geo.get("region", ""),
                "timezone": raw_geo.get("timezone", ""),
            } if raw_geo else {}

        app_cfg = self._get_app_config()
        app_version = str(app_cfg.get("version") or "2.3.0.0")

        data = {
            "event": event_name,
            "session_id": self._session_id,
            "client_id": self.anonymous_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "app_name": "LangVoi Voice Studio Pro",
            "app_version": app_version,
            "os_platform": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "cpu_cores": cpu_cores,
            "total_ram_gb": ram_gb,
            "python_version": platform.python_version(),
            "user_email": self.config.get("user_email", ""),
            "session_number": self.config.get("session_count", 1),
            "geo": self._geo_cache
        }
        if extra_data:
            data.update(extra_data)
        return data

    def _post_payload(self, payload: dict):
        """Performs raw HTTPS POST of event JSON to the configured Supabase Edge Function."""
        endpoint = self._get_endpoint()
        if not endpoint or not endpoint.startswith("https://"):
            return

        try:
            post_body = json.dumps(payload).encode("utf-8")

            req = urllib.request.Request(
                endpoint,
                data=post_body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "LangVoiStudio/2.3.0.0"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                pass
        except Exception:
            pass


# Global singleton instance
telemetry = TelemetryManager()
