#!/usr/bin/env bash
# Gaming: Steam/Proton, Lutris, Heroic, GameMode, MangoHud, Gamescope.

# wine-staging (in the list) conflicts with plain wine, which you may have
# installed; pacman --noconfirm won't swap them, so the install would stop.
# wine-staging provides the same wine. Your Wine prefixes are kept.
if [[ -n "$(installed_exact wine)" ]]; then
  log "Replacing wine with wine-staging"
  sudo pacman -Rdd --noconfirm wine
fi

log "Installing gaming packages"
mapfile -t pkgs < <(read_list "$ROOT/packages/gaming.txt")
pacman_install "${pkgs[@]}"

mapfile -t aur < <(read_list "$ROOT/packages/gaming-aur.txt")
aur_install_each "${aur[@]}"

# GameMode needs the user in the gamemode group to change CPU governor / priority.
sudo usermod -aG gamemode "$USER" || true

# Proton prefixes of Steam libraries on NTFS/exFAT drives live on the Linux
# drive instead (see GAMING.md): checked at login and whenever a library is
# added. A user tool on user files, so it stays in ~/.local/bin.
log "Keeping Proton prefixes off NTFS/exFAT drives"
install -Dm755 "$ROOT/gaming/arch-snrs-steam-prefixes" "$HOME/.local/bin/arch-snrs-steam-prefixes"
USER_UNITS="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$USER_UNITS/default.target.wants"
install -m644 "$ROOT"/gaming/arch-snrs-steam-prefixes.{service,path} "$USER_UNITS/"
ln -sfn ../arch-snrs-steam-prefixes.service "$USER_UNITS/default.target.wants/arch-snrs-steam-prefixes.service"
ln -sfn ../arch-snrs-steam-prefixes.path "$USER_UNITS/default.target.wants/arch-snrs-steam-prefixes.path"
systemctl --user daemon-reload 2>/dev/null && systemctl --user restart arch-snrs-steam-prefixes.path 2>/dev/null || true
"$HOME/.local/bin/arch-snrs-steam-prefixes" || warn "Some Proton prefixes on NTFS/exFAT drives were not moved (see above)"

# `stretch 4:3 %command%` in launch options: another aspect ratio, stretched
# to fill the screen (Gamescope). In /usr/local/bin because Steam's PATH has
# no ~/.local/bin; root's, like the system's other commands.
sudo install -m755 "$ROOT/gaming/stretch" /usr/local/bin/stretch

log "Gaming tips:"
log "  Steam launch options: gamemoderun mangohud %command%"
log "  Other aspect ratio, stretched to the screen: stretch 4:3 %command%"
log "  Use protonup-qt to install GE-Proton for games that need it."
