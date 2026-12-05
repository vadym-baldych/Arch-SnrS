#!/usr/bin/env bash
# System services and tweaks.

log "Enabling services"
sudo systemctl enable --now NetworkManager.service
sudo systemctl enable --now fstrim.timer
sudo systemctl enable --now paccache.timer
sudo systemctl enable --now systemd-timesyncd.service
sudo systemctl enable --now ufw.service
sudo systemctl enable --now power-profiles-daemon.service
sudo systemctl enable --now tailscaled.service
sudo systemctl enable sddm.service

log "Firewall (ufw): deny incoming, allow outgoing"
sudo ufw default deny incoming
sudo ufw default allow outgoing
# Tailscale: trust traffic from your own tailnet; UDP 41641 lets devices
# connect directly instead of through a relay.
sudo ufw allow in on tailscale0 comment 'Tailscale'
sudo ufw allow 41641/udp comment 'Tailscale direct connections'
sudo ufw --force enable

log "zram (compressed swap in RAM)"
if sudo_write_if_changed /etc/systemd/zram-generator.conf \
     $'[zram0]\nzram-size = min(ram / 2, 8192)\ncompression-algorithm = zstd'; then
  sudo systemctl daemon-reload
  sudo systemctl restart systemd-zram-setup@zram0.service || true
fi
# An earlier version tuned swapping for zram here; that's undone (kernel defaults).
if [[ -f /etc/sysctl.d/99-zram.conf ]]; then
  sudo rm -f /etc/sysctl.d/99-zram.conf
  sudo sysctl -q vm.swappiness=60 vm.watermark_boost_factor=15000 \
    vm.watermark_scale_factor=10 vm.page-cluster=3 || true
fi

# Windows (NTFS) drives mounted from the file manager or Disks: use the fast
# ntfs3 kernel driver (ntfs-3g only as a fallback), owned by you, UTF-8 file
# names (Cyrillic etc.), with space preallocated as files grow (less
# fragmentation for big game files).
log "NTFS mount options"
sudo install -d /etc/udisks2
sudo_write_if_changed /etc/udisks2/mount_options.conf \
  $'# Written by Arch-SnrS (scripts/services.sh).\n[defaults]\nntfs_drivers=ntfs3,ntfs\nntfs:ntfs3_defaults=uid=$UID,gid=$GID,iocharset=utf8,prealloc' || true

# Docker: the engine starts the first time something uses it (docker.socket),
# so it costs nothing until then. The docker group lets you run `docker`
# without sudo (note: that is as powerful as root).
sudo systemctl enable docker.socket
getent group docker >/dev/null && sudo usermod -aG docker "$USER"
# Left by the Docker Desktop setup this repo used before.
rm -f "${XDG_STATE_HOME:-$HOME/.local/state}/arch-snrs/docker-autostart-off"

log "Adding user to common groups"
sudo usermod -aG video,input,audio "$USER" || true
