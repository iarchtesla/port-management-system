from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .models import Session


class LoginDialog(tk.Toplevel):
    """Small modal login dialog used by the integrated application."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.logged_in = False
        self.title("Port Management System - Sign in")
        self.geometry("360x220")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=22)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Sign in",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        ttk.Label(
            frame,
            text="Demo: officer / officer123  or  manager / manager123",
            foreground="#667085",
        ).pack(anchor="w", pady=(0, 12))

        ttk.Label(frame, text="Username").pack(anchor="w")
        self.username_var = tk.StringVar(value="officer")
        ttk.Entry(frame, textvariable=self.username_var, width=32).pack(
            fill="x", pady=(2, 8)
        )

        ttk.Label(frame, text="Password").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(
            frame, textvariable=self.password_var, show="*", width=32
        )
        password_entry.pack(fill="x", pady=(2, 14))
        password_entry.focus_set()

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", command=self._cancel).pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(
            buttons,
            text="Sign in",
            command=self._attempt_login,
        ).pack(side="right")

        self.bind("<Return>", lambda _event: self._attempt_login())
        self.bind("<Escape>", lambda _event: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    # ------------------------------------------------------------------ #
    def _attempt_login(self) -> None:
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if Session.get().login(username, password):
            self.logged_in = True
            self.destroy()
            return
        messagebox.showerror(
            "Sign in failed",
            "Invalid username or password.",
            parent=self,
        )

    def _cancel(self) -> None:
        self.logged_in = False
        self.destroy()
