"""Central Light/Dark theme management for the Tkinter desktop UI.

The application deliberately keeps all palette values and ``ttk`` style
configuration in one place.  Views only refer to *semantic* colour roles
(``surface``, ``ink``, ``accent`` ...) and style names, which means a theme
switch never has to rebuild a view or lose its state.
"""

from __future__ import annotations

import json
import os
import tkinter as tk
import weakref
from dataclasses import dataclass, field
from tkinter import ttk
from typing import Callable, Mapping, Optional

LIGHT_MODE = "light"
DARK_MODE = "dark"
THEME_MODES = (LIGHT_MODE, DARK_MODE)

_FONT = "Segoe UI"
_MONO_FONT = "Consolas"


@dataclass(frozen=True)
class Palette:
    """Semantic colours shared by every screen."""

    name: str
    bg: str
    surface: str
    surface_alt: str
    ink: str
    muted: str
    accent: str
    accent_active: str
    accent_soft: str
    border: str
    input_bg: str
    input_fg: str
    selection_bg: str
    selection_fg: str
    header_bg: str
    header_fg: str
    header_muted: str
    tab_bg: str
    tab_active_bg: str
    tab_fg: str
    tab_selected_fg: str
    row_alt: str
    button_bg: str
    button_active: str
    button_fg: str
    ghost_active: str
    danger: str
    danger_bg: str
    danger_active: str
    success: str
    success_bg: str
    warning: str
    warning_bg: str
    warning_border: str
    disabled_bg: str
    disabled_fg: str
    scrollbar: str
    scrollbar_trough: str
    focus: str
    shadow: str
    status_colors: Mapping[str, str] = field(default_factory=dict)


LIGHT = Palette(
    name=LIGHT_MODE,
    bg="#eef2f7",
    surface="#ffffff",
    surface_alt="#f4f7fb",
    ink="#1f2937",
    muted="#667085",
    accent="#1d6fa5",
    accent_active="#155a87",
    accent_soft="#dbeafe",
    border="#d6dee8",
    input_bg="#ffffff",
    input_fg="#1f2937",
    selection_bg="#dbeafe",
    selection_fg="#1e3a8a",
    header_bg="#0b2545",
    header_fg="#ffffff",
    header_muted="#c9d6e2",
    tab_bg="#dbe4ee",
    tab_active_bg="#e8eef5",
    tab_fg="#475569",
    tab_selected_fg="#1d6fa5",
    row_alt="#f7f9fc",
    button_bg="#e2e8f0",
    button_active="#cbd5e1",
    button_fg="#1f2937",
    ghost_active="#e2e8f0",
    danger="#b91c1c",
    danger_bg="#fee2e2",
    danger_active="#fecaca",
    success="#166534",
    success_bg="#dcfce7",
    warning="#92400e",
    warning_bg="#fef3c7",
    warning_border="#f59e0b",
    disabled_bg="#e2e8f0",
    disabled_fg="#94a3b8",
    scrollbar="#cbd5e1",
    scrollbar_trough="#eef2f7",
    focus="#1d6fa5",
    shadow="#d6dee8",
    status_colors={
        "cleared": "#166534",
        "hold": "#b45309",
        "rejected": "#b91c1c",
        "pending": "#667085",
        "delivered": "#166534",
        "docked": "#1d6fa5",
        "at_sea": "#1d6fa5",
    },
)

DARK = Palette(
    name=DARK_MODE,
    bg="#0f1720",
    surface="#18212b",
    surface_alt="#202b37",
    ink="#e6edf3",
    muted="#9aa8b6",
    accent="#5aa9e6",
    accent_active="#3d8fce",
    accent_soft="#1e3a5f",
    border="#2d3b4a",
    input_bg="#111a23",
    input_fg="#e6edf3",
    selection_bg="#274b6d",
    selection_fg="#eaf4ff",
    header_bg="#08121c",
    header_fg="#f4f8fb",
    header_muted="#a9bccf",
    tab_bg="#16212c",
    tab_active_bg="#202c39",
    tab_fg="#a9b8c7",
    tab_selected_fg="#7cc0f0",
    row_alt="#1d2732",
    button_bg="#273543",
    button_active="#334557",
    button_fg="#e6edf3",
    ghost_active="#273543",
    danger="#f87171",
    danger_bg="#3a1d1d",
    danger_active="#4b2525",
    success="#4ade80",
    success_bg="#16351f",
    warning="#fbbf24",
    warning_bg="#3b2f14",
    warning_border="#b45309",
    disabled_bg="#22303d",
    disabled_fg="#6f8294",
    scrollbar="#3a4a5b",
    scrollbar_trough="#111a23",
    focus="#5aa9e6",
    shadow="#0b1219",
    status_colors={
        "cleared": "#4ade80",
        "hold": "#fbbf24",
        "rejected": "#f87171",
        "pending": "#9aa8b6",
        "delivered": "#4ade80",
        "docked": "#5aa9e6",
        "at_sea": "#5aa9e6",
    },
)

