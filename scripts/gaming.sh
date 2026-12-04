#!/usr/bin/env bash
# Gaming: Steam/Proton, Lutris, Heroic, GameMode, MangoHud, Gamescope.

log "Installing gaming packages"
mapfile -t pkgs < <(read_list "$ROOT/packages/gaming.txt")
pacman_install "${pkgs[@]}"

mapfile -t aur < <(read_list "$ROOT/packages/gaming-aur.txt")
if [[ ${#aur[@]} -gt 0 ]]; then
  aur_install "${aur[@]}" || warn "Some gaming AUR packages failed to install (see above); continuing"
fi

# GameMode needs the user in the gamemode group to change CPU governor / priority.
sudo usermod -aG gamemode "$USER" || true

log "Gaming tips:"
log "  Steam launch options: gamemoderun mangohud %command%"
log "  Use protonup-qt to install GE-Proton for games that need it."
