"""
LangVoi Voice Studio Pro - Main Desktop Entry Point.
Architect: Prince Sanchela.

Initializes High-Definition (HiDPI) Per-Monitor scaling and starts
the pure native desktop audio engineering workstation.
"""

import sys
import os
import ctypes
import tkinter as tk

# Ensure workspace root is in sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import LangVoiMainWindow


def enable_windows_hidpi():
    """Enables Windows Per-Monitor High-DPI Awareness for razor-sharp HD rendering."""
    try:
        # Shcore API (Windows 8.1+) - Per-monitor DPI aware
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            # User32 API (Windows Vista+) - System DPI aware
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def set_windows_app_id():
    """Sets explicit Windows AppUserModelID so Windows Taskbar groups directly into the MSIX logo."""
    if sys.platform != "win32":
        return

    # 1. First priority: Direct Windows Kernel AUMID query if running inside an MSIX / Centennial container
    try:
        kernel32 = ctypes.windll.kernel32
        if hasattr(kernel32, "GetCurrentApplicationUserModelId"):
            length = ctypes.c_uint32(0)
            res = kernel32.GetCurrentApplicationUserModelId(ctypes.byref(length), None)
            if res == 122 or res == 0:  # ERROR_INSUFFICIENT_BUFFER or SUCCESS
                buf = ctypes.create_unicode_buffer(length.value)
                if kernel32.GetCurrentApplicationUserModelId(ctypes.byref(length), buf) == 0:
                    aumid = buf.value.strip()
                    if aumid:
                        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
                        return
    except Exception:
        pass

    # 2. Check if running inside an MSIX / Centennial container via PackageFamilyName Win32 API
    try:
        kernel32 = ctypes.windll.kernel32
        length = ctypes.c_uint32(0)
        # 15700 (0x3D54) = APPMODEL_ERROR_NO_PACKAGE
        res = kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), None)
        if res == 0 or res == 122:  # ERROR_INSUFFICIENT_BUFFER
            buf = ctypes.create_unicode_buffer(length.value)
            if kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), buf) == 0:
                pfn = buf.value.strip()
                if pfn:
                    is_allround = "allround" in pfn.lower()
                    app_id = "LangVoiAllRounderStudio" if is_allround else "LANGVOISTUDIO"
                    # Look up Application Id in AppxManifest.xml if present up to 8 parent levels
                    search_dir = os.path.dirname(os.path.abspath(__file__))
                    for _ in range(8):
                        manifest = os.path.join(search_dir, "AppxManifest.xml")
                        if os.path.exists(manifest):
                            try:
                                import xml.etree.ElementTree as ET
                                tree = ET.parse(manifest)
                                for elem in tree.iter():
                                    if elem.tag.endswith("Application") and "Id" in elem.attrib:
                                        app_id = elem.attrib["Id"]
                                        break
                            except Exception:
                                pass
                            break
                        parent = os.path.dirname(search_dir)
                        if parent == search_dir:
                            break
                        search_dir = parent

                    aumid = f"{pfn}!{app_id}"
                    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
                    return
    except Exception:
        pass

    # 3. Check if installed path contains WindowsApps package identity
    try:
        cur_path = os.path.abspath(__file__).replace("/", "\\")
        for part in cur_path.split("\\"):
            if "PrinceSanchela.LangVoi" in part and "__" in part:
                # part is e.g. "PrinceSanchela.LangVoiVoiceStudioProAllRounderEdit_2.2.2.0_x64__f97pxwsy9t4p8"
                pkg_name = part.split("_")[0]
                pub_id = part.split("__")[1]
                pfn = f"{pkg_name}_{pub_id}"
                is_allround = "allround" in pkg_name.lower()
                app_id = "LangVoiAllRounderStudio" if is_allround else "LANGVOISTUDIO"
                aumid = f"{pfn}!{app_id}"
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
                return
    except Exception:
        pass

    # 4. Known Official Microsoft Store Package Family Names
    try:
        cur_path = os.path.abspath(__file__).lower()
        if "online" in cur_path or (len(sys.argv) > 0 and "online" in sys.argv[0].lower()):
            aumid = "PrinceSanchela.LangVoiVoiceStudio-OnlineEdition_f97pxwsy9t4p8!LANGVOISTUDIO"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
            return
        else:
            aumid = "PrinceSanchela.LangVoiVoiceStudioProAllRounderEdit_f97pxwsy9t4p8!LangVoiAllRounderStudio"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(aumid)
            return
    except Exception:
        pass

    # 5. Standalone fallback
    try:
        cur_path = os.path.abspath(__file__).lower()
        if "online" in cur_path:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PrinceSanchela.LangVoiVoiceStudio.OnlineEdition")
        else:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PrinceSanchela.LangVoiVoiceStudioPro.AllRounderEdition")
    except Exception:
        pass


def main():
    enable_windows_hidpi()
    set_windows_app_id()
    root = tk.Tk()
    app = LangVoiMainWindow(root)
    try:
        root.mainloop()
    finally:
        try:
            from core.telemetry import telemetry
            edition_name = "Online Edition" if "online" in BASE_DIR.lower() else "All-Round Offline Edition"
            telemetry.record_session_end(edition=edition_name)
        except Exception:
            pass


if __name__ == "__main__":
    main()
