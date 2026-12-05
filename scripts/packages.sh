#!/usr/bin/env bash
# Install package lists from packages/.

log "Installing official repo packages"
mapfile -t pkgs < <(read_list "$ROOT/packages/pacman.txt")
pacman_install "${pkgs[@]}"

# The launcher comes from fuzzel-git until a fuzzel release after 1.15.0
# (its mouse wheel scrolling is broken). The two conflict, so swap them here;
# if the build fails, the repo fuzzel goes back so there's still a launcher.
if pacman -Qq fuzzel &>/dev/null && ! pacman -Qq fuzzel-git &>/dev/null; then
  log "Replacing fuzzel with fuzzel-git (fixes mouse wheel scrolling)"
  sudo pacman -Rdd --noconfirm fuzzel
  aur_install fuzzel-git || { warn "fuzzel-git failed to build; keeping fuzzel"; pacman_install fuzzel; }
fi

# Docker Desktop brings its own `docker compose` and conflicts with the
# docker-compose package, so swap them here; if the build fails, the repo
# docker-compose goes back.
if pacman -Qq docker-compose &>/dev/null && ! pacman -Qq docker-desktop &>/dev/null; then
  log "Replacing docker-compose with Docker Desktop (it includes compose)"
  sudo pacman -Rdd --noconfirm docker-compose
  aur_install docker-desktop || { warn "docker-desktop failed to build; keeping docker-compose"; pacman_install docker-compose; }
fi

# rustup (Rust for development) supplies the `cargo` that some AUR builds use
# (Strata), but has no Rust version until one is picked, and then cargo
# refuses to run: pick the stable one (once; kept if you chose another).
if command -v rustup >/dev/null && ! rustup default &>/dev/null; then
  log "Rust: installing the stable toolchain as the default"
  rustup default stable || warn "Could not set up Rust (rustup default stable); AUR packages built with Rust will fail"
fi

log "Installing AUR packages"
mapfile -t aur < <(read_list "$ROOT/packages/aur.txt")
if [[ ${#aur[@]} -gt 0 ]]; then
  # One package failing to build shouldn't stop the rest of the setup.
  aur_install "${aur[@]}" || warn "Some AUR packages failed to install (see above); continuing"
fi

# Strata's terminal app (`strata launch`, `strata update`, ...) comes inside
# the desktop app's package, but not on PATH. The link goes again if Strata does.
STRATA_CLI=/usr/lib/Strata/control/bin/strata
if [[ -x "$STRATA_CLI" ]]; then
  [[ "$(readlink /usr/local/bin/strata 2>/dev/null)" == "$STRATA_CLI" ]] \
    || sudo ln -sfn "$STRATA_CLI" /usr/local/bin/strata
elif [[ "$(readlink /usr/local/bin/strata 2>/dev/null)" == "$STRATA_CLI" ]]; then
  sudo rm -f /usr/local/bin/strata
fi
