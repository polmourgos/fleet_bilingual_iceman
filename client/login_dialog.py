"""Tkinter connection/login dialog for local and LAN Fleet installations.

This dialog is deliberately a standalone component. The main GUI must not enable
LAN mode until every shared-data screen has completed repository migration.
"""
import tkinter as tk
from tkinter import messagebox, ttk

from client.connection import ConnectionProfile, authenticate_lan
from client.api_client import ApiError


def connect_profile(mode, server_url="", username="", password=""):
    """Validate a selected mode and authenticate LAN without local fallback."""
    if mode == "local":
        return ConnectionProfile(mode="local").validated(), None
    if mode != "lan":
        raise ValueError("Επιλέξτε έγκυρο τρόπο σύνδεσης")
    profile = ConnectionProfile(mode="lan", server_url=server_url).validated()
    api = authenticate_lan(profile, username.strip(), password)
    return profile, api


class ConnectionDialog:
    """Modal dialog returning (profile, api_client), or None when cancelled."""

    def __init__(self, parent, initial_profile=None):
        self.parent = parent
        self.initial_profile = (initial_profile or ConnectionProfile()).validated()
        self.result = None
        self.window = tk.Toplevel(parent)
        self.window.title("Σύνδεση Fleet Manager")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()

        self.mode = tk.StringVar(value=self.initial_profile.mode)
        self.server_url = tk.StringVar(value=self.initial_profile.server_url)
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self._build()
        self._update_fields()
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        self.window.bind("<Return>", lambda _event: self.connect())

    def _build(self):
        frame = ttk.Frame(self.window, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")
        ttk.Label(frame, text="Επιλογή βάσης δεδομένων",
                  font=("TkDefaultFont", 12, "bold")).grid(
                      row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        ttk.Radiobutton(frame, text="Τοπική βάση (SQLite)", variable=self.mode,
                        value="local", command=self._update_fields).grid(
                            row=1, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(frame, text="Κεντρικός server (LAN)", variable=self.mode,
                        value="lan", command=self._update_fields).grid(
                            row=2, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.lan_frame = ttk.Frame(frame)
        self.lan_frame.grid(row=3, column=0, columnspan=2, sticky="ew")
        ttk.Label(self.lan_frame, text="Διεύθυνση server").grid(row=0, column=0, sticky="w")
        self.url_entry = ttk.Entry(self.lan_frame, textvariable=self.server_url, width=38)
        self.url_entry.grid(row=1, column=0, sticky="ew", pady=(2, 8))
        ttk.Label(self.lan_frame, text="Όνομα χρήστη").grid(row=2, column=0, sticky="w")
        self.user_entry = ttk.Entry(self.lan_frame, textvariable=self.username, width=38)
        self.user_entry.grid(row=3, column=0, sticky="ew", pady=(2, 8))
        ttk.Label(self.lan_frame, text="Κωδικός").grid(row=4, column=0, sticky="w")
        self.password_entry = ttk.Entry(self.lan_frame, textvariable=self.password,
                                        show="*", width=38)
        self.password_entry.grid(row=5, column=0, sticky="ew", pady=(2, 8))

        actions = ttk.Frame(frame)
        actions.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(actions, text="Ακύρωση", command=self.cancel).grid(row=0, column=0, padx=4)
        ttk.Button(actions, text="Σύνδεση", command=self.connect).grid(row=0, column=1, padx=4)

    def _update_fields(self):
        state = "normal" if self.mode.get() == "lan" else "disabled"
        for widget in (self.url_entry, self.user_entry, self.password_entry):
            widget.configure(state=state)

    def connect(self):
        try:
            self.result = connect_profile(
                self.mode.get(), self.server_url.get(),
                self.username.get(), self.password.get(),
            )
        except (ValueError, ApiError, OSError, RuntimeError) as exc:
            messagebox.showerror("Αποτυχία σύνδεσης", str(exc), parent=self.window)
            return
        self.password.set("")
        self.window.destroy()

    def cancel(self):
        self.result = None
        self.password.set("")
        self.window.destroy()

    def show(self):
        self.parent.wait_window(self.window)
        return self.result
