from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .overview import ContainerSummary, OverviewService


class ReportsView(ttk.Frame):
    """Overview / reporting tab over the shared in-memory data."""

    def __init__(self, master: tk.Misc, service: OverviewService) -> None:
        super().__init__(master, padding=12)
        self.service = service
        self._search_var = tk.StringVar()

        self._build_metrics()
        self._build_tables()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build_metrics(self) -> None:
        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 10))
        self.metric_vars = {
            "ships": tk.StringVar(value="0"),
            "containers": tk.StringVar(value="0"),
            "invoiced": tk.StringVar(value="0.00"),
            "overdue": tk.StringVar(value="0"),
        }
        captions = (
            ("ships", "Ships"),
            ("containers", "Containers"),
            ("invoiced", "Invoiced (EGP)"),
            ("overdue", "Overdue"),
        )
        for index, (key, caption) in enumerate(captions):
            metrics.columnconfigure(index, weight=1, uniform="metric")
            card = ttk.Frame(metrics, relief="solid", borderwidth=1, padding=10)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            ttk.Label(card, text=caption, foreground="#667085").pack(anchor="w")
            ttk.Label(
                card,
                textvariable=self.metric_vars[key],
                font=("Segoe UI", 16, "bold"),
            ).pack(anchor="w")

    # ------------------------------------------------------------------ #
    def _build_tables(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        # ---- ships -------------------------------------------------- #
        ship_tab = ttk.Frame(notebook, padding=8)
        notebook.add(ship_tab, text="Ships")
        ship_tab.rowconfigure(1, weight=1)
        ship_tab.columnconfigure(0, weight=1)

        ship_columns = ("ship_id", "name", "captain", "total", "active", "status")
        self.ship_tree = ttk.Treeview(
            ship_tab, columns=ship_columns, show="headings", height=8
        )
        for column, heading, width in zip(
            ship_columns,
            ("Ship ID", "Name", "Captain", "Containers", "Active", "Status"),
            (110, 200, 150, 90, 80, 110),
        ):
            self.ship_tree.heading(column, text=heading)
            self.ship_tree.column(column, width=width, anchor="w")
        self.ship_tree.grid(row=1, column=0, sticky="nsew")

        # ---- containers -------------------------------------------- #
        container_tab = ttk.Frame(notebook, padding=8)
        notebook.add(container_tab, text="Containers")
        container_tab.rowconfigure(1, weight=1)
        container_tab.columnconfigure(0, weight=1)

        toolbar = ttk.Frame(container_tab)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(toolbar, text="Search").pack(side="left")
        search = ttk.Entry(toolbar, textvariable=self._search_var, width=30)
        search.pack(side="left", padx=6)
        search.bind("<KeyRelease>", lambda _event: self.refresh())
        ttk.Button(toolbar, text="Clear", command=self._clear_search).pack(side="left")
        ttk.Button(
            toolbar, text="Export summary CSV", command=self._export_summary
        ).pack(side="right", padx=(0, 6))
        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="right")

        container_columns = (
            "container_id",
            "ship_id",
            "type",
            "status",
            "location",
        )
        self.container_tree = ttk.Treeview(
            container_tab,
            columns=container_columns,
            show="headings",
            height=10,
        )
        for column, heading, width in zip(
            container_columns,
            ("Container ID", "Ship", "Type", "Status", "Storage location"),
            (130, 130, 170, 130, 150),
        ):
            self.container_tree.heading(column, text=heading)
            self.container_tree.column(column, width=width, anchor="w")
        self.container_tree.grid(row=1, column=0, sticky="nsew")

        # ---- status breakdown --------------------------------------- #
        status_tab = ttk.Frame(notebook, padding=8)
        notebook.add(status_tab, text="Status summary")
        self.status_text = tk.Text(status_tab, height=14, width=60, state="disabled")
        self.status_text.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    def _clear_search(self) -> None:
        self._search_var.set("")
        self.refresh()

    def _export_summary(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="port_summary.csv",
        )
        if not path:
            return
        try:
            rows = self.service.export_summary_csv(path)
        except OSError as error:
            messagebox.showerror("Export failed", str(error))
            return
        messagebox.showinfo("Export", f"{rows} summary rows exported.")

    # ------------------------------------------------------------------ #
    def _clear(self, tree: ttk.Treeview) -> None:
        for item in tree.get_children():
            tree.delete(item)

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        overview = self.service.get_overview()

        self.metric_vars["ships"].set(str(overview["total_ships"]))
        self.metric_vars["containers"].set(str(overview["total_containers"]))
        self.metric_vars["invoiced"].set(f"{overview['revenue']:,.2f}")
        self.metric_vars["overdue"].set(str(len(overview["overdue"])))

        self._clear(self.ship_tree)
        for ship in overview["ships"]:
            self.ship_tree.insert(
                "",
                "end",
                values=(
                    ship.ship_id,
                    ship.name,
                    ship.captain,
                    ship.total_containers,
                    ship.active_containers,
                    ship.status.name.title(),
                ),
            )

        self._clear(self.container_tree)
        summaries = overview["containers"]
        filtered = OverviewService.search_containers(
            summaries, self._search_var.get()
        )
        for item in filtered:
            self.container_tree.insert(
                "",
                "end",
                values=(
                    item.container_id,
                    item.ship_id or "—",
                    item.container_type,
                    item.status.name.title(),
                    item.location or "—",
                ),
            )

        lines = [f"{name.replace('_', ' ').title()}: {count}" for name, count in overview["status_counts"].items()]
        if overview["overdue"]:
            lines.append("")
            lines.append("Overdue containers: " + ", ".join(overview["overdue"]))
        self.status_text.configure(state="normal")
        self.status_text.delete("1.0", "end")
        self.status_text.insert("1.0", "\n".join(lines))
        self.status_text.configure(state="disabled")
