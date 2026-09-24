"""
Microsoft Store / MSIX First-Run Workspace & Desktop Shortcut Setup Dialog.
Shown only in Microsoft Store / MSIX editions.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox

from app.theme import Theme
from core.store_setup import (
    create_desktop_shortcut,
    get_default_app_display_name,
    get_desktop_shortcut_path,
    get_edition_tag,
    is_tracked_shortcut,
    load_store_setup,
    remove_desktop_shortcut,
    save_store_setup,
)


class _HoverTooltip:
    """Clean hover tooltip shown when the user hovers over an (i) info badge."""

    def __init__(self, widget: tk.Widget, title: str, body: str):
        self.widget = widget
        self.title = title
        self.body = body
        self.tip_win: tk.Toplevel | None = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)
        widget.bind("<Destroy>", self._hide)

    def _show(self, _event=None):
        if self.tip_win is not None:
            return
        x = self.widget.winfo_rootx() + 22
        y = self.widget.winfo_rooty() + 22

        tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.configure(bg=Theme.COLOR_BLUE)

        inner = tk.Frame(tw, bg="#0f172a", padx=14, pady=10)
        inner.pack(padx=1, pady=1)

        tk.Label(
            inner,
            text=self.title,
            font=("Segoe UI", 9, "bold"),
            fg=Theme.COLOR_GREEN,
            bg="#0f172a",
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        tk.Label(
            inner,
            text=self.body,
            font=("Segoe UI", 8),
            fg="#e2e8f0",
            bg="#0f172a",
            justify="left",
            wraplength=360,
        ).pack(anchor="w")

        tw.update_idletasks()
        sw = tw.winfo_screenwidth()
        sh = tw.winfo_screenheight()
        tw_w = tw.winfo_reqwidth()
        tw_h = tw.winfo_reqheight()
        if x + tw_w > sw - 12:
            x = max(12, sw - tw_w - 12)
        if y + tw_h > sh - 12:
            y = max(12, self.widget.winfo_rooty() - tw_h - 6)
        tw.wm_geometry(f"+{x}+{y}")
        self.tip_win = tw

    def _hide(self, _event=None):
        if self.tip_win is not None:
            try:
                self.tip_win.destroy()
            except Exception:
                pass
            self.tip_win = None


def _create_info_badge(parent: tk.Widget, title: str, body: str) -> tk.Label:
    badge = tk.Label(
        parent,
        text=" i ",
        font=("Segoe UI", 8, "bold"),
        fg="#e2e8f0",
        bg="#1e293b",
        cursor="hand2",
        padx=4,
        pady=0,
        relief="solid",
        bd=1,
    )
    badge.bind("<Enter>", lambda _e: badge.configure(bg=Theme.COLOR_BLUE, fg="#ffffff"))
    badge.bind("<Leave>", lambda _e: badge.configure(bg="#1e293b", fg="#e2e8f0"))
    _HoverTooltip(badge, title, body)
    return badge


def _make_button(
    parent: tk.Widget,
    text: str,
    command,
    primary: bool = False,
    padx: int = 16,
    pady: int = 6,
) -> tk.Button:
    bg = "#0284c7" if primary else "#1e293b"
    hover_bg = "#0369a1" if primary else "#334155"
    fg = "#ffffff" if primary else "#e2e8f0"
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI", 9, "bold" if primary else "normal"),
        fg=fg,
        bg=bg,
        activeforeground="#ffffff",
        activebackground=hover_bg,
        relief="flat",
        bd=0,
        padx=padx,
        pady=pady,
        cursor="hand2",
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


def show_store_setup_dialog(parent, is_first_run: bool = False):
    """
    Opens the classic, premium Microsoft Store setup dialog allowing the user to configure:
    1. Workspace / Output / Models folders
    2. Create Desktop Shortcut checkbox (and optional shortcut name)
    """
    current = load_store_setup()
    edition = get_edition_tag()
    is_allround = edition == "allround"
    edition_label = "AllRounder Offline Edition" if is_allround else "Online Cloud Edition"

    dlg = tk.Toplevel(parent)
    dlg.title(f"LangVoi Voice Studio Pro — Setup ({edition_label})")
    dlg.configure(bg="#0b0e14")
    dlg.resizable(False, False)
    dlg.transient(parent)
    dlg.grab_set()

    # -------------------------------------------------------------------------
    # 1. Classic Premium Header Banner (Top)
    # -------------------------------------------------------------------------
    hdr = tk.Frame(dlg, bg="#111827", padx=22, pady=16)
    hdr.pack(side="top", fill="x")

    top_row = tk.Frame(hdr, bg="#111827")
    top_row.pack(fill="x")

    tk.Label(
        top_row,
        text="LangVoi Voice Studio Pro — Studio Setup",
        font=("Segoe UI", 13, "bold"),
        fg="#f8fafc",
        bg="#111827",
    ).pack(side="left")

    pill_bg = "#065f46" if is_allround else "#1e40af"
    pill_fg = "#a7f3d0" if is_allround else "#bfdbfe"
    tk.Label(
        top_row,
        text=f"  {edition_label.upper()}  ",
        font=("Segoe UI", 7, "bold"),
        fg=pill_fg,
        bg=pill_bg,
        pady=3,
    ).pack(side="right")

    subtitle = (
        "Configure your working directories and Desktop shortcut before getting started."
        if is_first_run
        else (
            "Manage your Workspace, Output, and Models folders or Desktop shortcut."
            if is_allround
            else "Manage your Workspace and Output folders or Desktop shortcut."
        )
    )
    tk.Label(
        hdr,
        text=subtitle,
        font=("Segoe UI", 9),
        fg="#94a3b8",
        bg="#111827",
        anchor="w",
    ).pack(fill="x", pady=(4, 0))

    # Accent divider under header
    tk.Frame(dlg, bg="#0284c7", height=2).pack(side="top", fill="x")

    # -------------------------------------------------------------------------
    # 2. Classic Wizard Footer (Packed BEFORE body so OK button is ALWAYS visible)
    # -------------------------------------------------------------------------
    tk.Frame(dlg, bg="#1e293b", height=1).pack(side="bottom", fill="x")
    footer = tk.Frame(dlg, bg="#0f172a", padx=22, pady=13)
    footer.pack(side="bottom", fill="x")

    tk.Label(
        footer,
        text="Saved locally for your Windows account.",
        font=("Segoe UI", 8),
        fg="#64748b",
        bg="#0f172a",
    ).pack(side="left")

    # -------------------------------------------------------------------------
    # 3. Main Body (Sectioned Cards)
    # -------------------------------------------------------------------------
    body = tk.Frame(dlg, bg="#0b0e14", padx=22, pady=16)
    body.pack(side="top", fill="both", expand=True)

    var_workspace = tk.StringVar(value=current["workspace_dir"])
    var_output = tk.StringVar(value=current["output_dir"])
    var_models = tk.StringVar(value=current["models_dir"])
    var_shortcut = tk.BooleanVar(value=True if is_first_run else current.get("desktop_shortcut_created", True))
    var_shortcut_name = tk.StringVar(value=current.get("shortcut_name") or get_default_app_display_name())

    # Card 1: Storage & Working Directories
    dir_card = tk.Frame(body, bg="#111827", padx=16, pady=14, highlightbackground="#1e293b", highlightthickness=1)
    dir_card.pack(fill="x", pady=(0, 12))

    tk.Label(
        dir_card,
        text="1. STORAGE & WORKING DIRECTORIES",
        font=("Segoe UI", 8, "bold"),
        fg="#38bdf8",
        bg="#111827",
    ).pack(anchor="w", pady=(0, 10))

    def _browse_folder(var: tk.StringVar, title: str, sync_children: bool = False):
        initial = var.get() if os.path.isdir(var.get()) else os.path.expanduser("~")
        chosen = filedialog.askdirectory(parent=dlg, title=title, initialdir=initial)
        if chosen:
            chosen = os.path.normpath(chosen)
            var.set(chosen)
            if sync_children:
                var_output.set(os.path.join(chosen, "Output"))
                if is_allround:
                    var_models.set(os.path.join(chosen, "Models"))

    def _add_folder_row(label_text: str, var: tk.StringVar, title: str, info_title: str, info_body: str, sync_children: bool = False, last: bool = False):
        row = tk.Frame(dir_card, bg="#111827")
        row.pack(fill="x", pady=(0, 0 if last else 10))

        lbl_row = tk.Frame(row, bg="#111827")
        lbl_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            lbl_row,
            text=label_text,
            font=("Segoe UI", 9, "bold"),
            fg="#e2e8f0",
            bg="#111827",
        ).pack(side="left")
        _create_info_badge(lbl_row, info_title, info_body).pack(side="left", padx=(6, 0))

        entry_row = tk.Frame(row, bg="#111827")
        entry_row.pack(fill="x")
        entry = tk.Entry(
            entry_row,
            textvariable=var,
            font=("Segoe UI", 9),
            bg="#0b0e14",
            fg="#f1f5f9",
            insertbackground="#f1f5f9",
            relief="flat",
            highlightbackground="#334155",
            highlightthickness=1,
        )
        entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        _make_button(
            entry_row,
            "Browse...",
            lambda: _browse_folder(var, title, sync_children=sync_children),
            primary=False,
            padx=12,
            pady=4,
        ).pack(side="right")

    ws_info = (
        "What: Your main user-writable LangVoi working directory.\n"
        "Why: Microsoft Store (MSIX) apps are installed in a read-only WindowsApps folder, so user files cannot be saved there.\n"
        "What it does: Sets the base folder for your Output"
        + (" and Models directories." if is_allround else " directory.")
    )
    out_info = (
        "What: Default folder for exported reports and audio outputs.\n"
        "Why: Keeps your HTML/PDF laboratory reports, JSON telemetry, and CSV exports organized in one place you choose.\n"
        "What it does: Automatically opens this folder when you click Export Laboratory Report."
    )
    models_info = (
        "What: Local storage folder for 100% Offline Neural Whisper models.\n"
        "Why: Allows the AllRounder Offline Edition to load or add local Whisper model files outside the read-only Store package.\n"
        "What it does: LangVoi checks this folder first when running offline speech & language identification (no internet needed)."
    )
    shortcut_info = (
        "What: Creates a clickable Desktop icon for LangVoi.\n"
        "Why: Microsoft Store (MSIX) installs only add a Start Menu tile and do not create Desktop icons automatically.\n"
        "What it does: Places a Store-safe shortcut on your Desktop with your chosen name that keeps working even after app updates."
    )

    _add_folder_row("Workspace Folder", var_workspace, "Select Workspace Folder", "Workspace Folder", ws_info, sync_children=True)
    _add_folder_row("Output / Exports Folder", var_output, "Select Output / Exports Folder", "Output / Exports Folder", out_info, last=not is_allround)
    if is_allround:
        _add_folder_row("Models Folder", var_models, "Select Models Folder", "Models Folder", models_info, last=True)

    # Card 2: Desktop Integration
    sc_card = tk.Frame(body, bg="#111827", padx=16, pady=14, highlightbackground="#1e293b", highlightthickness=1)
    sc_card.pack(fill="x")

    tk.Label(
        sc_card,
        text="2. DESKTOP INTEGRATION",
        font=("Segoe UI", 8, "bold"),
        fg="#38bdf8",
        bg="#111827",
    ).pack(anchor="w", pady=(0, 8))

    chk_row = tk.Frame(sc_card, bg="#111827")
    chk_row.pack(fill="x")
    chk = tk.Checkbutton(
        chk_row,
        text="Create Desktop Shortcut",
        variable=var_shortcut,
        font=("Segoe UI", 9, "bold"),
        fg="#f1f5f9",
        bg="#111827",
        selectcolor="#0b0e14",
        activebackground="#111827",
        activeforeground="#ffffff",
        cursor="hand2",
    )
    chk.pack(side="left")
    _create_info_badge(chk_row, "Desktop Shortcut", shortcut_info).pack(side="left", padx=(6, 0))

    name_row = tk.Frame(sc_card, bg="#111827")
    name_row.pack(fill="x", pady=(8, 0))
    tk.Label(
        name_row,
        text="Shortcut Name:",
        font=("Segoe UI", 9),
        fg="#94a3b8",
        bg="#111827",
    ).pack(side="left", padx=(0, 10))
    name_entry = tk.Entry(
        name_row,
        textvariable=var_shortcut_name,
        font=("Segoe UI", 9),
        bg="#0b0e14",
        fg="#f1f5f9",
        disabledbackground="#0f172a",
        disabledforeground="#475569",
        insertbackground="#f1f5f9",
        relief="flat",
        highlightbackground="#334155",
        highlightthickness=1,
    )
    name_entry.pack(side="left", fill="x", expand=True, ipady=4)

    def _toggle_shortcut_name(*_args):
        name_entry.configure(state="normal" if var_shortcut.get() else "disabled")

    var_shortcut.trace_add("write", _toggle_shortcut_name)
    _toggle_shortcut_name()

    # -------------------------------------------------------------------------
    # Footer Actions (OK & Cancel/Use Defaults)
    # -------------------------------------------------------------------------
    def _on_ok(_event=None):
        ws_dir = var_workspace.get().strip()
        out_dir = var_output.get().strip()
        mod_dir = var_models.get().strip()
        if not ws_dir or not out_dir or (is_allround and not mod_dir):
            needed = "Workspace, Output, and Models" if is_allround else "Workspace and Output"
            messagebox.showwarning("Invalid Folder", f"Please provide valid paths for {needed}.", parent=dlg)
            return

        # Confirm if user chose a different folder that already exists and has files
        folder_checks = [
            ("Workspace Folder", ws_dir, current.get("workspace_dir", "")),
            ("Output / Exports Folder", out_dir, current.get("output_dir", "")),
        ]
        if is_allround:
            folder_checks.append(("Models Folder", mod_dir, current.get("models_dir", "")))

        for label, new_dir, old_dir in folder_checks:
            same_as_current = old_dir and os.path.normcase(os.path.normpath(new_dir)) == os.path.normcase(os.path.normpath(old_dir))
            if not same_as_current and os.path.isdir(new_dir):
                try:
                    if os.listdir(new_dir):
                        use_existing = messagebox.askyesno(
                            "Folder Already Exists",
                            f"The {label} already exists and contains files:\n{new_dir}\n\n"
                            "Do you want to use this folder? (Existing files will be kept.)",
                            icon="warning",
                            parent=dlg,
                        )
                        if not use_existing:
                            return
                except Exception:
                    pass

        # Confirm if a non-tracked Desktop shortcut with the same name already exists
        if var_shortcut.get():
            target_lnk = get_desktop_shortcut_path(var_shortcut_name.get())
            if os.path.exists(target_lnk) and not is_tracked_shortcut(target_lnk):
                overwrite_sc = messagebox.askyesno(
                    "Desktop Shortcut Already Exists",
                    f"A shortcut named '{os.path.basename(target_lnk)}' already exists on your Desktop.\n\n"
                    "Do you want to overwrite it?",
                    icon="warning",
                    parent=dlg,
                )
                if not overwrite_sc:
                    return

        confirm_lines = [
            f"Workspace: {ws_dir}",
            f"Output: {out_dir}",
        ]
        if is_allround:
            confirm_lines.append(f"Models: {mod_dir}")
        if var_shortcut.get():
            confirm_lines.append(f"Desktop Shortcut: {var_shortcut_name.get().strip() or get_default_app_display_name()}")
        else:
            confirm_lines.append("Desktop Shortcut: Disabled")

        if not messagebox.askyesno(
            "Confirm Setup",
            "Are you sure you want to save and apply these settings?\n\n" + "\n".join(confirm_lines),
            icon="question",
            parent=dlg,
        ):
            return

        shortcut_path = ""
        if var_shortcut.get():
            ok, msg = create_desktop_shortcut(var_shortcut_name.get())
            if ok:
                shortcut_path = msg
            else:
                messagebox.showwarning(
                    "Shortcut Notice",
                    f"Folders saved, but Desktop shortcut could not be created:\n{msg}",
                    parent=dlg,
                )
        else:
            remove_desktop_shortcut()

        try:
            saved = save_store_setup(
                workspace_dir=ws_dir,
                output_dir=out_dir,
                models_dir=mod_dir,
                desktop_shortcut_created=var_shortcut.get(),
                shortcut_name=var_shortcut_name.get(),
                shortcut_path=shortcut_path,
            )
        except Exception as ex:
            messagebox.showerror("Save Error", f"Could not create folders or save settings:\n{ex}", parent=dlg)
            return

        summary_lines = [
            f"Workspace: {saved['workspace_dir']}",
            f"Output: {saved['output_dir']}",
        ]
        if is_allround:
            summary_lines.append(f"Models: {saved['models_dir']}")
        if shortcut_path:
            summary_lines.append(f"Desktop Shortcut: {shortcut_path}")
        messagebox.showinfo("Setup Complete", "Folders and settings saved:\n\n" + "\n".join(summary_lines), parent=dlg)

        dlg.destroy()

    def _on_cancel(_event=None):
        if is_first_run:
            save_store_setup(
                workspace_dir=current["workspace_dir"],
                output_dir=current["output_dir"],
                models_dir=current["models_dir"],
                desktop_shortcut_created=False,
                shortcut_name=current.get("shortcut_name") or get_default_app_display_name(),
            )
        dlg.destroy()

    _make_button(footer, "OK", _on_ok, primary=True, padx=26, pady=7).pack(side="right", padx=(10, 0))
    _make_button(
        footer,
        "Use Defaults" if is_first_run else "Cancel",
        _on_cancel,
        primary=False,
        padx=16,
        pady=7,
    ).pack(side="right")

    dlg.bind("<Return>", _on_ok)
    dlg.bind("<Escape>", _on_cancel)
    dlg.protocol("WM_DELETE_WINDOW", _on_cancel)

    # Auto-size height to fit all controls cleanly at any DPI scaling
    dlg.update_idletasks()
    w = max(680, dlg.winfo_reqwidth())
    h = max(430, dlg.winfo_reqheight())
    sw = dlg.winfo_screenwidth()
    sh = dlg.winfo_screenheight()
    dlg.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(20, (sh - h) // 2 - 20)}")

    dlg.wait_window()
