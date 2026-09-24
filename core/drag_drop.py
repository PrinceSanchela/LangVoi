"""
Native OS Drag-and-Drop Engine for LangVoi Voice Studio Pro.
Provides zero-dependency Windows Shell DragAcceptFiles/WM_DROPFILES support.
Enables drag-and-drop of audio files (.wav, .mp3, .m4a, .flac, .ogg, .aac, .webm)
directly from Windows Explorer or Desktop onto the application window or oscilloscope.
"""

import sys
import os


def enable_drag_and_drop(widget, on_files_dropped):
    """
    Enables native OS drag and drop on a Tkinter window or widget.
    When audio files are dropped from Windows Explorer, calls on_files_dropped(file_paths).
    """
    if sys.platform != "win32":
        return False

    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32

        GWL_WNDPROC = -4
        WM_DROPFILES = 0x0233

        # Window procedure type
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_int64, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

        SetWindowLongPtr = getattr(user32, 'SetWindowLongPtrW', user32.SetWindowLongW)
        SetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, WNDPROC]
        SetWindowLongPtr.restype = ctypes.c_void_p

        CallWindowProc = user32.CallWindowProcW
        CallWindowProc.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        CallWindowProc.restype = ctypes.c_int64

        DragQueryFileW = shell32.DragQueryFileW
        DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
        DragQueryFileW.restype = wintypes.UINT

        DragFinish = shell32.DragFinish
        DragFinish.argtypes = [ctypes.c_void_p]
        DragFinish.restype = None

        hwnd = widget.winfo_id()
        if not hwnd:
            return False

        shell32.DragAcceptFiles(hwnd, True)

        old_proc = None

        def wndproc(h, msg, wp, lp):
            if msg == WM_DROPFILES:
                try:
                    hdrop = ctypes.c_void_p(wp)
                    cnt = DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
                    files = []
                    for i in range(cnt):
                        buf = ctypes.create_unicode_buffer(1024)
                        DragQueryFileW(hdrop, i, buf, 1024)
                        if buf.value:
                            files.append(buf.value)
                    DragFinish(hdrop)
                    if files and on_files_dropped:
                        # Schedule callback on Tk main thread safely
                        widget.after(10, lambda: on_files_dropped(files))
                except Exception as ex:
                    print(f"[DND DROP ERROR] {ex}")
                return 0
            return CallWindowProc(old_proc, h, msg, wp, lp)

        proc_ref = WNDPROC(wndproc)
        old_proc = SetWindowLongPtr(hwnd, GWL_WNDPROC, proc_ref)

        # Store references on widget to prevent garbage collection
        widget._dnd_proc = proc_ref
        widget._dnd_old_proc = old_proc
        return True
    except Exception as e:
        print(f"[DND WARNING] Failed to register Win32 DragAcceptFiles: {e}")
        return False
