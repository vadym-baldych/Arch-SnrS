#!/usr/bin/env bash
# Hermes Agent (Nous Research): the command-line agent (`hermes`) and its
# desktop app, from Nous Research's own installer (the one their README
# gives), not the AUR. It installs into ~/.hermes and links `hermes` in
# ~/.local/bin. Installed once: afterwards `hermes update` keeps both current.
# A failed install only warns: the rest of the setup goes on.
#
# Pinned: a new install always runs the installer of this release, checked
# against the SHA-256 written here, and installs this release's code
# (--commit); then it follows stable releases (--channel stable, which
# `hermes update` uses). So a changed installer isn't run. To move to a newer
# release, set the tag and commit (git ls-remote --tags
# https://github.com/NousResearch/hermes-agent.git 'v*', the ^{} line) and the
# SHA-256 of that commit's scripts/install.sh.

HERMES_VERSION=v0.23.6
HERMES_COMMIT=a6d60eda2aa6d0bf59189a79647ca8e35600a141
HERMES_SHA256_INSTALLER=8d965a522cc93defb2690c3928591fb0a2a8b85e8ed727efe385cf868a89068a
HERMES_INSTALLER="https://raw.githubusercontent.com/NousResearch/hermes-agent/$HERMES_COMMIT/scripts/install.sh"
HERMES_BIN="$HOME/.local/bin/hermes"
HERMES_ENTRY="${XDG_DATA_HOME:-$HOME/.local/share}/applications/com.nousresearch.hermes.desktop"

if [[ -x "$HERMES_BIN" ]]; then
  log "Hermes Agent already installed (update it with: hermes update)"
else
  tmp="$(mktemp -d)"
  log "Hermes Agent $HERMES_VERSION: running Nous Research's installer (with the desktop app; this takes a while)"
  # --non-interactive: no setup questions now (run `hermes setup` later).
  # --skip-computer-use: no cua-driver, which lets the agent move the mouse,
  #   type and read the screen on this desktop.
  # --skip-browser: no Chromium of its own for the agent's web browsing.
  # Both are remembered by `hermes update`; add them later if you want them:
  #   hermes pm install cua-driver    hermes pm install chromium
  if ! curl -fsSL --connect-timeout 15 --retry 2 -o "$tmp/install.sh" "$HERMES_INSTALLER"; then
    warn "Hermes Agent's installer couldn't be downloaded; run ./install.sh hermes to try again"
  elif [[ "$(sha256sum "$tmp/install.sh" | cut -d' ' -f1)" != "$HERMES_SHA256_INSTALLER" ]]; then
    warn "Hermes Agent's installer doesn't match the checksum in scripts/hermes.sh; not running it"
  elif bash "$tmp/install.sh" --non-interactive --include-desktop --skip-browser --skip-computer-use \
         --commit "$HERMES_COMMIT" --channel stable; then
    log "Hermes Agent installed. Run 'hermes setup' once to add your API keys."
  else
    warn "Hermes Agent couldn't be installed; run ./install.sh hermes to try again"
  fi
  rm -rf "$tmp"
fi

# The installer builds the desktop app but leaves its launcher entry to the
# app's first start; --build-only writes the entry now without opening it.
if [[ -x "$HERMES_BIN" && ! -f "$HERMES_ENTRY" ]]; then
  log "Hermes Agent: adding the desktop app to the launcher"
  "$HERMES_BIN" desktop --build-only </dev/null \
    || warn "Couldn't add Hermes's desktop app to the launcher; starting it once with 'hermes desktop' does it"
fi
