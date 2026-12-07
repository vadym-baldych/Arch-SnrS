#!/usr/bin/env python3
"""GTK 3 settings for apps that run under XWayland.

GTK apps on Wayland take their theme from gsettings (Settings > Dark style).
Under XWayland, GTK 3 can't read gsettings: with no XSETTINGS daemon it reads
~/.config/gtk-3.0/settings.ini, and without one it falls back to the light
Adwaita theme. That's how dialogs from X11 apps (SourceGit's folder picker,
games' launchers...) came up light. This keeps settings.ini in step with the
gsettings theme. On Wayland gsettings still wins, so it changes nothing there.

Only the theme and dark-preference keys are always set; icons, font and
cursor are added if missing, so what you set in nwg-look stays.

    python3 settings/gtk_settings.py THEME   (e.g. adw-gtk3-dark)
Also used by the Settings app (Dark style).
"""
import os
import sys

DEFAULTS = {  # same as the gsettings in scripts/theme.sh
    "gtk-icon-theme-name": "Papirus-Dark",
    "gtk-font-name": "Noto Sans 11",
    "gtk-cursor-theme-size": "24",
}


def path():
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(config, "gtk-3.0", "settings.ini")


def render(text, theme):
    """settings.ini text with the theme set (other keys and sections kept)."""
    lines = text.splitlines()
    if "[Settings]" not in lines:
        lines = ["[Settings]"] + ([""] if lines else []) + lines
    start = lines.index("[Settings]") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("[")), len(lines))
    wanted = {"gtk-theme-name": theme,
              "gtk-application-prefer-dark-theme": "1" if "dark" in theme.lower() else "0"}
    present = {}
    for i in range(start, end):
        key = lines[i].split("=", 1)[0].strip()
        if key and "=" in lines[i]:
            present[key] = i
    for key, value in wanted.items():
        if key in present:
            lines[present[key]] = f"{key}={value}"
    new = [f"{k}={v}" for k, v in wanted.items() if k not in present]
    new += [f"{k}={v}" for k, v in DEFAULTS.items() if k not in present]
    lines[start:start] = new
    return "\n".join(lines) + "\n"


def update(theme, target=None):
    target = target or path()
    try:
        with open(target, encoding="utf-8") as fh:
            old = fh.read()
    except FileNotFoundError:
        old = ""
    text = render(old, theme)
    if text == old:
        return
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, target)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1]:
        sys.exit("usage: gtk_settings.py THEME")
    update(sys.argv[1])
