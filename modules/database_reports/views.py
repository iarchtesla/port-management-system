from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.theme import ThemeManager, get_theme_manager

from .overview import OverviewService


class ReportsView(ttk.Frame):
    """Overview / reporting tab over the shared in-memory data."""

    def __init__(self, master: tk.Misc, service: OverviewService) -> None:
        super().__init__(master, padding=12)
        self.theme: ThemeManager = get_theme_manager()
        self.service = service
        self._search_var = tk.StringVar()
        self._status_message = tk.StringVar(value="Ready.")

        self._build_header()
        self._build_metrics()
        self._build_status_bar()
        self._build_tables()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build_header(self) -> None:
        header = ttk.Frame(self, style="App.TFrame")
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(
            header,
            text="Operational reports",
            style="SectionTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            header,
            text=(
                "A read-only overview of ships, containers, and customs "
                "billing across all modules."
            ),
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 0))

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
                font=("Segoe UI", 16, "bold"),
            ).pack(anchor="w")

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
            ship_tab,
            columns=ship_columns,
            show="headings",
            height=8,
            selectmode="browse",
        )
        for column, heading, width in zip(
            ship_columns,
            ("Ship ID", "Name", "Captain", "Containers", "Active", "Status"),
            (110, 200, 150, 90, 80, 110),
        ):
            self.ship_tree.heading(column, text=heading)
            self.ship_tree.column(column, width=width, minwidth=60, anchor="w")
        ship_scroll = ttk.Scrollbar(
            ship_tab, orient="vertical", command=self.ship_tree.yview
        )
        self.ship_tree.configure(yscrollcommand=ship_scroll.set)
        self.ship_tree.grid(row=1, column=0, sticky="nsew")
        ship_scroll.grid(row=1, column=1, sticky="ns")
        self.theme.register_treeview(self.ship_tree)

        # ---- containers -------------------------------------------- #
        container_tab = ttk.Frame(notebook, padding=8)
        notebook.add(container_tab, text="Containers")
        container_tab.rowconfigure(1, weight=1)
        container_tab.columnconfigure(0, weight=1)

        toolbar = ttk.Frame(container_tab)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(toolbar, text="Search", style="Muted.TLabel").pack(side="left")
        search = ttk.Entry(toolbar, textvariable=self._search_var, width=30)
        search.pack(side="left", padx=6)
        search.bind("<KeyRelease>", lambda _event: self._refresh_containers())
        search.bind("<Return>", lambda _event: self._refresh_containers())
        ttk.Button(
            toolbar, text="Clear", style="Ghost.TButton", command=self._clear_search
        ).pack(side="left")
        ttk.Button(
            toolbar,
            text="Export summary CSV",
            style="Accent.TButton",
            command=self._export_summary,
        ).pack(side="right", padx=(0, 6))
        ttk.Button(
            toolbar, text="Refresh", style="Ghost.TButton", command=self.refresh
        ).pack(side="right")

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
            selectmode="browse",
        )
        for column, heading, width in zip(
            container_columns,
            ("Container ID", "Ship", "Type", "Status", "Storage location"),
            (130, 130, 170, 130, 150),
        ):
            self.container_tree.heading(column, text=heading)
            self.container_tree.column(column, width=width, minwidth=60, anchor="w")
        container_scroll = ttk.Scrollbar(
            container_tab, orient="vertical", command=self.container_tree.yview
        )
        self.container_tree.configure(yscrollcommand=container_scroll.set)
        self.container_tree.grid(row=1, column=0, sticky="nsew")
        container_scroll.grid(row=1, column=1, sticky="ns")
        self.theme.register_treeview(self.container_tree)

        # ---- status breakdown -------------------------------------- #
        status_tab = ttk.Frame(notebook, padding=8)
        notebook.add(status_tab, text="Status summary")
        status_tab.rowconfigure(0, weight=1)
        status_tab.columnconfigure(0, weight=1)

        self.status_text = tk.Text(
            status_tab,
            height=14,
            width=60,
            state="disabled",
            wrap="word",
            font=("Segoe UI", 10),
            padx=12,
            pady=10,
        )
        status_scroll = ttk.Scrollbar(
            status_tab, orient="vertical", command=self.status_text.yview
        )
        self.status_text.configure(yscrollcommand=status_scroll.set)
        self.status_text.grid(row=0, column=0, sticky="nsew")
        status_scroll.grid(row=0, column=1, sticky="ns")
        self.theme.register_text(self.status_text)

    # ------------------------------------------------------------------ #
    def _clear_search(self) -> None:
        self._search_var.set("")
        self._refresh_containers()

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
            self._set_status(str(error), error=True)
            messagebox.showerror(
                "Export failed", str(error), parent=self.winfo_toplevel()
            )
            return
        self._set_status(f"{rows} summary rows exported.")
        messagebox.showinfo(
            "Export",
            f"{rows} summary rows exported.",
            parent=self.winfo_toplevel(),
        )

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
        for index, ship in enumerate(overview["ships"]):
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
                tags=("odd",) if index % 2 else (),
            )

        self._refresh_containers(overview["containers"])
        self._refresh_status_text(overview)
        self._set_status(
            f"Overview refreshed: {overview['total_ships']} ship(s), "
            f"{overview['total_containers']} container(s)."
        )

    def _refresh_containers(self, summaries=None) -> None:
        if summaries is None:
            summaries = self.service.get_overview()["containers"]
        self._clear(self.container_tree)
        filtered = OverviewService.search_containers(
            summaries, self._search_var.get()
        )
        for index, item in enumerate(filtered):
            tags = ["odd"] if index % 2 else []
            status_key = item.status.name.lower()
            if status_key in self.theme.palette.status_colors:
                tags.append(status_key)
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
                tags=tuple(tags),
            )

    def _refresh_status_text(self, overview) -> None:
        lines = [
            f"{name.replace('_', ' ').title()}: {count}"
            for name, count in overview["status_counts"].items()
        ]
        if overview["overdue"]:
            lines.append("")
            lines.append("Overdue containers: " + ", ".join(overview["overdue"]))
        self.status_text.configure(state="normal")
        self.status_text.delete("1.0", "end")
        self.status_text.insert("1.0", "\n".join(lines))
        self.status_text.configure(state="disabled")

    # ------------------------------------------------------------------ #
    def _set_status(self, message: str, error: bool = False) -> None:
        self._status_message.set(message)
        self._status_label.configure(
            style="ErrorStatusBar.TLabel" if error else "StatusBar.TLabel"
        )
