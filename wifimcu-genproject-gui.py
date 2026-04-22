#!/usr/bin/env python3
"""GUI wrapper for wifimcu-genproject.py.

Cross-platform (macOS, Linux, Windows) GUI for generating Arduino
webserver projects from the template.

Usage:
    python3 wifimcu-genproject-gui.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from wifimcu_genproject_gui import build_config_dict, validate_form

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = SCRIPT_DIR / "wifimcu_genproject_pkg" / "template"
GENPROJECT_SCRIPT = SCRIPT_DIR / "wifimcu-genproject.py"

ALL_VAR_TYPES = [
    "String32", "String64", "String128",
    "UInt8", "Int8", "UInt16", "Int16",
    "UInt32", "Int32", "UInt64", "Int64",
    "Bool",
]


class VariableEditor(ttk.Frame):
    """Frame containing the variable list editor."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._vars = []
        self._build_ui()

    def _build_ui(self):
        col = 0

        ttk.Label(self, text="Name").grid(row=0, column=col, padx=4, pady=4, sticky="w")
        col += 1
        ttk.Label(self, text="Type").grid(row=0, column=col, padx=4, pady=4, sticky="w")
        col += 1
        ttk.Label(self, text="Initial").grid(row=0, column=col, padx=4, pady=4, sticky="w")
        col += 1
        ttk.Label(self, text="Description").grid(row=0, column=col, padx=4, pady=4, sticky="w")

        self._listbox = tk.Listbox(self, width=70)
        self._listbox.grid(row=1, column=0, columnspan=4, padx=4, pady=4, sticky="we")

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=2, column=0, columnspan=4, padx=4, pady=4, sticky="we")

        ttk.Button(btn_frame, text="Add", command=self._add).grid(row=0, column=0, padx=2)
        ttk.Button(btn_frame, text="Edit", command=self._edit).grid(row=0, column=1, padx=2)
        ttk.Button(btn_frame, text="Remove", command=self._remove).grid(row=0, column=2, padx=2)

        self.columnconfigure(0, weight=1)

    def _add(self):
        d = _VarDialog(self._listbox)
        if d.result:
            self._vars.append(d.result)
            self._refresh()

    def _edit(self):
        idx = self._listbox.curselection()
        if not idx:
            messagebox.showwarning("No selection", "Select a variable to edit.")
            return
        i = idx[0]
        d = _VarDialog(self._listbox, data=self._vars[i])
        if d.result:
            self._vars[i] = d.result
            self._refresh()

    def _remove(self):
        idx = self._listbox.curselection()
        if not idx:
            messagebox.showwarning("No selection", "Select a variable to remove.")
            return
        self._vars.pop(idx[0])
        self._refresh()

    def _refresh(self):
        self._listbox.delete(0, tk.END)
        for v in self._vars:
            self._listbox.insert(tk.END, f"{v['name']:20s} {v['type']:12s} {str(v['initial']):10s} {v.get('description', '')}")

    def get_variables(self):
        return list(self._vars)

    def set_variables(self, variables):
        self._vars = list(variables)
        self._refresh()


