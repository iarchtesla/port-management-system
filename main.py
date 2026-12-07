from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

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
from modules.ships_containers.views import ShipsContainersView, configure_styles

# ---------------------------------------------------------------------------
# Role #3: Storage Management (integrated from team deliverable)
# ---------------------------------------------------------------------------
from modules.storage_management.repository import InMemoryStorageRepository
from modules.storage_management.service import StorageManagementService
from modules.storage_management.views import (
    StorageManagementView,
    configure_storage_styles,
)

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
        configure_styles(self)
        try:
            configure_storage_styles(self)
        except tk.TclError:
            pass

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
        header = tk.Frame(self, bg=NAVY)
        header.pack(fill="x")
        inner = tk.Frame(header, bg=NAVY)
        inner.pack(fill="x", padx=22, pady=12)

        tk.Label(
            inner,
            text="Port Management System",
            bg=NAVY,
            fg="#ffffff",
            font=("Segoe UI", 18, "bold"),
        ).pack(side="left")
        tk.Label(
            inner,
            text=(
                f"{self.user.username}  |  {self.access.role.title()} access"
            ),
            bg=NAVY,
            fg=HEADER_TEXT,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(18, 0))
        ttk.Button(inner, text="Sign out", command=self._logout).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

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

    # ------------------------------------------------------------------ #
    def _add_ships_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Ships & Containers")
        view = ShipsContainersView(
            frame,
            self.ship_service,
            self.container_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_storage_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Storage Management")
        view = StorageManagementView(
            frame,
            self.storage_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_customs_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Customs")
        view = CustomsView(
            frame,
            self.customs_service,
            username=self.user.username,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)

    def _add_reports_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Database Reports")
        view = ReportsView(frame, self.overview_service)
        view.pack(fill="both", expand=True)

    def _add_delivery_tab(self) -> None:
        frame = ttk.Frame(self.notebook)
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
