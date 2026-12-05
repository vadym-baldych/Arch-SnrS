#!/usr/bin/env bash
# Strata (runs AI models on your own GPU and RAM): the official downloads from
# Strata's GitHub releases, nothing built here.
#   - Desktop app: the AppImage, kept in ~/.local/share/strata/desktop. It
#     updates itself (Settings > About > Update), so it's only downloaded when
#     missing. A package from pacman/AUR can't do that.
#   - Terminal app (`strata launch`, `strata update`): Strata's own installer,
#     into ~/.local/share/strata/terminal with a `strata` link in ~/.local/bin;
#     `strata update` keeps it current.
# Your models and chats (~/Documents/Strata) aren't touched.
# A failed download only warns: the rest of the setup goes on.
#
# Pinned: a new install always gets this release, and every file is checked
# against the SHA-256 written here (not one downloaded next to it), so a
# changed or replaced release isn't installed. To move to a newer release, set
# the version and copy the four hashes from its SHA256SUMS.txt.

STRATA_VERSION=0.2.28
STRATA_SHA256_APPIMAGE=b8146e9d3360b0e9776709d7649f4294efa2d55fd313eddf2ccfd5b5cd09e8b7
STRATA_SHA256_INSTALLER=d67f9fb21904dad2f19909452e67b79ba7f0fc93454b9447c3a02b91fc0002e4
# install-manifest.txt names the terminal archive and its SHA-256; the
# installer checks the archive against it, then the release's signature.
STRATA_SHA256_MANIFEST=bab93d3f5bce70042ff08f0ec57fc69ef66eb2b96decc88674ce06aad7603671

STRATA_RELEASE="https://github.com/Niko1221/Strata/releases/download/v$STRATA_VERSION"
STRATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/strata"
STRATA_APPIMAGE="$STRATA_HOME/desktop/Strata.AppImage"
STRATA_ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps"
STRATA_DESKTOP="${XDG_DATA_HOME:-$HOME/.local/share}/applications/strata-desktop.desktop"

strata_fetch() { curl -fL --connect-timeout 15 --retry 2 --progress-bar -o "$2" "$1"; }

# Download one release file into $1/ and check it against SHA-256 $3.
# Prints the file's path.
strata_download() {
  local dir="$1" name="$2" sum="$3"
  strata_fetch "$STRATA_RELEASE/$name" "$dir/$name" || return 1
  if [[ "$(sha256sum "$dir/$name" | cut -d' ' -f1)" != "$sum" ]]; then
    warn "Strata download $name doesn't match the checksum in scripts/strata.sh; not installing it"
    return 1
  fi
  printf '%s\n' "$dir/$name"
}

strata_install_desktop() {
  local tmp file
  tmp="$(mktemp -d)" || return 1
  log "Strata: downloading the desktop app $STRATA_VERSION (AppImage, about 300 MB)"
  file="$(strata_download "$tmp" "Strata-$STRATA_VERSION-linux-x86_64.AppImage" "$STRATA_SHA256_APPIMAGE")" \
    || { rm -rf "$tmp"; return 1; }
  mkdir -p "$(dirname "$STRATA_APPIMAGE")" && chmod +x "$file" && mv -f "$file" "$STRATA_APPIMAGE"
  local rc=$?
  rm -rf "$tmp"
  return $rc
}

strata_install_terminal() {
  local tmp file rc
  tmp="$(mktemp -d)" || return 1
  log "Strata: installing the terminal app (strata) from release $STRATA_VERSION"
  # The installer reads the release folder from STRATA_FEED (default: the
  # latest release); point it at the pinned one. Its manifest is checked here
  # first, so the archive it names is the one pinned too.
  file="$(strata_download "$tmp" install.sh "$STRATA_SHA256_INSTALLER")" \
    && strata_download "$tmp" install-manifest.txt "$STRATA_SHA256_MANIFEST" >/dev/null \
    && STRATA_FEED="$STRATA_RELEASE" sh "$file"
  rc=$?
  rm -rf "$tmp"
  return $rc
}

# The app's icon and its entry in the app launcher.
strata_launcher() {
  if [[ ! -f "$STRATA_ICON_DIR/strata-desktop.png" ]]; then
    local tmp
    tmp="$(mktemp -d)"
    if (cd "$tmp" && "$STRATA_APPIMAGE" --appimage-extract 'usr/share/icons/hicolor/512x512/apps/strata-desktop.png' >/dev/null 2>&1) \
       && [[ -f "$tmp/squashfs-root/usr/share/icons/hicolor/512x512/apps/strata-desktop.png" ]]; then
      mkdir -p "$STRATA_ICON_DIR"
      cp "$tmp/squashfs-root/usr/share/icons/hicolor/512x512/apps/strata-desktop.png" "$STRATA_ICON_DIR/"
    else
      warn "Strata: couldn't take the icon out of the AppImage; the launcher shows a generic one"
    fi
    rm -rf "$tmp"
  fi
  mkdir -p "$(dirname "$STRATA_DESKTOP")"
  cat >"$STRATA_DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Strata
Comment=Run AI models on your own GPU
Exec="$STRATA_APPIMAGE"
Icon=strata-desktop
StartupWMClass=strata-desktop
Categories=Development;
Terminal=false
EOF
}

if [[ "$(uname -m)" != x86_64 ]]; then
  warn "Strata: no desktop app for $(uname -m); skipping"
else
  if [[ ! -x "$STRATA_APPIMAGE" ]]; then
    strata_install_desktop || warn "Strata: the desktop app couldn't be downloaded; run ./install.sh strata to try again"
  fi
  if [[ -x "$STRATA_APPIMAGE" ]]; then
    strata_launcher
  fi
  if [[ ! -x "$HOME/.local/bin/strata" ]]; then
    strata_install_terminal || warn "Strata: the terminal app couldn't be installed; run ./install.sh strata to try again"
  fi
fi

# The link to the old AUR package's terminal app (/usr/lib/Strata) goes: it
# would shadow the one in ~/.local/bin.
if [[ "$(readlink /usr/local/bin/strata 2>/dev/null)" == /usr/lib/Strata/control/bin/strata ]]; then
  sudo rm -f /usr/local/bin/strata || warn "Couldn't remove the old /usr/local/bin/strata link"
fi
