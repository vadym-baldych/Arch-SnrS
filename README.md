# Arch-SnrS

Turns a fresh Arch Linux install into a complete, themed **Hyprland** desktop with one command, and keeps it in sync with this repo afterwards.

- **Desktop:** Hyprland (Lua config), one floating top bar, launcher, notifications, lock screen, power menu, login screen
- **Look:** 11 color themes (Ember by default, Catppuccin, Gruvbox, Tokyo Night, Nord, Rosé Pine, Dracula, Everforest, Kanagawa, Vellum Night, and the light Vellum) plus a custom accent color; one palette and font across every app
- **Hardware:** NVIDIA / AMD / Intel GPU drivers auto-detected, PipeWire audio, Bluetooth
- **Apps:** file manager, image/video/music/PDF/office apps that open on click, browsers, Discord, Telegram, dev tools
- **Gaming:** Steam, Proton, GameMode, MangoHud, Gamescope
- **Settings app:** wallpaper, displays (drag-and-drop), Wi-Fi, Bluetooth, sound, users, power
- **Updatable:** `./update.sh` pulls this repo and re-applies it
- **Software list:** [SOFTWARE-LIST.md](SOFTWARE-LIST.md), everything installed, by category
- **Arch install guide:** [ARCHINSTALL_README.md](ARCHINSTALL_README.md), how to install the base system so nothing conflicts

Tuned for an RTX 5080 + Ryzen 9 9900X3D, but it detects the hardware and works on other machines too.

## Contents

