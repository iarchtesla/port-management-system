from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

from core.theme import ThemeManager, get_theme_manager

# ---------------------------------------------------------------------------
# Authentication / session
# ---------------------------------------------------------------------------
from modules.auth.models import Session, User
from modules.auth.views import LoginFrame

# ---------------------------------------------------------------------------
# Role #2: Ships & Containers (core domain, unchanged)
# ---------------------------------------------------------------------------
from modules.ships_containers.repository import (
    InMemoryContainerRepository,
    InMemoryShipRepository,
)
from modules.ships_containers.service import ContainerService, ShipService
from modules.ships_containers.views import ShipsContainersView

# ---------------------------------------------------------------------------
# Role #3: Storage Management (integrated from team deliverable)
# ---------------------------------------------------------------------------
from modules.storage_management.repository import InMemoryStorageRepository
from modules.storage_management.service import StorageManagementService
from modules.storage_management.views import StorageManagementView

# ---------------------------------------------------------------------------
# Customs (integrated from team deliverable)
# ---------------------------------------------------------------------------
from modules.customs.database import Database as CustomsDatabase
from modules.customs.database import seed_demo
from modules.customs.service import CustomsService
from modules.customs.views import CustomsView

# ---------------------------------------------------------------------------
# Database reports / overview
# ---------------------------------------------------------------------------
from modules.database_reports.overview import OverviewService
from modules.database_reports.views import ReportsView

# ---------------------------------------------------------------------------
# Delivery / truck exit workflow
# ---------------------------------------------------------------------------
from modules.delivery_testing.delivery import DeliveryService
from modules.delivery_testing.views import DeliveryView

# Backward-compatible header colour aliases.
NAVY = "#0b2545"
HEADER_TEXT = "#c9d6e2"


