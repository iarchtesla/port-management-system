from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from core.theme import ThemeManager, get_theme_manager
from modules.customs.logic import Checks, CustomsError
from modules.customs.service import CustomsService, User as CustomsUser


class CustomsView(ttk.Frame):
    """Compact desktop view over the existing customs service."""

    def __init__(
        self,
        master: tk.Misc,
        service: CustomsService,
        username: str,
        role: str,  # project role: admin | user
    ) -> None:
        super().__init__(master, padding=12)
        self.theme: ThemeManager = get_theme_manager()
        self.service = service
        self.username = username
        self.role = role
        self.customs_user = CustomsUser(
            username=username,
            role="manager" if role == "admin" else "officer",
        )
        self._search_var = tk.StringVar()
        self._status_var = tk.StringVar(value="all")
        self._status_message = tk.StringVar(value="Ready.")
        self._selected_id: str | None = None

        self._build_header()
        if role == "user":
            self._build_read_only_banner()
        self._build_metrics()
        self._build_toolbar()
        self._build_status_bar()
        self._build_table()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build_header(self) -> None:
        header = ttk.Frame(self, style="App.TFrame")
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(
            header,
            text="Customs clearance",
            style="SectionTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Inspect containers, review holds, and issue invoices.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 0))

    def _build_read_only_banner(self) -> None:
        banner = ttk.Frame(self, style="Notice.TFrame")
        banner.pack(fill="x", pady=(0, 10))
        ttk.Label(
            banner,
            text=(
                "Read-only session. You can inspect containers and issue invoices, "
                "but editing customs records requires admin access."
            ),
            style="Notice.TLabel",
            anchor="w",
            padding=(12, 8),
        ).pack(fill="x")

    # ------------------------------------------------------------------ #
    def _build_metrics(self) -> None:
        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 10))
        self.metric_vars = {
            "total": tk.StringVar(value="0"),
            "cleared": tk.StringVar(value="0"),
            "hold": tk.StringVar(value="0"),
            "rejected": tk.StringVar(value="0"),
            "revenue": tk.StringVar(value="0.00"),
        }
        captions = (
            ("total", "Containers"),
            ("cleared", "Cleared"),
            ("hold", "On hold"),
            ("rejected", "Rejected"),
            ("revenue", "Invoice revenue"),
        )
        for index, (key, caption) in enumerate(captions):
            metrics.columnconfigure(index, weight=1, uniform="metric")
            card = ttk.Frame(
                metrics, style="BorderedCard.TFrame", padding=10
            )
            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=(0 if index == 0 else 8, 0),
            )
            ttk.Label(
                card, text=caption, style="CardMuted.TLabel"
            ).pack(anchor="w")
            ttk.Label(
                card,
                textvariable=self.metric_vars[key],
                style="Card.TLabel",
                font=("Segoe UI", 15, "bold"),
            ).pack(anchor="w")

    # ------------------------------------------------------------------ #
    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(toolbar, text="Search", style="Muted.TLabel").pack(side="left")
        search = ttk.Entry(toolbar, textvariable=self._search_var, width=24)
        search.pack(side="left", padx=6)
        search.bind("<KeyRelease>", lambda _event: self.refresh())
        search.bind("<Return>", lambda _event: self.refresh())

        ttk.Label(toolbar, text="Status", style="Muted.TLabel").pack(
            side="left", padx=(12, 4)
        )
        status_combo = ttk.Combobox(
            toolbar,
            textvariable=self._status_var,
            values=("all", "pending", "cleared", "hold", "rejected"),
            state="readonly",
            width=12,
        )
        status_combo.pack(side="left")
        status_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        ttk.Button(
            toolbar, text="Refresh", style="Ghost.TButton", command=self.refresh
        ).pack(side="right")
        ttk.Button(
            toolbar,
            text="Inspect selected",
            style="Accent.TButton",
            command=self._inspect,
        ).pack(side="right", padx=(0, 6))
        ttk.Button(toolbar, text="Issue invoice", command=self._invoice).pack(
            side="right", padx=(0, 6)
        )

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
        table = ttk.Frame(self, style="BorderedCard.TFrame")
        table.pack(fill="both", expand=True)
        table.rowconfigure(0, weight=1)
        table.columnconfigure(0, weight=1)

        columns = ("id", "ship", "type", "cat", "value", "days", "status")
        self.tree = ttk.Treeview(
            table,
            columns=columns,
            show="headings",
            height=14,
            selectmode="browse",
        )
        for column, heading, width in zip(
            columns,
            ("ID", "Vessel", "Type", "Category", "Value (EGP)", "Days", "Status"),
            (110, 180, 110, 130, 130, 70, 120),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=60, anchor="w")
        scrollbar = ttk.Scrollbar(
            table, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.theme.register_treeview(self.tree)

    # ------------------------------------------------------------------ #
    def _on_select(self, _event: tk.Event) -> None:
        selection = self.tree.selection()
        if selection:
            self._selected_id = selection[0]
            self._set_status(f"Selected container {self._selected_id}.")

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        dashboard = self.service.dashboard()
        counts = dashboard["counts"]
        self.metric_vars["total"].set(str(dashboard["total"]))
        self.metric_vars["cleared"].set(str(counts.get("cleared", 0)))
        self.metric_vars["hold"].set(str(counts.get("hold", 0)))
        self.metric_vars["rejected"].set(str(counts.get("rejected", 0)))
        self.metric_vars["revenue"].set(f"{dashboard['revenue']:,.2f}")

        for item in self.tree.get_children():
            self.tree.delete(item)
        rows = self.service.search(self._search_var.get(), self._status_var.get())
        for index, (container, status) in enumerate(rows):
            tags = ["odd"] if index % 2 else []
            status_key = status.lower()
            if status_key in self.theme.palette.status_colors:
                tags.append(status_key)
            self.tree.insert(
                "",
                "end",
                iid=container.id,
                values=(
                    container.id,
                    container.ship,
                    container.type,
                    container.cat,
                    f"{container.value:,.2f}",
                    container.days,
                    status.title(),
                ),
                tags=tuple(tags),
            )
        if not rows:
            self._set_status("No containers match the current filters.")
        elif self._selected_id is None:
            self._set_status(f"Showing {len(rows)} container(s).")

    # ------------------------------------------------------------------ #
    def _inspect(self) -> None:
        if not self._selected_id:
            self._set_status("Select a container first.", error=True)
            return
        try:
            status, reasons = self.service.inspect(
                self.customs_user,
                self._selected_id,
                Checks(),
            )
        except CustomsError as error:
            self._set_status(str(error), error=True)
            messagebox.showerror(
                "Customs", str(error), parent=self.winfo_toplevel()
            )
            return
        self.refresh()
        message = f"Inspection result: {status}"
        if reasons:
            message += "\n" + "\n".join(reasons)
        self._set_status(f"Container {self._selected_id} inspected: {status}.")
        messagebox.showinfo(
            "Customs", message, parent=self.winfo_toplevel()
        )

    # ------------------------------------------------------------------ #
    def _invoice(self) -> None:
        if not self._selected_id:
            self._set_status("Select a container first.", error=True)
            return
        try:
            invoice = self.service.issue_invoice(
                self.customs_user, self._selected_id
            )
        except CustomsError as error:
            self._set_status(str(error), error=True)
            messagebox.showerror(
                "Customs", str(error), parent=self.winfo_toplevel()
            )
            return
        self.refresh()
        self._set_status(
            f"Invoice {invoice['number']} issued for {self._selected_id}."
        )
        messagebox.showinfo(
            "Customs",
            f"Invoice {invoice['number']} issued\n"
            f"Total: {invoice['total']:,.2f} EGP",
            parent=self.winfo_toplevel(),
        )

    # ------------------------------------------------------------------ #
    def _set_status(self, message: str, error: bool = False) -> None:
        self._status_message.set(message)
        self._status_label.configure(
            style="ErrorStatusBar.TLabel" if error else "StatusBar.TLabel"
        )
