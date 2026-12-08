#!/usr/bin/env bash
# Symlink everything in dotfiles/ into ~/.config (and a few home files).
# First install: existing files are backed up as <name>.bak.<timestamp>.
# Update: anything that replaced a link is reset to the repo version.

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

# Leftovers of older versions: links to config folders and files the repo no
# longer ships (wofi; mako, cava, btop and starship, whose config arch-theme
# now writes), and those folders themselves, kept alive in the repo by
# untracked or ignored files. Without this the theme step fails on the
# dead links. Only in a git checkout: that's how "no longer ships" is known.
if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  shipped() { [[ -n "$(git -C "$ROOT" ls-files -- "$1")" ]]; }
  for l in "$CONFIG"/* "$HOME"/.[!.]*; do
    [[ -L "$l" ]] || continue
    target="$(readlink "$l")"
    [[ "$target" == "$ROOT/dotfiles/"* ]] || continue
    shipped "${target#"$ROOT/"}" && continue
    log "Removing old link ${l/#"$HOME"/\~}"
    rm -f -- "$l"
    # A folder still there holds the app's own settings (btop.conf...): keep them.
    if [[ -d "$target" ]]; then
      mkdir -p -- "$l" && cp -a -- "$target/." "$l/"
    fi
  done
  for dir in "$ROOT"/dotfiles/config/*/; do
    shipped "dotfiles/config/$(basename "$dir")" || rm -rf -- "$dir"
  done
fi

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

# The network applet's package has its own autostart entry (plain
# `nm-applet`), which the session runs next to the one in conf/main.lua
# (`--indicator`, the only way its icon shows in the bar's tray). Only one can
# run, so the first to start wins: hide the package's entry.
mkdir -p "$CONFIG/autostart"
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Network (started by Hyprland)' \
  'Comment=Arch-SnrS: nm-applet --indicator is started in hypr/conf/main.lua' 'Hidden=true' \
  > "$CONFIG/autostart/nm-applet.desktop"
# Same for Blueman's tray applet (its package entry is blueman.desktop): it is
# started in conf/main.lua right after the network applet, so the two icons sit
# together in the tray instead of wherever the session's autostart puts it.
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Bluetooth (started by Hyprland)' \
  'Comment=Arch-SnrS: blueman-applet is started in hypr/conf/main.lua' 'Hidden=true' \
  > "$CONFIG/autostart/blueman.desktop"

# Neovim: LazyVim's starter config, copied (not linked) into ~/.config/nvim
# once. It is yours to change: LazyVim writes lazy-lock.json there and your
# plugins go in lua/plugins. An existing ~/.config/nvim is never touched.
if [[ ! -e "$CONFIG/nvim" && ! -L "$CONFIG/nvim" ]]; then
  log "Setting up LazyVim in ~/.config/nvim (plugins install on the first nvim start)"
  cp -r -- "$ROOT/dotfiles/starter/nvim" "$CONFIG/nvim"
fi

# NVIDIA-specific Hyprland env (only if drivers step detected NVIDIA).
if [[ -f "$ROOT/.nvidia-detected" ]]; then
  log "Enabling NVIDIA Hyprland env"
  cp "$ROOT/dotfiles/optional/nvidia.lua" "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
else
  rm -f "$ROOT/dotfiles/config/hypr/conf/nvidia.lua"
fi

# Git: remember HTTPS credentials after the first login, with no time limit
# (saved in plain text in ~/.git-credentials, readable only by you). Set only
# when no credential helper is configured, so your own choice is kept.
if command -v git >/dev/null && ! git config --global --get credential.helper >/dev/null; then
  log "Git: saving credentials (credential.helper store)"
  git config --global credential.helper store
fi

# Default shell
zsh_path="$(grep -m1 '/zsh$' /etc/shells 2>/dev/null || true)"  # a path chsh accepts
if [[ -n "$zsh_path" && "$(getent passwd "$USER" | cut -d: -f7)" != */zsh ]]; then
  log "Setting zsh as login shell"
  sudo chsh -s "$zsh_path" "$USER"
fi

mkdir -p "$HOME/Pictures/Screenshots" "$HOME/Pictures/Wallpapers"
xdg-user-dirs-update || true
