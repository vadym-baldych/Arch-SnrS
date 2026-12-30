#!/usr/bin/env bash
# AI CLIs (Claude Code, Codex...): update the ones that are installed, and replace
# packages of them (older installs) with their makers' builds. This never adds
# one: that's up to you, in Settings > CLIs (settings/ai_clis.py).

python3 "$ROOT/settings/ai_clis.py" update-all \
  || warn "Some AI CLIs didn't update (see above); retry with Update in Settings > CLIs"
