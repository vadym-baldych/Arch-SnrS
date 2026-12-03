#!/usr/bin/env bash
# Color themes (themes/), GTK/icon settings, Papirus folder color, login screen,
# btop. Your chosen theme and custom accent are kept on updates.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

# arch-theme renders themes/templates/* with the chosen palette into ~/.config.
sudo ln -sfn "$ROOT/themes/arch-theme" /usr/local/bin/arch-theme

# Older installs linked these folders from the repo; they are generated now.
for app in mako cava starship btop; do
  dir="$CONFIG/$app"
  if [[ -L "$dir" ]]; then
    target="$(readlink "$dir")"
    rm -f -- "$dir"
    mkdir -p "$dir"
    # keep btop's own settings file
    [[ -f "$target/btop.conf" ]] && cp -- "$target/btop.conf" "$dir/btop.conf"
  fi
done
rm -rf -- "$ROOT/dotfiles/config/btop"

GTK_ACCENT="$("$ROOT/themes/arch-theme" palette | python3 -c 'import json,sys; print(json.load(sys.stdin)["gtk_accent"])')"
GSETTINGS='
  gsettings set org.gnome.desktop.interface icon-theme "Papirus-Dark"
  gsettings set org.gnome.desktop.interface accent-color "'"$GTK_ACCENT"'" 2>/dev/null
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
# Login screen colors follow the desktop theme: arch-theme writes this file.
sudo touch "$SDDM_THEME/theme.conf.user"
sudo chown "$USER:$(id -gn)" "$SDDM_THEME/theme.conf.user"

log "Applying color theme"
"$ROOT/themes/arch-theme" apply --no-reload || warn "arch-theme apply failed"

# Papirus folder color to match the theme
if command -v papirus-folders >/dev/null; then
  sudo papirus-folders -C "$("$ROOT/themes/arch-theme" folder-color)" --theme Papirus-Dark \
    || warn "papirus-folders failed"
fi

# btop: use the generated theme (btop then manages this file itself)
BTOP_CONF="$CONFIG/btop/btop.conf"
if [[ ! -f "$BTOP_CONF" ]]; then
  mkdir -p "$(dirname "$BTOP_CONF")"
  printf 'color_theme = "current"\ntheme_background = False\nrounded_corners = True\n' >"$BTOP_CONF"
else
  sed -i 's/^color_theme = .*ember.*/color_theme = "current"/' "$BTOP_CONF"
fi
