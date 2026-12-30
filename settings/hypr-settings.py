#!/usr/bin/env python3
"""Settings: a System Preferences-style control panel for this Hyprland setup.

Quick toggles (dark style, night light, Wi-Fi, Bluetooth, SSH, volume, power mode)
are handled here directly; everything else opens a dedicated tool.
Edit the build_main() rows to add or change entries.
"""
import grp
import json
import os
import pwd
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

# ai_clis.py, display_layout.py and gtk_settings.py sit next to this file (sys.path[0] follows the symlink).
import ai_clis  # noqa: E402
import display_layout as dl  # noqa: E402
import gtk_settings  # noqa: E402

APP_ID = "dev.archsnrs.Settings"
HYPR = os.path.expanduser("~/.config/hypr")
# The repo this app lives in (/usr/local/bin/hypr-settings is a symlink into it).
REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
MONITORS_FILE = os.path.join(HYPR, "monitors.lua")  # required by hyprland.lua
WAYBAR_OUTPUT_FILE = os.path.expanduser("~/.config/waybar/output.jsonc")  # included by Waybar
INPUT_FILE = os.path.join(HYPR, "input.lua")  # required by hyprland.lua; kept across updates
INPUT_DEFAULTS = {
    "sensitivity": 0.0,   # pointer speed, -1.0 (slow) .. 1.0 (fast)
    "acceleration": True,  # libinput "adaptive" profile; off = "flat" (1:1, preferred for games)
    "natural_scroll": False,
    "scroll_factor": 1.0,
    "touchpad_natural_scroll": True,
    "touchpad_tap_to_click": True,
    "touchpad_scroll_factor": 1.0,
}
KEYBINDS_FILE = os.path.join(HYPR, "keybinds.lua")  # required by conf/binds.lua; kept across updates
KEYBINDS_CATALOG = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")),
                                "arch-snrs", "keybinds.json")  # written by conf/binds.lua
CHEATSHEET_ID = "dev.archsnrs.Cheatsheet"
BROWSER_STATE = os.path.join(os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")),
                             "arch-snrs", "browser")  # read by scripts/default-apps.sh on updates
BROWSER_TYPES = ["text/html", "application/xhtml+xml", "x-scheme-handler/http", "x-scheme-handler/https",
                 "x-scheme-handler/about", "x-scheme-handler/unknown"]
MODIFIERS = [("SUPER", Gdk.ModifierType.SUPER_MASK), ("CTRL", Gdk.ModifierType.CONTROL_MASK),
             ("ALT", Gdk.ModifierType.ALT_MASK), ("SHIFT", Gdk.ModifierType.SHIFT_MASK)]
MODIFIER_KEYS = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Super_L",
                 "Super_R", "Meta_L", "Meta_R", "Hyper_L", "Hyper_R", "ISO_Level3_Shift"}
REVERT_SECONDS = 15
SNAP_PX = 14  # snap distance on the arrangement canvas, in screen pixels
WALLPAPERS = os.path.expanduser("~/Pictures/Wallpapers")
ARCH_THEME = os.path.join(REPO, "themes", "arch-theme")
SNAPSHOT_TOOL = "/usr/local/bin/arch-snrs-snapshot"  # from snapshots/, installed by scripts/settings-app.sh
NIGHT_LIGHT_TEMP = "4500"
USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")


def out(cmd):
    """Run a command and return its stdout ("" on any failure)."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def spawn(cmd):
    """Start a command detached from this app."""
    subprocess.Popen(cmd, start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def english_layout():
    """Switch every keyboard to the first layout (English) before a password
    prompt: a password typed while the Ukrainian layout is active comes out
    in Cyrillic and sudo/polkit reject it as wrong."""
    try:
        subprocess.run(["hyprctl", "switchxkblayout", "all", "0"], timeout=2,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def icon(name):
    return Gtk.Image.new_from_icon_name(name)


def read_file(path, default=""):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


def hex_rgb(value):
    h = value.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgba_hex(rgba):
    return "#{:02x}{:02x}{:02x}".format(*(round(c * 255) for c in (rgba.red, rgba.green, rgba.blue)))


def load_palette():
    try:
        return json.loads(out([ARCH_THEME, "palette"]) or "{}")
    except ValueError:
        return {}


def load_themes():
    """[(slug, palette)] for every theme in themes/palettes/."""
    folder = os.path.join(REPO, "themes", "palettes")
    result = []
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if f.endswith(".json"):
            try:
                with open(os.path.join(folder, f)) as fh:
                    result.append((f[:-5], json.load(fh)))
            except (OSError, ValueError):
                pass
    return result


def swatches(colors, size=18):
    """A row of round color dots."""
    area = Gtk.DrawingArea(content_width=len(colors) * (size + 4), content_height=size,
                           valign=Gtk.Align.CENTER)

    def draw(_a, cr, _w, h):
        for i, c in enumerate(colors):
            cr.set_source_rgb(*hex_rgb(c))
            cr.arc(i * (size + 4) + size / 2, h / 2, size / 2, 0, 6.2832)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.15)
            cr.set_line_width(1)
            cr.arc(i * (size + 4) + size / 2, h / 2, size / 2 - 0.5, 0, 6.2832)
            cr.stroke()
    area.set_draw_func(draw)
    return area


def read_input_settings():
    """Settings saved in input.lua (on its "-- settings:" line), over the defaults."""
    settings = dict(INPUT_DEFAULTS)
    for line in read_file(INPUT_FILE).splitlines():
        if line.startswith("-- settings: "):
            try:
                saved = json.loads(line[len("-- settings: "):])
            except ValueError:
                break
            settings.update({k: v for k, v in saved.items() if k in INPUT_DEFAULTS})
            break
    return settings


def render_input_lua(s):
    def num(v):
        return f"{float(v):.2f}"

    def flag(v):
        return "true" if v else "false"
    return f"""-- Written by Settings > Mouse & touchpad. Kept across updates.
-- settings: {json.dumps(s)}
hl.config({{
    input = {{
        sensitivity    = {num(s["sensitivity"])},
        accel_profile  = "{"adaptive" if s["acceleration"] else "flat"}",
        natural_scroll = {flag(s["natural_scroll"])},
        scroll_factor  = {num(s["scroll_factor"])},
        touchpad = {{
            natural_scroll = {flag(s["touchpad_natural_scroll"])},
            tap_to_click   = {flag(s["touchpad_tap_to_click"])},
            scroll_factor  = {num(s["touchpad_scroll_factor"])},
        }},
    }},
}})
"""


WINDOW_OPACITY = 0.85  # same as the terminal and launcher; Hyprland blurs what's behind


def translucent_css(p):
    """85% opaque window in the theme's colors, like the terminal; rows get a faint light tint."""
    def rgba(key, alpha, fallback):
        r, g, b = (round(c * 255) for c in hex_rgb(p.get(key, fallback)))
        return f"rgba({r}, {g}, {b}, {alpha})"
    return f"""
/* backdrop-filter makes GTK 4.24+ ask Hyprland to blur behind the window
   (ext-background-effect); without it GTK asks for no blur at all. */
window.translucent {{ background-color: {rgba("bg", WINDOW_OPACITY, "#140f0d")};
                      backdrop-filter: blur(12px); }}
window.translucent navigation-view,
window.translucent navigation-view > navigation-page,
window.translucent toolbarview,
window.translucent headerbar,
window.translucent scrolledwindow,
window.translucent viewport,
window.translucent preferencespage {{ background: transparent; box-shadow: none; }}
window.translucent .boxed-list,
window.translucent .boxed-list-separate > row {{ background-color: {rgba("fg", 0.05, "#e8d5c4")}; }}
.keycap {{ font-family: "JetBrainsMono Nerd Font", monospace; font-size: 0.9em; padding: 2px 8px;
          border-radius: 6px; background-color: {rgba("fg", 0.08, "#e8d5c4")}; }}
.keycap.off {{ opacity: 0.5; }}
.cheatsheet-group {{ color: {p.get("accent", "#f2a477")}; font-weight: bold; }}
"""


# ---------- keyboard shortcuts ----------

def load_keybinds():
    """Current shortcuts as written by conf/binds.lua at the last Hyprland (re)load."""
    try:
        with open(KEYBINDS_CATALOG) as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def read_keybind_overrides():
    for line in read_file(KEYBINDS_FILE).splitlines():
        if line.startswith("-- settings:"):
            try:
                data = json.loads(line.split(":", 1)[1])
                return {k: v for k, v in data.items() if isinstance(v, str)}
            except (ValueError, AttributeError):
                break
    return {}


