#!/usr/bin/env bash
# PipeWire audio stack + Bluetooth.

log "Audio: PipeWire"
# jack2 (pulled in as a dependency on some systems) conflicts with pipewire-jack;
# remove it without its dependents, pipewire-jack provides the same "jack".
if pacman -Qq jack2 >/dev/null 2>&1; then
  log "Replacing jack2 with pipewire-jack"
  sudo pacman -Rdd --noconfirm jack2
fi
pacman_install \
  pipewire pipewire-alsa pipewire-pulse pipewire-jack wireplumber \
  alsa-utils alsa-firmware sof-firmware pavucontrol playerctl

# Make sure PulseAudio isn't fighting PipeWire.
sudo pacman -Rns --noconfirm pulseaudio pulseaudio-bluetooth 2>/dev/null || true

systemctl --user enable --now pipewire.socket pipewire-pulse.socket wireplumber.service || \
  warn "Could not enable user audio services now (no user session?). They'll be socket-activated on login."

log "Bluetooth"
pacman_install bluez bluez-utils blueman
sudo systemctl enable --now bluetooth.service

# Power on adapter at boot and keep it discoverable-friendly.
sudo sed -i 's/^#\?AutoEnable=.*/AutoEnable=true/' /etc/bluetooth/main.conf
grep -q '^AutoEnable=true' /etc/bluetooth/main.conf || \
  printf '\n[Policy]\nAutoEnable=true\n' | sudo tee -a /etc/bluetooth/main.conf >/dev/null
