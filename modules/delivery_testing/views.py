from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from core.theme import ThemeManager, get_theme_manager

from .delivery import DeliveryError, DeliveryService


class DeliveryView(ttk.Frame):
    """Delivery-note / truck-exit workflow tab."""

    def __init__(
        self,
        master: tk.Misc,
        service: DeliveryService,
        role: str = "admin",
    ) -> None:
        super().__init__(master, padding=12)
        self.theme: ThemeManager = get_theme_manager()
        self.service = service
        self.is_admin = role == "admin"
        self._container_var = tk.StringVar()
        self._truck_var = tk.StringVar()
        self._destination_var = tk.StringVar()
        self._status_message = tk.StringVar(value="Ready.")

        self._build_header()
        if not self.is_admin:
            self._build_read_only_banner()
        self._build_form()
        self._build_status_bar()
        self._build_table()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build_header(self) -> None:
        header = ttk.Frame(self, style="App.TFrame")
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(
            header,
            text="Delivery and truck exit",
            style="SectionTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Create delivery notes and complete the final gate workflow.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 0))

    def _build_read_only_banner(self) -> None:
        banner = ttk.Frame(self, style="Notice.TFrame")
        banner.pack(fill="x", pady=(0, 10))
        ttk.Label(
            banner,
            text=(
                "Read-only session. Delivery notes are visible, but creating "
                "or completing a delivery requires admin access."
            ),
            style="Notice.TLabel",
            anchor="w",
            padding=(12, 8),
        ).pack(fill="x")

    # ------------------------------------------------------------------ #
    def _build_form(self) -> None:
        form = ttk.LabelFrame(self, text="Create delivery note", padding=12)
        form.pack(fill="x", pady=(0, 10))
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(form, text="Container").grid(row=0, column=0, sticky="w")
        self.container_combo = ttk.Combobox(
            form, textvariable=self._container_var, state="readonly"
        )
        self.container_combo.grid(row=0, column=1, sticky="ew", padx=(6, 12))

        ttk.Label(form, text="Truck ID").grid(row=0, column=2, sticky="w")
        ttk.Entry(form, textvariable=self._truck_var, width=18).grid(
            row=0, column=3, sticky="ew", padx=(6, 0)
        )

        ttk.Label(form, text="Destination").grid(
            row=1, column=0, sticky="w", pady=(8, 0)
        )
        ttk.Entry(form, textvariable=self._destination_var).grid(
            row=1, column=1, columnspan=3, sticky="ew", padx=(6, 0), pady=(8, 0)
        )

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=4, sticky="e", pady=(10, 0))
        self._create_button = ttk.Button(
            buttons,
            text="Create note",
            style="Accent.TButton",
            command=self._create_note,
        )
        self._create_button.pack(side="left", padx=(0, 8))
        self._complete_button = ttk.Button(
            buttons,
            text="Complete delivery",
            command=self._complete_delivery,
        )
        self._complete_button.pack(side="left")
        if not self.is_admin:
            for button in (self._create_button, self._complete_button):
                button.configure(state="disabled")

    # ------------------------------------------------------------------ #
    def _build_status_bar(self) -> None:
        bar = ttk.Frame(self, style="StatusBar.TFrame")
        bar.pack(side="bottom", fill="x", pady=(8, 0))
        self._status_label = ttk.Label(
            bar,
            textvariable=self._status_message,
            style="StatusBar.TLabel",
            anchor="w",
            padding=(12, 6),
        )
        self._status_label.pack(fill="x")

    # ------------------------------------------------------------------ #
    def _build_table(self) -> None:
        table = ttk.LabelFrame(self, text="Delivery notes", padding=8)
        table.pack(fill="both", expand=True)
        table.rowconfigure(0, weight=1)
        table.columnconfigure(0, weight=1)

        columns = (
            "container_id",
            "truck_id",
            "destination",
            "status",
            "delivered_at",
        )
        self.tree = ttk.Treeview(
            table,
            columns=columns,
            show="headings",
            height=12,
            selectmode="browse",
        )
        for column, heading, width in zip(
            columns,
            ("Container", "Truck", "Destination", "Status", "Delivered at"),
            (150, 120, 220, 120, 200),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=70, anchor="w")
        scrollbar = ttk.Scrollbar(
            table, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.theme.register_treeview(self.tree)

    # ------------------------------------------------------------------ #
    def _refresh_containers(self) -> None:
        overview = self.service.container_repository
        options = [
            f"{container.container_id} ({container.status.name.title()})"
            for container in overview.list_all()
        ]
        self.container_combo.configure(values=options)
        if not self._container_var.get() and options:
            self._container_var.set(options[0])

    @staticmethod
    def _container_id_from_label(label: str) -> str:
        return label.split(" ", 1)[0].strip()

    # ------------------------------------------------------------------ #
    def _create_note(self) -> None:
        label = self._container_var.get().strip()
        if not label:
            self._set_status("Select a container first.", error=True)
            messagebox.showwarning(
                "Delivery", "Select a container first.", parent=self.winfo_toplevel()
            )
            return
        container_id = self._container_id_from_label(label)
        try:
            self.service.create_note(
                container_id,
                truck_id=self._truck_var.get(),
                destination=self._destination_var.get(),
            )
        except DeliveryError as error:
            self._set_status(str(error), error=True)
            messagebox.showerror(
                "Delivery", str(error), parent=self.winfo_toplevel()
            )
            return
        self.refresh()
        self._set_status(f"Delivery note created for {container_id}.")
        messagebox.showinfo(
            "Delivery",
            f"Delivery note created for {container_id}.",
            parent=self.winfo_toplevel(),
        )

    # ------------------------------------------------------------------ #
    def _complete_delivery(self) -> None:
        label = self._container_var.get().strip()
        if not label:
            self._set_status("Select a container first.", error=True)
            messagebox.showwarning(
                "Delivery", "Select a container first.", parent=self.winfo_toplevel()
            )
            return
        container_id = self._container_id_from_label(label)
        try:
            self.service.complete_delivery(
                container_id,
                truck_id=self._truck_var.get(),
                destination=self._destination_var.get(),
            )
        except DeliveryError as error:
            self._set_status(str(error), error=True)
            messagebox.showerror(
                "Delivery", str(error), parent=self.winfo_toplevel()
            )
            return
        self.refresh()
        self._set_status(f"Container {container_id} marked as delivered.")
        messagebox.showinfo(
            "Delivery",
            f"Container {container_id} marked as delivered.",
            parent=self.winfo_toplevel(),
        )

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        self._refresh_containers()
        for item in self.tree.get_children():
            self.tree.delete(item)
        notes = self.service.list_notes()
        for index, note in enumerate(notes):
            tags = ["odd"] if index % 2 else []
            status_key = note.status.lower()
            if status_key in self.theme.palette.status_colors:
                tags.append(status_key)
            self.tree.insert(
                "",
                "end",
                values=(
                    note.container_id,
                    note.truck_id or "—",
                    note.destination or "—",
                    note.status.title(),
                    note.delivered_at or "—",
                ),
                tags=tuple(tags),
            )
        if not notes:
            self._set_status("No delivery notes yet.")
        elif self._status_message.get() in ("Ready.", "No delivery notes yet."):
            self._set_status(f"Showing {len(notes)} delivery note(s).")

    # ------------------------------------------------------------------ #
    def _set_status(self, message: str, error: bool = False) -> None:
        self._status_message.set(message)
        self._status_label.configure(
            style="ErrorStatusBar.TLabel" if error else "StatusBar.TLabel"
        )
