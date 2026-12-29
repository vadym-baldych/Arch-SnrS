#!/usr/bin/env bash
# AI CLIs (Claude Code, Codex...): update the ones that are installed. This never
# installs one: that's up to you, in Settings > CLIs (settings/ai_clis.py).

python3 "$ROOT/settings/ai_clis.py" replace-old || true  # it warned
mapfile -t clis < <(python3 "$ROOT/settings/ai_clis.py" installed | sed '/^$/d')
if [[ ${#clis[@]} -eq 0 ]]; then
  log "No AI CLIs installed (add them in Settings > CLIs)"
else
  log "AI CLIs installed: ${clis[*]}"
  # Those from Arch's repos were updated with the system (base step)
  mapfile -t aur_clis < <(comm -12 <(printf '%s\n' "${clis[@]}" | sort) <(pacman -Qmq | sort))
  [[ ${#aur_clis[@]} -eq 0 ]] || aur_install_each "${aur_clis[@]}"
fi
