#!/usr/bin/env bash
# pacman tweaks, mirrors, full upgrade.

log "Tuning pacman.conf"
sudo sed -i \
  -e 's/^#Color/Color/' \
  -e 's/^#VerbosePkgLists/VerbosePkgLists/' \
  -e 's/^#ParallelDownloads.*/ParallelDownloads = 10/' \
  /etc/pacman.conf
grep -q '^ILoveCandy' /etc/pacman.conf || sudo sed -i '/^Color/a ILoveCandy' /etc/pacman.conf

# Enable multilib (32-bit libs for Steam/Wine/GPU drivers).
if grep -q '^#\[multilib\]' /etc/pacman.conf; then
  log "Enabling multilib"
  sudo sed -i '/^#\[multilib\]/,/^#Include/ s/^#//' /etc/pacman.conf
elif ! grep -q '^\[multilib\]' /etc/pacman.conf; then
  log "Adding multilib"
  printf '\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' | sudo tee -a /etc/pacman.conf >/dev/null
fi

# Upgrade first (this also syncs the package databases, including multilib).
log "Full system upgrade"
sudo pacman -Syu --noconfirm
pacman_install base-devel git curl pciutils reflector

log "Refreshing mirrors with reflector"
sudo reflector --latest 20 --protocol https --sort rate --save /etc/pacman.d/mirrorlist \
  || warn "reflector failed; keeping existing mirrors"
