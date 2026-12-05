#!/usr/bin/env bash
# Detect GPU vendor(s) and install matching drivers.

gpus="$(gpu_vendors || true)"
[[ -n "$gpus" ]] || warn "No GPU detected via lspci; skipping GPU drivers"

# Microcode
if grep -qi 'GenuineIntel' /proc/cpuinfo; then
  pacman_install intel-ucode
elif grep -qi 'AuthenticAMD' /proc/cpuinfo; then
  pacman_install amd-ucode
fi

if grep -q 'intel' <<<"$gpus"; then
  log "Intel GPU"
  pacman_install mesa lib32-mesa vulkan-intel lib32-vulkan-intel intel-media-driver
fi

# -w: whole words, or "ati" would match "corporation" (NVIDIA Corporation).
if grep -Eqw 'amd|ati|radeon' <<<"$gpus"; then
  log "AMD GPU"
  pacman_install mesa lib32-mesa vulkan-radeon lib32-vulkan-radeon
fi

if grep -q 'nvidia' <<<"$gpus"; then
  log "NVIDIA GPU"
  # nvidia-open-dkms is REQUIRED for Blackwell (RTX 50xx, e.g. RTX 5080) and
  # suits Turing (RTX 20xx / GTX 16xx) and newer. For older cards, swap for a
  # legacy driver from the AUR. dkms + linux-headers: if you run linux-zen or
  # linux-lts, install the matching -headers package too.
  # Note: Ryzen 9000 CPUs have a small Radeon iGPU, so the AMD branch above
  # also runs. That is harmless; plug your monitor into the RTX card.
  pacman_install linux-headers nvidia-open-dkms nvidia-utils lib32-nvidia-utils nvidia-settings libva-nvidia-driver egl-wayland

  echo 'options nvidia_drm modeset=1 fbdev=1' | sudo tee /etc/modprobe.d/nvidia.conf >/dev/null

  # Early KMS: add modules to mkinitcpio if not already present.
  if ! grep -q 'nvidia_drm' /etc/mkinitcpio.conf; then
    sudo sed -i -E 's/^MODULES=\((.*)\)/MODULES=(\1 nvidia nvidia_modeset nvidia_uvm nvidia_drm)/' /etc/mkinitcpio.conf
    sudo mkinitcpio -P
  fi

  # Marker for the dotfiles step, which then enables dotfiles/optional/nvidia.lua.
  touch "$ROOT/.nvidia-detected"
elif [[ -n "$gpus" ]]; then
  # No NVIDIA card (any more): drop its Hyprland settings. Kept when lspci
  # found no GPU at all, since that says nothing about the card.
  rm -f "$ROOT/.nvidia-detected"
fi

# Hardware video acceleration / diagnostics
pacman_install vulkan-tools libva-utils
