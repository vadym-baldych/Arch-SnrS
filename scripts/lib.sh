#!/usr/bin/env bash
# Shared helpers.

# Some environments (su, containers, cron) leave USER unset; steps rely on it.
USER="${USER:-$(id -un)}"
export USER

log() { printf '\033[1;34m[+]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[!]\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m[x]\033[0m %s\n' "$*" >&2; exit 1; }

# "install" on a first run, "update" when started via ./install.sh update.
is_update() { [[ "${ARCH_SNRS_MODE:-install}" == update ]]; }

# Print which of the named packages are installed under exactly that name.
# (`pacman -Qq name` also answers for a package that only provides it, e.g.
# rustup for "rust", so it can't tell a swap is needed.)
installed_exact() {
  local p
  for p in "$@"; do
    [[ "$(pacman -Qq "$p" 2>/dev/null)" == "$p" ]] && printf '%s\n' "$p"
  done
  return 0
}

# Read a package list: strips comments (incl. trailing ones), whitespace and blank lines.
read_list() { sed -e 's/#.*//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e '/^$/d' "$1"; }

pacman_install() { sudo pacman -S --needed --noconfirm "$@"; }

# Install via the AUR helper (also handles repo packages).
aur_install() { paru -S --needed --noconfirm "$@"; }

# AUR packages one at a time: in a single paru call, one that fails to
# download or build (e.g. a checksum lagging behind a new upstream file) stops
# the ones after it too. A failure only warns, and install.sh lists the
# failed ones again at the end of the run (AUR_FAILED).
aur_install_each() {
  local p
  for p in "$@"; do
    aur_install "$p" || { warn "AUR package $p failed to install (see above); continuing"; AUR_FAILED+=("$p"); }
  done
}

# Symlink src -> dest. Anything else already at dest is replaced: on a first
# install it is backed up as <dest>.bak.<timestamp>; on an update it is
# discarded (updates reset repo-managed config to the repo version).
link() {
  local src="$1" dest="$2"
  mkdir -p "$(dirname "$dest")"
  if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
    return 0
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    if is_update; then
      rm -rf -- "$dest"
    elif [[ ! -L "$dest" ]]; then
      mv -- "$dest" "$dest.bak.$(date +%s)"
      warn "Backed up existing $dest"
    fi
  fi
  ln -sfn -- "$src" "$dest"
}

# Write content to a root-owned file only when it changed. Returns 0 if written.
sudo_write_if_changed() {
  local dest="$1" content="$2"
  if [[ -f "$dest" ]] && [[ "$(cat "$dest")" == "$content" ]]; then
    return 1
  fi
  printf '%s\n' "$content" | sudo tee "$dest" >/dev/null
}

# Bring the repo to the latest upstream version, discarding local edits to
# tracked files. Untracked machine files that are git-ignored (display layout,
# NVIDIA env, btop settings...) are kept.
sync_repo() {
  command -v git >/dev/null || die "git is required for updates."
  git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    || die "$ROOT is not a git checkout, so it can't be updated. Clone the repo instead."

  local changes
  changes="$(git -C "$ROOT" status --porcelain -- . )"
  if [[ -n "$changes" ]]; then
    warn "Discarding local changes (updates reset repo files to the repo version):"
    printf '%s\n' "$changes" | sed 's/^/    /' >&2
  fi

  if git -C "$ROOT" rev-parse --abbrev-ref --symbolic-full-name '@{u}' >/dev/null 2>&1; then
    log "Pulling the latest version"
    git -C "$ROOT" fetch --prune \
      || die "Couldn't fetch the latest version (offline?). Nothing was changed."
    # Commits made here and never pushed would be lost by the reset: keep
    # them on a branch of their own.
    if [[ -n "$(git -C "$ROOT" rev-list '@{u}..HEAD')" ]]; then
      local keep
      keep="local-$(date +%Y%m%d-%H%M%S)"
      git -C "$ROOT" branch "$keep"
      warn "Commits here that aren't in the repo yet are kept on branch $keep (push them to keep them in the repo):"
      git -C "$ROOT" log --oneline '@{u}..HEAD' | sed 's/^/    /' >&2
    fi
    git -C "$ROOT" reset --hard '@{u}'
  else
    warn "This branch has no upstream; re-applying the current commit without pulling."
    git -C "$ROOT" reset --hard HEAD
  fi
  # Stray files apps created inside linked config folders (ignored files stay).
  git -C "$ROOT" clean -fdq -- dotfiles sddm settings
  log "Repo at $(git -C "$ROOT" log -1 --format='%h %s')"
}

gpu_vendors() {
  lspci -nn | grep -Ei 'vga|3d|display' | tr '[:upper:]' '[:lower:]'
}
