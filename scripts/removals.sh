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
