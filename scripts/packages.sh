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

# The launcher: fuzzel with our mouse patch (packages/fuzzel-arch-snrs; why and
# how to update it: MAINTAINING.md). Built here when its version changes, or
# when a library update broke the installed build. It conflicts with fuzzel and
# fuzzel-git (installed by earlier versions), which are removed only once the
# new package is built: without it the PC keeps the launcher it has.
launcher_pkgs=(fuzzel-arch-snrs)
# Codeberg (fuzzel's site) often drops downloads: retry, continuing where it
# stopped, and keep the file for later builds. makepkg checks its SHA-256.
fetch_launcher_source() {
  local url="$1" file="$2" try
  [[ -s "$file" ]] && return 0
  mkdir -p "$(dirname "$file")"
  for try in 1 2 3 4 5 6; do
    if curl -fL --connect-timeout 20 --speed-limit 500 --speed-time 30 -C - -o "$file.part" "$url"; then
      mv -- "$file.part" "$file"
      return 0
    else
      # 33, 36: the server can't continue a download, so start over
      case $? in 33|36) rm -f -- "$file.part" ;; esac
    fi
    warn "Download failed (try $try of 6)"
    sleep 5
  done
  return 1
}
build_launcher() {
  local src="$ROOT/packages/${launcher_pkgs[0]}" tmp want have old pkg url file
  want="$(. "$src/PKGBUILD"; echo "$pkgver-$pkgrel")"
  have="$(pacman -Q "${launcher_pkgs[0]}" 2>/dev/null | cut -d' ' -f2)"
  [[ "$have" == "$want" ]] && fuzzel --version &>/dev/null && return 0
  log "Building the launcher (${launcher_pkgs[0]} $want)"
  url="$(. "$src/PKGBUILD"; echo "${source[0]}")"
  file="${XDG_CACHE_HOME:-$HOME/.cache}/arch-snrs/${url##*/}"
  fetch_launcher_source "$url" "$file" || return 1
  tmp="$(mktemp -d)"
  cp "$src"/* "$file" "$tmp/"
  if (cd "$tmp" && env -u BUILDDIR -u SRCDEST PKGDEST="$tmp/out" makepkg -s --noconfirm --needed); then
    pkg="$(find "$tmp/out" -name '*.pkg.tar*' ! -name '*.sig' | head -n1)"
    mapfile -t old < <(installed_exact fuzzel fuzzel-git)
    [[ ${#old[@]} -eq 0 ]] || sudo pacman -Rdd --noconfirm "${old[@]}"
    [[ -n "$pkg" ]] && sudo pacman -U --noconfirm "$pkg"
  else
    rm -f -- "$file"  # in case it was the download that was bad
    false
  fi
  local status=$?
  rm -rf -- "$tmp"
  return $status
}
build_launcher || warn "The patched launcher didn't install (see above); retry with: ./install.sh packages"
# Never leave the desktop without a launcher
if ! fuzzel --version &>/dev/null; then
  warn "Installing the official fuzzel instead"
  mapfile -t broken < <(installed_exact fuzzel-arch-snrs fuzzel-git)
  [[ ${#broken[@]} -eq 0 ]] || sudo pacman -Rdd --noconfirm "${broken[@]}"
  pacman_install fuzzel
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
mapfile -t aur < <(read_list "$ROOT/packages/aur.txt")
aur_install_each "${aur[@]}"
