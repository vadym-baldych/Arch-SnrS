#!/usr/bin/env bash
# Ember theme for apps that are configured outside dotfiles/config:
# GTK3/GTK4 colors, GTK/icon theme settings, Papirus folder color, btop.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

log "Applying Ember theme to GTK apps"
link "$ROOT/dotfiles/theme/gtk3.css" "$CONFIG/gtk-3.0/gtk.css"
link "$ROOT/dotfiles/theme/gtk4.css" "$CONFIG/gtk-4.0/gtk.css"

GSETTINGS='
  gsettings set org.gnome.desktop.interface icon-theme "Papirus-Dark"
  gsettings set org.gnome.desktop.interface accent-color "orange" 2>/dev/null
  gsettings set org.gnome.desktop.interface font-name "Noto Sans 11"
  gsettings set org.gnome.desktop.interface monospace-font-name "JetBrainsMono Nerd Font 11"
  gsettings set org.gnome.desktop.interface cursor-size 24
'
# Dark/light is your choice (Settings > Dark style): set it on first install only.
if ! is_update; then
  GSETTINGS+='
  gsettings set org.gnome.desktop.interface color-scheme "prefer-dark"
  gsettings set org.gnome.desktop.interface gtk-theme "adw-gtk3-dark"
'
fi
# gsettings needs a session bus: use the desktop's when running inside it,
# otherwise (first install from a TTY) start a temporary one.
if [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
  sh -c "$GSETTINGS"
else
  dbus-run-session -- sh -c "$GSETTINGS"
fi || warn "Could not apply gsettings; run ./install.sh theme from inside Hyprland"

# Warm orange folders in the Papirus icon theme
if command -v papirus-folders >/dev/null; then
  sudo papirus-folders -C deeporange --theme Papirus-Dark || warn "papirus-folders failed"
fi

# Login screen (SDDM): desktop wallpaper behind a frosted-glass panel.
log "Installing Ember login screen"
SDDM_THEME=/usr/share/sddm/themes/ember
sudo install -d "$SDDM_THEME"
sudo install -m644 "$ROOT"/sddm/ember/{Main.qml,metadata.desktop,theme.conf} "$SDDM_THEME/"
sudo install -Dm644 "$ROOT/sddm/10-ember.conf" /etc/sddm.conf.d/10-ember.conf
# The wallpaper copy lives in a folder you own, so syncing needs no password.
sudo install -d -o "$USER" -g "$(id -gn)" -m755 "$SDDM_THEME/wallpaper"
sudo install -m755 "$ROOT/sddm/ember-login-wallpaper" /usr/local/bin/ember-login-wallpaper

# Re-sync whenever the wallpaper changes (waypaper rewrites its config.ini).
USER_UNITS="$CONFIG/systemd/user"
mkdir -p "$USER_UNITS/default.target.wants"
install -m644 "$ROOT"/sddm/ember-login-wallpaper.{path,service} "$USER_UNITS/"
ln -sfn ../ember-login-wallpaper.path "$USER_UNITS/default.target.wants/ember-login-wallpaper.path"
systemctl --user daemon-reload 2>/dev/null && systemctl --user restart ember-login-wallpaper.path 2>/dev/null || true
ember-login-wallpaper || warn "Login wallpaper not synced yet; it will be when you pick one"

# btop: pick the Ember theme (btop then manages this file itself)
BTOP_CONF="$CONFIG/btop/btop.conf"
if [[ ! -f "$BTOP_CONF" ]]; then
  mkdir -p "$(dirname "$BTOP_CONF")"
  printf 'color_theme = "ember"\ntheme_background = False\nrounded_corners = True\n' >"$BTOP_CONF"
fi
