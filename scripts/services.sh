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

log "Adding user to common groups"
sudo usermod -aG video,input,audio "$USER" || true
