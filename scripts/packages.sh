#!/usr/bin/env bash
# Install package lists from packages/.

# rustup (in the list below) conflicts with Arch's plain Rust packages, which
# you or an AUR build may have installed; pacman --noconfirm won't swap them,
# so the install would stop. rustup provides the same rust and cargo.
mapfile -t plain_rust < <(installed_exact rust cargo rustfmt)
if [[ ${#plain_rust[@]} -gt 0 ]]; then
  log "Replacing ${plain_rust[*]} with rustup"
  sudo pacman -Rdd --noconfirm "${plain_rust[@]}"
fi

log "Installing official repo packages"
mapfile -t pkgs < <(read_list "$ROOT/packages/pacman.txt")
pacman_install "${pkgs[@]}"

# The launcher: fuzzel 1.15.0's mouse wheel scrolling is broken, so the latest
# code (fuzzel-git, AUR) is used until the official repos have a newer fuzzel;
# then it switches back to that by itself. The two conflict, so swap them here.
FUZZEL_BROKEN=1.15.0
fuzzel_repo="$(LC_ALL=C pacman -Si fuzzel 2>/dev/null | sed -n 's/^Version *: *//p' | head -n1)"
if [[ -n "$fuzzel_repo" ]] && (( $(vercmp "${fuzzel_repo%-*}" "$FUZZEL_BROKEN") > 0 )); then
  use_fuzzel_git=false
  if pacman -Qq fuzzel-git &>/dev/null; then
    log "Replacing fuzzel-git with fuzzel $fuzzel_repo from the official repos"
    sudo pacman -Rdd --noconfirm fuzzel-git
  fi
  pacman_install fuzzel
else
  use_fuzzel_git=true
  if pacman -Qq fuzzel &>/dev/null && ! pacman -Qq fuzzel-git &>/dev/null; then
    log "Replacing fuzzel with fuzzel-git (fixes mouse wheel scrolling)"
    sudo pacman -Rdd --noconfirm fuzzel
  fi
fi

# rustup (Rust for development) supplies the `cargo` that AUR builds written
# in Rust use, but has no Rust version until one is picked, and then cargo
# refuses to run: pick the stable one (once; kept if you chose another).
if command -v rustup >/dev/null && ! rustup default &>/dev/null; then
  log "Rust: installing the stable toolchain as the default"
  rustup default stable || warn "Could not set up Rust (rustup default stable); AUR packages built with Rust will fail"
fi

# Microsoft's VS Code (visual-studio-code-bin, AUR) conflicts with the
# open-source build (`code`, shown as "Code - OSS"), which this repo installed
# for a while. paru --noconfirm won't remove a conflicting package, so VS Code
# would silently fail to install: swap it here.
if pacman -Qq code &>/dev/null && ! pacman -Qq visual-studio-code-bin &>/dev/null; then
  log "Replacing the open-source VS Code build (code) with Microsoft's"
  sudo pacman -Rdd --noconfirm code
fi

log "Installing AUR packages"
aur=()
while IFS= read -r p; do
  [[ "$p" == fuzzel-git ]] && ! $use_fuzzel_git && continue
  aur+=("$p")
done < <(read_list "$ROOT/packages/aur.txt")
aur_install_each "${aur[@]}"

# Never leave the desktop without a launcher: if fuzzel-git didn't build,
# install the official fuzzel (scrolling with the mouse wheel is then broken).
if ! command -v fuzzel >/dev/null; then
  warn "fuzzel-git failed to build; installing fuzzel from the official repos instead"
  pacman_install fuzzel
fi
