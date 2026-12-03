#!/usr/bin/env bash
# Symlink everything in dotfiles/ into ~/.config (and a few home files).
# First install: existing files are backed up as <name>.bak.<timestamp>.
# Update: anything that replaced a link is reset to the repo version.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

for dir in "$ROOT"/dotfiles/config/*/; do
  name="$(basename "$dir")"
  log "Linking ~/.config/$name"
  link "${dir%/}" "$CONFIG/$name"
done

for f in "$ROOT"/dotfiles/home/.[!.]*; do
  [[ -e "$f" ]] || continue
  log "Linking ~/$(basename "$f")"
  link "$f" "$HOME/$(basename "$f")"
done

# NVIDIA-specific Hyprland env (only if drivers step detected NVIDIA).
if [[ -f "$ROOT/.nvidia-detected" ]]; then
  log "Enabling NVIDIA Hyprland env"
  cp "$ROOT/dotfiles/optional/nvidia.lua" "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
else
  rm -f "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
fi

# Default shell
if command -v zsh >/dev/null && [[ "$SHELL" != *zsh ]]; then
  log "Setting zsh as login shell"
  chsh -s "$(command -v zsh)"
fi

mkdir -p "$HOME/Pictures/Screenshots" "$HOME/Pictures/Wallpapers"
xdg-user-dirs-update || true
