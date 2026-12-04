#!/usr/bin/env bash
# Symlink everything in dotfiles/ into ~/.config (and a few home files).
# First install: existing files are backed up as <name>.bak.<timestamp>.
# Update: anything that replaced a link is reset to the repo version.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

# Config folders the repo no longer ships: drop leftovers (git-ignored files
# keep the folder alive in the repo) and their old links in ~/.config.
for old in wofi; do
  rm -rf -- "$ROOT/dotfiles/config/$old"
  [[ -L "$CONFIG/$old" ]] && rm -f -- "$CONFIG/$old"
done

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

# Files for ~/.local/share (e.g. tray icons in the bar's color): linked one by
# one, since those folders also hold other apps' files.
while IFS= read -r -d '' f; do
  link "$f" "$HOME/.local/share/${f#"$ROOT/dotfiles/local/share/"}"
done < <(find "$ROOT/dotfiles/local/share" -type f -print0)
# Links to files the repo no longer ships (dangling): remove them.
while IFS= read -r -d '' l; do
  if [[ ! -e "$l" && "$(readlink "$l")" == "$ROOT/dotfiles/local/share/"* ]]; then
    rm -f -- "$l"
  fi
done < <(for d in "$ROOT"/dotfiles/local/share/*/; do
           find "$HOME/.local/share/$(basename "$d")" -type l -print0 2>/dev/null
         done)
# GTK trusts an icon cache over the folder (some apps leave one there), so
# refresh it, or the icons above aren't found.
ICONS="$HOME/.local/share/icons/hicolor"
if [[ -f "$ICONS/icon-theme.cache" ]] && command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -f -t -q "$ICONS" || warn "Could not refresh the icon cache in $ICONS"
fi

# NVIDIA-specific Hyprland env (only if drivers step detected NVIDIA).
if [[ -f "$ROOT/.nvidia-detected" ]]; then
  log "Enabling NVIDIA Hyprland env"
  cp "$ROOT/dotfiles/optional/nvidia.lua" "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
else
  rm -f "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
fi

# Default shell
zsh_path="$(grep -m1 '/zsh$' /etc/shells 2>/dev/null || true)"  # a path chsh accepts
if [[ -n "$zsh_path" && "$(getent passwd "$USER" | cut -d: -f7)" != */zsh ]]; then
  log "Setting zsh as login shell"
  sudo chsh -s "$zsh_path" "$USER"
fi

mkdir -p "$HOME/Pictures/Screenshots" "$HOME/Pictures/Wallpapers"
xdg-user-dirs-update || true
