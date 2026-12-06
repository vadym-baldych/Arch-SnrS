#!/usr/bin/env python3
"""Check which monitor hypr/scripts/xwayland-primary makes XWayland's main one
(Windows games render at its resolution), and that Hyprland starts it.

- the Primary display from Settings (workspace 1's monitor in monitors.lua) wins;
- without one (or if it's unplugged, off or mirroring): the monitor with the
  most pixels, then the highest refresh rate;
- disabled and mirroring monitors are never picked;
- monitors.lua as Settings writes it is read back correctly;
- a missing primary (XWayland restarted) is noticed in xrandr's list;
- conf/main.lua starts the script at Hyprland start.
Run: python3 tests/check_xwayland_primary.py   (exit code 1 on a problem)
"""
import importlib.machinery
import importlib.util
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "dotfiles", "config", "hypr", "scripts", "xwayland-primary")
sys.path.insert(0, os.path.join(ROOT, "settings"))

loader = importlib.machinery.SourceFileLoader("xwayland_primary", SCRIPT)
spec = importlib.util.spec_from_loader("xwayland_primary", loader)
xp = importlib.util.module_from_spec(spec)
loader.exec_module(xp)

problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


def mon(name, w, h, hz, **extra):
    return dict(name=name, width=w, height=h, refreshRate=hz, disabled=False, mirrorOf="none", **extra)


small = mon("HDMI-A-1", 1920, 1080, 144)
big = mon("DP-3", 2560, 1440, 165)
big_slow = mon("DP-1", 2560, 1440, 60)

check(xp.choose([small, big], None) == "DP-3", "biggest monitor not picked without a Primary display")
check(xp.choose([small, big], "HDMI-A-1") == "HDMI-A-1", "Settings' Primary display not used")
check(xp.choose([small, big], "DP-9") == "DP-3", "an unplugged Primary display isn't skipped")
check(xp.choose([big_slow, big], None) == "DP-3", "same size: higher refresh rate not preferred")
check(xp.choose([small, dict(big, disabled=True)], None) == "HDMI-A-1", "a disabled monitor was picked")
check(xp.choose([small, dict(big, mirrorOf="HDMI-A-1")], None) == "HDMI-A-1", "a mirroring monitor was picked")
check(xp.choose([small, dict(big, disabled=True)], "DP-3") == "HDMI-A-1", "a disabled Primary display was picked")
check(xp.choose([], None) is None, "no monitors should pick none")

# monitors.lua as Settings > Displays writes it.
try:
    import display_layout as dl
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "hypr"))
        def hypr_mon(name, w, h, hz, x):
            return dl.Display({"name": name, "make": "ACME", "model": name, "width": w, "height": h,
                               "refreshRate": hz, "x": x, "y": 0, "scale": 1, "transform": 0,
                               "availableModes": [f"{w}x{h}@{hz:.2f}Hz"],
                               "disabled": False, "mirrorOf": "none"})
        text = dl.render_monitors_lua([hypr_mon("HDMI-A-1", 1920, 1080, 144.0, 0),
                                       hypr_mon("DP-3", 2560, 1440, 165.0, 1920)], "HDMI-A-1")
        with open(os.path.join(tmp, "hypr", "monitors.lua"), "w") as fh:
            fh.write(text)
        old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = tmp
        try:
            check(xp.settings_primary() == "HDMI-A-1", "Primary display not read back from monitors.lua")
        finally:
            if old is None:
                os.environ.pop("XDG_CONFIG_HOME", None)
            else:
                os.environ["XDG_CONFIG_HOME"] = old
except ImportError as e:
    problems.append(f"settings/display_layout.py not importable: {e}")

# has_primary: XWayland that restarted has no primary ("+" without "*").
class Done:
    def __init__(self, out, rc=0):
        self.stdout, self.returncode = out, rc


real_run = xp.subprocess.run
try:
    for out, rc, want, msg in [
        ("Monitors: 2\n 0: +*DP-3 2560/700x1440/390+1920+0  DP-3\n 1: +HDMI-A-1 1920/360x1080/200+0+0  HDMI-A-1\n",
         0, True, "a primary monitor wasn't seen"),
        ("Monitors: 2\n 0: +DP-3 2560/700x1440/390+1920+0  DP-3\n 1: +HDMI-A-1 1920/360x1080/200+0+0  HDMI-A-1\n",
         0, False, "a missing primary (XWayland restarted) wasn't seen"),
        ("", 1, True, "no XWayland (xrandr fails) should not count as missing a primary"),
    ]:
        xp.subprocess.run = lambda *a, out=out, rc=rc, **k: Done(out, rc)
        check(xp.has_primary() is want, msg)
finally:
    xp.subprocess.run = real_run

with open(os.path.join(ROOT, "dotfiles", "config", "hypr", "conf", "main.lua")) as fh:
    main = fh.read()
check(re.search(r'^\s*hl\.exec_cmd\("uwsm app -- ~/\.config/hypr/scripts/xwayland-primary"\)', main, re.M),
      "conf/main.lua doesn't start scripts/xwayland-primary")
check(os.access(SCRIPT, os.X_OK), "scripts/xwayland-primary isn't executable")

if problems:
    print("\n".join(f"FAIL: {p}" for p in problems))
    sys.exit(1)
print("OK: XWayland's main monitor is the Primary display, else the biggest one")