class PortManagementApp(tk.Tk):
    """Integrated, role-aware desktop application."""

    def __init__(self) -> None:
        super().__init__()
        self.logged_out = False
        self.title("Port Management System")
        self.geometry("1280x820")
        self.minsize(1100, 700)

        self.theme: ThemeManager = get_theme_manager()
        session = Session.get()
        initial_mode = self.theme.resolve_initial_mode(session.theme_mode)
        session.theme_mode = initial_mode
        self.theme.apply(initial_mode, root=self)

        env_role = os.environ.get("PORT_ROLE")
        if env_role:
            self._apply_env_role(env_role)
            self._start_application()
        else:
            self._show_login()

    # ------------------------------------------------------------------ #
    # Startup / login
    # ------------------------------------------------------------------ #
    def _apply_env_role(self, env_role: str) -> None:
        role = env_role.strip().lower()
        role = {"manager": "admin", "officer": "user"}.get(role, role)
        if role not in ("admin", "user"):
            role = "admin"
        session = Session.get()
        session.user = User(f"env-{role}", role)
        session.access = session.user.permissions()

    def _clear_window(self) -> None:
        for widget in self.winfo_children():
            widget.destroy()

    def _show_login(self) -> None:
        """Render the login screen in the main window and keep it running."""
        self._clear_window()
        login = LoginFrame(
            self,
            on_success=self._start_application,
            on_exit=self.destroy,
        )
        login.pack(fill="both", expand=True)

    def _start_application(self) -> None:
        session = Session.get()
        if session.user is None or session.access is None:
            self._show_login()
            return
        self._clear_window()
        self._build_services()
        self._build_shell()

    # ------------------------------------------------------------------ #
    # Shared services
    # ------------------------------------------------------------------ #
    def _build_services(self) -> None:
        session = Session.get()
        self.session = session
        self.user = session.user
        self.access = session.access
        assert self.user is not None and self.access is not None

        # Ships & Containers
        self.ship_repository = InMemoryShipRepository()
        self.container_repository = InMemoryContainerRepository()
        self.ship_service = ShipService(self.ship_repository)
        self.container_service = ContainerService(
            self.container_repository, self.ship_repository
        )

        # Storage Management
        self.storage_repository = InMemoryStorageRepository()
        self.storage_service = StorageManagementService(
            self.storage_repository, self.container_service
        )
        self._seed_storage_locations()

        # Customs
        if session.customs_db is None:
            session.customs_db = CustomsDatabase()
            seed_demo(session.customs_db)
        self.customs_db = session.customs_db
        self.customs_service = session.customs_service or CustomsService(
            self.customs_db
        )

        # Delivery workflow
        self.delivery_service = DeliveryService(self.container_repository)

        # Reports
        self.overview_service = OverviewService(
            ship_repository=self.ship_repository,
            container_repository=self.container_repository,
            storage_service=self.storage_service,
            customs_service=self.customs_service,
        )

    def _seed_storage_locations(self) -> None:
        defaults = (
            ("DRY-01", "Dry cargo", 50, 1_000_000, False),
            ("COLD-01", "Refrigerated", 20, 500_000, True),
            ("HAZ-01", "Hazardous", 10, 300_000, False),
        )
        for location_id, zone, slots, weight, refrigerated in defaults:
            try:
                self.storage_service.add_location(
                    location_id, zone, slots, weight, refrigerated
                )
            except Exception:
                # Location already exists (e.g. service was reused) – safe to skip.
                pass

    # ------------------------------------------------------------------ #
    # Shell
    # ------------------------------------------------------------------ #
    def _build_shell(self) -> None:
        self._active_tab = ""
        self._context_var = tk.StringVar(value="")
        self._footer_var = tk.StringVar(value="")
        self._theme_button_var = tk.StringVar(
            value=self._theme_button_text()
        )

        header = ttk.Frame(self, style="Header.TFrame")
        header.pack(fill="x")
        inner = ttk.Frame(header, style="Header.TFrame")
        inner.pack(fill="x", padx=22, pady=(12, 10))

        title_box = ttk.Frame(inner, style="Header.TFrame")
        title_box.pack(side="left")
        ttk.Label(
            title_box,
            text="Port Management System",
            style="HeaderTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            title_box,
            textvariable=self._context_var,
            style="HeaderSubtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        ttk.Button(
            inner,
            text="Sign out",
            style="Header.TButton",
            command=self._logout,
        ).pack(side="right")
        ttk.Button(
            inner,
            textvariable=self._theme_button_var,
            style="HeaderGhost.TButton",
            command=self._toggle_theme,
        ).pack(side="right", padx=(0, 8))

        if self.access.is_read_only:
            banner = ttk.Frame(self, style="Notice.TFrame")
            banner.pack(fill="x", padx=10, pady=(8, 0))
            ttk.Label(
                banner,
                text=(
                    "Read-only session. You can view, search, filter, and export, "
                    "but data-changing controls are disabled."
                ),
                style="Notice.TLabel",
                anchor="w",
                padding=(12, 8),
            ).pack(fill="x")

        footer = ttk.Frame(self, style="StatusBar.TFrame")
        footer.pack(side="bottom", fill="x")
        self._footer_label = ttk.Label(
            footer,
            textvariable=self._footer_var,
            style="StatusBar.TLabel",
            anchor="w",
            padding=(12, 6),
        )
        self._footer_label.pack(fill="x")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(10, 8))
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._add_ships_tab()
        self._add_storage_tab()
        self._add_customs_tab()
        self._add_reports_tab()
        self._add_delivery_tab()

        # Read-only users still see all operational tabs, but each view
        # disables mutating controls.
        if self.access.is_read_only:
            self.notebook.tab(0, text="Ships & Containers (read-only)")

        self.notebook.select(0)
        self.after_idle(self._on_tab_changed)

    def _theme_button_text(self) -> str:
        return "Light mode" if self.theme.is_dark else "Dark mode"

    def _toggle_theme(self) -> None:
        palette = self.theme.toggle(root=self, persist=True)
        Session.get().theme_mode = palette.name
        self._theme_button_var.set(self._theme_button_text())
        self._update_footer()
        self._set_app_status(
            f"{palette.name.title()} mode enabled across all open views."
        )

    def _on_tab_changed(self, _event=None) -> None:
        try:
            if not self.winfo_exists():
                return
            tab_name = ""
            try:
                selected = self.notebook.select()
                if selected:
                    tab_name = self.notebook.tab(selected, "text")
            except tk.TclError:
                pass
            self._active_tab = tab_name

            role = "Admin" if self.access.is_admin else "Read-only"
            context = f"{self.user.username}  ·  {role} access"
            if tab_name:
                context += f"  ·  {tab_name}"
            self._context_var.set(context)
            self._update_footer()
        except tk.TclError:
            return

    def _update_footer(self) -> None:
        try:
            if not self.winfo_exists():
                return
            theme_name = "Dark" if self.theme.is_dark else "Light"
            access = "Admin" if self.access.is_admin else "Read-only"
            tab_name = self._active_tab or "No tab selected"
            self._footer_var.set(
                f"Theme: {theme_name}   |   Access: {access}   |   View: {tab_name}"
            )
            self._footer_label.configure(style="StatusBar.TLabel")
        except tk.TclError:
            return

    def _set_app_status(self, message: str, error: bool = False) -> None:
        self._footer_var.set(message)
        self._footer_label.configure(
            style="ErrorStatusBar.TLabel" if error else "SuccessStatusBar.TLabel"
        )

        def _reset() -> None:
            try:
                if self.winfo_exists():
                    self._update_footer()
            except tk.TclError:
                return

        self.after(3500, _reset)

    # ------------------------------------------------------------------ #
    def _add_ships_tab(self) -> None:
        frame = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(frame, text="Ships & Containers")
        view = ShipsContainersView(
            frame,
            self.ship_service,
            self.container_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_storage_tab(self) -> None:
        frame = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(frame, text="Storage Management")
        view = StorageManagementView(
            frame,
            self.storage_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_customs_tab(self) -> None:
        frame = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(frame, text="Customs")
        view = CustomsView(
            frame,
            self.customs_service,
            username=self.user.username,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_reports_tab(self) -> None:
        frame = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(frame, text="Database Reports")
        view = ReportsView(frame, self.overview_service)
        view.pack(fill="both", expand=True)

    def _add_delivery_tab(self) -> None:
        frame = ttk.Frame(self.notebook, padding=(8, 8))
        self.notebook.add(frame, text="Delivery Testing")
        view = DeliveryView(
            frame,
            self.delivery_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    # Session control
    # ------------------------------------------------------------------ #
    def _logout(self) -> None:
        if not messagebox.askyesno(
            "Sign out", "Sign out and return to the login screen?"
        ):
            return
        self.session.logout()
        self._show_login()


def main() -> None:
    app = PortManagementApp()
    app.mainloop()


if __name__ == "__main__":
    main()
