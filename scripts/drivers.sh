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
  # The open kernel modules are REQUIRED for Blackwell (RTX 50xx, e.g. RTX 5080)
  # and suit Turing (RTX 20xx / GTX 16xx) and newer. For older cards, swap for
  # a legacy driver from the AUR.
  # Note: Ryzen 9000 CPUs have a small Radeon iGPU, so the AMD branch above
  # also runs. That is harmless; plug your monitor into the RTX card.
  #
  # Kernel module: Arch's prebuilt one for each kernel it's built for
  # (nvidia-open for `linux`, nvidia-open-lts for `linux-lts`): nothing is
  # compiled here, and kernel updates are quick. Any other kernel (linux-zen,
  # linux-hardened...) needs the DKMS build, compiled on this PC for every
  # kernel (with each kernel's -headers). Games run the same on both.
  kernels="$(cat /usr/lib/modules/*/pkgbase 2>/dev/null | sort -u)"
  if grep -vxE 'linux|linux-lts' <<<"$kernels" | grep -q .; then
    nvidia_pkgs=(nvidia-open-dkms)
    while read -r k; do nvidia_pkgs+=("$k-headers"); done <<<"$kernels"
    nvidia_other=(nvidia-open nvidia-open-lts)
  else
    nvidia_pkgs=()
    grep -qx linux-lts <<<"$kernels" && nvidia_pkgs+=(nvidia-open-lts)
    if grep -qx linux <<<"$kernels" || [[ ${#nvidia_pkgs[@]} -eq 0 ]]; then
      nvidia_pkgs+=(nvidia-open)
    fi
    nvidia_other=(nvidia-open-dkms)
  fi
  # The prebuilt and DKMS modules conflict, and pacman --noconfirm won't
  # remove one for the other (the whole install would stop here). So swap
  # them: download everything first, then remove the old one and install,
  # so the PC is never left without a driver because a download failed.
  # (archinstall installs nvidia-open, which this keeps for `linux`.)
  nvidia_all_pkgs=("${nvidia_pkgs[@]}" nvidia-utils lib32-nvidia-utils nvidia-settings libva-nvidia-driver egl-wayland)
  mapfile -t nvidia_old < <(installed_exact "${nvidia_other[@]}")
  if [[ ${#nvidia_old[@]} -gt 0 ]]; then
    log "Replacing ${nvidia_old[*]} with ${nvidia_pkgs[*]}"
    sudo pacman -Sw --noconfirm --needed "${nvidia_all_pkgs[@]}"
    sudo pacman -Rdd --noconfirm "${nvidia_old[@]}"
  fi
  pacman_install "${nvidia_all_pkgs[@]}"
  # GPU inside Docker containers (CUDA, AI models): `docker run --gpus all` or
  # `--device nvidia.com/gpu=all`, Compose's `gpus: all`. The package's own
  # nvidia-cdi-refresh service (on by default, ordered before Docker) rewrites
  # the GPU description Docker reads (/var/run/cdi/nvidia.yaml) at boot and
  # after driver updates, so nothing to configure here.
  pacman_install nvidia-container-toolkit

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