def render_keybinds_lua(overrides):
    lines = ["-- Written by Settings > Keyboard shortcuts: the shortcuts you changed.",
             '-- "" = turned off. Defaults and actions are in conf/binds.lua.',
             "-- settings: " + json.dumps(overrides, sort_keys=True),
             "return {"]
    for key in sorted(overrides):
        lines.append(f"    [{json.dumps(key)}] = {json.dumps(overrides[key])},")
    lines.append("}")
    return "\n".join(lines) + "\n"


def combo_parts(keys):
    """'super + shift + e' -> ({'SUPER', 'SHIFT'}, 'e'); for comparing shortcuts."""
    parts = [p.strip() for p in keys.split("+") if p.strip()]
    mods = {p.upper() for p in parts if p.upper() in dict(MODIFIERS)}
    rest = [p.lower() for p in parts if p.upper() not in dict(MODIFIERS)]
    return frozenset(mods), (rest[-1] if rest else "")


def expand_combos(entry, keys):
    """Every key combination an entry takes with `keys` (families: one per member)."""
    if not keys:
        return set()
    if entry.get("family"):
        mods, _ = combo_parts(keys)
        return {(mods, m.lower()) for m in entry.get("members", [])}
    return {combo_parts(keys)}


KEY_LABELS = {"comma": ",", "period": ".", "slash": "/", "backslash": "\\", "semicolon": ";",
              "apostrophe": "'", "minus": "-", "equal": "=", "grave": "`", "bracketleft": "[",
              "bracketright": "]", "Return": "Enter", "space": "Space"}


def shortcut_text(entry, keys=None):
    """How a shortcut is shown: 'SUPER + comma' -> 'SUPER + ,'."""
    keys = entry["keys"] if keys is None else keys
    if not keys:
        return "Off"
    keys = " + ".join(KEY_LABELS.get(k.strip(), k.strip()) for k in keys.split("+"))
    if entry.get("family"):
        return f"{keys} + {entry['family']}"
    return keys


def plain_key_allowed(name):
    """Keys that may be bound without a modifier (they don't type text)."""
    return bool(re.fullmatch(r"F\d{1,2}|XF86\w+|Print|Pause|Scroll_Lock|Insert|Menu", name))


def base_key_name(keycode, keyval):
    """Key name on the first (English) layout without Shift: SHIFT + 1 is '1', not 'exclam'."""
    display = Gdk.Display.get_default()
    try:
        found, keys, keyvals = display.map_keycode(keycode)
    except (TypeError, ValueError):
        found = False
    if found:
        for k, kv in zip(keys, keyvals):
            if k.group == 0 and k.level == 0:
                keyval = kv
                break
    name = Gdk.keyval_name(Gdk.keyval_to_lower(keyval)) or ""
    return name.upper() if len(name) == 1 else name


def hypr_submap(name):
    """Pause (keycapture) or restore (reset) Hyprland's shortcuts while recording one."""
    spawn(["hyprctl", "dispatch", f'hl.dsp.submap("{name}")'])


def rounded_rect(cr, x, y, w, h, r):
    r = max(0, min(r, w / 2, h / 2))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


class SettingsWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Settings",
                         default_width=720, default_height=780)
        self._loading = True
        self.profiles = []
        self.cli_bin = None  # the CLIs page's content, once opened
        self._ssh_busy = False  # a pkexec systemctl for the SSH switch is running
        self.palette = load_palette()
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.add_css_class("translucent")
        self.apply_translucency()

        self.toasts = Adw.ToastOverlay()
        self.nav = Adw.NavigationView()
        self.toasts.set_child(self.nav)
        self.set_content(self.toasts)

        self.nav.add(self.page("Settings", self.build_main()))
        self.refresh()
        # Re-read system state whenever the window regains focus.
        self.connect("notify::is-active", lambda *_: self.is_active() and self.refresh())

    # ---------- helpers ----------

    def apply_translucency(self):
        self.css.load_from_string(translucent_css(self.palette))

    def page(self, title, content):
        view = Adw.ToolbarView()
        view.add_top_bar(Adw.HeaderBar())
        view.set_content(content)
        return Adw.NavigationPage(title=title, child=view)

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text))

    def run(self, cmd, password=False):
        if not shutil.which(cmd[0]):
            self.toast(f"{cmd[0]} is not installed")
            return
        if password:
            english_layout()
        spawn(cmd)

    def privileged(self, argv, on_ok, on_fail=None):
        """Run argv (starting with pkexec) without blocking the UI."""
        english_layout()
        try:
            proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error as e:
            self.toast(e.message)
            if on_fail:
                on_fail()
            return

        def done(p, res):
            try:
                p.wait_check_finish(res)
                on_ok()
            except GLib.Error:
                self.toast("Cancelled or failed")
                if on_fail:
                    on_fail()

        proc.wait_check_async(None, done)

    def launch_row(self, group, icon_name, title, subtitle, cmd, password=False):
        row = Adw.ActionRow(use_markup=False, title=title, subtitle=subtitle, activatable=True)
        row.add_prefix(icon(icon_name))
        row.add_suffix(icon("go-next-symbolic"))
        row.connect("activated", lambda *_: self.run(cmd, password))
        group.add(row)

    def sub_row(self, group, icon_name, title, subtitle, opener):
        row = Adw.ActionRow(use_markup=False, title=title, subtitle=subtitle, activatable=True)
        row.add_prefix(icon(icon_name))
        row.add_suffix(icon("go-next-symbolic"))
        row.connect("activated", lambda *_: opener())
        group.add(row)

    def switch_row(self, group, icon_name, title, subtitle, handler):
        row = Adw.SwitchRow(use_markup=False, title=title)
        if subtitle:
            row.set_subtitle(subtitle)
        row.add_prefix(icon(icon_name))
        row.connect("notify::active",
                    lambda r, _p: None if self._loading else handler(r.get_active()))
        group.add(row)
        return row

    # ---------- main page ----------

    def build_main(self):
        page = Adw.PreferencesPage()

        g = Adw.PreferencesGroup(title="Personalization")
        page.add(g)
        self.launch_row(g, "preferences-desktop-wallpaper-symbolic", "Wallpaper",
                        "Pick from ~/Pictures/Wallpapers", ["waypaper", "--folder", WALLPAPERS])
        self.sub_row(g, "applications-graphics-symbolic", "Theme & accent color",
                     "Color theme for the whole desktop, custom accent", self.open_theme)
        self.launch_row(g, "preferences-desktop-appearance-symbolic", "Appearance",
                        "GTK theme, icons, cursor, fonts", ["nwg-look"])
        self.launch_row(g, "preferences-desktop-appearance-symbolic", "Qt appearance",
                        "Theme and fonts for Qt apps", ["qt6ct"])
        self.browser_row(g)
        self.dark = self.switch_row(g, "weather-clear-night-symbolic", "Dark style",
                                    "Prefer dark theme in apps", self.set_dark)
        self.night = self.switch_row(g, "night-light-symbolic", "Night light",
                                     "Warmer screen colors", self.set_night)

        g = Adw.PreferencesGroup(title="Connectivity")
        page.add(g)
        self.wifi = self.switch_row(g, "network-wireless-symbolic", "Wi-Fi", None, self.set_wifi)
        self.launch_row(g, "network-wired-symbolic", "Network connections",
                        "Wi-Fi, Ethernet, VPN", ["nm-connection-editor"])
        self.bt = self.switch_row(g, "bluetooth-active-symbolic", "Bluetooth", None, self.set_bt)
        self.launch_row(g, "bluetooth-active-symbolic", "Bluetooth devices",
                        "Pair headphones, controllers, mice", ["blueman-manager"])
        self.ssh = self.switch_row(g, "network-server-symbolic", "SSH",
                                   "Remote login to this PC", self.set_ssh)
        self.ssh.set_visible(os.path.exists("/usr/lib/systemd/system/sshd.service"))

        g = Adw.PreferencesGroup(title="Devices")
        page.add(g)
        self.sub_row(g, "video-display-symbolic", "Displays",
                     "Resolution, refresh rate, scaling, adaptive sync", self.open_displays)
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol.set_draw_value(False)
        self.vol.set_size_request(240, -1)
        self.vol.set_valign(Gtk.Align.CENTER)
        self.vol.connect("value-changed", self.set_volume)
        row = Adw.ActionRow(use_markup=False, title="Volume")
        row.add_prefix(icon("audio-volume-high-symbolic"))
        row.add_suffix(self.vol)
        g.add(row)
        self.launch_row(g, "audio-card-symbolic", "Sound devices",
                        "Outputs, inputs, per-app volume", ["pavucontrol"])
        self.sub_row(g, "input-mouse-symbolic", "Mouse & touchpad",
                     "Pointer speed, acceleration, scrolling, tap to click", self.open_input)
        self.launch_row(g, "input-keyboard-symbolic", "Keyboard",
                        "Layouts and options (Hyprland config)",
                        ["mousepad", os.path.join(HYPR, "conf/main.lua")])
        self.sub_row(g, "input-keyboard-symbolic", "Keyboard shortcuts",
                     "Change any shortcut. SUPER + I shows them all", self.open_shortcuts)

        g = Adw.PreferencesGroup(title="System")
        page.add(g)
        self.sub_row(g, "system-users-symbolic", "Users", "Accounts and passwords", self.open_users)
        self.power = Adw.ComboRow(use_markup=False, title="Power mode")
        self.power.add_prefix(icon("system-shutdown-symbolic"))
        self.power.connect("notify::selected", self.set_power)
        g.add(self.power)
        self.load_profiles()
        self.launch_row(g, "software-update-available-symbolic", "Updates",
                        "Update all packages (paru -Syu)", ["kitty", "--hold", "-e", "paru", "-Syu"],
                        password=True)
        self.launch_row(g, "view-refresh-symbolic", "Update desktop config",
                        "Pull the latest repo and re-apply it (keeps wallpaper, displays, audio)",
                        ["kitty", "--hold", "-e", os.path.join(REPO, "update.sh")],
                        password=True)
        self.sub_row(g, "utilities-terminal-symbolic", "CLIs",
                     "Install or completely remove AI tools for the terminal", self.open_clis)
        self.sub_row(g, "document-revert-symbolic", "System snapshots",
                     "Save the system as it is now, and go back to it later", self.open_snapshots)
        self.sub_row(g, "help-about-symbolic", "About this PC",
                     "Hardware and system information", self.open_about)
        return page

    def browser_row(self, group):
        """Default web browser: every installed app that opens https links."""
        self.browsers = [a for a in Gio.AppInfo.get_all_for_type("x-scheme-handler/https") if a.should_show()]
        current = Gio.AppInfo.get_default_for_type("x-scheme-handler/https", False)
        ids = [a.get_id() for a in self.browsers]
        row = Adw.ComboRow(use_markup=False, title="Default browser",
                           subtitle="Opens links from other apps")
        row.add_prefix(icon("web-browser-symbolic"))
        row.set_model(Gtk.StringList.new([a.get_display_name() for a in self.browsers]))
        if current and current.get_id() in ids:
            row.set_selected(ids.index(current.get_id()))
        row.connect("notify::selected", self.set_browser)
        group.add(row)
        if not self.browsers:
            row.set_visible(False)

    def set_browser(self, row, _pspec):
        i = row.get_selected()
        if self._loading or i >= len(self.browsers):
            return
        app = self.browsers[i]
        try:
            subprocess.run(["xdg-mime", "default", app.get_id(), *BROWSER_TYPES], timeout=10, check=True)
        except (OSError, subprocess.SubprocessError):
            self.toast("Couldn't change the default browser")
            return
        os.makedirs(os.path.dirname(BROWSER_STATE), exist_ok=True)
        with open(BROWSER_STATE, "w") as f:
            f.write(app.get_id() + "\n")
        self.toast(f"Links now open in {app.get_display_name()}")

    def load_profiles(self):
        listing = out(["powerprofilesctl", "list"])
        self.profiles = re.findall(r"^\*?\s+(\S+):$", listing, re.M)
        if not self.profiles:
            self.power.set_visible(False)
            return
        labels = [p.replace("-", " ").capitalize() for p in self.profiles]
        self.power.set_model(Gtk.StringList.new(labels))

    def refresh(self):
        self._loading = True
        try:
            scheme = out(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"])
            self.dark.set_active("dark" in scheme)
            self.night.set_active(bool(out(["pgrep", "-x", "hyprsunset"])))
            self.wifi.set_active(out(["nmcli", "radio", "wifi"]) == "enabled")
            self.bt.set_active("Powered: yes" in out(["bluetoothctl", "show"]))
            self.refresh_ssh()
            self.refresh_clis()
            m = re.search(r"[\d.]+", out(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]))
            if m:
                self.vol.set_value(float(m.group()) * 100)
            current = out(["powerprofilesctl", "get"])
            if current in self.profiles:
                self.power.set_selected(self.profiles.index(current))
        finally:
            self._loading = False

    # ---------- quick settings ----------

    def set_dark(self, on):
        spawn(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme",
               "prefer-dark" if on else "default"])
        spawn(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme",
               "adw-gtk3-dark" if on else "adw-gtk3"])
        try:  # the same for XWayland apps' GTK dialogs
            gtk_settings.update("adw-gtk3-dark" if on else "adw-gtk3")
        except OSError:
            pass

    def set_night(self, on):
        if on:
            self.run(["hyprsunset", "-t", NIGHT_LIGHT_TEMP])
        else:
            spawn(["pkill", "-x", "hyprsunset"])

    def set_wifi(self, on):
        spawn(["nmcli", "radio", "wifi", "on" if on else "off"])

    def set_bt(self, on):
        spawn(["bluetoothctl", "power", "on" if on else "off"])

    def refresh_ssh(self):
        """Switch on only when sshd is both enabled at boot and running."""
        if self._ssh_busy:  # focus comes back when the password prompt closes, before systemctl ends
            return
        on = (out(["systemctl", "is-enabled", "sshd"]) == "enabled"
              and out(["systemctl", "is-active", "sshd"]) == "active")
        loading, self._loading = self._loading, True
        try:
            self.ssh.set_active(on)
        finally:
            self._loading = loading
        self.ssh.set_subtitle(f"On: ssh {pwd.getpwuid(os.getuid()).pw_name}@{socket.gethostname()}"
                              if on else "Remote login to this PC")

    def set_ssh(self, on):
        # Same as `sudo systemctl enable --now sshd` (disable --now to turn off).
        def finish(ok):
            self._ssh_busy = False
            self.refresh_ssh()
            if ok:
                self.toast("SSH server on" if on else "SSH server off")

        self._ssh_busy = True
        self.privileged(["pkexec", "systemctl", "enable" if on else "disable", "--now", "sshd"],
                        lambda: finish(True), lambda: finish(False))

    def set_volume(self, scale):
        if not self._loading:
            spawn(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{scale.get_value() / 100:.2f}"])

    def set_power(self, combo, _p):
        if not self._loading and self.profiles:
            spawn(["powerprofilesctl", "set", self.profiles[combo.get_selected()]])

    # ---------- displays ----------

    def open_displays(self):
        try:
            monitors = json.loads(out(["hyprctl", "monitors", "all", "-j"]) or "[]")
        except ValueError:
            monitors = []
        saved_primary, saved_vrr = dl.parse_saved(read_file(MONITORS_FILE))
        self.displays = [dl.Display(m, saved_vrr.get(m["name"])) for m in monitors]
        self.selected = None
        self.drag = None
        self.view = (1.0, 0.0, 0.0)
        self.syncing = False
        self.pos_rows = {}

        page = Adw.PreferencesPage()
        if not self.displays:
            page.add(Adw.PreferencesGroup(title="No displays found",
                                          description="Is Hyprland running?"))
            self.nav.push(self.page("Displays", page))
            return

        # Arrangement canvas
        g = Adw.PreferencesGroup(
            title="Arrangement",
            description="Drag displays to arrange them. They snap to each other's edges.")
        page.add(g)
        self.canvas = Gtk.DrawingArea(content_height=240, hexpand=True)
        self.canvas.set_draw_func(self.draw_layout)
        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", self.on_drag_begin)
        drag.connect("drag-update", self.on_drag_update)
        drag.connect("drag-end", self.on_drag_end)
        self.canvas.add_controller(drag)
        frame = Gtk.Frame(child=self.canvas)
        frame.add_css_class("view")
        g.add(frame)

        # Primary display + where the bar shows
        names = [d.name for d in self.displays]
        g = Adw.PreferencesGroup()
        page.add(g)
        self.primary_row = Adw.ComboRow(use_markup=False, title="Primary display",
                                        subtitle="Workspace 1 opens here",
                                        model=Gtk.StringList.new(names))
        primary = saved_primary if saved_primary in names else next(
            (d.name for d in self.displays if d.shown and d.x == 0 and d.y == 0), names[0])
        self.primary_row.set_selected(names.index(primary))
        g.add(self.primary_row)
        self.bar_row = Adw.ComboRow(use_markup=False, title="Show the bar on",
                                    model=Gtk.StringList.new(["All displays",
                                                              "Primary display only"]))
        self.bar_row.set_selected(1 if '"output"' in read_file(WAYBAR_OUTPUT_FILE) else 0)
        g.add(self.bar_row)

        for d in self.displays:
            page.add(self.display_group(d))

        g = Adw.PreferencesGroup()
        apply = Gtk.Button(label="Apply", halign=Gtk.Align.END)
        apply.add_css_class("suggested-action")
        apply.add_css_class("pill")
        apply.connect("clicked", lambda *_: self.apply_displays())
        g.add(apply)
        page.add(g)

        self.nav.push(self.page("Displays", page))

    def display_group(self, d):
        g = Adw.PreferencesGroup(title=d.name, description=d.desc)

        def combo(title, items, selected, on_change, subtitle=None):
            row = Adw.ComboRow(use_markup=False, title=title, model=Gtk.StringList.new(items))
            if subtitle:
                row.set_subtitle(subtitle)
            row.set_selected(selected)
            row.connect("notify::selected", lambda r, _p: on_change(r.get_selected()))
            g.add(row)
            return row

        enabled = Adw.SwitchRow(use_markup=False, title="Enabled", active=d.enabled)
        enabled.connect("notify::active", lambda r, _p: self.update_display(d, enabled=r.get_active()))
        g.add(enabled)

        combo("Resolution & refresh rate", d.modes, d.modes.index(d.mode),
              lambda i: self.update_display(d, mode=d.modes[i]))
        combo("Scale", d.scales, d.scales.index(d.scale),
              lambda i: self.update_display(d, scale=d.scales[i]))
        combo("Rotation", dl.TRANSFORMS, d.transform,
              lambda i: self.update_display(d, transform=i))
        combo("Adaptive sync (VRR)", [v[0] for v in dl.VRR_MODES], d.vrr,
              lambda i: setattr(d, "vrr", i), subtitle="G-Sync / FreeSync")

        others = [o.name for o in self.displays if o is not d]
        mirror_items = ["Off"] + [f"Mirror {n}" for n in others]
        combo("Mirroring", mirror_items,
              others.index(d.mirror) + 1 if d.mirror in others else 0,
              lambda i: self.update_display(d, mirror=others[i - 1] if i else ""))

        xs = Adw.SpinRow.new_with_range(-32768, 32768, 1)
        xs.set_title("Position X")
        ys = Adw.SpinRow.new_with_range(-32768, 32768, 1)
        ys.set_title("Position Y")
        for row, axis in ((xs, "x"), (ys, "y")):
            row.set_subtitle("Logical pixels; set exactly or drag above")
            row.connect("notify::value", lambda r, _p, a=axis: self.on_position_typed(d, a, r))
            g.add(row)
        self.pos_rows[d.name] = (xs, ys)
        self.sync_positions()
        return g

    def update_display(self, d, **changes):
        for k, v in changes.items():
            setattr(d, k, v)
        # Size or visibility changed: keep the layout gap- and overlap-free.
        if d.shown:
            dl.place(d, [o for o in self.displays if o.shown])
        dl.normalize(self.displays)
        self.sync_positions()
        self.canvas.queue_draw()

    def on_position_typed(self, d, axis, row):
        if self.syncing:
            return
        setattr(d, axis, int(row.get_value()))
        self.canvas.queue_draw()

    def sync_positions(self):
        self.syncing = True
        try:
            for d in self.displays:
                rows = self.pos_rows.get(d.name)
                if rows:
                    rows[0].set_value(d.x)
                    rows[1].set_value(d.y)
                    for r in rows:
                        r.set_sensitive(d.shown)
        finally:
            self.syncing = False

    # Canvas: logical layout coordinates -> canvas pixels via view = (k, ox, oy).

    def compute_view(self, width, height):
        shown = [d for d in self.displays if d.shown]
        if not shown:
            return (1.0, 0.0, 0.0)
        x0 = min(d.x for d in shown)
        y0 = min(d.y for d in shown)
        x1 = max(d.x + d.size[0] for d in shown)
        y1 = max(d.y + d.size[1] for d in shown)
        pad = 28
        k = min((width - 2 * pad) / max(x1 - x0, 1), (height - 2 * pad) / max(y1 - y0, 1))
        return (k, (width - (x1 - x0) * k) / 2 - x0 * k, (height - (y1 - y0) * k) / 2 - y0 * k)

    def draw_layout(self, _area, cr, width, height):
        if self.drag is None:  # freeze the view while dragging so nothing jumps
            self.view = self.compute_view(width, height)
        k, ox, oy = self.view
        fg = self.canvas.get_color()
        for d in [d for d in self.displays if d.shown]:
            w, h = d.size
            x, y = ox + d.x * k, oy + d.y * k
            if d is self.selected:
                cr.set_source_rgba(*hex_rgb(self.palette.get("accent", "#f2a477")), 0.95)
            else:
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.18)
            rounded_rect(cr, x + 2, y + 2, w * k - 4, h * k - 4, 6)
            cr.fill()

            mirrors = [m.name for m in self.displays if m.enabled and m.mirror == d.name]
            lines = [d.name, d.resolution] + [f"+ {n} (mirror)" for n in mirrors]
            if d is self.selected:
                cr.set_source_rgb(*hex_rgb(self.palette.get("bg", "#140f0d")))  # dark text on the accent
            else:
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 1)
            cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(12)
            line_h = 16
            top = y + h * k / 2 - line_h * len(lines) / 2 + 12
            for i, text in enumerate(lines):
                ext = cr.text_extents(text)
                cr.move_to(x + (w * k - ext.width) / 2, top + i * line_h)
                cr.show_text(text)

    def display_at(self, px, py):
        k, ox, oy = self.view
        for d in reversed([d for d in self.displays if d.shown]):
            w, h = d.size
            if ox + d.x * k <= px <= ox + (d.x + w) * k and oy + d.y * k <= py <= oy + (d.y + h) * k:
                return d
        return None

    def on_drag_begin(self, gesture, px, py):
        d = self.display_at(px, py)
        self.selected = d
        if d is None:
            gesture.set_state(Gtk.EventSequenceState.DENIED)
        else:
            self.drag = (d, d.x, d.y)
        self.canvas.queue_draw()

    def on_drag_update(self, _gesture, dx, dy):
        if self.drag:
            d, x0, y0 = self.drag
            k = self.view[0]
            d.x, d.y = round(x0 + dx / k), round(y0 + dy / k)
            self.canvas.queue_draw()

    def on_drag_end(self, _gesture, _dx, _dy):
        if not self.drag:
            return
        d = self.drag[0]
        dl.place(d, [o for o in self.displays if o.shown], threshold=SNAP_PX / self.view[0])
        dl.normalize(self.displays)
        self.drag = None
        self.sync_positions()
        self.canvas.queue_draw()

    def apply_displays(self):
        primary = self.displays[self.primary_row.get_selected()].name
        error = dl.validate(self.displays, primary)
        if error:
            self.toast(error)
            return
        bar = f'{{ "output": "{primary}" }}\n' if self.bar_row.get_selected() == 1 else "{}\n"
        files = {MONITORS_FILE: dl.render_monitors_lua(self.displays, primary),
                 WAYBAR_OUTPUT_FILE: bar}
        previous = {path: read_file(path, None) for path in files}
        self.write_display_files(files)
        self.confirm_displays(previous)

    def write_display_files(self, files):
        """Write (or delete, for None) each file, then reload Hyprland and Waybar."""
        for path, content in files.items():
            if content is None:
                try:
                    os.remove(path)
                except FileNotFoundError:
                    pass
            else:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    f.write(content)
        spawn(["hyprctl", "reload"])
        spawn(["pkill", "-SIGUSR2", "-x", "waybar"])

    def confirm_displays(self, previous):
        """Keep the new layout, or revert automatically if nobody confirms."""
        dialog = Adw.AlertDialog(heading="Keep these display settings?",
                                 body=f"Reverting in {REVERT_SECONDS} seconds.")
        dialog.add_response("revert", "Revert")
        dialog.add_response("keep", "Keep changes")
        dialog.set_response_appearance("keep", Adw.ResponseAppearance.SUGGESTED)
        state = {"left": REVERT_SECONDS, "done": False}

        def finish(keep):
            if state["done"]:
                return
            state["done"] = True
            if not keep:
                self.write_display_files(previous)
                self.toast("Display settings reverted")
                self.nav.pop()  # the page shows the rejected layout; reopen to reload

        def tick():
            if state["done"]:
                return GLib.SOURCE_REMOVE
            state["left"] -= 1
            if state["left"] <= 0:
                dialog.close()
                finish(False)
                return GLib.SOURCE_REMOVE
            dialog.set_body(f"Reverting in {state['left']} seconds.")
            return GLib.SOURCE_CONTINUE

        dialog.connect("response", lambda _d, r: finish(r == "keep"))
        GLib.timeout_add_seconds(1, tick)
        dialog.present(self)

    # ---------- users ----------

    # ---------- theme ----------

    def open_theme(self):
        self.palette = load_palette()
        current = self.palette.get("slug")
        page = Adw.PreferencesPage()

        g = Adw.PreferencesGroup(
            title="Theme",
            description="Colors for the bar, windows, launcher, terminal, notifications, "
                        "lock and login screen, and GTK apps. Also: SUPER+SHIFT+T.")
        page.add(g)
        self.theme_checks = {}
        for slug, t in load_themes():
            row = Adw.ActionRow(use_markup=False, title=t.get("name", slug), activatable=True)
            row.add_prefix(swatches([t["bg"], t["surface"], t["accent"], t["accent2"], t["fg"]]))
            check = icon("object-select-symbolic")
            check.set_visible(slug == current)
            row.add_suffix(check)
            self.theme_checks[slug] = check
            row.connect("activated", lambda _r, s=slug: self.theme_command(["set", s]))
            g.add(row)

        g = Adw.PreferencesGroup(
            title="Accent color",
            description="Override the theme's accent. Picking a theme resets it.")
        page.add(g)
        self.accent_buttons = []
        for key, title, subtitle in (
                ("accent", "Accent", "Highlights, active workspace, borders"),
                ("accent2", "Secondary accent", "Second color of the window border gradient")):
            button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False),
                                           valign=Gtk.Align.CENTER)
            rgba = Gdk.RGBA()
            rgba.parse(self.palette.get(key, "#f2a477"))
            button.set_rgba(rgba)
            button.connect("notify::rgba", self.on_accent_chosen)
            row = Adw.ActionRow(use_markup=False, title=title, subtitle=subtitle)
            row.add_suffix(button)
            g.add(row)
            self.accent_buttons.append(button)

        row = Adw.ActionRow(use_markup=False, title="Pick from screen",
                            subtitle="Click any pixel (wallpaper, window...) to use it as the accent",
                            activatable=True)
        row.add_prefix(icon("color-select-symbolic"))
        row.connect("activated", lambda *_: self.pick_accent())
        g.add(row)
        self.reset_accent_row = Adw.ActionRow(use_markup=False, title="Reset accent",
                                              subtitle="Use the theme's own accent colors",
                                              activatable=True)
        self.reset_accent_row.add_prefix(icon("edit-undo-symbolic"))
        self.reset_accent_row.connect("activated", lambda *_: self.theme_command(["accent", "reset"]))
        self.reset_accent_row.set_sensitive(bool(self.palette.get("custom_accent")))
        g.add(self.reset_accent_row)

        self.nav.push(self.page("Theme & accent color", page))

    def theme_command(self, args):
        """Run arch-theme in the background, then refresh the page's state."""
        try:
            proc = Gio.Subprocess.new([ARCH_THEME] + args,
                                      Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as e:
            self.toast(e.message)
            return

        def done(p, res):
            try:
                _ok, _out, err = p.communicate_utf8_finish(res)
            except GLib.Error as e:
                self.toast(e.message)
                return
            if not p.get_successful():
                self.toast((err or "arch-theme failed").strip().splitlines()[-1])
            self.update_theme_page()

        proc.communicate_utf8_async(None, None, done)

    def update_theme_page(self):
        self.palette = load_palette()
        self.apply_translucency()
        for slug, check in getattr(self, "theme_checks", {}).items():
            check.set_visible(slug == self.palette.get("slug"))
        self._loading = True
        try:
            for button, key in zip(getattr(self, "accent_buttons", []), ("accent", "accent2")):
                rgba = Gdk.RGBA()
                rgba.parse(self.palette.get(key, "#f2a477"))
                button.set_rgba(rgba)
            # Going between light and dark themes switches Dark style too
            scheme = out(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"])
            self.dark.set_active("dark" in scheme)
        finally:
            self._loading = False
        if hasattr(self, "reset_accent_row"):
            self.reset_accent_row.set_sensitive(bool(self.palette.get("custom_accent")))

    def on_accent_chosen(self, _button, _pspec):
        if self._loading:
            return
        main, second = (rgba_hex(b.get_rgba()) for b in self.accent_buttons)
        if main == self.palette.get("accent") and second == self.palette.get("accent2"):
            return
        if main != self.palette.get("accent") and second == self.palette.get("accent2") \
                and not self.palette.get("custom_accent"):
            self.theme_command(["accent", main])  # secondary follows the main color
        else:
            self.theme_command(["accent", main, second])

    def pick_accent(self):
        if not shutil.which("hyprpicker"):
            self.toast("hyprpicker is not installed")
            return
        try:
            proc = Gio.Subprocess.new(["hyprpicker", "--format=hex", "--no-fancy"],
                                      Gio.SubprocessFlags.STDOUT_PIPE)
        except GLib.Error as e:
            self.toast(e.message)
            return

        def done(p, res):
            try:
                _ok, stdout, _err = p.communicate_utf8_finish(res)
            except GLib.Error:
                return
            m = re.search(r"#?[0-9a-fA-F]{6}", stdout or "")
            if m:
                self.theme_command(["accent", m.group()])

        proc.communicate_utf8_async(None, None, done)

    # ---------- mouse & touchpad ----------

    def open_input(self):
        self.input_settings = read_input_settings()
        self.input_widgets = {}
        self._input_timer = None
        page = Adw.PreferencesPage()

        g = Adw.PreferencesGroup(title="Mouse")
        page.add(g)
        self.input_scale(g, "sensitivity", "Pointer speed", "Slower or faster than default",
                         -1.0, 1.0, 0.05, 0.0)
        self.input_switch(g, "acceleration", "Mouse acceleration",
                          "Faster movement moves the pointer further. Off: 1:1, best for games")
        self.input_scale(g, "scroll_factor", "Scroll speed", None, 0.25, 3.0, 0.05, 1.0)
        self.input_switch(g, "natural_scroll", "Natural scrolling",
                          "Content follows your fingers, like on a phone")

        g = Adw.PreferencesGroup(title="Touchpad", description="Laptops and external touchpads")
        page.add(g)
        self.input_switch(g, "touchpad_tap_to_click", "Tap to click",
                          "One-finger tap: click. Two fingers: right-click")
        self.input_scale(g, "touchpad_scroll_factor", "Scroll speed", None, 0.25, 3.0, 0.05, 1.0)
        self.input_switch(g, "touchpad_natural_scroll", "Natural scrolling", None)

        g = Adw.PreferencesGroup()
        page.add(g)
        row = Adw.ActionRow(use_markup=False, title="Reset to defaults", activatable=True)
        row.add_prefix(icon("edit-undo-symbolic"))
        row.connect("activated", lambda *_: self.reset_input())
        g.add(row)

        self.nav.push(self.page("Mouse & touchpad", page))

    def input_scale(self, group, key, title, subtitle, low, high, step, default):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
        scale.set_size_request(240, -1)
        scale.set_valign(Gtk.Align.CENTER)
        scale.set_draw_value(True)
        scale.set_digits(2)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        scale.add_mark(default, Gtk.PositionType.BOTTOM, None)
        scale.set_value(self.input_settings[key])
        scale.connect("value-changed", lambda s: self.set_input(key, round(s.get_value(), 2)))
        row = Adw.ActionRow(use_markup=False, title=title)
        if subtitle:
            row.set_subtitle(subtitle)
        row.add_suffix(scale)
        group.add(row)
        self.input_widgets[key] = scale

    def input_switch(self, group, key, title, subtitle):
        row = Adw.SwitchRow(use_markup=False, title=title, active=self.input_settings[key])
        if subtitle:
            row.set_subtitle(subtitle)
        row.connect("notify::active", lambda r, _p: self.set_input(key, r.get_active()))
        group.add(row)
        self.input_widgets[key] = row

    def set_input(self, key, value):
        if self._loading or self.input_settings.get(key) == value:
            return
        self.input_settings[key] = value
        # Sliders fire many events while dragging: write once they settle.
        if self._input_timer:
            GLib.source_remove(self._input_timer)
        self._input_timer = GLib.timeout_add(300, self.apply_input)

    def apply_input(self):
        self._input_timer = None
        if self.input_settings == INPUT_DEFAULTS:
            try:
                os.remove(INPUT_FILE)
            except FileNotFoundError:
                pass
        else:
            os.makedirs(HYPR, exist_ok=True)
            tmp = INPUT_FILE + ".tmp"
            with open(tmp, "w") as f:
                f.write(render_input_lua(self.input_settings))
            os.replace(tmp, INPUT_FILE)
        spawn(["hyprctl", "reload"])
        return False

    def reset_input(self):
        self._loading = True
        try:
            self.input_settings = dict(INPUT_DEFAULTS)
            for key, widget in self.input_widgets.items():
                if isinstance(widget, Gtk.Scale):
                    widget.set_value(INPUT_DEFAULTS[key])
                else:
                    widget.set_active(INPUT_DEFAULTS[key])
        finally:
            self._loading = False
        self.apply_input()
        self.toast("Mouse and touchpad reset to defaults")

    # ---------- keyboard shortcuts ----------

    def open_shortcuts(self):
        self.shortcut_page = Adw.NavigationPage(title="Keyboard shortcuts",
                                                child=self.build_shortcuts())
        self.nav.push(self.shortcut_page)

    def refresh_shortcuts(self):
        if getattr(self, "shortcut_page", None) and self.nav.get_visible_page() is self.shortcut_page:
            self.shortcut_page.set_child(self.build_shortcuts(reload=False))

    def build_shortcuts(self, reload=True):
        if reload:
            self.keybinds = load_keybinds()
            self.overrides = read_keybind_overrides()
        view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        view.add_top_bar(header)

        if not self.keybinds:
            view.set_content(Adw.StatusPage(
                icon_name="input-keyboard-symbolic", title="Shortcuts not loaded yet",
                description="Hyprland lists the shortcuts when it loads its config. "
                            "Log in to the desktop (or run hyprctl reload), then open this page again."))
            return view

        if self.overrides:
            reset = Gtk.Button(label="Reset all")
            reset.add_css_class("flat")
            reset.connect("clicked", lambda *_: self.confirm_reset_shortcuts())
            header.pack_end(reset)

        page = Adw.PreferencesPage()
        intro = Adw.PreferencesGroup(
            description="Click a shortcut to change it. Changes apply right away; "
                        "SUPER + I shows the cheat sheet.")
        page.add(intro)

        groups = {}
        for entry in self.keybinds:
            g = groups.get(entry["group"])
            if g is None:
                g = groups[entry["group"]] = Adw.PreferencesGroup(title=entry["group"])
                page.add(g)
            g.add(self.shortcut_row(entry))

        g = Adw.PreferencesGroup()
        page.add(g)
        row = Adw.ActionRow(use_markup=False, title="Edit the config file",
                            subtitle="Add new shortcuts or change what they do (conf/binds.lua)",
                            activatable=True)
        row.add_prefix(icon("text-editor-symbolic"))
        row.add_suffix(icon("go-next-symbolic"))
        row.connect("activated", lambda *_: self.run(["mousepad", os.path.join(HYPR, "conf/binds.lua")]))
        g.add(row)

        view.set_content(page)
        return view

    def shortcut_row(self, entry):
        row = Adw.ActionRow(use_markup=False, title=entry["desc"], activatable=True)
        if entry.get("family"):
            row.set_subtitle(f"Change the modifier keys; the {entry['family'].lower()} stay the same")
        if entry["keys"] != entry["default"]:
            undo = Gtk.Button(icon_name="edit-undo-symbolic", valign=Gtk.Align.CENTER,
                              tooltip_text=f"Back to default: {shortcut_text(entry, entry['default'])}")
            undo.add_css_class("flat")
            undo.connect("clicked", lambda *_: self.set_shortcut(entry, entry["default"]))
            row.add_suffix(undo)
        label = Gtk.Label(label=shortcut_text(entry), valign=Gtk.Align.CENTER)
        label.add_css_class("keycap")
        if not entry["keys"]:
            label.add_css_class("off")
        row.add_suffix(label)
        row.connect("activated", lambda *_: self.capture_shortcut(entry))
        return row

    def capture_shortcut(self, entry):
        family = bool(entry.get("family"))
        body = ("Hold the new modifier keys (SUPER, CTRL, ALT, SHIFT) and press any key."
                if family else
                "Press the new key combination, e.g. SUPER + T. Esc cancels.")
        dialog = Adw.AlertDialog(heading=entry["desc"], body=body)
        shown = Gtk.Label(label=shortcut_text(entry))
        shown.add_css_class("keycap")
        shown.add_css_class("title-2")
        dialog.set_extra_child(shown)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("off", "Turn off")
        dialog.add_response("set", "Set")
        dialog.set_response_appearance("set", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_response_appearance("off", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_response_enabled("set", False)
        dialog.set_default_response("set")
        dialog.set_close_response("cancel")
        captured = {"keys": None}

        def on_key(_ctrl, keyval, keycode, state):
            name = base_key_name(keycode, keyval)
            if name in MODIFIER_KEYS:
                return False
            mods = [m for m, mask in MODIFIERS if state & mask]
            if family:
                if not mods:
                    return False  # Esc, Enter, Tab keep working
                keys = " + ".join(mods)
            else:
                if not mods and not plain_key_allowed(name):
                    return False
                keys = " + ".join(mods + [name])
            captured["keys"] = keys
            shown.set_label(shortcut_text(entry, keys))
            dialog.set_response_enabled("set", True)
            return True

        ctrl = Gtk.EventControllerKey()
        ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        ctrl.connect("key-pressed", on_key)
        dialog.add_controller(ctrl)

        def on_response(_d, response):
            hypr_submap("reset")
            if response == "set" and captured["keys"]:
                self.set_shortcut(entry, captured["keys"])
            elif response == "off":
                self.set_shortcut(entry, "")

        dialog.connect("response", on_response)
        hypr_submap("keycapture")
        dialog.present(self)

    def set_shortcut(self, entry, keys):
        if keys == entry["keys"]:
            return
        clash = None
        mine = expand_combos(entry, keys)
        for other in self.keybinds:
            if other is not entry and mine & expand_combos(other, other["keys"]):
                clash = other
                break
        if clash is None:
            self.save_shortcuts({entry["id"]: keys})
            return
        dialog = Adw.AlertDialog(
            heading="Shortcut already in use",
            body=f"{shortcut_text(entry, keys)} is used by “{clash['desc']}”. "
                 f"Use it for “{entry['desc']}” and turn “{clash['desc']}” off?")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("replace", "Replace")
        dialog.set_response_appearance("replace", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", lambda _d, r: r == "replace" and self.save_shortcuts(
            {entry["id"]: keys, clash["id"]: ""}))
        dialog.present(self)

    def save_shortcuts(self, changes):
        by_id = {e["id"]: e for e in self.keybinds}
        for key_id, keys in changes.items():
            if keys == by_id[key_id]["default"]:
                self.overrides.pop(key_id, None)
            else:
                self.overrides[key_id] = keys
            by_id[key_id]["keys"] = keys
        self.write_shortcuts()

    def write_shortcuts(self):
        if self.overrides:
            os.makedirs(HYPR, exist_ok=True)
            tmp = KEYBINDS_FILE + ".tmp"
            with open(tmp, "w") as f:
                f.write(render_keybinds_lua(self.overrides))
            os.replace(tmp, KEYBINDS_FILE)
        else:
            try:
                os.remove(KEYBINDS_FILE)
            except FileNotFoundError:
                pass
        spawn(["hyprctl", "reload"])
        self.refresh_shortcuts()

    def confirm_reset_shortcuts(self):
        dialog = Adw.AlertDialog(heading="Reset all shortcuts?",
                                 body="Every shortcut goes back to its default.")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("reset", "Reset all")
        dialog.set_response_appearance("reset", Adw.ResponseAppearance.DESTRUCTIVE)

        def on_response(_d, response):
            if response == "reset":
                self.overrides = {}
                for e in self.keybinds:
                    e["keys"] = e["default"]
                self.write_shortcuts()
                self.toast("Shortcuts reset to defaults")

        dialog.connect("response", on_response)
        dialog.present(self)

    def open_users(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup(title="Users")
        add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text="Add user",
                         valign=Gtk.Align.CENTER)
        add.add_css_class("flat")
        add.connect("clicked", lambda *_: self.add_user_dialog())
        g.set_header_suffix(add)
        page.add(g)

        me = pwd.getpwuid(os.getuid()).pw_name
        try:
            admins = set(grp.getgrnam("wheel").gr_mem)
        except KeyError:
            admins = set()

        for u in sorted(pwd.getpwall(), key=lambda u: u.pw_uid):
            if not 1000 <= u.pw_uid < 60000 or u.pw_shell.endswith(("nologin", "false")):
                continue
            name = u.pw_name
            row = Adw.ActionRow(use_markup=False,
                title=name + ("  (you)" if name == me else ""),
                subtitle="Administrator" if name in admins else "Standard user")
            row.add_prefix(icon("avatar-default-symbolic"))

            pw_cmd = ["passwd"] if name == me else ["sudo", "passwd", name]
            pw = Gtk.Button(label="Change password", valign=Gtk.Align.CENTER)
            pw.connect("clicked", lambda _b, c=pw_cmd: self.run(["kitty", "-e", *c], password=True))
            row.add_suffix(pw)

            if name != me:
                rm = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text="Delete user",
                                valign=Gtk.Align.CENTER)
                rm.add_css_class("flat")
                rm.connect("clicked", lambda _b, n=name: self.delete_user_dialog(n))
                row.add_suffix(rm)
            g.add(row)

        self.nav.push(self.page("Users", page))

    def reopen_users(self):
        self.nav.pop()
        self.open_users()

    def add_user_dialog(self):
        dialog = Adw.AlertDialog(heading="Add user",
                                 body="You'll set the password in a terminal next.")
        box = Adw.PreferencesGroup()
        entry = Adw.EntryRow(use_markup=False, title="Username")
        admin = Adw.SwitchRow(use_markup=False, title="Administrator", subtitle="Can use sudo")
        box.add(entry)
        box.add(admin)
        dialog.set_extra_child(box)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("add", "Add")
        dialog.set_response_appearance("add", Adw.ResponseAppearance.SUGGESTED)

        def on_response(_d, response):
            if response != "add":
                return
            name = entry.get_text().strip()
            if not USERNAME_RE.match(name):
                self.toast("Use lowercase letters, digits, - or _ (max 32)")
                return
            shell = shutil.which("zsh") or "/bin/bash"
            argv = ["pkexec", "useradd", "-m", "-s", shell]
            if admin.get_active():
                argv += ["-G", "wheel"]
            argv.append(name)

            def ok():
                self.toast(f"User {name} created")
                self.run(["kitty", "-e", "sudo", "passwd", name], password=True)
                self.reopen_users()

            self.privileged(argv, ok)

        dialog.connect("response", on_response)
        dialog.present(self)

    def delete_user_dialog(self, name):
        dialog = Adw.AlertDialog(
            heading=f"Delete {name}?",
            body="Their home folder and all their files will be permanently deleted.")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)

        def on_response(_d, response):
            if response == "delete":
                self.privileged(["pkexec", "userdel", "-r", name],
                                lambda: (self.toast(f"User {name} deleted"), self.reopen_users()))

        dialog.connect("response", on_response)
        dialog.present(self)

    # ---------- AI CLIs ----------

    def open_clis(self):
        self.cli_bin = Adw.Bin()
        self.cli_state = None
        self.cli_page = self.page("CLIs", self.cli_bin)
        self.nav.push(self.cli_page)
        self.refresh_clis()

    def refresh_clis(self):
        """Redraw the page if what's installed changed."""
        if self.cli_bin is None:
            return
        installed = ai_clis.installed_packages()
        state = {name: ai_clis.installed_as(cli, installed) for name, cli in ai_clis.CLIS.items()}
        if state == self.cli_state:
            return
        self.cli_state = state
        self.cli_status = {}  # name: its version label and Update button
        page = Adw.PreferencesPage()
        page.add(Adw.PreferencesGroup(
            description="AI agents that run in the terminal, installed with their makers' own installers. "
                        "The buttons open a terminal that shows the progress. "
                        "Some update themselves; system updates also update the installed ones "
                        "and never add others."))
        for title, here in (("Installed", True), ("Available", False)):
            names = [n for n in ai_clis.CLIS if bool(state[n]) == here]
            if not names:
                continue
            g = Adw.PreferencesGroup(title=title)
            page.add(g)
            for name in names:
                cli = ai_clis.CLIS[name]
                row = Adw.ActionRow(use_markup=False, title=cli["title"],
                                    subtitle=f"{cli['about']} · {cli['command']}")
                row.add_prefix(icon("utilities-terminal-symbolic"))
                button = Gtk.Button(label="Remove" if here else "Install", valign=Gtk.Align.CENTER)
                if here:
                    update = Gtk.Button(label="Update", valign=Gtk.Align.CENTER)
                    update.connect("clicked", lambda _b, n=name: self.run_cli_tool("update", n))
                    status = Gtk.Label(css_classes=["dim-label", "caption"])
                    row.add_suffix(status)
                    row.add_suffix(update)
                    self.cli_status[name] = (status, update)
                    button.connect("clicked", lambda _b, n=name: self.remove_cli_dialog(n))
                else:
                    button.connect("clicked", lambda _b, n=name: self.run_cli_tool("install", n))
                row.add_suffix(button)
                g.add(row)
        self.cli_bin.set_child(page)
        for name in self.cli_status:
            self.check_cli(name)

    def check_cli(self, name):
        """Show whether it's up to date. Asks its maker's site, so only while
        the CLIs page is open."""
        if name not in self.cli_status or self.nav.get_visible_page() is not self.cli_page:
            return
        status, update = self.cli_status[name]
        status.set_label("Checking…")

        def show(result):
            status.set_label(ai_clis.check_text(*result))
            for widget, css, on in ((status, "success", result[2] is True), (status, "accent", result[2] is False),
                                    (status, "dim-label", result[2] is None),
                                    (update, "suggested-action", result[2] is False)):
                (widget.add_css_class if on else widget.remove_css_class)(css)

        threading.Thread(target=lambda: GLib.idle_add(show, ai_clis.check(ai_clis.CLIS[name])), daemon=True).start()

    def run_cli_tool(self, action, name, *options):
        """Install, update or remove in a terminal; the page is redrawn when it closes
        (or when you come back to this window)."""
        english_layout()
        try:
            proc = Gio.Subprocess.new(["kitty", "-e", os.path.join(REPO, "settings", "ai_clis.py"),
                                       "--window", action, name, *options], Gio.SubprocessFlags.NONE)
        except GLib.Error as e:
            self.toast(e.message)
            return
        self.cli_bin.set_sensitive(False)  # one at a time: they may use pacman

        def done(p, res):
            p.wait_finish(res)
            self.cli_bin.set_sensitive(True)
            self.refresh_clis()
            if action == "update":
                self.check_cli(name)
            if action != "update" and bool(self.cli_state[name]) == (action == "install"):
                self.toast(f"{ai_clis.CLIS[name]['title']} "
                           + ("installed" if action == "install" else "removed"))

        proc.wait_async(None, done)

    def remove_cli_dialog(self, name):
        cli = ai_clis.CLIS[name]
        paths = ai_clis.data_paths(cli, ai_clis.installed_packages())
        home = os.path.expanduser("~")
        body = ("Its settings, login, chat history and downloads are permanently deleted, "
                "and sessions that are open now are closed.")
        if paths:
            body += "\n\n" + "\n".join(p.replace(home, "~", 1) if p.startswith(home) else p for p in paths)
        if cli.get("note"):
            body += "\n\n" + cli["note"]
        dialog = Adw.AlertDialog(heading=f"Remove {cli['title']}?", body=body)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("remove", "Remove completely")
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", lambda _d, r: self.run_cli_tool("remove", name, "--yes")
                       if r == "remove" else None)
        dialog.present(self)

    # ---------- system snapshots ----------

    def open_snapshots(self):
        self.snap_bin = Adw.Bin()
        self.snap_bin.set_child(Adw.Spinner())
        self.nav.push(self.page("System snapshots", self.snap_bin))
        self.load_snapshots()

    def snapshot_command(self, args, on_ok, on_fail):
        """Run the root helper; on_ok gets its output, on_fail a message to show
        ("" when the password prompt was cancelled)."""
        if args[0] != "list":
            english_layout()
        try:
            proc = Gio.Subprocess.new(["pkexec", SNAPSHOT_TOOL, *args],
                                      Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as e:
            on_fail(e.message)
            return

        def done(p, res):
            try:
                _, stdout, stderr = p.communicate_utf8_finish(res)
            except GLib.Error as e:
                on_fail(e.message)
                return
            if p.get_successful():
                on_ok(stdout)
            elif p.get_if_exited() and p.get_exit_status() == 126:  # prompt dismissed
                on_fail("")
            else:
                on_fail(stderr.strip() or "That didn't work")

        proc.communicate_utf8_async(None, None, done)

    def load_snapshots(self):
        if not os.path.exists(SNAPSHOT_TOOL):
            self.show_snapshot_problem("Run ./install.sh settings-app in the Arch-SnrS folder first.")
            return

        def ok(stdout):
            state = json.loads(stdout)
            if state["supported"]:
                self.show_snapshots(state)
            else:
                self.show_snapshot_problem(state["reason"])

        self.snapshot_command(["list"], ok,
                              lambda msg: self.show_snapshot_problem(msg or "Couldn't read the snapshots."))

    def show_snapshot_problem(self, text):
        self.snap_bin.set_child(Adw.StatusPage(icon_name="document-revert-symbolic",
                                               title="Snapshots aren't available",
                                               description=GLib.markup_escape_text(text)))

    def show_snapshots(self, state):
        page = Adw.PreferencesPage()
        about = ("A snapshot saves programs, drivers and system settings. "
                 "Your home folder and other drives aren't part of it. "
                 "Nothing is saved automatically.")
        if state["home_included"]:
            about = ("A snapshot saves the whole system. On this PC that includes your home folder, "
                     "because /home isn't a subvolume of its own. Nothing is saved automatically.")
        g = Adw.PreferencesGroup(description=about)
        page.add(g)
        create = Adw.ActionRow(use_markup=False, title="Create snapshot", activatable=True,
                               subtitle=f"{state['free'] / 1000 ** 3:.0f} GB free on the system drive")
        create.add_prefix(icon("list-add-symbolic"))
        create.connect("activated", lambda *_: self.create_snapshot_dialog())
        g.add(create)

        g = Adw.PreferencesGroup(title="Snapshots")
        page.add(g)
        if not state["snapshots"]:
            g.add(Adw.ActionRow(use_markup=False, title="No snapshots yet",
                                subtitle="Create one before a big update or a risky change"))
        for snap in state["snapshots"]:
            when = time.strftime("%-d %b %Y, %H:%M", time.localtime(snap["created"]))
            row = Adw.ActionRow(use_markup=False, title=snap["name"],
                                subtitle=" · ".join([when, *(f"Linux {k}" for k in snap["kernels"])]))
            row.add_prefix(icon("document-revert-symbolic"))
            back = Gtk.Button(label="Roll back", valign=Gtk.Align.CENTER)
            back.connect("clicked", lambda _b, s=snap: self.rollback_dialog(s, state["home_included"]))
            row.add_suffix(back)
            rm = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text="Delete snapshot",
                            valign=Gtk.Align.CENTER)
            rm.add_css_class("flat")
            rm.connect("clicked", lambda _b, s=snap: self.delete_snapshot_dialog(s))
            row.add_suffix(rm)
            g.add(row)
        self.snap_bin.set_child(page)
        self.snap_bin.set_sensitive(True)

    def change_snapshots(self, args, message):
        """Create, delete or roll back; the page waits meanwhile."""
        self.snap_bin.set_sensitive(False)

        def ok(_stdout):
            self.toast(message)
            self.load_snapshots()

        def fail(text):
            self.snap_bin.set_sensitive(True)
            if text:
                dialog = Adw.AlertDialog(heading="That didn't work", body=text)
                dialog.add_response("ok", "OK")
                dialog.present(self)
            self.load_snapshots()

        self.snapshot_command(args, ok, fail)

    def create_snapshot_dialog(self):
        dialog = Adw.AlertDialog(heading="Create snapshot",
                                 body="Give it a name you'll recognize later.")
        box = Adw.PreferencesGroup()
        entry = Adw.EntryRow(use_markup=False, title="Name", activates_default=True,
                             text=time.strftime("Snapshot %-d %b, %H:%M"))
        box.add(entry)
        dialog.set_extra_child(box)
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("create", "Create")
        dialog.set_response_appearance("create", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("create")
        dialog.connect("response", lambda _d, r: self.change_snapshots(
            ["create", entry.get_text()], "Snapshot created") if r == "create" else None)
        dialog.present(self)

    def delete_snapshot_dialog(self, snap):
        dialog = Adw.AlertDialog(heading="Delete snapshot?",
                                 body=f"You won't be able to go back to “{snap['name']}”. "
                                      "The system you're using now isn't changed.")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", lambda _d, r: self.change_snapshots(
            ["delete", snap["id"]], "Snapshot deleted") if r == "delete" else None)
        dialog.present(self)

    def rollback_dialog(self, snap, home_included):
        home = ("Your home folder goes back too: files made or changed since then won't be in it."
                if home_included else "Your home folder and other drives stay as they are.")
        dialog = Adw.AlertDialog(
            heading="Roll back and restart?",
            body=f"The system goes back to “{snap['name']}”: programs, system settings, users, saved "
                 f"Wi-Fi networks, and Docker images and volumes. {home}\n\n"
                 "The PC restarts right away, so save your work first. The system you have now stays "
                 "in the list, so you can return to it or delete it.")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("rollback", "Roll back and restart")
        dialog.set_response_appearance("rollback", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.connect("response", lambda _d, r: self.change_snapshots(
            ["rollback", snap["id"]], "Restarting…") if r == "rollback" else None)
        dialog.present(self)

    # ---------- about ----------

    def open_about(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup()
        page.add(g)
        for title, value in self.system_info():
            row = Adw.ActionRow(use_markup=False, title=title, subtitle=value, subtitle_selectable=True)
            row.add_css_class("property")
            g.add(row)
        self.nav.push(self.page("About this PC", page))

    @staticmethod
    def system_info():
        def read(path):
            try:
                with open(path) as f:
                    return f.read()
            except OSError:
                return ""

        os_name = re.search(r'^PRETTY_NAME="?([^"\n]+)', read("/etc/os-release"), re.M)
        cpu = re.search(r"^model name\s*:\s*(.+)$", read("/proc/cpuinfo"), re.M)
        mem = re.search(r"^MemTotal:\s*(\d+)", read("/proc/meminfo"), re.M)
        hypr = re.search(r"v?(\d+\.\d+\.\d+)", out(["hyprctl", "version"]))
        up = int(float((read("/proc/uptime").split() or ["0"])[0]))

        info = [
            ("Device name", socket.gethostname()),
            ("Operating system", os_name.group(1) if os_name else "Linux"),
            ("Kernel", os.uname().release),
            ("Processor", cpu.group(1) if cpu else "Unknown"),
        ]
        for line in out(["lspci"]).splitlines():
            if re.search(r"VGA|3D|Display", line):
                gpu = line.split(": ", 1)[-1]
                info.append(("Graphics", re.sub(r"\s*\(rev \w+\)$", "", gpu)))
        if mem:
            info.append(("Memory", f"{int(mem.group(1)) / 1024 ** 2:.1f} GiB"))
        info.append(("Hyprland", hypr.group(1) if hypr else "Unknown"))
        info.append(("Uptime", f"{up // 3600} h {up % 3600 // 60} min"))
        return info


class CheatSheetWindow(Gtk.ApplicationWindow):
    """SUPER + I: every shortcut at a glance. Esc, SUPER + I again or clicking elsewhere closes it."""

    COLUMNS = [["Apps"], ["Windows", "Screenshots"], ["Workspaces"]]

    def __init__(self, app):
        super().__init__(application=app, title="Keyboard shortcuts", decorated=False,
                         resizable=False)
        css = Gtk.CssProvider()
        css.load_from_string(translucent_css(load_palette()))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.add_css_class("translucent")

        entries = load_keybinds()
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                        margin_top=22, margin_bottom=22, margin_start=26, margin_end=26)
        title = Gtk.Label(label="Keyboard shortcuts", xalign=0)
        title.add_css_class("title-2")
        outer.append(title)

        if not entries:
            outer.append(Gtk.Label(label="Shortcuts appear after Hyprland loads its config.", xalign=0))
        columns = Gtk.Box(spacing=36)
        outer.append(columns)
        for groups in self.COLUMNS:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
            for group in groups:
                items = [e for e in entries if e["group"] == group and e["keys"]]
                if items:
                    col.append(self.group_box(group, items))
            columns.append(col)

        hint = Gtk.Label(label="Esc to close  ·  Change them in Settings › Keyboard shortcuts", xalign=0)
        hint.add_css_class("dim-label")
        hint.add_css_class("caption")
        outer.append(hint)
        self.set_child(outer)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda _c, kv, _kc, _s: kv == Gdk.KEY_Escape and self.close())
        self.add_controller(keys)
        # Close when another window gets focus (after it has been focused once).
        self._was_active = False
        self.connect("notify::is-active", self.on_active)

    def on_active(self, *_):
        if self.is_active():
            self._was_active = True
        elif self._was_active:
            self.close()

    @staticmethod
    def group_box(name, items):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        heading = Gtk.Label(label=name, xalign=0)
        heading.add_css_class("cheatsheet-group")
        box.append(heading)
        grid = Gtk.Grid(column_spacing=14, row_spacing=6)
        for i, e in enumerate(items):
            keys = Gtk.Label(label=shortcut_text(e), xalign=0, halign=Gtk.Align.START)
            keys.add_css_class("keycap")
            grid.attach(keys, 0, i, 1, 1)
            grid.attach(Gtk.Label(label=e["desc"], xalign=0), 1, i, 1, 1)
        box.append(grid)
        return box


class CheatSheetApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=CHEATSHEET_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        # Launched again while open (SUPER + I twice): close it.
        windows = self.get_windows()
        if windows:
            windows[0].close()
            return
        CheatSheetWindow(self).present()


class SettingsApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        win = self.props.active_window or SettingsWindow(self)
        win.present()


if __name__ == "__main__":
    if "--cheatsheet" in sys.argv[1:]:
        sys.exit(CheatSheetApp().run(sys.argv[:1]))
    sys.exit(SettingsApp().run(sys.argv))
