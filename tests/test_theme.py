from __future__ import annotations

import json
import os
import tempfile
import tkinter as tk
import unittest
from tkinter import ttk
from unittest.mock import patch

from core.theme import (
    DARK,
    LIGHT,
    PALETTES,
    ThemeManager,
    ThemeStore,
    get_palette,
    normalize_mode,
    reset_theme_manager,
)
from modules.auth.models import Session


class PaletteTests(unittest.TestCase):
    def test_required_semantic_roles_exist(self) -> None:
        required = (
            "bg",
            "surface",
            "surface_alt",
            "ink",
            "muted",
            "accent",
            "border",
            "input_bg",
            "input_fg",
            "selection_bg",
            "selection_fg",
        )
        for palette in (LIGHT, DARK):
            for role in required:
                self.assertTrue(getattr(palette, role), f"{palette.name}.{role}")
            self.assertTrue(palette.status_colors)

    def test_light_and_dark_are_visually_distinct(self) -> None:
        for role in ("bg", "surface", "ink", "accent", "border", "input_bg"):
            self.assertNotEqual(
                getattr(LIGHT, role),
                getattr(DARK, role),
                f"{role} should differ between themes",
            )

    def test_lookup_and_normalisation(self) -> None:
        self.assertIs(get_palette("dark"), DARK)
        self.assertIs(get_palette("light"), LIGHT)
        self.assertIs(get_palette("anything-else"), LIGHT)
        self.assertEqual(normalize_mode(" DARK "), "dark")
        self.assertEqual(normalize_mode(None), "light")
        self.assertEqual(set(PALETTES), {"light", "dark"})


class ThemeStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._temp.name, "preferences.json")
        self.store = ThemeStore(path=self.path)

    def tearDown(self) -> None:
        self._temp.cleanup()

    def test_round_trip(self) -> None:
        self.assertIsNone(self.store.load())
        self.store.save("dark")
        self.assertEqual(self.store.load(), "dark")
        self.store.save("light")
        self.assertEqual(self.store.load(), "light")

    def test_invalid_json_is_ignored(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("{not valid json")
        self.assertIsNone(self.store.load())

    def test_unknown_theme_is_ignored(self) -> None:
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump({"theme": "sepia"}, handle)
        self.assertIsNone(self.store.load())


class ThemeManagerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._temp.name, "preferences.json")
        self.store = ThemeStore(path=self.path)
        self.manager = ThemeManager(store=self.store)

    def tearDown(self) -> None:
        reset_theme_manager()
        self._temp.cleanup()

    def test_apply_switches_palette_without_a_tk_root(self) -> None:
        self.manager.apply("dark", persist=False)
        self.assertEqual(self.manager.mode, "dark")
        self.assertIs(self.manager.palette, DARK)
        self.assertTrue(self.manager.is_dark)

        self.manager.apply("light", persist=False)
        self.assertEqual(self.manager.mode, "light")
        self.assertIs(self.manager.palette, LIGHT)
        self.assertFalse(self.manager.is_dark)

    def test_invalid_mode_falls_back_to_light(self) -> None:
        self.manager.apply("dark", persist=False)
        self.manager.apply("sepia", persist=False)
        self.assertEqual(self.manager.mode, "light")

    def test_toggle_persists_choice(self) -> None:
        self.manager.apply("light", persist=False)
        self.manager.toggle(persist=True)
        self.assertEqual(self.manager.mode, "dark")
        self.assertEqual(self.store.load(), "dark")

        self.manager.toggle(persist=True)
        self.assertEqual(self.manager.mode, "light")
        self.assertEqual(self.store.load(), "light")

    def test_listeners_receive_palette_changes(self) -> None:
        seen: list[str] = []
        remover = self.manager.add_listener(
            lambda palette: seen.append(palette.name)
        )
        self.manager.apply("dark", persist=False)
        self.manager.apply("light", persist=False)
        self.assertEqual(seen, ["dark", "light"])
        remover()
        self.manager.apply("dark", persist=False)
        self.assertEqual(seen, ["dark", "light"])

    def test_resolve_initial_mode_precedence(self) -> None:
        self.store.save("light")
        with patch.dict(os.environ, {"PORT_THEME": "dark"}, clear=False):
            self.assertEqual(self.manager.resolve_initial_mode("light"), "dark")

        with patch.dict(os.environ, {"PORT_THEME": "sepia"}, clear=False):
            self.assertEqual(self.manager.resolve_initial_mode("dark"), "light")

        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(self.manager.resolve_initial_mode("dark"), "light")
            self.store.save("dark")
            self.assertEqual(self.manager.resolve_initial_mode("light"), "dark")

    def test_session_carries_theme_preference(self) -> None:
        Session.reset()
        self.addCleanup(Session.reset)
        session = Session.get()
        self.assertEqual(session.theme_mode, "light")
        session.theme_mode = "dark"
        self.assertEqual(Session.get().theme_mode, "dark")
        session.logout()
        # Signing out is not a theme reset; the UI preference survives.
        self.assertEqual(session.theme_mode, "dark")


class GuiThemeTests(unittest.TestCase):
    """Live restyle checks; skipped automatically when Tk has no display."""

    def setUp(self) -> None:
        try:
            self.root = tk.Tk()
        except tk.TclError as error:  # pragma: no cover - headless CI
            raise unittest.SkipTest(f"Tk display unavailable: {error}")
        self.root.withdraw()
        self._temp = tempfile.TemporaryDirectory()
        self.store = ThemeStore(
            path=os.path.join(self._temp.name, "preferences.json")
        )
        self.manager = ThemeManager(store=self.store)

    def tearDown(self) -> None:
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self._temp.cleanup()

    def test_switching_restyles_ttk_and_registered_raw_widgets(self) -> None:
        style = ttk.Style(self.root)
        text = tk.Text(self.root)
        tree = ttk.Treeview(self.root, columns=("a",))
        self.manager.register_text(text)
        self.manager.register_treeview(tree)

        self.manager.apply("light", root=self.root, persist=False)
        self.assertEqual(style.lookup("TLabel", "background"), LIGHT.bg)
        self.assertEqual(style.lookup("Treeview", "background"), LIGHT.surface)
        self.assertEqual(str(text.cget("background")), LIGHT.input_bg)
        self.assertEqual(
            str(tree.tag_configure("odd", "background")), LIGHT.row_alt
        )

        self.manager.toggle(root=self.root, persist=True)
        self.assertEqual(self.manager.mode, "dark")
        self.assertEqual(style.lookup("TLabel", "background"), DARK.bg)
        self.assertEqual(style.lookup("Treeview", "background"), DARK.surface)
        self.assertEqual(str(text.cget("background")), DARK.input_bg)
        self.assertEqual(
            str(tree.tag_configure("odd", "background")), DARK.row_alt
        )
        self.assertEqual(self.store.load(), "dark")

        text.destroy()
        tree.destroy()


if __name__ == "__main__":
    unittest.main()
