#!/usr/bin/env bash
# pacman tweaks, mirrors, full upgrade.

log "Tuning pacman.conf"
sudo sed -i \
  -e 's/^#Color/Color/' \
  -e 's/^#VerbosePkgLists/VerbosePkgLists/' \
  -e 's/^#\?ParallelDownloads.*/ParallelDownloads = 10/' \
  /etc/pacman.conf
grep -q '^ILoveCandy' /etc/pacman.conf || sudo sed -i '/^Color/a ILoveCandy' /etc/pacman.conf

# Enable multilib (32-bit libs for Steam/Wine/GPU drivers).
if grep -q '^#\[multilib\]' /etc/pacman.conf; then
  log "Enabling multilib"
  sudo sed -i '/^#\[multilib\]/,/^#Include/ s/^#//' /etc/pacman.conf
elif ! grep -q '^\[multilib\]' /etc/pacman.conf; then
  log "Adding multilib"
  printf '\n[multilib]\nInclude = /etc/pacman.d/mirrorlist\n' | sudo tee -a /etc/pacman.conf >/dev/null
fi

# Languages: English (system language) and Ukrainian (dates, sorting, spellcheck
# and apps that you switch to Ukrainian).
locales_changed=0
for loc in en_US.UTF-8 uk_UA.UTF-8; do
  if ! grep -q "^${loc} UTF-8" /etc/locale.gen; then
    sudo sed -i "s/^#\s*${loc} UTF-8/${loc} UTF-8/" /etc/locale.gen
    grep -q "^${loc} UTF-8" /etc/locale.gen || echo "${loc} UTF-8" | sudo tee -a /etc/locale.gen >/dev/null
    locales_changed=1
  fi
done
if [[ $locales_changed -eq 1 ]]; then
  log "Generating locales (English, Ukrainian)"
  sudo locale-gen
fi
[[ -f /etc/locale.conf ]] || echo 'LANG=en_US.UTF-8' | sudo tee /etc/locale.conf >/dev/null

refresh_mirrors() {
  log "Refreshing mirrors with reflector"
  sudo reflector --latest 20 --protocol https --sort rate --save /etc/pacman.d/mirrorlist \
    || warn "reflector failed; keeping existing mirrors"
}

# Fastest mirrors before the big download. On a first install reflector
# isn't there yet: the upgrade uses archinstall's mirrors, then they're refreshed.
mirrors_refreshed=false
if command -v reflector >/dev/null; then
  refresh_mirrors
  mirrors_refreshed=true
fi

# Upgrade (this also syncs the package databases, including multilib).
log "Full system upgrade"
sudo pacman -Syu --noconfirm
pacman_install base-devel git curl pciutils reflector
$mirrors_refreshed || refresh_mirrors
