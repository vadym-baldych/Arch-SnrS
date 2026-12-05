#!/usr/bin/env bash
# Uninstall packages listed in packages/removed.txt (things this repo used to
# install). Skips packages that are back in another list, aren't installed,
# or that something else still depends on. pacman asks before removing.

wanted="$(for list in "$ROOT"/packages/*.txt; do
  [[ "$(basename "$list")" == removed.txt ]] || read_list "$list"
done)"

to_remove=()
while read -r p; do
  grep -qxF -- "$p" <<<"$wanted" && continue
  pacman -Qq "$p" >/dev/null 2>&1 || continue
  needed_by="$(LC_ALL=C pacman -Qi "$p" | sed -n 's/^Required By *: *//p')"
  if [[ -n "$needed_by" && "$needed_by" != None ]]; then
    warn "Keeping $p: still needed by $needed_by"
    continue
  fi
  to_remove+=("$p")
done < <(read_list "$ROOT/packages/removed.txt")

if [[ ${#to_remove[@]} -gt 0 ]]; then
  log "Removing packages dropped from the repo: ${to_remove[*]}"
  sudo pacman -Rns "${to_remove[@]}" || warn "Skipped removing: ${to_remove[*]}"
else
  log "Nothing to remove"
fi

# Data of removed apps, deleted once the app itself is gone (if you keep it
# installed when pacman asks, its data stays). Only the folders listed here.
remove_app_data() {
  local pkg="$1" d; shift
  pacman -Qq "$pkg" &>/dev/null && return 0
  for d in "$@"; do
    [[ -e "$d" || -L "$d" ]] || continue
    log "Removing $pkg data: ${d/#"$HOME"/\~}"
    rm -rf -- "$d"
  done
}
# wlogout: its folder in ~/.config (colors and icons arch-theme drew for it),
# left when the repo stopped shipping it.
remove_app_data wlogout "${XDG_CONFIG_HOME:-$HOME/.config}/wlogout"
# Firefox: profiles (bookmarks, passwords, history), extensions and cache, in
# the old place (~/.mozilla) and the one newer versions use (~/.config/mozilla).
# LibreWolf keeps its own in ~/.librewolf.
remove_app_data firefox "$HOME/.mozilla" \
  "${XDG_CONFIG_HOME:-$HOME/.config}/mozilla/firefox" "${XDG_CACHE_HOME:-$HOME/.cache}/mozilla/firefox"
for d in "${XDG_CONFIG_HOME:-$HOME/.config}/mozilla" "${XDG_CACHE_HOME:-$HOME/.cache}/mozilla"; do
  # (an if, not `[[ ]] &&`: a false test as a step's last command would stop the update)
  if [[ -d "$d" ]]; then rmdir --ignore-fail-on-non-empty -- "$d"; fi
done
