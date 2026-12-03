#!/usr/bin/env bash
# Install paru (AUR helper) if missing.

if command -v paru >/dev/null; then
  log "paru already installed"
else
  log "Building paru"
  tmp="$(mktemp -d)"
  git clone https://aur.archlinux.org/paru-bin.git "$tmp/paru-bin"
  (cd "$tmp/paru-bin" && makepkg -si --noconfirm)
  rm -rf "$tmp"
fi
