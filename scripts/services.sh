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

# Docker Desktop doesn't start at login (it holds a few GB of RAM for its VM):
# open it from the launcher when you need it. Done once Docker Desktop has
# created its settings (first start), so if you turn "Start Docker Desktop
# when you sign in" back on later, updates leave it on.
DOCKER_MARK="${XDG_STATE_HOME:-$HOME/.local/state}/arch-snrs/docker-autostart-off"
DOCKER_SETTINGS=("$HOME/.docker/desktop/settings-store.json" "$HOME/.docker/desktop/settings.json")
docker_started=false
for f in "${DOCKER_SETTINGS[@]}"; do [[ -f "$f" ]] && docker_started=true; done
if [[ ! -f "$DOCKER_MARK" ]] && $docker_started; then
  systemctl --user disable docker-desktop.service &>/dev/null || true
  for f in "${DOCKER_SETTINGS[@]}"; do
    [[ -f "$f" ]] || continue
    python3 - "$f" <<'PYEOF' || warn "Could not turn off Docker Desktop autostart in $f"
import json, sys
path = sys.argv[1]
with open(path) as fh:
    data = json.load(fh)
data["AutoStart" if path.endswith("settings-store.json") else "autoStart"] = False
with open(path, "w") as fh:
    json.dump(data, fh, indent=2)
PYEOF
  done
  # The plain Docker engine isn't needed at boot either (Docker Desktop has its own).
  for unit in docker.service docker.socket; do
    systemctl is-enabled "$unit" &>/dev/null && sudo systemctl disable "$unit" || true
  done
  mkdir -p "$(dirname "$DOCKER_MARK")" && touch "$DOCKER_MARK"
fi

log "Adding user to common groups"
# kvm: Docker Desktop runs Docker in a small VM.
sudo usermod -aG video,input,audio,kvm "$USER" || true
