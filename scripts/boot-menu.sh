#!/usr/bin/env bash
# GRUB boot menu (only when GRUB is the bootloader): this system first, then
# other Linux systems, then Windows, then system snapshots, and UEFI Firmware
# Settings last; no USB sticks. Rebuilt on every install and update, and by a
# pacman hook after kernel, microcode and GRUB updates. Its colors come from
# the theme step.
# /boot is often the EFI partition, readable only by root: check it with sudo.

if [[ ! -f /etc/default/grub ]] || ! sudo test -d /boot/grub || ! command -v grub-mkconfig >/dev/null; then
  log "GRUB isn't the bootloader; nothing to do"
  return 0
fi

log "GRUB boot menu"
# Lists the firmware's boot entries (Windows, other Linux systems).
[[ -d /sys/firmware/efi ]] && pacman_install efibootmgr
sudo install -m755 "$ROOT/boot/29_arch-snrs-other-systems" /etc/grub.d/29_arch-snrs-other-systems
sudo install -m755 "$ROOT/boot/29_arch-snrs-snapshots" /etc/grub.d/29_arch-snrs-snapshots
sudo install -m755 "$ROOT/boot/arch-snrs-grub-update" /usr/local/bin/arch-snrs-grub-update
sudo install -Dm644 "$ROOT/boot/95-arch-snrs-grub.hook" /etc/pacman.d/hooks/95-arch-snrs-grub.hook

# /etc/default/grub: the theme (graphical output needed; grub-mkconfig leaves
# it out until the theme step has copied theme.txt to /boot), and GRUB's own
# firmware entries off where it puts them (after UEFI Firmware Settings):
# 29_arch-snrs-other-systems lists them earlier instead.
GRUB_DEFAULT_FILE=/etc/default/grub
GRUB_THEME_FILE=/boot/grub/themes/arch-snrs/theme.txt
grub_new="$(sed -e '/^#\?GRUB_THEME=/d' -e '/^#\?GRUB_DISABLE_BOOTNEXT=/d' \
  -e 's/^GRUB_TERMINAL_OUTPUT=.*console.*/#&/' "$GRUB_DEFAULT_FILE")"
grub_new+=$'\nGRUB_THEME="'"$GRUB_THEME_FILE"'"'
grub_new+=$'\nGRUB_DISABLE_BOOTNEXT=true'
sudo_write_if_changed "$GRUB_DEFAULT_FILE" "$grub_new" || true
sudo test -f "$GRUB_THEME_FILE" || warn "GRUB theme isn't in /boot yet; the boot menu keeps its old look"

sudo /usr/local/bin/arch-snrs-grub-update || warn "Could not update the GRUB menu; run: sudo arch-snrs-grub-update"

# The list behind the menu's "Snapshots" entry (Btrfs only; the settings-app
# step installs the tool).
if [[ "$(findmnt -n -o FSTYPE /)" == btrfs && -x /usr/local/bin/arch-snrs-snapshot ]]; then
  sudo /usr/local/bin/arch-snrs-snapshot menu || warn "Snapshots won't be in the boot menu"
fi
