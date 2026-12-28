#!/usr/bin/env bash
# Settings app (settings/hypr-settings.py): a System Preferences-style hub.
# Its packages (python-gobject, libadwaita, hyprsunset, awww, waypaper)
# come from packages/hyprland.txt and packages/aur.txt.

log "Installing Settings app"
chmod +x "$ROOT/settings/hypr-settings.py"
sudo ln -sfn "$ROOT/settings/hypr-settings.py" /usr/local/bin/hypr-settings
sudo install -Dm644 "$ROOT/settings/hypr-settings.desktop" \
  /usr/local/share/applications/hypr-settings.desktop

# System snapshots (Settings > System snapshots): a root helper, and the polkit
# rules that let Settings run it (listing without a password, changes with one).
if [[ "$(findmnt -n -o FSTYPE /)" == btrfs ]]; then
  pacman_install btrfs-progs
fi
sudo install -m755 "$ROOT/snapshots/arch-snrs-snapshot" /usr/local/bin/arch-snrs-snapshot
sudo install -Dm644 "$ROOT/snapshots/dev.archsnrs.snapshot.policy" \
  /usr/share/polkit-1/actions/dev.archsnrs.snapshot.policy

# Waybar includes this file; Settings > Displays writes the bar's output to it.
WAYBAR_OUTPUT="${XDG_CONFIG_HOME:-$HOME/.config}/waybar/output.jsonc"
[[ -f "$WAYBAR_OUTPUT" ]] || echo '{}' >"$WAYBAR_OUTPUT"

# Wallpaper picker: awww backend (a quick fade between wallpapers),
# wallpapers folder. Created once, then waypaper keeps its own state (last
# wallpaper) in this file.
WAYPAPER_CONF="${XDG_CONFIG_HOME:-$HOME/.config}/waypaper/config.ini"
if [[ ! -f "$WAYPAPER_CONF" ]]; then
  mkdir -p "$(dirname "$WAYPAPER_CONF")"
  cat >"$WAYPAPER_CONF" <<EOF
[Settings]
folder = $HOME/Pictures/Wallpapers
backend = awww
fill = fill
monitors = All
swww_transition_type = fade
swww_transition_duration = 0.8
swww_transition_fps = 120
EOF
fi
