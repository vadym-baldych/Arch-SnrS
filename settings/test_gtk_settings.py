#!/usr/bin/env python3
"""Tests for gtk_settings.py. Runs anywhere (no GTK needed):
    python3 settings/test_gtk_settings.py
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gtk_settings as gs  # noqa: E402


class Render(unittest.TestCase):
    def test_new_file_gets_theme_and_defaults(self):
        text = gs.render("", "adw-gtk3-dark")
        self.assertEqual(text.splitlines()[0], "[Settings]")
        self.assertIn("gtk-theme-name=adw-gtk3-dark", text)
        self.assertIn("gtk-application-prefer-dark-theme=1", text)
        self.assertIn("gtk-icon-theme-name=Papirus-Dark", text)

    def test_light_theme(self):
        self.assertIn("gtk-application-prefer-dark-theme=0", gs.render("", "adw-gtk3"))

    def test_keeps_your_other_settings(self):
        old = ("[Settings]\ngtk-theme-name=Adwaita\ngtk-icon-theme-name=Mine\n"
               "gtk-font-name=Inter 10\ngtk-cursor-theme-name=Bibata\n")
        text = gs.render(old, "adw-gtk3-dark")
        self.assertIn("gtk-theme-name=adw-gtk3-dark", text)
        self.assertNotIn("Adwaita", text)
        self.assertIn("gtk-icon-theme-name=Mine", text)
        self.assertIn("gtk-font-name=Inter 10", text)
        self.assertIn("gtk-cursor-theme-name=Bibata", text)
        self.assertNotIn("Papirus-Dark", text)
        self.assertEqual(text.count("gtk-theme-name="), 1)

    def test_other_sections_untouched(self):
        old = "[Other]\ngtk-theme-name=keep\n"
        text = gs.render(old, "adw-gtk3")
        self.assertIn("[Other]\ngtk-theme-name=keep", text)
        self.assertTrue(text.startswith("[Settings]\ngtk-theme-name=adw-gtk3\n"))

    def test_idempotent(self):
        once = gs.render("", "adw-gtk3-dark")
        self.assertEqual(gs.render(once, "adw-gtk3-dark"), once)

    def test_update_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "gtk-3.0", "settings.ini")
            gs.update("adw-gtk3-dark", target)
            with open(target) as fh:
                self.assertIn("gtk-theme-name=adw-gtk3-dark", fh.read())


if __name__ == "__main__":
    unittest.main()