PALETTES: dict[str, Palette] = {LIGHT_MODE: LIGHT, DARK_MODE: DARK}


def normalize_mode(mode: Optional[str]) -> str:
    """Return a supported theme mode, defaulting to light."""

    if isinstance(mode, str) and mode.strip().lower() == DARK_MODE:
        return DARK_MODE
    return LIGHT_MODE


def get_palette(mode: Optional[str] = None) -> Palette:
    return PALETTES[normalize_mode(mode)]


def default_preferences_path() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(base, "port-management-system", "preferences.json")


class ThemeStore:
    """Small JSON preference store; failures are intentionally non-fatal."""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or default_preferences_path()

    def load(self) -> Optional[str]:
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError, TypeError):
            return None
        if not isinstance(data, dict):
            return None
        theme = data.get("theme")
        return theme if theme in THEME_MODES else None

    def save(self, mode: str) -> None:
        mode = normalize_mode(mode)
        try:
            directory = os.path.dirname(self.path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as handle:
                json.dump({"theme": mode}, handle, indent=2)
                handle.write("\n")
        except OSError:
            # A read-only home directory must never stop the application.
            pass


# ---------------------------------------------------------------------------
# ttk configuration
# ---------------------------------------------------------------------------
def apply_ttk_theme(root: tk.Misc, palette: Palette) -> None:
    """Configure every ttk style used by the application for *palette*."""

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    root.configure(bg=palette.bg)

    # Native popdowns / menus read these through the option database.
    root.option_add("*TCombobox*Listbox.background", palette.input_bg)
    root.option_add("*TCombobox*Listbox.foreground", palette.input_fg)
    root.option_add("*TCombobox*Listbox.selectBackground", palette.selection_bg)
    root.option_add("*TCombobox*Listbox.selectForeground", palette.selection_fg)
    root.option_add("*TCombobox*Listbox.font", f"{{{_FONT}}} 10")
    root.option_add("*Menu.background", palette.surface)
    root.option_add("*Menu.foreground", palette.ink)
    root.option_add("*Menu.activeBackground", palette.selection_bg)
    root.option_add("*Menu.activeForeground", palette.selection_fg)
    root.option_add("*Dialog.background", palette.surface)
    root.option_add("*Dialog.foreground", palette.ink)
    root.option_add("*Dialog.borderColor", palette.border)
    root.option_add("*Dialog.buttonBackground", palette.button_bg)
    root.option_add("*Dialog.buttonForeground", palette.button_fg)

    style.configure(
        ".",
        font=(_FONT, 10),
        background=palette.bg,
        foreground=palette.ink,
    )

    # -- frames --------------------------------------------------------- #
    style.configure("TFrame", background=palette.bg)
    style.configure("App.TFrame", background=palette.bg)
    style.configure("Toolbar.TFrame", background=palette.bg)
    style.configure("Surface.TFrame", background=palette.surface)
    style.configure("Card.TFrame", background=palette.surface)
    style.configure("Panel.TFrame", background=palette.surface)
    style.configure(
        "BorderedCard.TFrame",
        background=palette.surface,
        bordercolor=palette.border,
        lightcolor=palette.border,
        darkcolor=palette.border,
        relief="solid",
        borderwidth=1,
    )
    style.configure("Header.TFrame", background=palette.header_bg)
    style.configure("HeaderBar.TFrame", background=palette.header_bg)
    style.configure("StatusBar.TFrame", background=palette.surface_alt)
    style.configure("Notice.TFrame", background=palette.warning_bg)

    # -- labels --------------------------------------------------------- #
    style.configure("TLabel", background=palette.bg, foreground=palette.ink)
    style.configure(
        "Muted.TLabel",
        background=palette.bg,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "Card.TLabel",
        background=palette.surface,
        foreground=palette.ink,
    )
    style.configure(
        "CardMuted.TLabel",
        background=palette.surface,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "Panel.TLabel",
        background=palette.surface,
        foreground=palette.ink,
        font=(_FONT, 10),
    )
    style.configure(
        "PanelMuted.TLabel",
        background=palette.surface,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "HeaderTitle.TLabel",
        background=palette.header_bg,
        foreground=palette.header_fg,
        font=(_FONT, 18, "bold"),
    )
    style.configure(
        "HeaderSubtitle.TLabel",
        background=palette.header_bg,
        foreground=palette.header_muted,
        font=(_FONT, 10),
    )
    style.configure(
        "Title.TLabel",
        background=palette.header_bg,
        foreground=palette.header_fg,
        font=(_FONT, 21, "bold"),
    )
    style.configure(
        "Subtitle.TLabel",
        background=palette.header_bg,
        foreground=palette.header_muted,
        font=(_FONT, 10),
    )
    style.configure(
        "SectionTitle.TLabel",
        background=palette.bg,
        foreground=palette.ink,
        font=(_FONT, 13, "bold"),
    )
    style.configure(
        "DialogTitle.TLabel",
        background=palette.surface,
        foreground=palette.ink,
        font=(_FONT, 14, "bold"),
    )
    style.configure(
        "StatValue.TLabel",
        background=palette.surface,
        foreground=palette.accent,
        font=(_FONT, 18, "bold"),
    )
    style.configure(
        "StatLabel.TLabel",
        background=palette.surface,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "MetricTitle.TLabel",
        background=palette.surface,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "MetricValue.TLabel",
        background=palette.surface,
        foreground=palette.accent,
        font=(_FONT, 19, "bold"),
    )
    style.configure(
        "Error.TLabel",
        background=palette.bg,
        foreground=palette.danger,
        font=(_FONT, 9),
    )
    style.configure(
        "Error.Card.TLabel",
        background=palette.surface,
        foreground=palette.danger,
        font=(_FONT, 9),
    )
    style.configure(
        "ErrorStatus.TLabel",
        background=palette.bg,
        foreground=palette.danger,
        font=(_FONT, 9),
    )
    style.configure(
        "Success.TLabel",
        background=palette.bg,
        foreground=palette.success,
        font=(_FONT, 9),
    )
    style.configure(
        "Warning.TLabel",
        background=palette.bg,
        foreground=palette.warning,
        font=(_FONT, 9),
    )
    style.configure(
        "Notice.TLabel",
        background=palette.warning_bg,
        foreground=palette.warning,
        font=(_FONT, 9, "bold"),
    )
    style.configure(
        "ReadOnly.TLabel",
        background=palette.surface_alt,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "Status.TLabel",
        background=palette.bg,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "StatusBar.TLabel",
        background=palette.surface_alt,
        foreground=palette.muted,
        font=(_FONT, 9),
    )
    style.configure(
        "SuccessStatusBar.TLabel",
        background=palette.surface_alt,
        foreground=palette.success,
        font=(_FONT, 9),
    )
    style.configure(
        "ErrorStatusBar.TLabel",
        background=palette.surface_alt,
        foreground=palette.danger,
        font=(_FONT, 9),
    )
    style.configure(
        "Mono.TLabel",
        background=palette.surface,
        foreground=palette.ink,
        font=(_MONO_FONT, 10),
    )

    # -- buttons -------------------------------------------------------- #
    style.configure(
        "TButton",
        padding=(12, 6),
        font=(_FONT, 9, "bold"),
        background=palette.button_bg,
        foreground=palette.button_fg,
        bordercolor=palette.border,
        lightcolor=palette.button_bg,
        darkcolor=palette.button_bg,
        focuscolor=palette.focus,
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "TButton",
        background=[
            ("disabled", palette.disabled_bg),
            ("pressed", palette.button_active),
            ("active", palette.button_active),
        ],
        foreground=[("disabled", palette.disabled_fg)],
        bordercolor=[("focus", palette.focus)],
    )
    style.configure(
        "Accent.TButton",
        background=palette.accent,
        foreground="#ffffff",
        bordercolor=palette.accent,
        lightcolor=palette.accent,
        darkcolor=palette.accent,
        focuscolor=palette.accent,
    )
    style.map(
        "Accent.TButton",
        background=[
            ("disabled", palette.disabled_bg),
            ("pressed", palette.accent_active),
            ("active", palette.accent_active),
        ],
        foreground=[("disabled", palette.disabled_fg)],
    )
    style.configure(
        "Danger.TButton",
        background=palette.danger_bg,
        foreground=palette.danger,
        bordercolor=palette.danger_bg,
        lightcolor=palette.danger_bg,
        darkcolor=palette.danger_bg,
        focuscolor=palette.danger,
    )
    style.map(
        "Danger.TButton",
        background=[
            ("disabled", palette.disabled_bg),
            ("active", palette.danger_active),
        ],
        foreground=[("disabled", palette.disabled_fg)],
    )
    style.configure(
        "Ghost.TButton",
        background=palette.bg,
        foreground=palette.muted,
        bordercolor=palette.bg,
        lightcolor=palette.bg,
        darkcolor=palette.bg,
        focuscolor=palette.focus,
    )
    style.map(
        "Ghost.TButton",
        background=[("active", palette.ghost_active)],
        foreground=[("active", palette.ink)],
    )
    style.configure(
        "CardGhost.TButton",
        background=palette.surface,
        foreground=palette.muted,
        bordercolor=palette.surface,
        lightcolor=palette.surface,
        darkcolor=palette.surface,
        focuscolor=palette.focus,
    )
    style.map(
        "CardGhost.TButton",
        background=[("active", palette.ghost_active)],
        foreground=[("active", palette.ink)],
    )
    style.configure(
        "Header.TButton",
        background=palette.header_bg,
        foreground=palette.header_fg,
        bordercolor=palette.header_bg,
        lightcolor=palette.header_bg,
        darkcolor=palette.header_bg,
        focuscolor=palette.accent,
    )
    style.map(
        "Header.TButton",
        background=[("active", palette.accent)],
        foreground=[("active", "#ffffff")],
    )
    style.configure(
        "HeaderGhost.TButton",
        background=palette.header_bg,
        foreground=palette.header_muted,
        bordercolor=palette.header_bg,
        lightcolor=palette.header_bg,
        darkcolor=palette.header_bg,
        focuscolor=palette.accent,
    )
    style.map(
        "HeaderGhost.TButton",
        background=[("active", palette.accent)],
        foreground=[("active", "#ffffff")],
    )

    # -- inputs --------------------------------------------------------- #
    style.configure(
        "TEntry",
        fieldbackground=palette.input_bg,
        foreground=palette.input_fg,
        insertcolor=palette.input_fg,
        bordercolor=palette.border,
        lightcolor=palette.border,
        darkcolor=palette.border,
        padding=6,
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", palette.focus)],
        lightcolor=[("focus", palette.focus)],
        darkcolor=[("focus", palette.focus)],
    )
    style.configure(
        "TCombobox",
        fieldbackground=palette.input_bg,
        background=palette.button_bg,
        foreground=palette.input_fg,
        arrowcolor=palette.muted,
        bordercolor=palette.border,
        lightcolor=palette.border,
        darkcolor=palette.border,
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[
            ("readonly", palette.input_bg),
            ("disabled", palette.disabled_bg),
        ],
        foreground=[
            ("readonly", palette.input_fg),
            ("disabled", palette.disabled_fg),
        ],
        background=[("active", palette.button_active)],
        arrowcolor=[("disabled", palette.disabled_fg)],
    )
    style.configure(
        "TCheckbutton",
        background=palette.surface,
        foreground=palette.ink,
        indicatorcolor=palette.input_bg,
        indicatorbackground=palette.input_bg,
        bordercolor=palette.border,
        focuscolor=palette.focus,
    )
    style.map(
        "TCheckbutton",
        background=[("active", palette.surface)],
        foreground=[("disabled", palette.disabled_fg)],
    )
    style.configure(
        "TRadiobutton",
        background=palette.surface,
        foreground=palette.ink,
        indicatorcolor=palette.input_bg,
        indicatorbackground=palette.input_bg,
        bordercolor=palette.border,
        focuscolor=palette.focus,
    )
    style.map(
        "TRadiobutton",
        background=[("active", palette.surface)],
        foreground=[("disabled", palette.disabled_fg)],
    )

    # -- notebook / tabs ------------------------------------------------ #
    style.configure(
        "TNotebook",
        background=palette.bg,
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "TNotebook.Tab",
        padding=(18, 9),
        font=(_FONT, 10, "bold"),
        background=palette.tab_bg,
        foreground=palette.tab_fg,
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[
            ("selected", palette.surface),
            ("active", palette.tab_active_bg),
        ],
        foreground=[
            ("selected", palette.tab_selected_fg),
            ("active", palette.ink),
        ],
    )

    # -- tables --------------------------------------------------------- #
    style.configure(
        "Treeview",
        background=palette.surface,
        fieldbackground=palette.surface,
        foreground=palette.ink,
        bordercolor=palette.border,
        lightcolor=palette.border,
        darkcolor=palette.border,
        rowheight=32,
        borderwidth=0,
        font=(_FONT, 9),
    )
    style.map(
        "Treeview",
        background=[("selected", palette.selection_bg)],
        foreground=[("selected", palette.selection_fg)],
    )
    style.configure(
        "Treeview.Heading",
        background=palette.surface_alt,
        foreground=palette.ink,
        font=(_FONT, 9, "bold"),
        padding=(8, 8),
        relief="flat",
        borderwidth=0,
    )
    style.map(
        "Treeview.Heading",
        background=[("active", palette.tab_active_bg)],
        foreground=[("active", palette.ink)],
    )

    # -- scrollbars ----------------------------------------------------- #
    for name in ("TScrollbar", "Vertical.TScrollbar", "Horizontal.TScrollbar"):
        style.configure(
            name,
            background=palette.scrollbar,
            troughcolor=palette.scrollbar_trough,
            arrowcolor=palette.muted,
            bordercolor=palette.scrollbar_trough,
            lightcolor=palette.scrollbar,
            darkcolor=palette.scrollbar,
            borderwidth=0,
            relief="flat",
        )
        style.map(name, background=[("active", palette.muted)])

    # -- grouping / separators ----------------------------------------- #
    style.configure(
        "TLabelframe",
        background=palette.bg,
        foreground=palette.ink,
        bordercolor=palette.border,
        lightcolor=palette.border,
        darkcolor=palette.border,
        relief="solid",
        borderwidth=1,
        padding=8,
    )
    style.configure(
        "TLabelframe.Label",
        background=palette.bg,
        foreground=palette.ink,
        font=(_FONT, 10, "bold"),
    )
    style.configure("TSeparator", background=palette.border)
    style.configure(
        "TProgressbar",
        background=palette.accent,
        troughcolor=palette.surface_alt,
        bordercolor=palette.border,
    )


# ---------------------------------------------------------------------------
# Theme manager
# ---------------------------------------------------------------------------
class ThemeManager:
    """Owns the current palette and refreshes live widgets on mode changes."""

    def __init__(self, store: Optional[ThemeStore] = None) -> None:
        self._store = store if store is not None else ThemeStore()
        self._mode = LIGHT_MODE
        self._palette = LIGHT
        self._root: Optional[tk.Misc] = None
        self._listeners: list[tuple[object, bool]] = []
        self._widgets: dict[str, list[weakref.ref]] = {
            "toplevel": [],
            "text": [],
            "listbox": [],
            "canvas": [],
            "treeview": [],
        }

    # -- state ---------------------------------------------------------- #
    @property
    def mode(self) -> str:
        return self._mode

    @property
    def palette(self) -> Palette:
        return self._palette

    @property
    def is_dark(self) -> bool:
        return self._mode == DARK_MODE

    def resolve_initial_mode(self, session_mode: Optional[str] = None) -> str:
        env_mode = os.environ.get("PORT_THEME")
        if isinstance(env_mode, str) and env_mode.strip().lower() in THEME_MODES:
            return env_mode.strip().lower()
        stored = self._store.load()
        if stored in THEME_MODES:
            return stored
        if isinstance(session_mode, str) and session_mode in THEME_MODES:
            return session_mode
        return LIGHT_MODE

    def apply(
        self,
        mode: Optional[str],
        root: Optional[tk.Misc] = None,
        *,
        persist: bool = False,
    ) -> Palette:
        self._mode = normalize_mode(mode)
        self._palette = PALETTES[self._mode]
        if root is not None:
            self._root = root
        if self._root is not None:
            try:
                root_ready = self._root.winfo_exists()
            except tk.TclError:
                root_ready = False
            if root_ready:
                apply_ttk_theme(self._root, self._palette)
                self._refresh_registered()
        self._notify()
        if persist:
            self._store.save(self._mode)
        return self._palette

    def toggle(
        self, root: Optional[tk.Misc] = None, *, persist: bool = True
    ) -> Palette:
        target = DARK_MODE if self._mode == LIGHT_MODE else LIGHT_MODE
        return self.apply(target, root=root, persist=persist)

    def ensure_styles(self, root: tk.Misc) -> Palette:
        """Apply the active styles to *root* (used by standalone entry points)."""

        if self._root is None:
            self._mode = self.resolve_initial_mode()
            self._palette = PALETTES[self._mode]
        self._root = root
        apply_ttk_theme(root, self._palette)
        self._refresh_registered()
        return self._palette

    # -- listeners ------------------------------------------------------ #
    def add_listener(self, callback: Callable[[Palette], None]):
        try:
            reference = weakref.WeakMethod(callback)  # type: ignore[arg-type]
            is_weak = True
        except TypeError:
            # Plain functions/lambdas would be collected immediately if we
            # stored a weak reference, so keep a strong reference instead.
            reference = callback
            is_weak = False
        entry = (reference, is_weak)
        self._listeners.append(entry)

        def remove() -> None:
            if entry in self._listeners:
                self._listeners.remove(entry)

        return remove

    def _notify(self) -> None:
        alive: list[tuple[object, bool]] = []
        for reference, is_weak in self._listeners:
            callback = reference() if is_weak else reference
            if callback is None:
                continue
            alive.append((reference, is_weak))
            try:
                callback(self._palette)  # type: ignore[operator]
            except (tk.TclError, RuntimeError):
                # A destroyed widget may have left a listener behind.
                continue
        self._listeners = alive

    # -- live raw-widget registry --------------------------------------- #
    def _register(self, kind: str, widget: tk.Misc) -> None:
        self._widgets[kind].append(weakref.ref(widget))
        self._style_registered(kind, widget)

    def register_toplevel(self, widget: tk.Misc) -> None:
        self._register("toplevel", widget)

    def register_text(self, widget: tk.Text) -> None:
        self._register("text", widget)

    def register_listbox(self, widget: tk.Listbox) -> None:
        self._register("listbox", widget)

    def register_canvas(self, widget: tk.Canvas) -> None:
        self._register("canvas", widget)

    def register_treeview(self, widget: ttk.Treeview) -> None:
        self._register("treeview", widget)

    def _style_registered(self, kind: str, widget: tk.Misc) -> None:
        palette = self._palette
        try:
            if kind == "toplevel":
                widget.configure(bg=palette.bg)
            elif kind == "text":
                widget.configure(
                    background=palette.input_bg,
                    foreground=palette.input_fg,
                    insertbackground=palette.input_fg,
                    selectbackground=palette.selection_bg,
                    selectforeground=palette.selection_fg,
                    highlightbackground=palette.border,
                    highlightcolor=palette.focus,
                    relief="flat",
                    borderwidth=0,
                )
            elif kind == "listbox":
                widget.configure(
                    background=palette.input_bg,
                    foreground=palette.input_fg,
                    selectbackground=palette.selection_bg,
                    selectforeground=palette.selection_fg,
                    highlightbackground=palette.border,
                    highlightcolor=palette.focus,
                    relief="flat",
                    borderwidth=0,
                )
            elif kind == "canvas":
                widget.configure(
                    background=palette.surface_alt,
                    highlightbackground=palette.border,
                    highlightcolor=palette.focus,
                    relief="flat",
                    borderwidth=0,
                )
                try:
                    widget.configure(
                        selectbackground=palette.selection_bg,
                        selectforeground=palette.selection_fg,
                    )
                except tk.TclError:
                    pass
            elif kind == "treeview":
                tree = widget
                tree.tag_configure("odd", background=palette.row_alt)
                tree.tag_configure("even", background=palette.surface)
                for name, colour in palette.status_colors.items():
                    tree.tag_configure(name, foreground=colour)
                tree.tag_configure("danger", foreground=palette.danger)
                tree.tag_configure("success", foreground=palette.success)
                tree.tag_configure("warning", foreground=palette.warning)
                tree.tag_configure("muted", foreground=palette.muted)
        except tk.TclError:
            pass

    def _refresh_registered(self) -> None:
        for kind, references in self._widgets.items():
            alive: list[weakref.ref] = []
            for reference in references:
                widget = reference()
                if widget is None:
                    continue
                try:
                    if not widget.winfo_exists():
                        continue
                except tk.TclError:
                    continue
                alive.append(reference)
                self._style_registered(kind, widget)
            self._widgets[kind] = alive


_instance: Optional[ThemeManager] = None


def get_theme_manager() -> ThemeManager:
    global _instance
    if _instance is None:
        _instance = ThemeManager()
    return _instance


def reset_theme_manager(store: Optional[ThemeStore] = None) -> ThemeManager:
    """Replace the singleton (useful for tests and isolated entry points)."""

    global _instance
    _instance = ThemeManager(store=store)
    return _instance
