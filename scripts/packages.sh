#!/usr/bin/env bash
# Install package lists from packages/.

log "Installing official repo packages"
mapfile -t pkgs < <(read_list "$ROOT/packages/pacman.txt")
pacman_install "${pkgs[@]}"

log "Installing AUR packages"
mapfile -t aur < <(read_list "$ROOT/packages/aur.txt")
if [[ ${#aur[@]} -gt 0 ]]; then
  aur_install "${aur[@]}"
fi
