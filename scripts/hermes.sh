#!/usr/bin/env bash
# Hermes Agent (Nous Research): the command-line agent (`hermes`) and its
# desktop app, from Nous Research's own installer (the one their README
# gives), not the AUR. It installs into ~/.hermes and links `hermes` in
# ~/.local/bin. Installed once: afterwards `hermes update` keeps both current.
# A failed install only warns: the rest of the setup goes on.

HERMES_INSTALLER=https://hermes-agent.nousresearch.com/install.sh
HERMES_BIN="$HOME/.local/bin/hermes"
HERMES_ENTRY="${XDG_DATA_HOME:-$HOME/.local/share}/applications/com.nousresearch.hermes.desktop"

if [[ -x "$HERMES_BIN" ]]; then
  log "Hermes Agent already installed (update it with: hermes update)"
else
  tmp="$(mktemp -d)"
  log "Hermes Agent: running Nous Research's installer (with the desktop app; this takes a while)"
  # --non-interactive: no setup questions now (run `hermes setup` later).
  # --skip-computer-use: no cua-driver, which lets the agent move the mouse,
  #   type and read the screen on this desktop.
  # --skip-browser: no Chromium of its own for the agent's web browsing.
  # Both are remembered by `hermes update`; add them later if you want them:
  #   hermes pm install cua-driver    hermes pm install chromium
  if curl -fsSL --connect-timeout 15 --retry 2 -o "$tmp/install.sh" "$HERMES_INSTALLER" \
     && bash "$tmp/install.sh" --non-interactive --include-desktop --skip-browser --skip-computer-use; then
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
