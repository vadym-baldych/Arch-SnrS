# Software list

Everything this repo installs on the PC, grouped by what it's for.

- **Source** is the file that installs it. To add or remove software, edit that file and this list together.
- `tests/check_software_list.py` checks that the two match; run it before committing.
- To uninstall something, move it to `packages/removed.txt` and to [Removed](#removed) at the end of this file.

Sources: official repos (pacman) unless marked **AUR**. Drivers marked *Intel*, *AMD* or *NVIDIA* are installed only when that hardware is detected.

## Contents

- [Base system and package management](#base-system-and-package-management)
- [Drivers and hardware](#drivers-and-hardware)
- [Audio](#audio)
- [Bluetooth](#bluetooth)
- [Network and security](#network-and-security)
- [Desktop: Hyprland](#desktop-hyprland)
- [Bar, launcher, notifications, power menu](#bar-launcher-notifications-power-menu)
- [Wallpaper](#wallpaper)
- [Screenshots, clipboard, colors](#screenshots-clipboard-colors)
- [Look and theming](#look-and-theming)
- [Fonts](#fonts)
- [Languages](#languages)
- [App toolkit support](#app-toolkit-support)
- [Terminal and shell](#terminal-and-shell)
- [Command-line tools](#command-line-tools)
- [Files and storage](#files-and-storage)
- [Open-on-click apps](#open-on-click-apps)
- [Internet and productivity](#internet-and-productivity)
- [Chat](#chat)
- [Email](#email)
- [Recording and streaming](#recording-and-streaming)
- [Development](#development)
- [AI](#ai)
- [Game development](#game-development)
- [Power and memory](#power-and-memory)
- [Gaming](#gaming)
- [Built into this repo](#built-into-this-repo)
- [Removed](#removed)

## Base system and package management

| Package | What it is | Source |
|---|---|---|
| `base-devel` | Compilers and build tools (needed for AUR packages) | `scripts/base.sh`, `packages/pacman.txt` |
| `git` | Version control; also pulls this repo on updates | `scripts/base.sh`, `packages/pacman.txt` |
| `curl` | Downloads from the command line | `scripts/base.sh`, `packages/pacman.txt` |
| `reflector` | Picks the fastest pacman mirrors | `scripts/base.sh`, `packages/pacman.txt` |
| `pacman-contrib` | pacman helpers; weekly package cache cleanup (`paccache`) | `packages/pacman.txt` |
| `paru-bin` | AUR helper (**AUR**, built by the installer) | `scripts/aur.sh` |
| `efibootmgr` | Reads the firmware's boot entries, which the GRUB menu lists (Windows, other Linux systems; UEFI + GRUB only) | `scripts/boot-menu.sh` |
| `btrfs-progs` | Btrfs tools, used by Settings → System snapshots (only when the system is on Btrfs) | `scripts/settings-app.sh` |

## Drivers and hardware

| Package | What it is | Source |
|---|---|---|
| `amd-ucode` | CPU microcode updates (*AMD CPU*) | `scripts/drivers.sh` |
| `intel-ucode` | CPU microcode updates (*Intel CPU*) | `scripts/drivers.sh` |
| `nvidia-open` | NVIDIA open kernel driver, prebuilt for the `linux` kernel; required for RTX 50 (*NVIDIA*) | `scripts/drivers.sh` |
| `nvidia-open-lts` | The same driver prebuilt for `linux-lts` (*NVIDIA, when `linux-lts` is installed*) | `scripts/drivers.sh` |
| `nvidia-open-dkms` | The same driver compiled on your PC, with each kernel's `-headers`; used instead of the two above only when another kernel (`linux-zen`...) is installed (*NVIDIA*) | `scripts/drivers.sh` |
| `nvidia-utils` | NVIDIA OpenGL/Vulkan userspace (*NVIDIA*) | `scripts/drivers.sh` |
| `lib32-nvidia-utils` | 32-bit NVIDIA libraries for Steam/Wine (*NVIDIA*) | `scripts/drivers.sh` |
| `nvidia-settings` | NVIDIA control panel (*NVIDIA*) | `scripts/drivers.sh` |
| `libva-nvidia-driver` | Hardware video decoding on NVIDIA (*NVIDIA*) | `scripts/drivers.sh` |
| `egl-wayland` | NVIDIA EGL support for Wayland (*NVIDIA*) | `scripts/drivers.sh` |
| `nvidia-container-toolkit` | GPU inside Docker containers, for CUDA and AI models (`docker run --gpus all`, Compose `gpus: all`); keeps Docker's GPU description up to date after driver updates by itself (*NVIDIA*) | `scripts/drivers.sh` |
| `mesa` | Open-source OpenGL and VA-API video decoding (*AMD / Intel GPU*) | `scripts/drivers.sh` |
| `lib32-mesa` | 32-bit Mesa for Steam/Wine (*AMD / Intel GPU*) | `scripts/drivers.sh` |
| `vulkan-radeon` | Vulkan driver (*AMD GPU*) | `scripts/drivers.sh` |
| `lib32-vulkan-radeon` | 32-bit Vulkan driver (*AMD GPU*) | `scripts/drivers.sh` |
| `vulkan-intel` | Vulkan driver (*Intel GPU*) | `scripts/drivers.sh` |
| `lib32-vulkan-intel` | 32-bit Vulkan driver (*Intel GPU*) | `scripts/drivers.sh` |
| `intel-media-driver` | Hardware video decoding (*Intel GPU*) | `scripts/drivers.sh` |
| `vulkan-tools` | `vulkaninfo`, to check the Vulkan setup | `scripts/drivers.sh` |
| `libva-utils` | `vainfo`, to check hardware video decoding | `scripts/drivers.sh` |
| `pciutils` | `lspci` (used to detect the GPU) | `scripts/base.sh`, `packages/pacman.txt` |
| `usbutils` | `lsusb` | `packages/pacman.txt` |
| `lm_sensors` | CPU/board temperature sensors | `packages/pacman.txt` |
| `brightnessctl` | Laptop screen brightness keys | `packages/hyprland.txt` |

## Audio

| Package | What it is | Source |
|---|---|---|
| `pipewire` | Audio/video server | `scripts/audio-bluetooth.sh` |
| `pipewire-alsa` | ALSA apps through PipeWire | `scripts/audio-bluetooth.sh` |
| `pipewire-pulse` | PulseAudio apps through PipeWire | `scripts/audio-bluetooth.sh` |
| `pipewire-jack` | JACK (pro audio) apps through PipeWire | `scripts/audio-bluetooth.sh` |
| `wireplumber` | PipeWire session manager (`wpctl`) | `scripts/audio-bluetooth.sh` |
| `alsa-utils` | Low-level sound tools (`alsamixer`) | `scripts/audio-bluetooth.sh` |
| `alsa-firmware` | Firmware for some sound cards | `scripts/audio-bluetooth.sh` |
| `sof-firmware` | Firmware for modern laptop/onboard audio | `scripts/audio-bluetooth.sh` |
| `pavucontrol` | Sound devices and per-app volume (Settings → Sound devices) | `scripts/audio-bluetooth.sh` |
| `playerctl` | Media keys and the bar's player controls | `scripts/audio-bluetooth.sh` |
| `lib32-pipewire` | 32-bit PipeWire for games | `packages/gaming.txt` |
| `lib32-libpulse` | 32-bit PulseAudio client for games | `packages/gaming.txt` |

## Bluetooth

| Package | What it is | Source |
|---|---|---|
| `bluez` | Bluetooth stack | `scripts/audio-bluetooth.sh` |
| `bluez-utils` | `bluetoothctl` | `scripts/audio-bluetooth.sh` |
| `blueman` | Bluetooth pairing app (the bar's Bluetooth icon opens it) | `scripts/audio-bluetooth.sh` |

## Network and security

| Package | What it is | Source |
|---|---|---|
| `networkmanager` | Network connections (Wi-Fi, Ethernet, VPN) | `packages/pacman.txt` |
| `network-manager-applet` | Tray icon and connection editor | `packages/pacman.txt` |
| `ufw` | Firewall (blocks incoming connections) | `packages/pacman.txt` |
| `tailscale` | Private network between your devices (WireGuard VPN); `tailscaled` service enabled | `packages/pacman.txt` |
| `openssh` | SSH client and server | `packages/pacman.txt` |
| `wget` | Downloads from the command line | `packages/pacman.txt` |
| `rsync` | Fast file sync and copy | `packages/pacman.txt` |
| `bind` | DNS tools (`dig`, `nslookup`) | `packages/pacman.txt` |

## Desktop: Hyprland

| Package | What it is | Source |
|---|---|---|
| `hyprland` | Tiling Wayland compositor (the desktop) | `packages/hyprland.txt` |
| `uwsm` | Starts Hyprland as a systemd session | `packages/hyprland.txt` |
| `hyprlock` | Lock screen | `packages/hyprland.txt` |
| `hypridle` | Locks and turns screens off when idle | `packages/hyprland.txt` |
| `hyprpolkitagent` | Password prompts for admin actions | `packages/hyprland.txt` |
| `hyprsunset` | Night light | `packages/hyprland.txt` |
| `xdg-desktop-portal-hyprland` | Screen sharing, screenshots for apps | `packages/hyprland.txt` |
| `xdg-desktop-portal-gtk` | File chooser dialogs for apps | `packages/hyprland.txt` |
| `xorg-xrandr` | Tells XWayland which monitor is the main one, so Windows games render at its resolution | `packages/hyprland.txt` |
| `polkit` | Permission system for admin actions | `packages/pacman.txt` |
| `sddm` | Login screen | `packages/pacman.txt` |
| `xdg-user-dirs` | Creates Documents, Downloads, Pictures... | `packages/pacman.txt` |
| `xdg-utils` | `xdg-open`, `xdg-mime` (default apps) | `packages/pacman.txt` |

## Bar, launcher, notifications, power menu

| Package | What it is | Source |
|---|---|---|
| `waybar` | Top bar | `packages/hyprland.txt` |
| `fuzzel-arch-snrs` | fuzzel, the app launcher and pick lists (clipboard, themes, power menu), with our mouse patch: the wheel scrolls the list, small mouse movements don't move the selection ([MAINTAINING.md](MAINTAINING.md)) | `packages/fuzzel-arch-snrs/`, `scripts/packages.sh` |
| `fuzzel` | The unpatched launcher from the official repos: only if `fuzzel-arch-snrs` fails to build and there's no other launcher | `scripts/packages.sh` |
| `mako` | Notifications | `packages/hyprland.txt` |

## Wallpaper

| Package | What it is | Source |
|---|---|---|
| `awww` | Draws the wallpaper; fades smoothly when you change it | `packages/hyprland.txt` |
| `waypaper` | Wallpaper picker (Settings → Wallpaper) (**AUR**) | `packages/aur.txt` |

## Screenshots, clipboard, colors

| Package | What it is | Source |
|---|---|---|
| `grim` | Takes screenshots | `packages/hyprland.txt` |
| `slurp` | Selects a screen area | `packages/hyprland.txt` |
| `swappy` | Annotates screenshots | `packages/hyprland.txt` |
| `wl-clipboard` | Copy/paste from the command line | `packages/hyprland.txt` |
| `libnotify` | `notify-send`: the "Screenshot copied / saved" messages | `packages/hyprland.txt` |
| `cliphist` | Clipboard history (`SUPER + SHIFT + V`), shown with image previews | `packages/hyprland.txt` |
| `ffmpeg` | Makes the image thumbnails in the clipboard history | `packages/hyprland.txt` |
| `hyprpicker` | Color picker (`SUPER + SHIFT + C`, accent from screen) | `packages/hyprland.txt` |

## Look and theming

| Package | What it is | Source |
|---|---|---|
| `adw-gtk-theme` | libadwaita look for GTK3 apps | `packages/hyprland.txt` |
| `papirus-icon-theme` | Icon theme | `packages/hyprland.txt` |
| `papirus-folders` | Recolors Papirus folders to match the theme (**AUR**) | `packages/aur.txt` |
| `adwaita-icon-theme` | Fallback icons and cursor | `packages/hyprland.txt` |
| `nwg-look` | GTK theme, icons, cursor, fonts (Settings → Appearance) | `packages/hyprland.txt` |
| `qt6ct` | Qt 6 app appearance (Settings → Qt appearance) | `packages/hyprland.txt` |
| `qt6-imageformats` | Lets the login screen show .webp/.tiff wallpapers | `packages/hyprland.txt` |
| `cava` | Audio visualizer in the terminal | `packages/hyprland.txt` |

## Fonts

| Package | What it is | Source |
|---|---|---|
| `ttf-jetbrains-mono-nerd` | Main UI and terminal font, with icons | `packages/fonts.txt` |
| `noto-fonts` | General text font | `packages/fonts.txt` |
| `noto-fonts-cjk` | Chinese, Japanese, Korean | `packages/fonts.txt` |
| `noto-fonts-emoji` | Emoji | `packages/fonts.txt` |
| `ttf-liberation` | Arial/Times/Courier-compatible fonts for documents | `packages/fonts.txt` |

## Languages

English (system language) and Ukrainian. Keyboard: `SUPER + Space` or the EN/UA button in the bar switches; locales are generated by `scripts/base.sh`.

| Package | What it is | Source |
|---|---|---|
| `hunspell` | Spellchecker used by LibreOffice and browsers | `packages/pacman.txt` |
| `hunspell-en_us` | English spellcheck dictionary | `packages/pacman.txt` |
| `hunspell-uk` | Ukrainian spellcheck dictionary (**AUR**) | `packages/aur.txt` |
| `libreoffice-fresh-uk` | Ukrainian LibreOffice language pack | `packages/pacman.txt` |

## App toolkit support

| Package | What it is | Source |
|---|---|---|
| `gtk3` | GTK 3 toolkit | `packages/hyprland.txt` |
| `gtk-layer-shell` | Lets a GTK 3 program draw over the desktop (the `ALT + Tab` overlay) | `packages/hyprland.txt` |
| `gtk4` | GTK 4 toolkit | `packages/hyprland.txt` |
| `libadwaita` | GNOME-style widgets (Settings app) | `packages/hyprland.txt` |
| `qt6-wayland` | Wayland support for Qt 6 apps | `packages/hyprland.txt` |
| `python-gobject` | Python bindings for GTK (Settings app) | `packages/hyprland.txt` |
| `python-cairo` | Drawing in Python (Settings → Displays map) | `packages/hyprland.txt` |

## Terminal and shell

| Package | What it is | Source |
|---|---|---|
| `kitty` | Terminal | `packages/hyprland.txt` |
| `zsh` | Shell (set as login shell) | `packages/pacman.txt` |
| `zsh-autosuggestions` | Suggests commands from history | `packages/pacman.txt` |
| `zsh-syntax-highlighting` | Colors commands as you type | `packages/pacman.txt` |
| `starship` | Prompt | `packages/pacman.txt` |
| `tmux` | Terminal multiplexer | `packages/pacman.txt` |
| `fastfetch` | System info (`ff`; in kitty with the Arch logo as a picture in the theme colors) | `packages/pacman.txt` |
| `librsvg` | `rsvg-convert`: draws the fastfetch logo picture when the theme changes, and the clipboard picker's small icons | `packages/pacman.txt` |

## Command-line tools

| Package | What it is | Source |
|---|---|---|
| `nano` | Simple terminal text editor (the default `EDITOR`) | `packages/pacman.txt` |
| `htop` | Process viewer | `packages/pacman.txt` |
| `btop` | Process and resource monitor | `packages/pacman.txt` |
| `nvtop` | GPU monitor: load, VRAM, temperature, per-app usage (click the GPU in the bar) | `packages/hyprland.txt` |
| `ripgrep` | Fast text search (`rg`) | `packages/pacman.txt` |
| `fd` | Fast file search | `packages/pacman.txt` |
| `fzf` | Fuzzy finder | `packages/pacman.txt` |
| `bat` | `cat` with syntax highlighting | `packages/pacman.txt` |
| `eza` | Modern `ls` | `packages/pacman.txt` |
| `zoxide` | Smart `cd` (`z`) | `packages/pacman.txt` |
| `jq` | JSON processor | `packages/pacman.txt` |
| `man-db` | `man` pages | `packages/pacman.txt` |
| `man-pages` | Linux manual pages | `packages/pacman.txt` |
| `tldr` | Short command examples | `packages/pacman.txt` |
| `github-cli` | GitHub from the terminal (`gh`) | `packages/pacman.txt` |
| `unzip` | Extract .zip | `packages/pacman.txt` |
| `zip` | Create .zip | `packages/pacman.txt` |
| `7zip` | 7-Zip archives (`7z`) | `packages/pacman.txt` |

## Files and storage

| Package | What it is | Source |
|---|---|---|
| `thunar` | File manager | `packages/pacman.txt` |
| `thunar-archive-plugin` | Extract/compress from the right-click menu | `packages/pacman.txt` |
| `thunar-volman` | Auto-mount USB drives and phones | `packages/pacman.txt` |
| `thunar-media-tags-plugin` | Music tags and bulk rename | `packages/pacman.txt` |
| `tumbler` | Thumbnails | `packages/pacman.txt` |
| `ffmpegthumbnailer` | Video thumbnails | `packages/pacman.txt` |
| `poppler-glib` | PDF thumbnails | `packages/pacman.txt` |
| `file-roller` | Archive manager | `packages/pacman.txt` |
| `gvfs` | Trash, network and removable drives in the file manager | `packages/pacman.txt` |
| `gvfs-mtp` | Android phones | `packages/pacman.txt` |
| `gvfs-smb` | Windows/Samba network shares | `packages/pacman.txt` |
| `gvfs-afc` | iPhones | `packages/pacman.txt` |
| `udisks2` | Mounting drives without root | `packages/pacman.txt` |
| `ntfs-3g` | Windows (NTFS) drives | `packages/pacman.txt` |
| `ntfsprogs` | Format and resize NTFS partitions (used by GParted) | `packages/pacman.txt` |
| `exfatprogs` | exFAT drives (SD cards, USB sticks) | `packages/pacman.txt` |
| `dosfstools` | FAT drives | `packages/pacman.txt` |
| `gnome-disk-utility` | Disks: format, mount, check health (SMART), benchmark, create and restore disk images | `packages/pacman.txt` |
| `gparted` | Partition editor, like Windows Disk Management: create, delete, resize, move partitions | `packages/pacman.txt` |
| `xorg-xhost` | Lets GParted (runs as root) show its window on Wayland | `packages/pacman.txt` |

## Open-on-click apps

Set as the default for their file types by `scripts/default-apps.sh`.

| Package | What it is | Source |
|---|---|---|
| `loupe` | Images (arrow keys browse the folder) | `packages/pacman.txt` |
| `mpv` | Video | `packages/pacman.txt` |
| `audacious` | Music | `packages/pacman.txt` |
| `zathura` | PDF and EPUB | `packages/pacman.txt` |
| `zathura-pdf-mupdf` | PDF/EPUB support for zathura | `packages/pacman.txt` |
| `libreoffice-fresh` | Word, Excel, PowerPoint and ODF documents | `packages/pacman.txt` |
| `mousepad` | Plain text, configs, logs | `packages/pacman.txt` |

## Internet and productivity

| Package | What it is | Source |
|---|---|---|
| `librewolf` | Privacy-focused Firefox fork: no telemetry, uBlock Origin built in | `packages/pacman.txt` |
| `google-chrome` | Google Chrome web browser, the default (change in Settings → Default browser) (**AUR**; Google's official build). Also runs Notion as an app window (Notion in the launcher) | `packages/aur.txt` |

## Chat

| Package | What it is | Source |
|---|---|---|
| `discord` | Discord: voice, video and text chat | `packages/pacman.txt` |
| `telegram-desktop` | Telegram | `packages/pacman.txt` |

## Email

| Package | What it is | Source |
|---|---|---|
| `thunderbird` | Email, calendar and contacts; opens email links (`mailto:`) | `packages/pacman.txt` |

## Recording and streaming

| Package | What it is | Source |
|---|---|---|
| `obs-studio` | OBS Studio: screen recording and live streaming; captures the screen through the Hyprland portal, encodes on the GPU (NVENC) | `packages/pacman.txt` |

## Development

| Package | What it is | Source |
|---|---|---|
| `visual-studio-code-bin` | VS Code, Microsoft's build with its extension marketplace (**AUR**; Microsoft's official release repackaged) | `packages/aur.txt` |
| `sourcegit-bin` | SourceGit: Git GUI with a commit graph, staging by line or hunk, merge, rebase, cherry-pick, stash, worktrees, blame (**AUR**; free and open source, MIT; the project's own release build) | `packages/aur.txt` |
| `lazygit` | Git in the terminal: staging, rebase, cherry-pick, branches by keyboard (`lazygit`; `<space>gg` in LazyVim) | `packages/pacman.txt` |
| `neovim` | Neovim (`nvim`), set up as LazyVim: a starter config copied once into `~/.config/nvim` | `packages/pacman.txt` |
| `tree-sitter-cli` | Builds Neovim's syntax parsers (LazyVim needs it) | `packages/pacman.txt` |
| `cmake` | C/C++ build system | `packages/pacman.txt` |
| `python` | Python | `packages/pacman.txt` |
| `python-pip` | Python package installer | `packages/pacman.txt` |
| `nodejs` | JavaScript runtime | `packages/pacman.txt` |
| `npm` | JavaScript package manager | `packages/pacman.txt` |
| `rustup` | Rust toolchain installer | `packages/pacman.txt` |
| `go` | Go | `packages/pacman.txt` |
| `docker` | Containers; the engine starts on first use (`docker.socket`), and you're in the `docker` group (no sudo needed); published ports listen on this PC only (`"ip": "127.0.0.1"` in `/etc/docker/daemon.json`) | `packages/pacman.txt` |
| `docker-compose` | `docker compose`: multi-container apps from a compose file | `packages/pacman.txt` |
| `docker-buildx` | `docker buildx`: the build backend `docker build` uses | `packages/pacman.txt` |
| `lazydocker` | Docker in the terminal (`lazydocker`): containers, images, volumes, logs and stats; start, stop, restart and remove by keyboard | `packages/pacman.txt` |

## AI

What AI coding agents need. The agents themselves are optional.

| Package | What it is | Source |
|---|---|---|
| `bubblewrap` | Sandbox (`bwrap`) that AI coding agents run their commands in: writes only in the project, network only to allowed sites (Claude Code's `/sandbox`, VS Code's agent sandbox); unused until you turn one on | `packages/pacman.txt` |
| `socat` | Relays a sandboxed command's allowed network traffic to the agent's filtering proxy (needed with `bubblewrap`) | `packages/pacman.txt` |

### Optional AI CLIs

Not installed by the installer: **Settings → CLIs** installs each with one click, or removes it with all its data (`settings/ai_clis.py`). Updates (`./update.sh`) only update the ones you have.

| CLI package | What it is | Source |
|---|---|---|
| `claude-code` | Claude Code: Anthropic's coding agent (`claude`) (**AUR**; Anthropic's official build) | `settings/ai_clis.py` |
| `opencode` | OpenCode: open-source coding agent (`opencode`); connects to any model provider, including models you run yourself (Ollama, llama.cpp, LM Studio, vLLM: anything with an OpenAI-compatible API) | `settings/ai_clis.py` |
| `openai-codex` | Codex: OpenAI's coding agent (`codex`) | `settings/ai_clis.py` |
| `github-copilot-cli-bin` | GitHub Copilot CLI (`copilot`) (**AUR**; GitHub's official build) | `settings/ai_clis.py` |
| `antigravity-cli` | Antigravity CLI: Google's coding agent (`agy`) (**AUR**; Google's official build) | `settings/ai_clis.py` |
| `grok-build-cli-bin` | Grok Build 2.x: xAI's coding agent (`grok`) (**AUR**; xAI's official build) | `settings/ai_clis.py` |
| `pi-coding-agent-bin` | Pi: small, extensible open-source coding agent for many models (`pi`) (**AUR**; the project's official build) | `settings/ai_clis.py` |
| `hermes-agent` | Hermes Agent: Nous Research's open-source agent (`hermes`) (**AUR**, built from source) | `settings/ai_clis.py` |

## Game development

| Package | What it is | Source |
|---|---|---|
| `godot` | Godot: 2D/3D game engine with its own editor | `packages/pacman.txt` |
| `love` | LÖVE (love2d): 2D game framework, games written in Lua (`love .` runs one) | `packages/pacman.txt` |

## Power and memory

| Package | What it is | Source |
|---|---|---|
| `power-profiles-daemon` | Performance / balanced / power saver (Settings → Power mode) | `packages/pacman.txt` |
| `zram-generator` | Compressed swap in RAM | `packages/pacman.txt` |

## Gaming

| Package | What it is | Source |
|---|---|---|
| `steam` | Steam (with Proton for Windows games) | `packages/gaming.txt` |
| `protonup-qt` | Installs GE-Proton and other Proton builds (**AUR**) | `packages/gaming-aur.txt` |
| `gamemode` | CPU/GPU performance mode while gaming | `packages/gaming.txt` |
| `lib32-gamemode` | 32-bit GameMode | `packages/gaming.txt` |
| `mangohud` | FPS and hardware overlay | `packages/gaming.txt` |
| `lib32-mangohud` | 32-bit MangoHud | `packages/gaming.txt` |
| `gamescope` | Gaming compositor (upscaling, frame limits) | `packages/gaming.txt` |
| `vulkan-icd-loader` | Vulkan loader | `packages/gaming.txt` |
| `lib32-vulkan-icd-loader` | 32-bit Vulkan loader | `packages/gaming.txt` |

32-bit audio libraries for games are listed under [Audio](#audio).

## Built into this repo

Not packages: tools from this repo that the installer puts on the PC.

| Tool | What it is | Where |
|---|---|---|
| `hypr-settings` | The Settings app | `settings/hypr-settings.py` |
| `arch-snrs-snapshot` | Creates, deletes and rolls back system snapshots on Btrfs, for Settings → System snapshots, the terminal or the GRUB menu; never by itself | `snapshots/` |
| `arch-theme` | Color theme and accent switcher: the desktop's config colors, plus Neovim, Thunderbird, Chrome, SourceGit, the Godot editor, the login screen, the GRUB menu, Papirus folder colors, the tray icons, the power menu icons and the fastfetch logo | `themes/arch-theme` |
| LazyVim starter | Neovim config: LazyVim with lazy.nvim pinned to a release and checked by commit, plugins pinned in `lazy-lock.json`; copied once to `~/.config/nvim` | `dotfiles/starter/nvim/` |
| Ember login screen | SDDM theme: wallpaper behind frosted glass | `sddm/ember/` |
| `ember-login-wallpaper` | Copies your wallpaper to the login screen | `sddm/ember-login-wallpaper` |
| GRUB theme | Boot menu in the desktop's theme colors (GRUB only); `arch-snrs-grub-sync` copies it to `/boot` | `themes/templates/grub-theme.txt`, `themes/grub/` |
| GRUB menu order | This system, other Linux systems, Windows, system snapshots, then UEFI Firmware Settings; no USB sticks and no second entry for this system's GRUB. `arch-snrs-grub-update` rebuilds the menu on updates and from a pacman hook | `boot/` |
| `arch-snrs-thunderbird-sync` | Points Thunderbird's root-owned policy file at the theme `arch-theme` renders (run by a root path unit) | `themes/thunderbird/` |
| `arch-snrs-chrome-sync` | Puts the theme's color into Chrome's root-owned policy file (run by a root path unit) | `themes/chrome/` |
| Gaming mode | `SUPER + G`: effects and notifications off, no screen lock, performance power profile | `dotfiles/config/hypr/scripts/gaming-mode`, `conf/gamemode.lua` |
| `arch-snrs-steam-prefixes` | Keeps Proton prefixes of Steam libraries on NTFS drives on the Linux drive | `gaming/` |
| `stretch` | Launch option (`stretch 4:3 %command%`): a game at another aspect ratio, stretched by Gamescope to fill the screen | `gaming/` |
| `xwayland-primary` | Makes the Primary display (or the biggest monitor) XWayland's main monitor, so games don't render at a smaller screen's resolution | `dotfiles/config/hypr/scripts/xwayland-primary` |
| `install.sh`, `update.sh` | Installer and updater | repo root |

## Removed

Packages archinstall can install that this setup replaces, and ones this repo dropped recently; uninstalled on every run if present (see `packages/removed.txt`).

| Package | Why | Source |
|---|---|---|
| `dolphin` | From archinstall's Hyprland profile. `thunar` is the file manager here | `packages/removed.txt` |
| `polkit-kde-agent` | From archinstall's Hyprland profile. `hyprpolkitagent` asks for passwords here; two agents would compete | `packages/removed.txt` |
| `dunst` | From archinstall's Hyprland profile. `mako` shows notifications here; with both installed they'd compete for them | `packages/removed.txt` |
| `swaybg` | From archinstall's Sway profile. Replaced by `awww`: swaybg restarted on every wallpaper change, so the screen flickered | `packages/removed.txt` |
| `wofi` | From archinstall's Hyprland profile. Replaced by `fuzzel`: wofi could launch the previously highlighted app and drew overlapping rows | `packages/removed.txt` |
| `qt5ct` | Dropped: no installed app uses Qt 5 (all use Qt 6; `qt6ct` sets their look) | `packages/removed.txt` |
| `qt5-wayland` | Dropped: Wayland support for Qt 5 apps, which nothing installed uses | `packages/removed.txt` |
| `otf-font-awesome` | Dropped: nothing used it; the bar's JetBrainsMono Nerd Font already has the Font Awesome icons | `packages/removed.txt` |
| `lutris` | Dropped: launcher for games from other stores, not used | `packages/removed.txt` |
| `heroic-games-launcher-bin` | Dropped: Epic, GOG and Amazon launcher, not used | `packages/removed.txt` |
| `wine-staging` | Dropped: only Lutris used it; Steam's Proton brings its own Wine | `packages/removed.txt` |
| `winetricks` | Dropped with `wine-staging` (Wine helper) | `packages/removed.txt` |
| `pulseaudio` | archinstall's PulseAudio audio choice. Replaced by PipeWire | `scripts/audio-bluetooth.sh` |
| `pulseaudio-bluetooth` | archinstall's PulseAudio audio choice. Replaced by PipeWire | `scripts/audio-bluetooth.sh` |
