#!/usr/bin/env bash
# Arch post-install setup: Hyprland desktop, drivers, audio, bluetooth, apps.
# Run as a normal user (not root) with sudo access, after a base Arch install + network.
#
#   ./install.sh               first-time install: run every step
#   ./install.sh update        pull the latest repo, then re-apply everything
#   ./update.sh                same as ./install.sh update
#   ./install.sh drivers ...   run only these steps (see --list)
#   ./install.sh --list        list steps
#
# Everything is safe to rerun. An update resets repo-managed config (Hyprland,
# bar, launcher, terminal, theme, default apps...) to the repo version, and
# keeps your wallpaper, display layout, audio/Bluetooth/Wi-Fi state, users and
# app preferences. See README "Updating".
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ROOT
# shellcheck source=scripts/lib.sh
source "$ROOT/scripts/lib.sh"

# drivers and audio-bluetooth come before packages: apps that need a JACK or
# OpenGL provider must find PipeWire / the right GPU driver already installed.
STEPS=(base aur drivers audio-bluetooth packages clis hyprland gaming dotfiles
       settings-app theme boot-menu default-apps services removals reload)

# Everything runs inside main(), so bash has read this whole file before an
# update rewrites it on disk (git reset), and then re-executes the new version.
main() {
  if [[ "${1:-}" == "--list" ]]; then
    printf '%s\n' "${STEPS[@]}"
    return 0
  fi

  [[ $EUID -eq 0 ]] && die "Run as a normal user, not root."
  command -v sudo >/dev/null || die "sudo is required."

  local mode=install
  case "${1:-}" in
    update)
      shift
      sync_repo
      # Continue with the freshly pulled installer and scripts.
      exec "$ROOT/install.sh" --apply-update "$@"
      ;;
    --apply-update)
      shift
      mode=update
      ;;
  esac
  export ARCH_SNRS_MODE="$mode"

  sudo -v
  local steps=("${STEPS[@]}")
  [[ $# -gt 0 ]] && steps=("$@")

  local step file
  AUR_FAILED=()  # filled by the packages, clis and gaming steps
  for step in "${steps[@]}"; do
    file="$ROOT/scripts/$step.sh"
    [[ -f "$file" ]] || die "Unknown step: $step"
    log "=== $step ==="
    # shellcheck disable=SC1090
    source "$file"
  done

  if [[ ${#AUR_FAILED[@]} -gt 0 ]]; then
    warn "These AUR packages didn't install: ${AUR_FAILED[*]}"
    warn "Retry with: ./install.sh packages clis   (or: paru -S ${AUR_FAILED[*]})"
  fi
  if [[ "$mode" == update ]]; then
    log "Update done."
  else
    log "Done. Reboot to start the desktop."
  fi
}

main "$@"; exit $?
