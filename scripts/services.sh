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
# Up to half of RAM can be compressed swap (about 3x smaller in zstd). It only
# takes memory for what is actually swapped out.
if sudo_write_if_changed /etc/systemd/zram-generator.conf \
     $'[zram0]\nzram-size = ram / 2\ncompression-algorithm = zstd'; then
  sudo systemctl daemon-reload
  sudo systemctl restart systemd-zram-setup@zram0.service || true
fi
# Tuning for zram (Arch Wiki): swap idle memory to zram early instead of
# dropping file cache, and read it back one page at a time.
if sudo_write_if_changed /etc/sysctl.d/99-zram.conf \
     $'vm.swappiness = 180\nvm.watermark_boost_factor = 0\nvm.watermark_scale_factor = 125\nvm.page-cluster = 0'; then
  sudo sysctl --system >/dev/null || true
fi

log "Adding user to common groups"
# kvm: Docker Desktop runs Docker in a small VM.
sudo usermod -aG video,input,audio,kvm "$USER" || true
