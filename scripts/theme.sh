#!/usr/bin/env bash
# Color themes (themes/), GTK/icon settings, Papirus folder color, login screen,
# btop. Your chosen theme and custom accent are kept on updates.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

# arch-theme renders themes/templates/* with the chosen palette into ~/.config.
sudo ln -sfn "$ROOT/themes/arch-theme" /usr/local/bin/arch-theme

# (Older installs linked mako, cava, starship and btop from the repo: the
# dotfiles step, which runs first, replaces those links with real folders.)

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

# Apps run as root (GParted) don't see your gsettings, so they'd open in the
# light default theme. Give root the same GTK theme and icons, and link your
# generated gtk.css so they follow theme changes too.
GTK_THEME_NAME=adw-gtk3-dark
if [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
  t="$(gsettings get org.gnome.desktop.interface gtk-theme 2>/dev/null | tr -d "'")"
  [[ -n "$t" ]] && GTK_THEME_NAME="$t"
fi
sudo install -d /root/.config/gtk-3.0
printf '[Settings]\ngtk-theme-name=%s\ngtk-application-prefer-dark-theme=%s\ngtk-icon-theme-name=Papirus-Dark\ngtk-font-name=Noto Sans 11\n' \
  "$GTK_THEME_NAME" "$([[ "$GTK_THEME_NAME" == *dark* ]] && echo 1 || echo 0)" \
  | sudo tee /root/.config/gtk-3.0/settings.ini >/dev/null
sudo ln -sfn "$HOME/.config/gtk-3.0/gtk.css" /root/.config/gtk-3.0/gtk.css

# Qt apps (OBS...) get their icon theme from qt5ct/qt6ct: use Papirus-Dark
# there too, so they find the same icons (OBS's tray icon is then one that
# arch-theme recolors). Only this one setting is changed.
for qt in qt5ct qt6ct; do
  python3 - "$CONFIG/$qt/$qt.conf" <<'PY'
import os, sys
path = sys.argv[1]
lines = open(path).read().splitlines() if os.path.exists(path) else []
if "[Appearance]" not in lines:
    lines = ["[Appearance]"] + ([""] if lines else []) + lines
start = lines.index("[Appearance]") + 1
end = next((i for i in range(start, len(lines)) if lines[i].startswith("[")), len(lines))
keys = [i for i in range(start, end) if lines[i].startswith("icon_theme=")]
if keys:
    lines[keys[0]] = "icon_theme=Papirus-Dark"
else:
    lines.insert(start, "icon_theme=Papirus-Dark")
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w") as f:
    f.write("\n".join(lines) + "\n")
PY
done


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
# Thunderbird colors: arch-theme writes a matching theme add-on into a folder
# you own; a root path unit then points Thunderbird's policy file at it
# (arch-snrs-thunderbird-sync sets only that one entry). The policy file stays
# root's: if it were yours, any program running as you could change
# Thunderbird's system-wide settings.
TB_THEME_DIR="$HOME/.local/state/arch-snrs/thunderbird"
if [[ -d /usr/lib/thunderbird ]]; then
  log "Thunderbird theme"
  mkdir -p "$TB_THEME_DIR"
  sudo install -d /etc/thunderbird/policies
  # Earlier versions made the policy file yours: give it back to root (kept
  # for PCs that skipped updates).
  TB_POLICIES=/etc/thunderbird/policies/policies.json
  if sudo test -e "$TB_POLICIES"; then
    sudo chown root:root "$TB_POLICIES" && sudo chmod 644 "$TB_POLICIES"
  fi
  sudo install -m755 "$ROOT/themes/thunderbird/arch-snrs-thunderbird-sync" /usr/local/bin/arch-snrs-thunderbird-sync
  sudo_write_if_changed /etc/systemd/system/arch-snrs-thunderbird-theme.service \
    $'[Unit]\nDescription=Point Thunderbird at the Arch-SnrS color theme\n\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/arch-snrs-thunderbird-sync '"$TB_THEME_DIR" || true
  sudo_write_if_changed /etc/systemd/system/arch-snrs-thunderbird-theme.path \
    $'[Unit]\nDescription=Watch the Arch-SnrS Thunderbird theme\n\n[Path]\nPathChanged='"$TB_THEME_DIR"$'\n\n[Install]\nWantedBy=multi-user.target' || true
  sudo systemctl daemon-reload
  sudo systemctl enable --now arch-snrs-thunderbird-theme.path
fi

# GRUB boot menu in the desktop's theme colors (only if GRUB is the bootloader).
# arch-theme renders it into a folder you own; a root path unit copies it into
# /boot whenever it changes, so switching themes needs no password.
# /boot is often the EFI partition, readable only by root: check it with sudo.
if [[ -f /etc/default/grub ]] && sudo test -d /boot/grub && command -v grub-mkconfig >/dev/null; then
  log "GRUB boot menu theme"
  GRUB_THEME_DIR=/boot/grub/themes/arch-snrs
  GRUB_STATE="$HOME/.local/state/arch-snrs/grub"
  mkdir -p "$GRUB_STATE"
  sudo install -d "$GRUB_THEME_DIR"
  # Fonts: JetBrains Mono, Latin + Cyrillic + arrows, in the sizes the theme uses.
  FONT_TTF=/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf
  [[ -f "$FONT_TTF" ]] || FONT_TTF="$(fc-match -f '%{file}' 'JetBrains Mono')"
  for size in 16 20 28; do
    sudo test -f "$GRUB_THEME_DIR/archsnrs-$size.pf2" && continue
    sudo grub-mkfont -n ArchSnrS -s "$size" -r 0x20-0x7E,0xA0-0x17F,0x400-0x4FF,0x2190-0x2193 \
      -o "$GRUB_THEME_DIR/archsnrs-$size.pf2" "$FONT_TTF" || warn "grub-mkfont $size failed"
  done
  sudo install -m755 "$ROOT/themes/grub/arch-snrs-grub-sync" /usr/local/bin/arch-snrs-grub-sync
  sudo_write_if_changed /etc/systemd/system/arch-snrs-grub-theme.service \
    $'[Unit]\nDescription=Copy the Arch-SnrS GRUB theme to /boot\n\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/arch-snrs-grub-sync '"$GRUB_STATE" || true
  sudo_write_if_changed /etc/systemd/system/arch-snrs-grub-theme.path \
    $'[Unit]\nDescription=Watch the Arch-SnrS GRUB theme\n\n[Path]\nPathChanged='"$GRUB_STATE"$'/theme.txt\n\n[Install]\nWantedBy=multi-user.target' || true
  sudo systemctl daemon-reload
  sudo systemctl enable --now arch-snrs-grub-theme.path
fi

log "Applying color theme"
"$ROOT/themes/arch-theme" apply --no-reload || warn "arch-theme apply failed"
# Thunderbird: set the policy now too (later theme changes are picked up automatically).
if systemctl is-enabled arch-snrs-thunderbird-theme.path &>/dev/null; then
  sudo systemctl start arch-snrs-thunderbird-theme.service || warn "Could not point Thunderbird at its theme"
fi
# First copy into /boot right away (later theme changes are copied automatically).
if systemctl is-enabled arch-snrs-grub-theme.path &>/dev/null; then
  sudo systemctl start arch-snrs-grub-theme.service || warn "Could not copy the GRUB theme"

  # Point GRUB at the theme (graphical output needed). grub-mkconfig leaves the
  # theme out if theme.txt isn't in /boot yet, so this runs after the copy, and
  # again whenever grub.cfg doesn't load the theme.
  GRUB_DEFAULT_FILE=/etc/default/grub
  GRUB_THEME_FILE=/boot/grub/themes/arch-snrs/theme.txt
  grub_new="$(sed -e '/^#\?GRUB_THEME=/d' -e 's/^GRUB_TERMINAL_OUTPUT=.*console.*/#&/' "$GRUB_DEFAULT_FILE")"
  grub_new+=$'\nGRUB_THEME="'"$GRUB_THEME_FILE"'"'
  sudo_write_if_changed "$GRUB_DEFAULT_FILE" "$grub_new" || true
  if ! sudo test -f "$GRUB_THEME_FILE"; then
    warn "GRUB theme wasn't copied to /boot; boot menu keeps its old look"
  # (grub.cfg has the path relative to /boot's partition when /boot is separate.)
  elif ! sudo grep -q "themes/arch-snrs/theme.txt" /boot/grub/grub.cfg 2>/dev/null; then
    log "Regenerating GRUB config with the theme"
    sudo grub-mkconfig -o /boot/grub/grub.cfg || warn "grub-mkconfig failed; run it yourself"
  fi
fi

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
