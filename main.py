from __future__ import annotations

import os
import tkinter as tk

from modules.ships_containers.permissions import RolePermissions
from modules.ships_containers.repository import (
    InMemoryContainerRepository,
    InMemoryShipRepository,
)
from modules.ships_containers.service import ContainerService, ShipService
from modules.ships_containers.views import (
    BG,
    NAVY,
    ShipsContainersView,
    configure_styles,
)


class PortManagementApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Port Management System - Ships & Containers")
        self.geometry("1180x760")
        self.minsize(980, 620)

        configure_styles(self)

        self.access = RolePermissions.from_role(os.environ.get("PORT_ROLE", "admin"))

        self.ship_repository = InMemoryShipRepository()
        self.container_repository = InMemoryContainerRepository()
        self.ship_service = ShipService(self.ship_repository)
        self.container_service = ContainerService(
            self.container_repository,
            self.ship_repository,
        )

        self._build_shell()

    def _build_shell(self) -> None:
        header = tk.Frame(self, bg=NAVY)
        header.pack(fill="x")

        inner = tk.Frame(header, bg=NAVY)
        inner.pack(fill="x", padx=24, pady=18)

        tk.Label(
            inner,
            text="Port Management System",
            bg=NAVY,
            fg="#ffffff",
            font=("Segoe UI", 21, "bold"),
        ).pack(anchor="w")
        tk.Label(
            inner,
            text=(
                "Role #2  |  Ships & Containers  |  "
                f"{self.access.role.title()} access"
            ),
            bg=NAVY,
            fg="#c9d6e2",
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(3, 0))

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(16, 12))

        view = ShipsContainersView(
            body,
            self.ship_service,
            self.container_service,
            role=self.access.role,
        )
        view.pack(fill="both", expand=True)


def main() -> None:
    app = PortManagementApp()
    app.mainloop()


if __name__ == "__main__":
    main()
