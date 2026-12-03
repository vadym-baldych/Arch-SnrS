#!/usr/bin/env bash
# Hyprland and its ecosystem (packages come from packages/hyprland.txt).

log "Installing Hyprland stack"
mapfile -t pkgs < <(read_list "$ROOT/packages/hyprland.txt")
pacman_install "${pkgs[@]}"

log "Installing fonts"
mapfile -t fonts < <(read_list "$ROOT/packages/fonts.txt")
pacman_install "${fonts[@]}"
