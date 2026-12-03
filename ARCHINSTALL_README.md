# Installing Arch Linux for Arch-SnrS

How to install the base Arch Linux system so that `./install.sh` can take over without conflicts. The short version: **install a minimal system with NetworkManager and a sudo user, and let this repo add everything else** (desktop, drivers, login screen, apps).

Written for the `archinstall` guided installer. A manual install works too, see [Manual install](#manual-install).

## Contents

- [Before you start](#before-you-start)
- [1. Make a USB stick](#1-make-a-usb-stick)
- [2. Boot and connect to the internet](#2-boot-and-connect-to-the-internet)
- [3. archinstall settings](#3-archinstall-settings)
- [4. First boot: run Arch-SnrS](#4-first-boot-run-arch-snrs)
- [What would conflict, and why](#what-would-conflict-and-why)
- [Manual install](#manual-install)
- [Fixing an install that already conflicts](#fixing-an-install-that-already-conflicts)

## Before you start

In the BIOS/UEFI setup (usually `Del` or `F2` at power-on):

| Setting | Set to | Why |
|---|---|---|
| Boot mode | **UEFI** (not Legacy/CSM) | archinstall's defaults and both bootloaders expect it |
| Secure Boot | **Off** | The NVIDIA driver (`nvidia-open-dkms`) is built on your PC and isn't signed |
| Fast Boot (Windows dual boot) | Off in Windows power settings | Otherwise Windows keeps its disk locked |

Plug the monitor into the **graphics card** (RTX 5080), not the motherboard: the Ryzen 9000 has a small built-in GPU too.

Back up anything on the disk you install to. The installer erases it.

## 1. Make a USB stick

1. Download the ISO from [archlinux.org/download](https://archlinux.org/download/).
2. Write it to a USB stick (all data on the stick is erased):
   - **Any system:** [balenaEtcher](https://etcher.balena.io/) or [Ventoy](https://www.ventoy.net/).
   - **macOS terminal:** find the stick with `diskutil list` (e.g. `/dev/disk4`; double-check the size so you don't pick your Mac's disk), then:

     ```bash
     diskutil unmountDisk /dev/disk4
     ```

     ```bash
     sudo dd if=archlinux-x86_64.iso of=/dev/rdisk4 bs=4m status=progress
     ```

## 2. Boot and connect to the internet

Boot from the stick (boot menu key is usually `F8`, `F11` or `F12`) and pick "Arch Linux install medium".

- **Ethernet:** works automatically.
- **Wi-Fi:** find the device name with `iwctl device list` (usually `wlan0`), then connect. It asks for the password:

  ```bash
  iwctl station wlan0 connect "Your-Network"
  ```

Check with `ping -c 3 archlinux.org`, then start the installer:

```bash
archinstall
```

## 3. archinstall settings

Go through the menu top to bottom. **Bold** rows matter for Arch-SnrS; the rest are up to you.

| Menu entry | Choose | Notes |
|---|---|---|
| Archinstall language | English | Only the installer's language |
| Locales | Keyboard `us`, locale `en_US.UTF-8` | Arch-SnrS adds Ukrainian (layout and locale) itself |
| Mirrors and repositories | Your region. Optional repositories: **multilib** | multilib is for Steam and 32-bit drivers. Optional: Arch-SnrS enables it anyway |
| Disk configuration | "Use a best-effort default partition layout", your disk, **btrfs** or **ext4** | btrfs gives snapshots; ext4 is simpler. Both work |
| Swap | **Swap on zram: enabled** (the default) | Arch-SnrS writes its own zram settings; no conflict |
| Bootloader | **systemd-boot** (or GRUB) | Both work. Dual booting Windows on another disk: GRUB finds it more easily |
| Kernels | **`linux`** (the default) | The NVIDIA driver is built for this kernel. If you add `linux-zen` or `linux-lts`, also install its `-headers` package later |
| Additional firmware | Default | |
| Hostname | Any name for the PC | |
| Authentication | **Create a user and make it a superuser (sudo)**. Root password: optional | `install.sh` must run as a normal user with sudo |
| **Profile** | **Type: Minimal** | **Don't pick Desktop**, not even Hyprland. See [below](#what-would-conflict-and-why) |
| Applications → Audio | **pipewire**, or "No audio server" | **Never pulseaudio** |
| Applications → Bluetooth | Either | Arch-SnrS installs and enables Bluetooth |
| **Network configuration** | **NetworkManager** | Arch-SnrS uses NetworkManager (Wi-Fi in the bar and Settings). Don't choose "Copy ISO network configuration" or manual setup |
| Pacman | Default | Arch-SnrS turns on parallel downloads and colors |
| Additional packages | **`git`** | Needed to download this repo |
| Timezone | Yours, e.g. `Europe/Kyiv` | |
| Automatic time sync (NTP) | Enabled | |

Then choose **Install**. When it finishes, say **no** to chrooting into the new system and reboot:

```bash
reboot
```

Remove the USB stick when the screen goes dark.

## 4. First boot: run Arch-SnrS

You get a text login. Log in as **your user** (not root).

Connect to Wi-Fi if you're not on Ethernet (NetworkManager is already running):

```bash
nmcli --ask device wifi connect "Your-Network"
```

Then download and run the installer:

```bash
git clone https://github.com/vadym-baldych/Arch-SnrS.git ~/Arch-SnrS
```

```bash
cd ~/Arch-SnrS && ./install.sh
```

It asks for your password once, then runs for 10-20 minutes. Reboot when it says "Done", and the login screen appears. Next steps are in the main [README](README.md): signing in to Tailscale, picking a wallpaper and theme, and so on.

## What would conflict, and why

| If you choose... | What goes wrong | Choose instead |
|---|---|---|
| A **Desktop** profile (GNOME, KDE, Hyprland, Sway...) | Installs a second desktop, its own login screen (gdm, sddm with another theme, ly...) and configs that clash with Arch-SnrS's. With archinstall's Hyprland profile you'd get a different Hyprland setup, possibly with a different greeter | **Minimal** |
| archinstall's **graphics driver** (only offered with a desktop profile) | Arch-SnrS picks drivers by detecting your hardware (`nvidia-open-dkms` for the RTX 5080 and 50-series). A different NVIDIA package conflicts with it | Nothing: Minimal doesn't ask |
| A **greeter** (login screen) | Arch-SnrS installs SDDM with its own theme; two display managers fight over the screen | Nothing: Minimal doesn't ask |
| **pulseaudio** | Arch-SnrS uses PipeWire | pipewire or none |
| Network: "Copy ISO network configuration" / manual / systemd-networkd | Two network managers fight over the connection, and the bar and Settings can't control Wi-Fi | **NetworkManager** |
| A **root-only** install (no user) | `install.sh` refuses to run as root | A user with sudo |
| Kernel other than `linux`, without headers | The NVIDIA driver can't build, so you get no picture after login | `linux`, or install `linux-zen-headers` / `linux-lts-headers` |
| Secure Boot on | The NVIDIA module won't load | Secure Boot off |

## Manual install

Following the [Arch Wiki installation guide](https://wiki.archlinux.org/title/Installation_guide) instead? Arch-SnrS needs the system to end up like this:

- **Packages:** `base`, `linux`, `linux-firmware`, `amd-ucode` (Intel CPU: `intel-ucode`), `networkmanager`, `sudo`, `git`, a text editor. Nothing graphical.
- **Network:** `systemctl enable NetworkManager`.
- **Locale:** `en_US.UTF-8` generated, and `LANG=en_US.UTF-8` in `/etc/locale.conf`.
- **User:** a normal user in the `wheel` group, with `%wheel ALL=(ALL:ALL) ALL` enabled via `EDITOR=nano visudo`.
- **Bootloader:** systemd-boot or GRUB installed and working.
- **Not installed:** any display manager, desktop environment, PulseAudio, or NVIDIA driver.

Then follow [4. First boot](#4-first-boot-run-arch-snrs).

## Fixing an install that already conflicts

Already installed with a desktop profile? You don't need to reinstall:

1. Turn off any other login screen before running `install.sh` (it enables SDDM). See which one is active:

   ```bash
   systemctl status display-manager --no-pager | head -1
   ```

   Then disable that one, for example `sudo systemctl disable gdm` (or `lightdm`, `ly`). If it's already `sddm`, leave it.

2. NVIDIA: list installed NVIDIA kernel drivers:

   ```bash
   pacman -Qq | grep -E '^nvidia(-open|-lts)?$'
   ```

   Remove each one it prints so `nvidia-open-dkms` can install, for example `sudo pacman -Rdd nvidia-open`. Leave `nvidia-utils` and other `nvidia-*` libraries.

3. Network: if `iwd` or `systemd-networkd` manages the connection instead of NetworkManager, switch over (disable only the ones you have):

   ```bash
   sudo systemctl disable systemd-networkd
   ```

   ```bash
   sudo systemctl enable NetworkManager
   ```

   Reboot afterwards so only NetworkManager is running.

4. Run `./install.sh`. It replaces PulseAudio and jack2 by itself. An archinstall Hyprland config in `~/.config/hypr` is backed up as `hypr.bak.<time>` and replaced.

5. The other desktop's packages can stay. They just add entries to the session menu on the login screen. Remove them with `pacman -Rns` if you want a clean system.
