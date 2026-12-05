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

log "Gaming tips:"
log "  Steam launch options: gamemoderun mangohud %command%"
log "  Use protonup-qt to install GE-Proton for games that need it."
