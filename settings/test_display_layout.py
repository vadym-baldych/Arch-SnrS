#!/usr/bin/env python3
"""Tests for display_layout.py. Runs anywhere (no GTK needed):
    python3 settings/test_display_layout.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import display_layout as dl  # noqa: E402


def mon(name, w, h, hz=60.0, x=0, y=0, scale=1, transform=0, **extra):
    m = {"name": name, "make": "ACME", "model": name, "width": w, "height": h,
         "refreshRate": hz, "x": x, "y": y, "scale": scale, "transform": transform,
         "availableModes": [f"{w}x{h}@{hz:.2f}Hz", "1920x1080@60.00Hz"],
         "disabled": False, "mirrorOf": "none"}
    m.update(extra)
    return dl.Display(m)


def no_overlaps(displays):
    shown = [d for d in displays if d.shown]
    for i, a in enumerate(shown):
        for b in shown[i + 1:]:
            if dl.overlaps(a.x, a.y, *a.size, b):
                return False
    return True


class DisplayModel(unittest.TestCase):
    def test_size_uses_scale_and_rotation(self):
        d = mon("DP-1", 2560, 1440, scale=1.25)
        self.assertEqual(d.size, (2048, 1152))
        d.transform = 1  # 90 degrees
        self.assertEqual(d.size, (1152, 2048))

    def test_current_mode_is_listed_and_selected(self):
        d = mon("DP-1", 3840, 2160, hz=239.99)
        self.assertEqual(d.mode, "3840x2160@239.99")
        self.assertIn(d.mode, d.modes)
        self.assertEqual(len(d.modes), len(set(d.modes)))

    def test_mirror_and_disabled_are_not_shown(self):
        self.assertFalse(mon("A", 1920, 1080, mirrorOf="DP-1").shown)
        self.assertFalse(mon("A", 1920, 1080, disabled=True).shown)


class Placement(unittest.TestCase):
    def test_valid_position_is_kept(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=2560, y=0)
        dl.place(b, [a, b])
        self.assertEqual((b.x, b.y), (2560, 0))

    def test_overlapping_drop_moves_to_nearest_edge(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=2000, y=100)
        dl.place(b, [a, b])
        self.assertEqual(b.x, 2560)  # pushed out to the right edge
        self.assertTrue(no_overlaps([a, b]))

    def test_floating_drop_joins_nearest_edge(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=4000, y=200)
        dl.place(b, [a, b])
        self.assertEqual((b.x, b.y), (2560, 200))

    def test_snaps_to_aligned_edges_within_threshold(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=2560, y=345)
        dl.place(b, [a, b], threshold=30)
        self.assertEqual(b.y, 360)  # bottom edges aligned (1440 - 1080)
        b.y = 170
        dl.place(b, [a, b], threshold=30)
        self.assertEqual(b.y, 180)  # centered

    def test_no_snap_outside_threshold(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=2560, y=100)
        dl.place(b, [a, b], threshold=30)
        self.assertEqual(b.y, 100)

    def test_above_placement(self):
        a, b = mon("A", 2560, 1440), mon("B", 1920, 1080, x=300, y=-900)
        dl.place(b, [a, b])
        self.assertEqual((b.x, b.y), (300, -1080))

    def test_three_monitors_stay_overlap_free(self):
        a = mon("A", 2560, 1440)
        b = mon("B", 1920, 1080, x=2560)
        c = mon("C", 1920, 1080, x=2600, y=50)  # dropped on top of B
        dl.place(c, [a, b, c])
        self.assertTrue(no_overlaps([a, b, c]))

    def test_single_display_goes_to_origin(self):
        a = mon("A", 2560, 1440, x=500, y=500)
        dl.place(a, [a])
        self.assertEqual((a.x, a.y), (0, 0))

    def test_normalize_moves_layout_to_origin(self):
        a = mon("A", 2560, 1440, x=1920)
        b = mon("B", 1920, 1080, x=0, y=-100)
        dl.normalize([a, b])
        self.assertEqual([(a.x, a.y), (b.x, b.y)], [(1920, 100), (0, 0)])


class Output(unittest.TestCase):
    def setUp(self):
        self.a = mon("DP-1", 3840, 2160, hz=239.99, scale=1.5)
        self.b = mon("HDMI-A-1", 2560, 1440, hz=165.0, x=2560)

    def test_render(self):
        self.b.transform = 1
        lua = dl.render_monitors_lua([self.a, self.b], "DP-1")
        self.assertIn('hl.monitor({ output = "DP-1", mode = "3840x2160@239.99", '
                      'position = "0x0", scale = 1.5, transform = 0, vrr = 2 })', lua)
        self.assertIn('output = "HDMI-A-1", mode = "2560x1440@165.00", position = "2560x0", '
                      'scale = 1, transform = 1', lua)
        self.assertIn('hl.workspace_rule({ workspace = "1", monitor = "DP-1", default = true })', lua)

    def test_render_mirror_and_disabled(self):
        self.b.mirror = "DP-1"
        lua = dl.render_monitors_lua([self.a, self.b], "DP-1")
        self.assertIn('position = "auto", mirror = "DP-1"', lua)
        self.b.mirror, self.b.enabled = "", False
        lua = dl.render_monitors_lua([self.a, self.b], "DP-1")
        self.assertIn('hl.monitor({ output = "HDMI-A-1", disabled = true })', lua)

    def test_parse_saved_round_trip(self):
        self.b.vrr = 0
        primary, vrr = dl.parse_saved(dl.render_monitors_lua([self.a, self.b], "HDMI-A-1"))
        self.assertEqual(primary, "HDMI-A-1")
        self.assertEqual(vrr, {"DP-1": 2, "HDMI-A-1": 0})

    def test_validate(self):
        self.assertIsNone(dl.validate([self.a, self.b], "DP-1"))
        self.b.mirror = "DP-1"
        self.assertIsNotNone(dl.validate([self.a, self.b], "HDMI-A-1"))  # primary mirrors
        self.a.mirror = "HDMI-A-1"
        self.assertIsNotNone(dl.validate([self.a, self.b], "DP-1"))      # mirror chain
        self.a.mirror, self.b.mirror = "", ""
        self.a.enabled = self.b.enabled = False
        self.assertIsNotNone(dl.validate([self.a, self.b], "DP-1"))      # nothing on


if __name__ == "__main__":
    unittest.main(verbosity=2)
