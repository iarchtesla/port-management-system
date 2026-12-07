from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from core.theme import ThemeManager, get_theme_manager

from .models import Session


class LoginFrame(ttk.Frame):
    """Polished login screen rendered inside the main application window."""

    def __init__(
        self,
        master: tk.Misc,
        on_success,
        on_exit,
    ) -> None:
        super().__init__(master, style="App.TFrame", padding=24)
        self.on_success = on_success
        self.on_exit = on_exit
        self.theme: ThemeManager = get_theme_manager()

        self.username_var = tk.StringVar(value="officer")
        self.password_var = tk.StringVar()
        self.error_var = tk.StringVar()
        self._theme_button_var = tk.StringVar(value=self._theme_button_text())

        self._build()
        self._remove_theme_listener = self.theme.add_listener(
            self._on_theme_changed
        )
        self.bind("<Destroy>", self._on_destroy)

    # ------------------------------------------------------------------ #
    def _theme_button_text(self) -> str:
        return "Light mode" if self.theme.is_dark else "Dark mode"

    def _build(self) -> None:
        outer = ttk.Frame(self, style="App.TFrame")
        outer.pack(fill="both", expand=True)

        card = ttk.Frame(outer, style="BorderedCard.TFrame")
        card.place(relx=0.5, rely=0.5, anchor="center")

        header = ttk.Frame(card, style="Header.TFrame", padding=(36, 26))
        header.pack(fill="x")
        ttk.Label(
            header,
            text="Port Management System",
            style="Title.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Integrated port operations workspace",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        body = ttk.Frame(card, style="Card.TFrame", padding=(36, 28))
        body.pack(fill="both", expand=True)

        top_row = ttk.Frame(body, style="Card.TFrame")
        top_row.pack(fill="x")
        ttk.Label(
            top_row,
            text="Sign in",
            style="DialogTitle.TLabel",
        ).pack(side="left")
        ttk.Button(
            top_row,
            textvariable=self._theme_button_var,
            style="CardGhost.TButton",
            command=self._toggle_theme,
        ).pack(side="right")

        ttk.Label(
            body,
            text="Use your port operations account to continue.",
            style="CardMuted.TLabel",
        ).pack(anchor="w", pady=(4, 18))

        ttk.Label(body, text="Username", style="Card.TLabel").pack(anchor="w")
        username_entry = ttk.Entry(
            body, textvariable=self.username_var, width=36
        )
        username_entry.pack(fill="x", pady=(4, 12))

        ttk.Label(body, text="Password", style="Card.TLabel").pack(anchor="w")
        password_entry = ttk.Entry(
            body,
            textvariable=self.password_var,
            show="*",
            width=36,
        )
        password_entry.pack(fill="x", pady=(4, 8))

        ttk.Label(
            body,
            textvariable=self.error_var,
            style="Error.Card.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.pack(fill="x", pady=(4, 0))
        ttk.Button(
            buttons,
            text="Sign in",
            style="Accent.TButton",
            command=self.attempt_login,
        ).pack(side="right")
        ttk.Button(
            buttons,
            text="Exit",
            command=self.on_exit,
        ).pack(side="right", padx=(0, 8))

        username_entry.bind("<Return>", lambda _event: self.attempt_login())
        password_entry.bind("<Return>", lambda _event: self.attempt_login())
        username_entry.bind("<Escape>", lambda _event: self.on_exit())
        password_entry.bind("<Escape>", lambda _event: self.on_exit())
        self.after(100, password_entry.focus_set)

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=(20, 14))
        ttk.Label(
            body,
            text="Demo accounts",
            style="Card.TLabel",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            body,
            text=(
                "manager / manager123  ·  admin access\n"
                "officer / officer123  ·  read-only access"
            ),
            style="CardMuted.TLabel",
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

    # ------------------------------------------------------------------ #
    def _toggle_theme(self) -> None:
        palette = self.theme.toggle(
            root=self.winfo_toplevel(), persist=True
        )
        Session.get().theme_mode = palette.name
        self.error_var.set("")

    def _on_theme_changed(self, _palette) -> None:
        try:
            self._theme_button_var.set(self._theme_button_text())
        except tk.TclError:
            pass

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self:
            remover = getattr(self, "_remove_theme_listener", None)
            if remover is not None:
                remover()
                self._remove_theme_listener = None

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
        self.theme = get_theme_manager()
        self.theme.register_toplevel(self)
        self.logged_in = False
        self.title("Port Management System - Sign in")
        self.geometry("400x290")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, style="App.TFrame", padding=22)
        frame.pack(fill="both", expand=True)

        card = ttk.Frame(frame, style="BorderedCard.TFrame", padding=24)
        card.pack(fill="both", expand=True)

        ttk.Label(
            card,
            text="Sign in",
            style="DialogTitle.TLabel",
        ).pack(anchor="w", pady=(0, 4))
        ttk.Label(
            card,
            text="manager / manager123  ·  officer / officer123",
            style="CardMuted.TLabel",
        ).pack(anchor="w", pady=(0, 14))

        ttk.Label(card, text="Username", style="Card.TLabel").pack(anchor="w")
        self.username_var = tk.StringVar(value="officer")
        ttk.Entry(card, textvariable=self.username_var, width=32).pack(
            fill="x", pady=(2, 8)
        )

        ttk.Label(card, text="Password", style="Card.TLabel").pack(anchor="w")
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(
            card, textvariable=self.password_var, show="*", width=32
        )
        password_entry.pack(fill="x", pady=(2, 14))
        password_entry.focus_set()

        buttons = ttk.Frame(card, style="Card.TFrame")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", command=self._cancel).pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(
            buttons,
            text="Sign in",
            style="Accent.TButton",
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
