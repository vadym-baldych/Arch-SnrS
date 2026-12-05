#!/usr/bin/env python3
"""Check that the network and Bluetooth tray icons start, once, side by side.

Hyprland starts the tray applets (dotfiles/config/hypr/conf/main.lua); the
bar's tray shows icons in the order their apps start. Checks:
- Waybar has a tray and starts before the applets (they register with it);
- nm-applet (with --indicator, the only way it shows in the tray) and
  blueman-applet start one right after the other, so their icons sit together;
- each applet's own package autostart entry is hidden by scripts/dotfiles.sh
  (Hidden=true in ~/.config/autostart/<same name>.desktop), or a second copy
  starts;
- the packages that ship the applets are installed.
Run: python3 tests/check_tray_applets.py   (exit code 1 on a problem)
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_software_list import read_list, script_packages  # noqa: E402

# applet command -> (package that ships it, its package's autostart file name)
APPLETS = {
    "nm-applet": ("network-manager-applet", "nm-applet.desktop"),
    "blueman-applet": ("blueman", "blueman.desktop"),
}
# These two must start next to each other, in this order.
NEIGHBORS = ["nm-applet", "blueman-applet"]


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as fh:
        return fh.read()


def autostart_commands():
    """Commands in the hyprland.start block of main.lua, in order."""
    text = read("dotfiles", "config", "hypr", "conf", "main.lua")
    m = re.search(r'hl\.on\("hyprland\.start", function\(\)(.*?)\nend\)', text, re.S)
    if not m:
        return None
    cmds = []
    for line in m.group(1).splitlines():
        line = line.split("--", 1)[0] if line.strip().startswith("--") else line
        c = re.search(r'hl\.exec_cmd\("(.*)"\)', line)
        if c:
            cmds.append(re.sub(r"^uwsm app -- ", "", c.group(1)))
    return cmds


def hidden_autostart_entries():
    """File names dotfiles.sh writes into $CONFIG/autostart with Hidden=true."""
    text = read("scripts", "dotfiles.sh").replace("\\\n", " ")
    names = set()
    for m in re.finditer(r"printf ([^\n]*?)>\s*\"\$CONFIG/autostart/([^\"]+)\"", text):
        if "'Hidden=true'" in m.group(1):
            names.add(m.group(2))
    return names


def waybar_modules():
    text = read("dotfiles", "config", "waybar", "config.jsonc")
    # Drop // comments (not inside strings: none of the config's strings has //
    # after a quote-free stretch), then parse.
    text = re.sub(r'^\s*//.*$', "", text, flags=re.M)
    conf = json.loads(text)
    return [m for key in ("modules-left", "modules-center", "modules-right")
            for m in conf.get(key, [])]


def installed_packages():
    names = script_packages(r"\bpacman_install\b")
    for name in os.listdir(os.path.join(ROOT, "packages")):
        if name.endswith(".txt") and name != "removed.txt":
            names |= read_list(os.path.join(ROOT, "packages", name))
    return names


def check():
    problems = []
    cmds = autostart_commands()
    if cmds is None:
        return ["main.lua: no hl.on(\"hyprland.start\", ...) autostart block found"]
    programs = [c.split()[0] for c in cmds]

    if "tray" not in waybar_modules():
        problems.append("waybar/config.jsonc: no \"tray\" module, the applets have nowhere to show")
    if "waybar" not in programs:
        problems.append("main.lua: Waybar isn't started")

    for applet, (package, desktop) in APPLETS.items():
        count = programs.count(applet)
        if count != 1:
            problems.append(f"main.lua: {applet} started {count} times (want once)")
            continue
        i = programs.index(applet)
        if "waybar" in programs and i < programs.index("waybar"):
            problems.append(f"main.lua: {applet} starts before Waybar (no tray to join yet)")
        if desktop not in hidden_autostart_entries():
            problems.append(f"scripts/dotfiles.sh: {package}'s own autostart entry "
                            f"({desktop}) isn't hidden, so {applet} starts twice")
        if package not in installed_packages():
            problems.append(f"{applet}: its package {package} isn't installed by any list/script")

    if "nm-applet" in programs and "--indicator" not in cmds[programs.index("nm-applet")].split():
        problems.append("main.lua: nm-applet needs --indicator to show in the tray")

    if all(programs.count(a) == 1 for a in NEIGHBORS):
        idx = [programs.index(a) for a in NEIGHBORS]
        if idx != list(range(idx[0], idx[0] + len(idx))):
            problems.append("main.lua: " + " and ".join(NEIGHBORS)
                            + " must start one right after the other, so their icons sit together")
    return problems


def main():
    problems = check()
    if problems:
        print("\n".join(problems))
        return 1
    print("Tray applets OK: " + ", ".join(NEIGHBORS) + " start once, side by side")
    return 0


if __name__ == "__main__":
    sys.exit(main())
