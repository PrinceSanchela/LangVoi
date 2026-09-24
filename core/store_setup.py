"""
Microsoft Store / MSIX First-Run Setup & Desktop Shortcut Manager.

Handles:
1. Detecting whether the app is running as a Microsoft Store / MSIX edition.
2. Persisting user-selected Workspace, Output, and Models folders in %LOCALAPPDATA%.
3. Creating an MSIX-safe (shell:AppsFolder) or Win32 Desktop shortcut (.lnk).
"""

import ctypes
import json
import os
import shutil
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read_app_config() -> dict:
    cfg_path = os.path.join(BASE_DIR, "config", "app_config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def get_msix_aumid() -> str | None:
    """Returns the MSIX ApplicationUserModelID if running inside an MSIX container."""
    if sys.platform != "win32":
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        if hasattr(kernel32, "GetCurrentApplicationUserModelId"):
            length = ctypes.c_uint32(0)
            res = kernel32.GetCurrentApplicationUserModelId(ctypes.byref(length), None)
            if res in (0, 122) and length.value > 0:
                buf = ctypes.create_unicode_buffer(length.value)
                if kernel32.GetCurrentApplicationUserModelId(ctypes.byref(length), buf) == 0:
                    aumid = buf.value.strip()
                    if aumid:
                        return aumid
    except Exception:
        pass
    return None


def get_package_family_name() -> str | None:
    """Returns the MSIX PackageFamilyName if running inside a WindowsApps/MSIX container."""
    if sys.platform != "win32":
        return None
    try:
        kernel32 = ctypes.windll.kernel32
        length = ctypes.c_uint32(0)
        res = kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), None)
        if res in (0, 122) and length.value > 0:
            buf = ctypes.create_unicode_buffer(length.value)
            if kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), buf) == 0:
                pfn = buf.value.strip()
                if pfn:
                    return pfn
    except Exception:
        pass
    return None


def is_microsoft_store_edition() -> bool:
    """Returns True only for Microsoft Store / MSIX builds."""
    if get_package_family_name() is not None:
        return True
    if "windowsapps" in os.path.abspath(__file__).lower():
        return True
    cfg = _read_app_config()
    return bool(cfg.get("is_microsoft_store_edition", False))


def get_edition_tag() -> str:
    """Returns 'allround' or 'online' so dual-installed Store editions stay isolated."""
    cfg = _read_app_config()
    name = (cfg.get("software_name") or "").lower()
    pfn = (get_package_family_name() or "").lower()
    if "allround" in name or "allround" in pfn or "allround" in BASE_DIR.lower():
        return "allround"
    return "online"


def get_default_app_display_name() -> str:
    cfg = _read_app_config()
    return cfg.get("software_name") or "LangVoi Voice Studio Pro"


def _get_state_dir() -> str:
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    state_dir = os.path.join(local_app_data, "LangVoi", get_edition_tag())
    os.makedirs(state_dir, exist_ok=True)
    return state_dir


def get_store_setup_path() -> str:
    return os.path.join(_get_state_dir(), "store_setup.json")


def _get_user_shell_folder(value_name: str, fallback_subfolder: str, csidl: int) -> str:
    """Resolves the active Windows Documents/Desktop folder, including OneDrive redirection."""
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw_val, _ = winreg.QueryValueEx(key, value_name)
                if raw_val:
                    expanded = os.path.expandvars(str(raw_val))
                    if os.path.isdir(expanded):
                        return expanded
        except Exception:
            pass

        for env_var in ("OneDriveConsumer", "OneDrive"):
            od_root = os.environ.get(env_var)
            if od_root:
                od_sub = os.path.join(od_root, fallback_subfolder)
                if os.path.isdir(od_sub):
                    return od_sub

        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), fallback_subfolder)


def _get_documents_dir() -> str:
    return _get_user_shell_folder("Personal", "Documents", 0x0005)