class _VarDialog:
    """Modal dialog for adding/editing a variable."""

    def __init__(self, parent, data=None):
        self.result = None
        self._root = tk.Toplevel(parent)
        self._root.title("Variable" if not data else "Edit Variable")
        self._root.resizable(False, False)
        self._root.transient(parent)
        self._root.grab_set()

        name_val = tk.StringVar(value=(data or {}).get("name", ""))
        type_val = tk.StringVar(value=(data or {}).get("type", ALL_VAR_TYPES[0]))
        initial_val = tk.StringVar(value=str((data or {}).get("initial", "")))
        desc_val = tk.StringVar(value=(data or {}).get("description", ""))

        row = 0
        ttk.Label(self._root, text="Name:").grid(row=row, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(self._root, textvariable=name_val).grid(row=row, column=1, padx=8, pady=4, sticky="we")
        row += 1

        ttk.Label(self._root, text="Type:").grid(row=row, column=0, padx=8, pady=4, sticky="e")
        cb = ttk.Combobox(self._root, textvariable=type_val, values=ALL_VAR_TYPES, state="readonly", width=20)
        cb.grid(row=row, column=1, padx=8, pady=4, sticky="we")
        row += 1

        ttk.Label(self._root, text="Initial:").grid(row=row, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(self._root, textvariable=initial_val).grid(row=row, column=1, padx=8, pady=4, sticky="we")
        row += 1

        ttk.Label(self._root, text="Description:").grid(row=row, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(self._root, textvariable=desc_val).grid(row=row, column=1, padx=8, pady=4, sticky="we")
        row += 1

        btn_frame = ttk.Frame(self._root)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=12)

        def ok():
            name = name_val.get().strip()
            if not name:
                messagebox.showerror("Validation", "Name is required.")
                return
            self.result = {
                "name": name,
                "type": type_val.get(),
                "initial": initial_val.get().strip(),
                "description": desc_val.get().strip(),
            }
            self._root.destroy()

        ttk.Button(btn_frame, text="OK", command=ok).grid(row=0, column=0, padx=4)
        ttk.Button(btn_frame, text="Cancel", command=self._root.destroy).grid(row=0, column=1, padx=4)

        self._root.columnconfigure(1, weight=1)
        self._root.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self._root.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self._root.winfo_height()) // 2
        self._root.geometry(f"+{x}+{y}")


class GenProjectApp:
    """Main application window."""

    def __init__(self):
        self._root = tk.Tk()
        self._root.title("WiFi MCU Project Generator")
        self._root.geometry("820x620")
        self._root.minsize(700, 500)
        self._config_path = tk.StringVar()
        self._project_name = tk.StringVar()
        self._project_version = tk.StringVar()
        self._sta_ssid = tk.StringVar()
        self._sta_password = tk.StringVar()
        self._ap_ssid = tk.StringVar()
        self._ap_password = tk.StringVar()
        self._hostname = tk.StringVar()
        self._output_dir = tk.StringVar()
        self._variables = []
        self._build_ui()

    def _build_ui(self):
        # Main container with scrollbar
        main = ttk.Frame(self._root, padding=12)
        main.pack(fill="both", expand=True)

        # Scrollable area
        canvas = tk.Canvas(main, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main, orient="vertical", command=canvas.yview)
        self._scrollable_frame = ttk.Frame(canvas)

        self._scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=self._scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        # Bind mouse wheel to scroll
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _on_mousewheel_mac(event):
            canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

        if sys.platform == "darwin":
            self._scrollable_frame.bind_all("<Button-4>", _on_mousewheel_mac)
            self._scrollable_frame.bind_all("<Button-5>", _on_mousewheel_mac)
        else:
            self._scrollable_frame.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.bind_all("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        # --- Config file ---
        cfg_frame = ttk.LabelFrame(self._scrollable_frame, text="Configuration File", padding=8)
        cfg_frame.pack(fill="x", padx=4, pady=4)

        ttk.Entry(cfg_frame, textvariable=self._config_path, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(cfg_frame, text="Import", command=self._import_config).pack(side="right", padx=4)
        ttk.Button(cfg_frame, text="Export", command=self._export_config).pack(side="right", padx=4)

        # --- Project settings ---
        proj_frame = ttk.LabelFrame(self._scrollable_frame, text="Project Settings", padding=8)
        proj_frame.pack(fill="x", padx=4, pady=4)

        proj_frame.rowconfigure(0, weight=0)
        proj_frame.rowconfigure(1, weight=0)
        proj_frame.rowconfigure(2, weight=0)
        proj_frame.columnconfigure(0, weight=0)
        proj_frame.columnconfigure(1, weight=1)
        ttk.Label(proj_frame, text="Project Name:").grid(row=0, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(proj_frame, textvariable=self._project_name).grid(row=0, column=1, padx=(8, 0), sticky="we")
        ttk.Label(proj_frame, text="Version:").grid(row=1, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(proj_frame, textvariable=self._project_version).grid(row=1, column=1, padx=(8, 0), sticky="we")
        ttk.Label(proj_frame, text="Output Directory:").grid(row=2, column=0, padx=8, pady=4, sticky="e")
        proj_frame.columnconfigure(1, weight=1)

        # --- WiFi settings ---
        wifi_frame = ttk.LabelFrame(self._scrollable_frame, text="WiFi Settings", padding=8)
        wifi_frame.pack(fill="x", padx=4, pady=4)

        wifi_frame.rowconfigure(0, weight=0)
        wifi_frame.rowconfigure(1, weight=0)
        wifi_frame.rowconfigure(2, weight=0)
        wifi_frame.rowconfigure(3, weight=0)
        wifi_frame.columnconfigure(0, weight=0)
        wifi_frame.columnconfigure(1, weight=1)
        ttk.Label(wifi_frame, text="STA SSID:").grid(row=0, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(wifi_frame, textvariable=self._sta_ssid).grid(row=0, column=1, padx=(8, 0), sticky="we")
        ttk.Label(wifi_frame, text="STA Password:").grid(row=1, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(wifi_frame, textvariable=self._sta_password, show="*").grid(row=1, column=1, padx=(8, 0), sticky="we")
        ttk.Label(wifi_frame, text="AP SSID:").grid(row=2, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(wifi_frame, textvariable=self._ap_ssid).grid(row=2, column=1, padx=(8, 0), sticky="we")
        ttk.Label(wifi_frame, text="AP Password:").grid(row=3, column=0, padx=8, pady=4, sticky="e")
        ttk.Entry(wifi_frame, textvariable=self._ap_password, show="*").grid(row=3, column=1, padx=(8, 0), sticky="we")
        wifi_frame.columnconfigure(1, weight=1)

        # --- Hostname ---
        host_frame = ttk.LabelFrame(self._scrollable_frame, text="Hostname", padding=8)
        host_frame.pack(fill="x", padx=4, pady=4)
        ttk.Entry(host_frame, textvariable=self._hostname).pack(fill="x")

        # --- Variables ---
        var_frame = ttk.LabelFrame(self._scrollable_frame, text="User Variables", padding=8)
        var_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self._var_editor = VariableEditor(var_frame)
        self._var_editor.pack(fill="both", expand=True)

        # --- Action buttons ---
        btn_frame = ttk.Frame(self._scrollable_frame)
        btn_frame.pack(fill="x", padx=4, pady=12)
        ttk.Button(btn_frame, text="Install arduino-cli", command=self._install).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(btn_frame, text="Generate Project", command=self._generate, style="Accent.TButton").pack(side="left", fill="x", expand=True, padx=(4, 0))

    def _load_config(self, path):
        """Load a JSON config file into the form fields."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            messagebox.showerror("Error", f"Failed to load config:\n{e}")
            return

        proj = cfg.get("project", {})
        self._project_name.set(proj.get("name", ""))
        self._project_version.set(proj.get("version", ""))

        wifi = cfg.get("wifi", {})
        self._sta_ssid.set(wifi.get("sta_ssid", ""))
        self._sta_password.set(wifi.get("sta_password", ""))
        self._ap_ssid.set(wifi.get("ap_ssid", ""))
        self._ap_password.set(wifi.get("ap_password", ""))
        self._hostname.set(wifi.get("hostname", ""))

        variables = cfg.get("variables", [])
        self._var_editor.set_variables(variables)

    def _import_config(self):
        path = filedialog.askopenfilename(
            parent=self._root,
            title="Import Configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if path:
            self._config_path.set(path)
            self._load_config(path)

    def _export_config(self):
        path = filedialog.asksaveasfilename(
            parent=self._root,
            title="Export Configuration",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if path:
            cfg = self._build_config_dict()
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(cfg, f, indent=4)
                self._config_path.set(path)
                messagebox.showinfo("Exported", f"Configuration saved to:\n{path}")
            except OSError as e:
                messagebox.showerror("Error", f"Failed to save config:\n{e}")

    def _build_config_dict(self):
        """Build a config dict from the current form state."""
        return {
            "project": {
                "name": self._project_name.get().strip(),
                "version": self._project_version.get().strip(),
            },
            "wifi": {
                "sta_ssid": self._sta_ssid.get().strip(),
                "sta_password": self._sta_password.get().strip(),
                "ap_ssid": self._ap_ssid.get().strip(),
                "ap_password": self._ap_password.get().strip(),
                "hostname": self._hostname.get().strip(),
            },
            "variables": self._var_editor.get_variables(),
        }

    def _validate(self):
        """Validate form fields. Returns error message or None."""
        name = self._project_name.get().strip()
        if not name:
            return "Project name is required."
        version = self._project_version.get().strip()
        if not version:
            return "Version is required."
        hostname = self._hostname.get().strip()
        if not hostname:
            return "Hostname is required."
        return None

    def _install(self):
        """Run 'make install' to check/install arduino-cli."""
        progress = _ProgressDialog(self._root)
        progress.update("Checking arduino-cli installation...")

        result = subprocess.run(
            ["make", "install"],
            cwd=str(TEMPLATE_DIR),
            capture_output=True,
            text=True,
        )
        progress.update("Install output:\n" + result.stdout)
        if result.returncode != 0:
            progress.update("Install output:\n" + result.stdout + "\nErrors:\n" + result.stderr)
            progress.done()
            messagebox.showerror("Install Failed", f"Failed to install arduino-cli:\n{result.stderr}")
            return

        progress.update("Install complete!\n" + result.stdout)
        progress.done()
        messagebox.showinfo("Success", "arduino-cli is ready!\n" + result.stdout)

    def _generate(self):
        """Run the project generator."""
        err = self._validate()
        if err:
            messagebox.showerror("Validation Error", err)
            return

        name = self._project_name.get().strip()
        tmp_config = None

        try:
            # Write temp config
            tmp_config = SCRIPT_DIR / "_gui_temp_config.json"
            cfg = self._build_config_dict()
            with open(tmp_config, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=4)

            project_dir = SCRIPT_DIR / name
            if project_dir.exists():
                if not messagebox.askyesno("Overwrite", f"Project '{name}' already exists.\nOverwrite?"):
                    return
                shutil.rmtree(project_dir)

            # Show progress
            progress = _ProgressDialog(self._root)
            progress.update("Starting project generation...")

            # Run generator via subprocess
            result = subprocess.run(
                [sys.executable, str(GENPROJECT_SCRIPT), "--name", name, "--conf", str(tmp_config)],
                cwd=str(SCRIPT_DIR),
                capture_output=True,
                text=True,
            )
            progress.update("Build output:\n" + result.stdout)
            if result.returncode != 0:
                progress.update("Build output:\n" + result.stdout + "\nErrors:\n" + result.stderr)
                progress.done()
                messagebox.showerror("Generation Failed", f"Project generation failed:\n{result.stderr}")
                return

            progress.update("Success!\n" + result.stdout)
            progress.done()

            messagebox.showinfo("Success", f"Project '{name}' generated at:\n{project_dir}")

        except Exception as e:
            messagebox.showerror("Error", f"Unexpected error:\n{e}")
        finally:
            if tmp_config and tmp_config.exists():
                tmp_config.unlink()


def main():
    if not TEMPLATE_DIR.is_dir():
        messagebox.showerror("Error", f"Template directory not found:\n{TEMPLATE_DIR}")
        sys.exit(1)

    if not GENPROJECT_SCRIPT.is_file():
        messagebox.showerror("Error", f"Generator script not found:\n{GENPROJECT_SCRIPT}")
        sys.exit(1)

    app = GenProjectApp()
    app._root.mainloop()


if __name__ == "__main__":
    main()