- [Installing](#installing)
- [Updating](#updating)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Mouse, bar and other controls](#mouse-bar-and-other-controls)
- [Using the desktop](#using-the-desktop)
- [Settings app](#settings-app)
- [Themes and accent color](#themes-and-accent-color)
- [Gaming](#gaming)
- [What gets installed](#what-gets-installed)
- [Install steps](#install-steps)
- [Repository layout](#repository-layout)
- [Customizing](#customizing)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Installing

Requirements: a base Arch install (`archinstall` or manual), a normal user with `sudo`, and a network connection. **Installing Arch itself:** follow [ARCHINSTALL_README.md](ARCHINSTALL_README.md), which lists the archinstall choices that work with this repo and the ones that would conflict.

Log in on the text console as your user, then:

```bash
sudo pacman -S --needed git
git clone https://github.com/vadym-baldych/Arch-SnrS.git ~/Arch-SnrS
cd ~/Arch-SnrS
./install.sh
```

Reboot when it finishes. The login screen appears; pick the **Hyprland (uwsm-managed)** session, which is the default on first boot.

Keep the cloned folder where it is: your configs are symlinks into it.

Run only some steps (everything is safe to rerun):

```bash
./install.sh drivers theme
./install.sh --list
```

## Updating

When this repo changes, apply it to the PC with:

```bash
./update.sh
```

`./install.sh update` and **Settings → System → Update desktop config** do the same thing.

An update:

1. Pulls the latest repo (`git fetch` + reset to `origin/main`).
2. Reruns every step with the new scripts: installs new packages, removes dropped ones, and reapplies configs, the theme and the login screen. Links to configs the repo no longer ships go too (an app's own settings in them are kept).
3. Reloads the running desktop (Hyprland, Waybar, notifications, kitty), so there's no need to log out.

| Reset to the repo version | Kept as you set it |
|---|---|
| Hyprland config and keybinds, power menu, Waybar, kitty, mako, hyprlock, starship, fastfetch, cava | Wallpaper (desktop and login screen), color theme and custom accent |
| GTK colors, icons, fonts, login screen theme | Display layout, primary display, bar placement (Settings → Displays), mouse and touchpad settings |
| Default apps (what opens on click) | Volume, audio devices, Bluetooth pairings, Wi-Fi networks |
| System tweaks (pacman.conf, zram, firewall, services) | Users, power mode, dark/light choice, btop options |

> **Local edits to repo files are discarded without a backup.** Files in `~/.config/...` that this repo manages are symlinks into it, so editing them (including through Settings → Keyboard and **Edit the config file** on the shortcuts page) edits the repo. Shortcuts you change in Settings → Keyboard shortcuts are saved separately and kept. Commit and push a change to keep it. (Commits you made on this PC and didn't push are kept on a `local-<date>` branch.)

**Removing a package:** move it from its list to `packages/removed.txt`. Every run uninstalls listed packages that are still installed. It skips any that are back in another list or that something else depends on, and pacman asks before removing.

## Keyboard shortcuts

`SUPER` is the Windows key. These are the defaults: **`SUPER + I`** shows a cheat sheet of your current shortcuts, and **Settings → Keyboard shortcuts** changes any of them (saved to `~/.config/hypr/keybinds.lua`, kept across updates). The actions themselves are defined in `dotfiles/config/hypr/conf/binds.lua`.

### Apps

| Shortcut | Action |
|---|---|
| `SUPER + Enter` | Terminal (kitty) |
| `SUPER + D` | App launcher (fuzzel); press again to close. The mouse wheel scrolls the list |
| `SUPER + E` | File manager (Thunar) |
| `SUPER + I` | Shortcut cheat sheet; press again or Esc to close |
| `SUPER + ,` | Settings |
| `SUPER + SHIFT + V` | Clipboard history with image previews: pick an entry to copy it again |
| `SUPER + N` | Recent notifications, and Do Not Disturb on/off |
| `SUPER + SHIFT + T` | Switch color theme (pick from a list) |
| `SUPER + SHIFT + C` | Color picker: click any pixel to copy its hex code |
| `SUPER + Space` | Switch keyboard layout: English / Ukrainian (or click EN/UA in the bar) |
| `SUPER + L` | Lock the screen |
| `SUPER + SHIFT + E` | Power menu: lock, sleep, log out, restart, shut down; press again or Esc to close |
| `SUPER + G` | Gaming mode on/off: effects and notifications off, no screen lock, performance power profile ([GAMING.md](GAMING.md#gaming-mode)) |

### Windows

| Shortcut | Action |
|---|---|
| `SUPER + Q` | Close the window |
| `SUPER + F` | Fullscreen on/off (for games, use the game's own fullscreen setting instead: [GAMING.md](GAMING.md#black-bars-around-a-game)) |
| `SUPER + V` | Floating on/off |
| `SUPER + P` | Pseudo-tile: keep the window's own size inside its tile |
| `SUPER + J` | Switch the split direction (side by side ↔ stacked) |
| `ALT + Tab` | Switch between open windows on every workspace, most recently used first: hold `ALT`, press `Tab` to move through the previews, let go to switch. The mouse works too: point at one and let go, or click it. `SHIFT` goes back, `Esc` cancels. A quick press goes to the previous window |
| `SUPER + ← → ↑ ↓` | Focus the window in that direction |
| `SUPER + SHIFT + ← → ↑ ↓` | Move the window in that direction |
| `SUPER + left-drag` | Move a window with the mouse |
| `SUPER + right-drag` | Resize a window with the mouse |
| Drag a window border | Resize (borders and gaps are grab handles) |

### Workspaces

| Shortcut | Action |
|---|---|
| `SUPER + 1 … 9, 0` | Go to workspace 1 … 10 |
| `SUPER + SHIFT + 1 … 9, 0` | Move the window to workspace 1 … 10 |
| `SUPER + scroll` | Next / previous workspace |
| `SUPER + S` | Show/hide the scratchpad (a hidden workspace that floats over the others) |
| `SUPER + SHIFT + S` | Send the window to the scratchpad |
| 3-finger horizontal swipe | Switch workspace (touchpads) |

### Screenshots

| Shortcut | Action |
|---|---|
| `ALT + SHIFT + 4` | Select an area: copied to the clipboard |
| `CTRL + ALT + SHIFT + 4` | Select an area: saved to `~/Pictures/Screenshots/` |
| `Print` | Select an area, then annotate/save/copy it in Swappy |
| `SHIFT + Print` | Whole screen, saved to `~/Pictures/Screenshots/` |

### Media keys

These work on the lock screen too. Volume, mute and brightness show the new level in a small popup at the bottom of the screen, also over fullscreen windows (not on the lock screen).

| Key | Action |
|---|---|
| Volume up / down | ±5% (up to 150%); hold to repeat |
| Mute / mic mute | Toggle speaker / microphone mute |
| Brightness up / down | ±5% (laptop screens); hold to repeat |
| Play/pause, next, previous | Control whatever is playing (Spotify, browser, mpv…) |

### Terminal (kitty)

| Shortcut | Action |
|---|---|
| `CTRL + SHIFT + C` / `V` | Copy / paste |
| `CTRL + SHIFT + T` | New tab |
| `CTRL + SHIFT + →` / `←` | Next / previous tab |
| `CTRL + SHIFT + Enter` | Split: new window inside kitty |
| `CTRL + SHIFT + =` / `-` | Bigger / smaller text |
| `CTRL + SHIFT + A`, then `M` / `L` / `1` / `D` | Transparency: more opaque / more transparent / opaque / back to default (85% opaque, blurred) |

### Shell (zsh)

| Shortcut / command | Action |
|---|---|
| `CTRL + R` | Search command history (fzf) |
| `CTRL + T` | Insert a file path (fzf) |
| `ALT + C` | Jump into a subfolder (fzf) |
| `→` at the end of a line | Accept the grey autosuggestion |
| `z <part of a folder name>` | Jump to a folder you've visited (zoxide) |
| `ff` | System info (fastfetch), also shown when a kitty window or tab opens. In kitty the Arch logo is a picture in the theme's colors (redrawn when you switch themes); elsewhere a text logo |
| `ll` | Detailed file list with git status (eza) |
| `update` | Update all packages (`paru -Syu`) |
| `cat` | Mapped to `bat` |

### Launcher, power menu, lock screen, login screen

| Where | Keys |
|---|---|
| Launcher | Type to search, `↑ ↓` to choose, `Enter` to open, `Esc` to close |
| Clipboard history | Same as the launcher; `Shift + Delete` removes an entry; **Clear history** at the top (or `Ctrl + Shift + Delete`) empties it |
| Power menu | Lock, Sleep, Log out, Restart, Shut down in the launcher: `↑ ↓` or type to pick, `Enter`, `Esc` to cancel |
| Lock screen | Type your password, `Enter` |
| Login screen | Type your password, `Enter`; click the session name to switch session |

## Mouse, bar and other controls

The top bar (Waybar) is a row of "islands". From left to right:

| Island | Click | Other |
|---|---|---|
| Arch logo | Open the launcher | |
| Workspaces `1 2 3` | Go to that workspace | Scroll to switch workspaces; the active one is the peach pill |
| Volume | Open the sound mixer (pavucontrol) | Right-click: mute. Scroll: volume |
| Microphone | Mute/unmute | |
| ☕ Coffee | Stay awake: no auto-lock or screen-off | Click again to turn off |
| 🎮 Gamepad | Turn gaming mode off | Shown only while gaming mode is on (`SUPER + G`) |
| Now playing | Play/pause | Scroll: previous/next track. Long titles are shortened, so the clock stays centered. Hidden when nothing plays |
| Clock (center) | Switch between time and date | Hover: calendar |
| ⌨ EN / UA | Switch keyboard layout | Current keyboard layout; `SUPER + Space` switches too |
| Battery (laptops only) | | Hover: time left. Accent below 30%, red below 15% |
| CPU load + temp │ GPU load + temp, VRAM used/total │ RAM used/total | CPU, RAM: open btop. GPU: open nvtop | Hover: details (GPU model, VRAM, swap). Turns red at 85°C |
| Tray | App tray icons, all in the theme's text color like the rest of the bar (network, Bluetooth, Steam, Telegram, Discord, OBS, Chrome; red/yellow/accent for warnings and alerts) | |
| 🔔 Bell | Recent notifications: pick one to copy its text, or clear the list | Right-click: Do Not Disturb. Crossed out while notifications are silenced (also by gaming mode) |
| ⚙ | Settings | |
| ⏻ | Power menu | |

**Idle behavior:** the screen locks after 5 minutes and turns off after 10 minutes. The ☕ island pauses both.

## Using the desktop

- **Opening files:** double-click in Thunar opens the right app. Images open in Loupe (arrow keys flip through the folder), video in mpv, music in Audacious, PDF/EPUB in Zathura, Office files in LibreOffice, text in Mousepad, archives in File Roller.
- **Tabs in Thunar:** `Ctrl + T` new tab, middle-click a folder to open it in a new tab, `Ctrl + Page Up/Down` to switch, `Ctrl + W` to close, `F3` for two folders side by side.
- **Phones and drives:** Android phones, iPhones, USB drives and Windows shares appear in Thunar's sidebar.
- **Disks and partitions:** **Disks** (GNOME Disks) formats drives, checks their health and makes or restores disk images. **GParted** creates, deletes, resizes and moves partitions, like Disk Management on Windows; it asks for your password. Both are in the app launcher.
- **Windows (NTFS) drives:** click one in the file manager's sidebar (or in Disks) to mount it at `/run/media/<you>/<label>`, readable and writable by you. It uses the fast `ntfs3` kernel driver with UTF-8 file names, so Ukrainian names show correctly (`/etc/udisks2/mount_options.conf`); internal drives ask for your password. To mount one at boot on a fixed path, see [Games on an NTFS drive](GAMING.md#games-on-an-ntfs-drive).
- **Clipboard:** everything you copy, text and images, is remembered; `SUPER + SHIFT + V` brings it back. Images show a thumbnail; search until only a few entries are left to see one large.
- **Notifications** appear top-right and disappear after 5 seconds; critical ones stay until clicked. The bell in the bar (or `SUPER + N`) lists up to 50 recent ones until you log out. Right-click the bell for **Do Not Disturb**: new ones go straight to the list, only critical ones still appear, and it stays on until you turn it off or log out.
- **Night light / dark style / Wi-Fi / Bluetooth** are switches in Settings.
- **SSH into this PC:** turn on **Settings → SSH** (it runs `systemctl enable --now sshd` and asks for your password); the switch shows the `ssh user@host` to use. The firewall lets it in over Tailscale only; to allow it from your local network too, run `sudo ufw allow ssh`.
- **Wallpaper:** put images in `~/Pictures/Wallpapers`, then pick one in Settings → Wallpaper. The login screen follows automatically.
- **Languages:** the system is in English, and you can type in English or Ukrainian: `SUPER + Space` or a click on EN/UA in the bar switches the layout. Both locales are installed, with spellchecking in LibreOffice and the browsers, and LibreOffice's Ukrainian language pack.
- **Default browser:** Chrome (LibreWolf is installed too). Pick another in Settings → Default browser; updates keep your choice.
- **Email:** Thunderbird; email links open in it. Add your account on first start (Gmail and Outlook sign in through their own login page).
- **Recording and streaming:** OBS Studio. Add a **Screen Capture (PipeWire)** source and pick a screen or window in the dialog; for GPU encoding choose an **NVENC** encoder in Settings → Output.
- **Docker:** `docker` and `docker compose` in the terminal; `lazydocker` shows containers, logs and stats and manages them by keyboard. The engine starts the first time you use it, not at boot. Your user is in the `docker` group, so no `sudo` is needed (log out and in once after installing); that group is as powerful as root. Published ports (`-p 8080:80`) are reachable from this PC only, since Docker's own firewall rules would bypass ufw; to share one on your network, give the address: `-p 0.0.0.0:8080:80` (or change `"ip"` in `/etc/docker/daemon.json`). On NVIDIA PCs containers can use the GPU (CUDA, AI models): `docker run --gpus all …`, or `gpus: all` under a service in a compose file; check with `docker run --rm --gpus all ubuntu nvidia-smi`.
- **Notion:** in the launcher, as notion.so in its own Chrome window (Notion has no Linux app).
- **Git:** **SourceGit** (in the launcher) is the Git window: commit graph, staging by line or hunk, branches, merge, rebase, cherry-pick, stash, worktrees and blame. In the terminal, `lazygit` does the same with the keyboard. Git remembers your HTTPS login after the first push or pull, with no time limit (`credential.helper store`, set only if you have no credential helper; the password or token is saved in plain text in `~/.git-credentials`, readable only by you). To forget it, delete that file; to stop saving, run `git config --global --unset credential.helper`.
- **Neovim (LazyVim):** `nvim` opens Neovim set up as [LazyVim](https://lazyvim.org). The first start downloads LazyVim and its plugins (pinned in `~/.config/nvim/lazy-lock.json`); `:Lazy` shows them and `:Lazy update` updates them, `:LazyExtras` adds language support, and `<space>gg` opens lazygit. Its colors follow the desktop theme (arch-theme writes `lua/plugins/arch-snrs-theme.lua`; restart Neovim after switching). To use another colorscheme, set LazyVim's `colorscheme` option in a file of your own in `lua/plugins`. `~/.config/nvim` is yours: the installer copies its starter config there once and never overwrites it (delete the folder to get the starter again at the next update). Nano stays the default `EDITOR`.
- **AI CLIs:** none is installed by default. **Settings → CLIs** installs Claude Code, OpenCode, Codex, GitHub Copilot, Antigravity, Grok, Pi or Hermes with one click, using their makers' own installers, and updates or completely removes them.
- **Claude Code** (if installed): run `claude` in a project folder and sign in once. Type `/sandbox` to turn on its sandbox: the commands it runs can then write only inside the project and reach only websites you allow (it uses `bubblewrap` and `socat`, which are installed), and it asks you less often. It updates itself in the background; the new version is used from the next start.
- **OpenCode** (if installed): `opencode` in a project folder is an AI coding agent like Claude Code that works with models you run yourself. Ollama (`127.0.0.1:11434`) and LM Studio (`127.0.0.1:1234`) on their default ports are found automatically. For another server with an OpenAI-compatible API (llama.cpp's `llama-server`, vLLM...), add it to `~/.config/opencode/opencode.json` with its address and model names:

  ```json
  {
    "$schema": "https://opencode.ai/config.json",
    "providers": {
      "local": {
        "name": "Local models",
        "package": "@opencode/ai/providers/openai-compatible",
        "settings": { "baseURL": "http://127.0.0.1:8080/v1" },
        "models": { "qwen3-coder": { "name": "Qwen 3 Coder" } }
      }
    }
  }
  ```

  In OpenCode, `/models` picks the model and `/connect` adds a provider. See [OpenCode's providers](https://opencode.ai/docs/providers).
- **Tailscale:** connects this PC to your other devices over a private network. The service runs from the first boot; sign in once with `sudo tailscale up --operator=$USER`, which prints a login link, then `tailscale status` lists your devices. The firewall allows traffic from your tailnet.

## Settings app

Open with `SUPER + ,`, the ⚙ in the bar, or "Settings" in the launcher. It's a GTK4/libadwaita app in `settings/hypr-settings.py`.

| Section | What's inside |
|---|---|
| Personalization | Wallpaper picker, **Theme & accent color**, **Default browser**, GTK theme/icons/cursor/fonts, Qt theme, **Dark style** switch, **Night light** switch |
| Connectivity | **Wi-Fi**, **Bluetooth** and **SSH** switches, network connections (Wi-Fi, Ethernet, VPN), Bluetooth pairing |
| Devices | **Displays**, volume slider, sound devices, **Mouse & touchpad**, keyboard config, **Keyboard shortcuts** |
| System | **Users**, power mode (performance / balanced / power saver), package updates, **Update desktop config**, **CLIs**, **System snapshots**, About this PC |

**Displays:**
- **Default:** every monitor starts at its highest resolution and, at that resolution, its highest refresh rate. Anything you set here overrides that for that monitor.
- **Arrange:** drag monitors on the map; they snap edge-to-edge and can't overlap. You can also type exact X/Y positions.
- **Per monitor:** resolution and refresh rate, scale, rotation (including portrait and flipped), adaptive sync (VRR), mirroring, on/off.
- **Primary display:** workspace 1 opens there, and Windows games (Proton) take it as the main monitor, rendering at its resolution. The bar can show on all displays or the primary only.
- **Apply:** changes take effect immediately and revert after 15 seconds unless you click **Keep changes**, so a bad mode can't leave you with a black screen.

**Theme & accent color:** click a theme to switch the whole desktop to it. Below that, two color buttons set a custom main and secondary accent; **Pick from screen** takes the accent from any pixel (say, your wallpaper); **Reset accent** goes back to the theme's own. See [Themes](#themes-and-accent-color).

**Mouse & touchpad:** pointer speed, mouse acceleration (turn it off for 1:1 aim in games), scroll speed and natural scrolling for the mouse; tap to click, scroll speed and natural scrolling for touchpads. Changes apply instantly and are kept across updates (saved to `~/.config/hypr/input.lua`). **Reset to defaults** removes them.

**Keyboard shortcuts:** every shortcut, grouped like the cheat sheet. Click one and press the new key combination (while you do, your other shortcuts pause so the keys reach Settings; Esc cancels). Arrow, number and mouse shortcuts change as a group: you pick the modifier keys. If a combination is already taken, Settings offers to move it. Each changed shortcut has an undo button; **Reset all** goes back to the defaults. Changes apply immediately and are kept across updates in `~/.config/hypr/keybinds.lua`.

**Users:** add a user (standard or administrator), delete a user (removes their home folder), change passwords. Actions that need admin rights ask for your password.

**CLIs:** AI agents for the terminal. Each button opens a terminal that shows the progress.
- **Install** runs the maker's own install script, which puts the newest release in your home folder. These scripts aren't pinned or checked by this repo, unlike its other downloads: you trust the maker's website. Changes they make to your shell's startup files are undone (`~/.local/bin` is already in `PATH`).
- **Up to date?** Next to each installed tool is its version, and the newer one if there is one (its **Update** button is then highlighted). This is checked on the makers' sites only when you open the CLIs page, and again after an update there.
- **Update** runs the tool's own updater. Claude Code, GitHub Copilot and Antigravity also update themselves while you use them. `./update.sh` and **Updates** update all the installed ones, never add one, and replace a package from an older install with the maker's build (settings and login stay).
- **Remove** deletes the tool and everything it keeps in its standard places: settings, login, all sessions and chat history, caches, its background service, link handler, temporary files, downloaded packages. The dialog lists the folders first. This can't be undone.
- **What stays:** files in your projects (`CLAUDE.md`, `.claude/`...), lines you added to your shell config, and anything in a folder you moved with a variable such as `CODEX_HOME`. VS Code extensions of the same tools share these folders, so removing the CLI signs them out too.
- **From a terminal:** `settings/ai_clis.py list`, `check`, `install NAME`, `update NAME`, `update-all`, `remove NAME`.

**System snapshots:** save the system as it is now, and go back to it if an update or a change breaks something. Snapshots are only made when you press **Create snapshot**, never automatically. They need the system on Btrfs with its own subvolume, as archinstall sets it up.
- **What's in one:** programs, drivers, system settings, users, saved Wi-Fi networks, Docker images and volumes, and the kernel files from `/boot`. Your home folder, logs and other drives are never part of it.
- **Roll back** swaps the system and restarts the PC right away. The system you had stays in the list as "Before rollback to ...": roll back to it to undo, or delete it to free its space.
- **Space:** a new snapshot takes little (mostly the kernel files), and grows as the system changes. Delete old ones.
- **Not a backup:** snapshots are on the same drive, so they don't help if it fails.
- **If the desktop doesn't start:** press `Ctrl + Alt + F3`, log in, run `sudo arch-snrs-snapshot list`, then `sudo arch-snrs-snapshot rollback ID`. If the PC doesn't get that far, use the boot menu.
- **From the boot menu (GRUB only):** choose **Snapshots**, pick one, then type `y` and press Enter. It rolls back and restarts, the same as in Settings, and works even if the installed system is broken: the snapshot starts with its own kernel. Any other answer, or none for 60 seconds, restarts and changes nothing. The entry is there only while you have snapshots.

## Themes and accent color

One floating top bar of rounded islands, no bottom bar, **JetBrainsMono Nerd Font** everywhere. The colors come from a theme, and every part of the desktop switches together: window borders, bar, launcher, terminal, notifications, lock screen, password prompts, power menu, login screen, GTK apps, Papirus folder color, tray icons, prompt, btop, cava, Neovim, Thunderbird, Chrome's toolbar, SourceGit and the Godot editor.

| Theme | Slug | Accent |
|---|---|---|
| Ember (default): warm peach on dark brown | `ember` | `#f2a477` |
| Catppuccin Mocha | `catppuccin-mocha` | mauve |
| Gruvbox Dark | `gruvbox` | orange |
| Tokyo Night | `tokyo-night` | blue |
| Nord | `nord` | frost |
| Rosé Pine | `rose-pine` | rose |
| Dracula | `dracula` | purple |
| Everforest | `everforest` | green |
| Kanagawa | `kanagawa` | wave blue |
| Vellum (light): iron-gall ink on parchment | `vellum` | dark sepia |
| Vellum Night: parchment on iron-gall ink | `vellum-night` | parchment |

**Switching:** Settings → Theme & accent color, `SUPER + SHIFT + T`, or the terminal:

```bash
arch-theme list
```

```bash
arch-theme set nord
```

**Vellum Night** is this repo's own dark counterpart of Vellum, in the same sepia tones. **Vellum** is the one light theme, based on OldJobobo's [Vellum for Omarchy](https://github.com/OldJobobo/omarchy-vellum-theme) (MIT). The terminal colors are its sepia inks; the red and green used for errors and diffs are tinted a little so they can be told apart. Its wallpapers aren't included: they're in that repo's `backgrounds/` folder. Switching to a light theme turns **Dark style** off, and switching back to a dark one turns it on; between two dark themes your choice stays. Apps run as root (GParted) follow at the next `./update.sh`.

**Custom accent color:** choose it in Settings (color buttons or **Pick from screen**), or:

```bash
arch-theme accent "#ff8800"
```

An optional second color sets the other end of the window-border gradient (`arch-theme accent "#ff8800" "#cc4400"`); without it, a darker shade of the first is used. `arch-theme accent reset` goes back to the theme's accent, and switching themes resets it too.

Running apps reload right away. GTK apps that are already open pick up new colors after a restart, and so do Neovim, Thunderbird, SourceGit and Godot (close Godot before switching: it saves its settings on exit). Godot gets its theme once you've opened it once, at the next theme switch or update. Your theme and accent are stored in `~/.local/state/arch-snrs/theme.json` and kept across updates.

**How it works:** `themes/palettes/<slug>.json` holds each theme's colors (plus a 16-color terminal palette). `themes/arch-theme` fills them into the templates in `themes/templates/` and writes the results:

| Part | Template → written to |
|---|---|
| Window borders | `hypr-colors.lua` → `~/.config/hypr/colors.lua` (used by `hypr/conf/theme.lua`) |
| Lock screen | `hyprlock-colors.conf` → `~/.config/hypr/colors.conf` |
| Password prompts (hyprpolkitagent) | `hyprtoolkit.conf` → `~/.config/hypr/hyprtoolkit.conf` |
| Top bar | `waybar-colors.css`, `waybar-theme.jsonc` (clock calendar) → `~/.config/waybar/` |
| Launcher | `fuzzel.ini` → `~/.config/fuzzel/fuzzel.ini` |
| Power menu | `fuzzel-power.ini` → `~/.config/fuzzel/power.ini` (the launcher's look; the highlighted row is a muted tile with accent text), icons `power/*.svg` → `~/.local/state/arch-snrs/power-icons/` in the accent color |
| Terminal | `kitty-theme.conf` → `~/.config/kitty/current-theme.conf` |
| Notifications, cava, prompt, btop | `mako.conf`, `cava.conf`, `starship.toml`, `btop.theme` → their config files |
| GTK3 / GTK4 apps | `gtk3.css`, `gtk4.css` → `~/.config/gtk-*/gtk.css` |
| Login screen | `sddm-theme.conf.user` → `/usr/share/sddm/themes/ember/theme.conf.user` |
| Thunderbird | a color theme add-on → `~/.local/state/arch-snrs/thunderbird/`; a root service (`arch-snrs-thunderbird-theme.path`) points `/etc/thunderbird/policies/policies.json` at it, so that file stays root's |
| Chrome | the background color → `~/.local/state/arch-snrs/chrome/color`; a root service (`arch-snrs-chrome-theme.path`) puts it in Chrome's policy file (`/etc/opt/chrome/policies/managed/arch-snrs-theme.json`), which stays root's. Chrome changes within seconds. Because of the policy, its menu says "Managed by your organization", and a theme picked in Chrome isn't used |
| SourceGit | `sourcegit.json` → `~/.config/SourceGit/arch-snrs-theme.json` (its theme overrides: window colors, diff colors, commit graph lines), selected with the Dark theme (Light for a light theme) in `~/.config/SourceGit/preference.json` |
| Tray icons | Papirus's panel icons recolored into `~/.local/share/icons/Papirus-Dark/*/panel` (GTK uses them before the system copy) |
| Folder icons | the palette's `folder` color: links in `~/.local/share/icons/Papirus-Dark/*/places` to Papirus's colored folders (and their aliases, e.g. Public and Videos), like `papirus-folders` does system-wide (no password needed). Reopen file manager windows to see the new color |
| `ff` logo | `fastfetch-logo.svg` → `~/.local/state/arch-snrs/fastfetch-logo.png`, and `fastfetch-logo.kitty` / `.kitty-image` next to it: the picture for kitty and placeholder text that shows it, which `ff` prints so the logo moves with the text when the window is resized |
| Neovim | `nvim-theme.lua` → `~/.config/nvim/lua/plugins/arch-snrs-theme.lua`: LazyVim's tokyonight colorscheme with the palette's colors (a custom tokyonight style), background left to kitty; only if `~/.config/nvim/lua/plugins` exists |
| Godot editor | "Custom" color preset (base and accent) in `~/.config/godot/editor_settings-*.tres` |

The terminal, file manager, launcher and Settings app are 85% opaque, and Hyprland blurs what's behind them (frosted glass). The bar, notifications and power menu are blurred too.

Windows open by growing from 94% and fading in (350 ms, with most of the motion in the first ~120 ms and no bounce), and close faster (160 ms). Moving and resizing glide to their new place without overshoot. The launcher and notifications open the same way, a bit more subtly; right-click menus fade in quickly. To change the timing, edit the `hl.animation` lines in `conf/theme.lua` (speed is in tenths of a second).

Layout and effects (gaps, rounding, blur, animations) are shared by all themes and live in `dotfiles/config/hypr/conf/theme.lua`, and `waybar/style.css` (the launcher's and power menu's layout is in the launcher template).

**Adding a theme:** copy a file in `themes/palettes/`, rename it and change the colors. `folder` is a [Papirus folder color](https://github.com/PapirusDevelopmentTeam/papirus-folders) and `gtk_accent` a GNOME accent name (blue, teal, green, yellow, orange, red, pink, purple, slate). A light theme also needs `"mode": "light"`. It shows up in Settings and `arch-theme list` immediately.

No wallpaper is included; warm pixel art fits the theme best.

**Boot menu (GRUB):** if GRUB is your bootloader, its menu uses the current theme's colors and font (no wallpaper). Switching themes updates it too: `arch-theme` writes the theme to `~/.local/state/arch-snrs/grub/` and a system service copies it to `/boot/grub/themes/arch-snrs/`.

The menu lists this system first, then other Linux systems, then Windows and your [system snapshots](#settings-app), with **UEFI Firmware Settings** last. Other systems come from the firmware's boot entries; USB sticks, network boot, old BIOS-mode entries and the firmware's own entry for this system's GRUB (often "UEFI OS", which would only open this menu again) are left out, so a stick you booted from once doesn't stay in the menu (boot from one with the firmware's boot menu key, usually `F8`, `F11` or `F12`). The menu is rebuilt on every `./update.sh` and after kernel, microcode and GRUB updates (`sudo arch-snrs-grub-update` does it by hand). After a GRUB package update it waits until GRUB is reinstalled to the boot partition, and prints the `grub-install` command for it (with `--removable` when GRUB is only the firmware's fallback loader, `\EFI\BOOT\BOOTX64.EFI`).

**Login screen:** shows your desktop wallpaper with a single frosted-glass panel holding the clock, password, session and power buttons. When you change the wallpaper, `ember-login-wallpaper` (run by a systemd user path unit) copies it to the login screen, since SDDM can't read your home folder. Preview it without logging out:

```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/ember
```

## Gaming

Steam and Proton, games on an NTFS drive, adaptive sync, NVIDIA, and what to do when a game won't start: see [GAMING.md](GAMING.md).

## What gets installed

**Full list:** [SOFTWARE-LIST.md](SOFTWARE-LIST.md) has every package by category, with what it does and which file installs it.

The package lists are plain text, one package per line:

| File | Contents |
|---|---|
| `packages/pacman.txt` | CLI tools, system services, file manager, apps, dev tools |
| `packages/hyprland.txt` | Hyprland ecosystem, bar, launcher, screenshots, clipboard, theme, Settings app libraries |
| `packages/fonts.txt` | JetBrainsMono Nerd Font, Noto (incl. CJK and emoji), Liberation |
| `packages/gaming.txt` | Steam, GameMode, MangoHud, Gamescope, 32-bit libraries |
| `packages/aur.txt`, `gaming-aur.txt` | VS Code, Google Chrome, SourceGit, waypaper, Ukrainian dictionary, papirus-folders, ProtonUp-Qt |
| `packages/fuzzel-arch-snrs/` | The launcher: fuzzel built with a small mouse patch ([MAINTAINING.md](MAINTAINING.md)) |
| `packages/removed.txt` | Packages to uninstall (dropped from the lists) |

Drivers and audio/Bluetooth packages are chosen in `scripts/drivers.sh` and `scripts/audio-bluetooth.sh`: microcode, NVIDIA/AMD/Intel GPU drivers, PipeWire, BlueZ.

## Install steps

`./install.sh` runs these in order. Pass step names to run only those.

| Step | What it does |
|---|---|
| `base` | pacman.conf tweaks (color, parallel downloads), multilib, fastest mirrors, full upgrade |
| `aur` | Installs `paru` (AUR helper) |
| `drivers` | CPU microcode, GPU drivers by vendor; NVIDIA early KMS and GPU access in Docker containers |
| `audio-bluetooth` | PipeWire + WirePlumber, BlueZ + Blueman (replaces jack2 and PulseAudio if present) |
| `packages` | `packages/pacman.txt` + `packages/aur.txt` + the patched launcher |
| `clis` | Updates the AI CLIs you installed in Settings → CLIs, and replaces packages of them with their makers' builds; never adds one |
| `hyprland` | Hyprland ecosystem + fonts |
| `gaming` | Gaming packages, GameMode group, keeps Proton prefixes of Steam libraries on NTFS drives on the Linux drive (`arch-snrs-steam-prefixes`), `stretch` (games at another aspect ratio, stretched to the screen) |
| `dotfiles` | Symlinks `dotfiles/config/*` into `~/.config`, `dotfiles/home/*` into `~` and the files in `dotfiles/local/share` into `~/.local/share`; copies LazyVim's starter config to `~/.config/nvim` if there's none; git's `credential.helper store` if none is set; zsh as login shell |
| `settings-app` | Installs the Settings app, its system snapshot helper and the wallpaper picker config |
| `theme` | Installs `arch-theme` and applies your color theme; GTK theme, icons, fonts, login screen + wallpaper sync |
| `boot-menu` | GRUB only: menu order (this system, other Linux systems, Windows, system snapshots, UEFI Firmware Settings last; no USB sticks), theme, rebuilds the menu, and a pacman hook that rebuilds it after kernel, microcode and GRUB updates |
| `default-apps` | Sets which app opens each file type |
| `services` | NetworkManager, SDDM, Tailscale, firewall (ufw: deny incoming except Tailscale), zram, SSD trim, package cache cleanup, power profiles, Docker (on first use) |
| `removals` | Uninstalls packages listed in `packages/removed.txt` (ones archinstall can install that this setup replaces) |
| `reload` | Reloads Hyprland, Waybar, mako and kitty when run inside the desktop |

## Repository layout

```text
install.sh, update.sh      entry points
scripts/                   one file per step + lib.sh helpers
packages/                  package lists, and the patched launcher's PKGBUILD
MAINTAINING.md             things to recheck over time: patches, pins, workarounds
dotfiles/config/<app>/     linked to ~/.config/<app>
dotfiles/home/             linked to ~ (.zshrc)
dotfiles/local/share/      files linked one by one into ~/.local/share (tray icons)
themes/                    color themes: palettes, templates, arch-theme
dotfiles/optional/         files enabled per machine (NVIDIA env)
dotfiles/starter/nvim/     LazyVim starter config, copied once to ~/.config/nvim (yours after that)
settings/                  Settings app, AI CLI installer/updater/remover, display layout logic, and tests
tests/                     repo checks (SOFTWARE-LIST.md in sync with the package lists; network/Bluetooth tray icons start once, side by side; Docker gets the GPU on NVIDIA PCs only; the kitty logo of `ff` moves with the text on resize; Proton prefixes of NTFS libraries move to the Linux drive; XWayland's main monitor is the Primary display)
sddm/                      login screen theme and wallpaper sync
snapshots/                 system snapshot helper and the polkit rules that let Settings run it
boot/                      GRUB menu order and rebuild (script, helper, pacman hook)
gaming/                    arch-snrs-steam-prefixes and its user units (Proton prefixes off NTFS drives), stretch
```

**Hyprland config:** Hyprland 0.55+ reads `~/.config/hypr/hyprland.lua`; `.conf` files are unsupported since 0.57. `hyprland.lua` loads:
- `conf/main.lua`: monitors fallback, autostart, environment, layout, input, window rules
- `conf/theme.lua`: the look
- `conf/binds.lua`: shortcuts
- `conf/switcher.lua`: the `ALT + Tab` window switcher (`scripts/window-switcher` draws its previews)
- `conf/nvidia.lua`: NVIDIA machines only
- `monitors.lua`: written by Settings → Displays
- `input.lua`: written by Settings → Mouse & touchpad
- `keybinds.lua`: written by Settings → Keyboard shortcuts (read by `conf/binds.lua`)

hypridle and hyprlock still use their own `.conf` files.

**Files written on the PC** (git-ignored, kept across updates): `hypr/monitors.lua`, `hypr/input.lua`, `hypr/keybinds.lua`, `hypr/conf/nvidia.lua`, `waybar/output.jsonc`, and the color files `arch-theme` generates (`hypr/colors.*`, `waybar/colors.css`, `waybar/theme.jsonc`, `kitty/current-theme.conf`).

## Customizing

- **Software:** add packages to `packages/*.txt` and to [SOFTWARE-LIST.md](SOFTWARE-LIST.md). To uninstall something later, move it to `packages/removed.txt` (and to the Removed section of the list). `python3 tests/check_software_list.py` tells you if the list is out of date.
- **Configs:** edit files in `dotfiles/`. Changes apply live (most apps reload automatically). Commit and push them, or the next update resets them.
- **Colors:** switch themes or set an accent (see [Themes](#themes-and-accent-color)). To change how an app uses the colors, edit its template in `themes/templates/` and run `arch-theme apply`.
- **Keyboard layouts:** English and Ukrainian by default; `SUPER + Space` or the bar's EN / UA button switches. Change `kb_layout` in `dotfiles/config/hypr/conf/main.lua` (e.g. `"us,ua,de"`), and add the short name the bar shows to `SHORT` in `dotfiles/config/waybar/scripts/language` (e.g. `"German": "DE"`).
- **Old NVIDIA cards** (before RTX 20 / GTX 16): swap the open kernel modules (`nvidia_pkgs` in `scripts/drivers.sh`) for a legacy driver from the AUR.
- **Another app's tray icon in full color:** map its tray ID to a one-color (`-symbolic`) icon under `"icons"` in the tray section of `dotfiles/config/waybar/config.jsonc` (Electron apps use IDs like `Name_status_icon_1`; put new icons in `dotfiles/local/share/icons/hicolor/scalable/apps/`).
- **CPU temperature in the bar** comes from AMD's `k10temp` or Intel's `coretemp` sensor, whichever the PC has (else the first thermal zone). For another sensor, add its folder to `hwmon-path-abs` in `dotfiles/config/waybar/config.jsonc`.

## Troubleshooting

- **Hyprland config errors:** run `hyprctl configerrors`. Each file in `conf/` loads separately, so a mistake in `theme.lua` only affects the look, not shortcuts or autostart.
- **Monitor stretched after sleep:** after waking, each HDMI display is briefly switched to another refresh rate and back (`dotfiles/config/hypr/scripts/resume-displays`, run by hypridle), which fixes the stretched picture; the screen blinks once. If a DisplayPort monitor does it too, change the hypridle line to `resume-displays HDMI-A-1 DP-3` (your output names are in Settings → Displays), or run that command by hand.
- **NTFS drive won't mount, or mounts read-only:** Windows left it marked as in use (Fast Startup or hibernation). In Windows, turn off Fast Startup (Control Panel → Power Options → Choose what the power buttons do) and shut down normally. If Windows isn't available, `sudo ntfsfix -d /dev/<partition>` clears the mark; run `chkdsk` from Windows later if you can.
- **Screen doesn't turn off when idle:** run the `$dpms_off` command from `dotfiles/config/hypr/hypridle.conf` in a terminal to see Hyprland's error. It uses the Lua dispatcher syntax introduced in Hyprland 0.57.
- **Blur missing behind the bar or launcher:** check the layer rule at the end of `conf/theme.lua` against `hyprctl configerrors`.
- **A display setting went wrong:** wait 15 seconds and it reverts. Or delete `~/.config/hypr/monitors.lua`; Hyprland then falls back to automatic settings.
- **Login screen shows a plain background:** pick a wallpaper in Settings, or run `ember-login-wallpaper`.
- **Run one part again:** `./install.sh <step>`, e.g. `./install.sh theme`.
- **Display layout logic:** `python3 settings/test_display_layout.py` runs its tests on any machine.
- **A dialog of an X11 app is light, or has a pale halo** (folder pickers in SourceGit and other XWayland apps): GTK there reads `~/.config/gtk-3.0/settings.ini`, not your Dark style setting. `./install.sh theme` (or Settings > Dark style) writes it; `python3 settings/test_gtk_settings.py` tests it.

## License

[MIT](LICENSE): use, change and share it freely, keeping the copyright notice.