def get_default_folders() -> dict:
    docs_dir = os.path.join(_get_documents_dir(), "LangVoi")
    return {
        "workspace_dir": docs_dir,
        "output_dir": os.path.join(docs_dir, "Output"),
        "models_dir": os.path.join(docs_dir, "Models"),
    }


def load_store_setup() -> dict:
    defaults = get_default_folders()
    defaults.update({
        "setup_completed": False,
        "desktop_shortcut_created": False,
        "shortcut_name": get_default_app_display_name(),
        "shortcut_path": "",
    })
    path = get_store_setup_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                defaults.update(data)
        except Exception:
            pass
    return defaults


def has_completed_store_setup() -> bool:
    return bool(load_store_setup().get("setup_completed", False))


def _remove_if_empty_dir(old_path: str, new_paths: set[str]):
    if not old_path:
        return
    norm_old = os.path.normcase(os.path.normpath(old_path))
    if norm_old in new_paths:
        return
    try:
        if os.path.isdir(old_path) and not os.listdir(old_path):
            os.rmdir(old_path)
    except Exception:
        pass


def save_store_setup(
    workspace_dir: str,
    output_dir: str,
    models_dir: str,
    desktop_shortcut_created: bool,
    shortcut_name: str,
    shortcut_path: str | None = None,
) -> dict:
    prev = load_store_setup()

    folders_to_create = [workspace_dir, output_dir]
    if get_edition_tag() == "allround" and models_dir:
        folders_to_create.append(models_dir)

    for folder in folders_to_create:
        if folder:
            os.makedirs(folder, exist_ok=True)

    new_norm_paths = {
        os.path.normcase(os.path.normpath(p))
        for p in folders_to_create
        if p
    }
    for old_key in ("output_dir", "models_dir", "workspace_dir"):
        _remove_if_empty_dir(prev.get(old_key, ""), new_norm_paths)

    resolved_shortcut_path = prev.get("shortcut_path", "") if shortcut_path is None else shortcut_path
    if not desktop_shortcut_created:
        resolved_shortcut_path = ""

    data = {
        "setup_completed": True,
        "workspace_dir": os.path.normpath(workspace_dir),
        "output_dir": os.path.normpath(output_dir),
        "models_dir": os.path.normpath(models_dir),
        "desktop_shortcut_created": bool(desktop_shortcut_created),
        "shortcut_name": (shortcut_name or get_default_app_display_name()).strip(),
        "shortcut_path": resolved_shortcut_path,
    }
    with open(get_store_setup_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return data


def get_configured_output_dir() -> str | None:
    if not is_microsoft_store_edition():
        return None
    out_dir = load_store_setup().get("output_dir")
    if out_dir and os.path.isdir(out_dir):
        return out_dir
    return None


def get_configured_models_dir() -> str | None:
    if not is_microsoft_store_edition():
        return None
    models_dir = load_store_setup().get("models_dir")
    if models_dir and os.path.isdir(models_dir):
        return models_dir
    return None


def _get_desktop_dir() -> str:
    return _get_user_shell_folder("Desktop", "Desktop", 0x0010)


def _prepare_shortcut_icon() -> str:
    src_icon = os.path.join(BASE_DIR, "assets", "app_icon.ico")
    if not os.path.exists(src_icon):
        return ""
    dst_icon = os.path.join(_get_state_dir(), "app_icon.ico")
    try:
        shutil.copy2(src_icon, dst_icon)
        return dst_icon
    except Exception:
        return src_icon


def _sanitize_shortcut_name(shortcut_name: str | None) -> str:
    clean_name = (shortcut_name or get_default_app_display_name()).strip()
    for bad_ch in '<>:"/\\|?*':
        clean_name = clean_name.replace(bad_ch, "")
    return clean_name or "LangVoi Voice Studio Pro"


def get_desktop_shortcut_path(shortcut_name: str | None = None) -> str:
    clean_name = _sanitize_shortcut_name(shortcut_name)
    return os.path.join(_get_desktop_dir(), f"{clean_name}.lnk")


def is_tracked_shortcut(lnk_path: str) -> bool:
    prev = load_store_setup()
    tracked = prev.get("shortcut_path", "")
    if not tracked or not lnk_path:
        return False
    return os.path.normcase(os.path.normpath(tracked)) == os.path.normcase(os.path.normpath(lnk_path))


def remove_desktop_shortcut(exclude_path: str | None = None):
    """Removes the previously tracked Desktop shortcut if it exists."""
    prev = load_store_setup()
    candidates = []
    if prev.get("shortcut_path"):
        candidates.append(prev["shortcut_path"])
    if prev.get("shortcut_name"):
        old_clean = _sanitize_shortcut_name(prev["shortcut_name"])
        candidates.append(os.path.join(_get_desktop_dir(), f"{old_clean}.lnk"))

    norm_exclude = os.path.normcase(os.path.normpath(exclude_path)) if exclude_path else None
    for path in candidates:
        if not path:
            continue
        if norm_exclude and os.path.normcase(os.path.normpath(path)) == norm_exclude:
            continue
        try:
            if os.path.isfile(path):
                os.remove(path)
        except Exception:
            pass


def create_desktop_shortcut(shortcut_name: str | None = None) -> tuple[bool, str]:
    """
    Creates or updates a Desktop .lnk shortcut (removing any previous differently-named copy).
    In MSIX, points to explorer.exe shell:AppsFolder\\<AUMID> so updates never break it.
    When running unpacked, points to LangVoi_Studio.exe.
    """
    if sys.platform != "win32":
        return False, "Desktop shortcuts are only supported on Windows."

    clean_name = _sanitize_shortcut_name(shortcut_name)
    lnk_path = os.path.join(_get_desktop_dir(), f"{clean_name}.lnk")
    remove_desktop_shortcut(exclude_path=lnk_path)
    icon_path = _prepare_shortcut_icon()

    aumid = get_msix_aumid()
    if not aumid:
        pfn = get_package_family_name()
        if pfn:
            app_id = "LangVoiAllRounderStudio" if get_edition_tag() == "allround" else "LANGVOISTUDIO"
            aumid = f"{pfn}!{app_id}"

    if aumid:
        target = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "explorer.exe")
        arguments = f"shell:AppsFolder\\{aumid}"
        work_dir = os.path.expanduser("~")
    else:
        exe_path = os.path.join(BASE_DIR, "LangVoi_Studio.exe")
        if os.path.exists(exe_path):
            target = exe_path
            arguments = ""
        else:
            target = sys.executable
            arguments = f'"{os.path.join(BASE_DIR, "run.py")}"'
        work_dir = BASE_DIR

    def _ps_escape(val: str) -> str:
        return val.replace("'", "''")

    ps_lines = [
        "$ws = New-Object -ComObject WScript.Shell",
        f"$sc = $ws.CreateShortcut('{_ps_escape(lnk_path)}')",
        f"$sc.TargetPath = '{_ps_escape(target)}'",
        f"$sc.Arguments = '{_ps_escape(arguments)}'",
        f"$sc.WorkingDirectory = '{_ps_escape(work_dir)}'",
        f"$sc.Description = '{_ps_escape(clean_name)}'",
    ]
    if icon_path:
        ps_lines.append(f"$sc.IconLocation = '{_ps_escape(icon_path)},0'")
    ps_lines.append("$sc.Save()")

    ps_script = "; ".join(ps_lines)
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True,
            text=True,
            creationflags=creation_flags,
            timeout=15,
        )
        if res.returncode == 0 and os.path.exists(lnk_path):
            return True, lnk_path
        return False, res.stderr.strip() or "Failed to create desktop shortcut."
    except Exception as ex:
        return False, str(ex)
