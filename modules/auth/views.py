from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .models import Session


class LoginFrame(ttk.Frame):
    """Login screen rendered inside the main application window."""

    def __init__(
        self,
        master: tk.Misc,
        on_success,
        on_exit,
    ) -> None:
        super().__init__(master, padding=40)
        self.on_success = on_success
        self.on_exit = on_exit

        self.username_var = tk.StringVar(value="officer")
        self.password_var = tk.StringVar()
        self.error_var = tk.StringVar()

        self._build()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        card = ttk.Frame(self, padding=30, relief="solid", borderwidth=1)
        card.pack(expand=True)

        ttk.Label(
            card,
            text="Port Management System",
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            card,
            text="Sign in to continue",
            font=("Segoe UI", 11),
            foreground="#667085",
        ).pack(anchor="w", pady=(2, 18))

        ttk.Label(card, text="Username").pack(anchor="w")
        username_entry = ttk.Entry(
            card, textvariable=self.username_var, width=34
        )
        username_entry.pack(fill="x", pady=(2, 10))

        ttk.Label(card, text="Password").pack(anchor="w")
        password_entry = ttk.Entry(
            card,
            textvariable=self.password_var,
            show="*",
            width=34,
        )
        password_entry.pack(fill="x", pady=(2, 6))

        ttk.Label(
            card,
            textvariable=self.error_var,
            foreground="#b91c1c",
        ).pack(anchor="w", pady=(2, 10))

        buttons = ttk.Frame(card)
        buttons.pack(fill="x", pady=(4, 0))
        ttk.Button(buttons, text="Exit", command=self.on_exit).pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(
            buttons,
            text="Sign in",
            command=self.attempt_login,
        ).pack(side="right")

        username_entry.bind("<Return>", lambda _event: self.attempt_login())
        password_entry.bind("<Return>", lambda _event: self.attempt_login())
        self.after(100, password_entry.focus_set)

        ttk.Label(
            card,
            text="Demo: officer / officer123  •  manager / manager123",
            foreground="#667085",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(16, 0))

    # ------------------------------------------------------------------ #
    def attempt_login(self) -> None:
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if Session.get().login(username, password):
            self.error_var.set("")
            self.on_success()
            return
        self.error_var.set("Invalid username or password.")


class LoginDialog(tk.Toplevel):
    """Optional modal login dialog retained for standalone/backward compatibility."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.logged_in = False
        self.title("Port Management System - Sign in")
        self.geometry("380x260")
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
