from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from modules.customs.logic import Checks, CustomsError, calc_fees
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
        self.service = service
        self.username = username
        self.role = role
        self.customs_user = CustomsUser(
            username=username,
            role="manager" if role == "admin" else "officer",
        )
        self._search_var = tk.StringVar()
        self._status_var = tk.StringVar(value="all")
        self._selected_id: str | None = None

        self._build_metrics()
        self._build_toolbar()
        self._build_table()
        self.refresh()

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
            card = ttk.Frame(metrics, relief="solid", borderwidth=1, padding=10)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            ttk.Label(card, text=caption, foreground="#667085").pack(anchor="w")
            ttk.Label(
                card,
                textvariable=self.metric_vars[key],
                font=("Segoe UI", 15, "bold"),
            ).pack(anchor="w")

    # ------------------------------------------------------------------ #
    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(toolbar, text="Search").pack(side="left")
        search = ttk.Entry(toolbar, textvariable=self._search_var, width=24)
        search.pack(side="left", padx=6)
        search.bind("<KeyRelease>", lambda _event: self.refresh())

        ttk.Label(toolbar, text="Status").pack(side="left", padx=(12, 4))
        status_combo = ttk.Combobox(
            toolbar,
            textvariable=self._status_var,
            values=("all", "pending", "cleared", "hold", "rejected"),
            state="readonly",
            width=12,
        )
        status_combo.pack(side="left")
        status_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh())

        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="right")
        ttk.Button(toolbar, text="Inspect selected", command=self._inspect).pack(
            side="right", padx=(0, 6)
        )
        ttk.Button(toolbar, text="Issue invoice", command=self._invoice).pack(
            side="right", padx=(0, 6)
        )

    # ------------------------------------------------------------------ #
    def _build_table(self) -> None:
        table = ttk.Frame(self)
        table.pack(fill="both", expand=True)
        table.rowconfigure(0, weight=1)
        table.columnconfigure(0, weight=1)

        columns = ("id", "ship", "type", "cat", "value", "days", "status")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=14)
        for column, heading, width in zip(
            columns,
            ("ID", "Vessel", "Type", "Category", "Value (EGP)", "Days", "Status"),
            (100, 160, 100, 120, 120, 60, 110),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    # ------------------------------------------------------------------ #
    def _on_select(self, _event: tk.Event) -> None:
        selection = self.tree.selection()
        if selection:
            self._selected_id = selection[0]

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
        for container, status in rows:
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
            )

    # ------------------------------------------------------------------ #
    def _inspect(self) -> None:
        if not self._selected_id:
            messagebox.showinfo("Customs", "Select a container first.")
            return
        try:
            status, reasons = self.service.inspect(
                self.customs_user,
                self._selected_id,
                Checks(),
            )
        except CustomsError as error:
            messagebox.showerror("Customs", str(error))
            return
        self.refresh()
        message = f"Inspection result: {status}"
        if reasons:
            message += "\n" + "\n".join(reasons)
        messagebox.showinfo("Customs", message)

    # ------------------------------------------------------------------ #
    def _invoice(self) -> None:
        if not self._selected_id:
            messagebox.showinfo("Customs", "Select a container first.")
            return
        try:
            invoice = self.service.issue_invoice(self.customs_user, self._selected_id)
        except CustomsError as error:
            messagebox.showerror("Customs", str(error))
            return
        self.refresh()
        messagebox.showinfo(
            "Customs",
            f"Invoice {invoice['number']} issued\nTotal: {invoice['total']:,.2f} EGP",
        )
