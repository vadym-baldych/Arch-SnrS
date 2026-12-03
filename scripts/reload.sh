#!/usr/bin/env bash
# Apply the new config to a running desktop without logging out.

if [[ -z "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
  log "Not inside Hyprland; changes apply at next login"
  return 0 2>/dev/null || exit 0
fi

log "Reloading the running desktop"
hyprctl reload >/dev/null || warn "hyprctl reload failed; check: hyprctl configerrors"
pkill -SIGUSR2 -x waybar || true     # Waybar re-reads config + style
makoctl reload 2>/dev/null || true   # notifications
pkill -SIGUSR1 -x kitty || true      # kitty re-reads kitty.conf
systemctl --user daemon-reload 2>/dev/null || true
