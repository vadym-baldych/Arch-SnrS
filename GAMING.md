# Gaming

Steam with Proton, GameMode, MangoHud and Gamescope, installed by the `gaming` step (`./install.sh gaming`). Back to the [README](README.md).

- [Steam](#steam)
- [Gaming mode](#gaming-mode)
- [Fullscreen, resolution and flicker](#fullscreen-resolution-and-flicker)
  - [Stretched 4:3 (other aspect ratios)](#stretched-43-other-aspect-ratios)
- [Games on an NTFS drive](#games-on-an-ntfs-drive)
- [Dual-booting with Windows](#dual-booting-with-windows)
- [Display, memory and drivers](#display-memory-and-drivers)
- [Troubleshooting](#troubleshooting)

## Steam

- **Steam:** set each game's launch options to `gamemoderun mangohud %command%` for the performance mode and FPS overlay.
- **Proton:** install GE-Proton through **ProtonUp-Qt** for games that need it.

## Gaming mode

**`SUPER + G`** turns gaming mode on, and again off. While it's on:
- window animations, blur, shadows, gaps and rounded corners are off, so the GPU only works on the game;
- notifications are hidden (critical ones, like a low battery, still show);
- the screen doesn't lock or turn off, even if you play with a controller and don't touch the keyboard;
- the power profile is **performance**; the one you had comes back when you turn it off;
- a gamepad icon shows in the bar, next to the ☕ button; click it to turn gaming mode off.

It stays on until you turn it off, and a new login always starts with it off. The parts: `dotfiles/config/hypr/scripts/gaming-mode` (`on`, `off`, `toggle`) and `dotfiles/config/hypr/conf/gamemode.lua` (the look). It's separate from GameMode (`gamemoderun` in launch options), which tunes the CPU for one game while it runs; use both.

## Fullscreen, resolution and flicker

### Black bars around a game

Use the game's own display setting, **Fullscreen** or **Borderless (windowed fullscreen)**, not `SUPER + F`. `SUPER + F` only stretches the game's *window* to the screen; the game keeps drawing at the size it had (as a tile, or the windowed resolution set in the game), and Hyprland fills the rest with black. That happens at the native resolution too. If a game opens as a window: press `SUPER + F` to leave Hyprland's fullscreen, then switch the game's setting to Fullscreen or Borderless at your monitor's resolution.

With two monitors, a game goes fullscreen on the monitor it opened on. Set it to that monitor's resolution, or move it first (`SUPER + SHIFT + 1…0` to its workspace).

**The picture is the size of your other monitor** (e.g. a 1920×1080 picture in the corner of a 2560×1440 screen, the rest black, in a game set to the big monitor's resolution): Windows games take the size of XWayland's *main* monitor. `xwayland-primary` (started with Hyprland) makes that your **Primary display** from Settings → Displays, or without one the monitor with the most pixels. Pick the gaming monitor as Primary display there, then restart the game. Check with `xrandr --listmonitors`: the main one has a `*`. If a game still uses the other monitor's size, pick the monitor again in its video settings, or set its fullscreen once with `SUPER + F` and restart it: games save the monitor as a *number* in this list, and the main monitor always comes first, so a saved "monitor 1" can now mean the other screen.

**Fullscreen or borderless:** at your monitor's own resolution, the game's **Fullscreen** works and Hyprland makes the window fullscreen by itself. **Borderless** opens as an ordinary tile in many games; press `SUPER + F` once on it. Lower resolutions in Fullscreen are what goes wrong (picture cropped or in a corner): see the next section.

### Playing at a lower resolution

A game can't change the monitor's resolution on Wayland: at a lower setting it gets a smaller picture, scaled up or with black bars depending on the game. Better ways to get more FPS:
- **The game's own upscaler:** keep the resolution at your monitor's and lower the render scale, or turn on DLSS / FSR / XeSS in the game's video settings. Sharper than a lower resolution, and no black bars.
- **Gamescope** scales any game to fill the screen. Set the game to Fullscreen at the lower resolution, and in Steam → the game → Properties → Launch options:
  ```
  gamescope -W 2560 -H 1440 -w 1920 -h 1080 -r 165 -f -F fsr -- %command%
  ```
  `-W/-H`: your monitor's resolution, `-w/-h`: the game's, `-r`: refresh rate; `-F fsr` sharpens the upscale. With GameMode and MangoHud: `gamemoderun gamescope … --mangoapp -- %command%`.

### Stretched 4:3 (other aspect ratios)

To play at 4:3 (or 5:4, 16:10…) with the picture **stretched to fill the screen** instead of black bars at the sides, put `stretch` and the ratio in the game's launch options (Steam → the game → Properties → Launch options):

```
stretch 4:3 %command%
```

- The game then runs in Gamescope at that ratio and the monitor's height (4:3 on a 2560×1440 screen: 1920×1440), and the picture is stretched to the whole monitor, at its refresh rate.
- An exact resolution instead of a ratio, e.g. a lower one for more FPS: `stretch 1280x960 %command%` or `stretch 1440x1080 %command%`.
- In the game, pick **Fullscreen** at that resolution; it's usually the only one offered.
- Example, Deadlock at 16:10: launch options `stretch 16:10 %command%`; in its Video settings Window mode **Full Screen**, aspect ratio **16x10**, and the largest 16:10 resolution offered (2304×1440 on a 2560×1440 monitor), then Apply Settings and restart the game.
- It opens on the monitor that has focus when the game starts, and uses that monitor's resolution.
- With GameMode and MangoHud: `gamemoderun stretch 4:3 mangohud %command%` (MangoHud then runs as Gamescope's overlay).
- More Gamescope options go before the ratio. If the mouse leaves the game or the camera spins in a shooter: `stretch --force-grab-cursor 4:3 %command%`.
- Back to normal: remove `stretch 4:3` from the launch options.
- **Still black bars?** If `stretch` can't stretch (no Hyprland monitor found, no Gamescope), the game starts normally and a "Game not stretched" notification says why. No notification and still bars: check the launch options are saved, and while the game runs, `pgrep -a gamescope` should list it.

Hyprland itself can't stretch a game: a game at a lower Fullscreen resolution is scaled up keeping its shape, with black bars. `stretch` is in `gaming/stretch` (installed to `/usr/local/bin`).

**Why a launch option for each game, not automatic:** to stretch, Gamescope has to give the game a screen in that game's ratio, so it must know the ratio before the game starts. Without it, Proton fits the game's resolution into the monitor keeping its shape: the black bars come from Proton, and Hyprland can't stretch a window. Steam has no launch options for all games, so the only other place to step in is a custom compatibility tool set as the default for every game, which would also run all the other games through one fixed Proton version. The launch option is set once per game: Steam keeps it, and updates don't touch it.

### Screen flickers in games

Most likely adaptive sync (VRR), which turns on for fullscreen windows (`SUPER + F` counts too). On VA monitors (most curved ones), brightness changes a little with the refresh rate, so when the FPS jumps (menus, loading screens, FPS above the monitor's refresh rate and back) the picture flickers.
1. **Check:** Settings → Displays → that monitor → Adaptive sync → **Off**. If the flicker is gone, it was VRR.
2. **Keep VRR, steady the FPS:** cap it a few frames below the refresh rate (e.g. 160 on a 165 Hz monitor) with the game's own FPS limit, or with MangoHud: launch options `MANGOHUD_CONFIG=fps_limit=160 mangohud %command%`. Flicker that's left is mostly in menus and loading screens.
3. **Or leave VRR off** for that monitor: no flicker, a little tearing or stutter when the FPS drops below the refresh rate.

If it flickers outside games, VRR is stuck on: a notification says so, and logging out and back in fixes it.

## Games on an NTFS drive

Steam can install games on a Windows (NTFS) drive, but mount it at boot on a fixed path so the library is always found. Get its UUID with `lsblk -f`, then add a line to `/etc/fstab` (`nofail` lets the PC boot without it):

```
UUID=<uuid>  /mnt/games  ntfs3  uid=1000,gid=1000,iocharset=utf8,prealloc,nofail,x-gvfs-show  0 0
```

(`uid`/`gid`: your `id -u` and `id -g`), then `sudo mkdir -p /mnt/games && sudo systemctl daemon-reload && sudo mount /mnt/games` and add `/mnt/games/SteamLibrary` in Steam → Settings → Storage.

**Proton's Windows folders stay on your Linux drive by themselves.** Proton keeps a Windows folder ("prefix") per game in the library's `steamapps/compatdata`. Prefixes need symlinks, case-sensitive file names and Linux permissions, which NTFS doesn't handle well (Valve doesn't support it), so games can fail to start or break after an update. `arch-snrs-steam-prefixes` makes `steamapps/compatdata` of each library on an NTFS drive a link to `~/.local/share/Steam/compatdata-<drive UUID>`; the game files themselves stay on the drive.
- It runs at login and whenever Steam's library list changes (`~/.config/systemd/user/arch-snrs-steam-prefixes.{service,path}`), so a library you add later is covered too.
- A library with no prefixes yet is linked right away. Prefixes already on the drive are moved only while Steam is closed (with Steam open they're moved at the next login). To move them now, quit Steam and run `arch-snrs-steam-prefixes`.
- It never overwrites a prefix: if a game has one in both places, it says so and leaves both; delete the one you don't need and run it again.
- If the link is broken (the drive comes from another PC or user, or this PC was reinstalled and its prefixes are gone), it is deleted and made again, with new empty prefixes: games set themselves up again at the next launch, and Steam Cloud saves come back.
- **exFAT and FAT drives can't hold the link**, so it only warns and moves nothing. Proton prefixes there often break: move the library to an NTFS or Linux drive (Steam → Settings → Storage → the drive → Move).
- To see what it did: `journalctl --user -u arch-snrs-steam-prefixes`.

## Dual-booting with Windows

If Windows is on the same PC and uses the same NTFS drive, turn off **Fast Startup** in Windows **before** Linux writes to that drive. With it on, "Shut down" in Windows is really a hibernation: Windows keeps its own snapshot of every NTFS drive's folder structure and trusts it over the disk when it starts again. Whatever Linux wrote in between is lost: folders vanish (a whole Steam library, games Linux installed), while their space stays marked as used.
- **Turn it off** in Windows: run `powercfg /h off` in an admin terminal (also turns off hibernation), or Control Panel → Power Options → Choose what the power buttons do → uncheck *Turn on fast startup*. Windows updates sometimes turn it back on; check after big ones.
- **Restarting** from Windows into Linux is always a full shutdown; only *Shut down* hibernates.
- **Signs it already happened:** a Steam library on that drive suddenly empty ("Disk write error" when installing to it: its `steamapps` folder is gone), or `df -h` showing far more space used than `du -sh <drive>/*` adds up to. Then, in Windows, run `chkdsk <letter>: /f` on that drive (an admin terminal) to repair it and free the lost space. Pieces it recovers land in a `found.000` folder; they're safe to delete. Only then install games there from Linux again, and if Steam still says "Disk write error", make the library's empty `steamapps` folder (`mkdir -p <library>/steamapps/common`) and restart Steam.
- If Linux refuses to mount the drive, or mounts it read-only, see *NTFS drive won't mount* in the README's [Troubleshooting](README.md#troubleshooting).
- **Safest:** an NTFS drive shared by two systems stays fragile. If you game mostly on Linux, give its Steam library a Linux (ext4 or btrfs) partition; Windows keeps its own library on NTFS.

## Display, memory and drivers

- **Adaptive sync** (G-Sync/FreeSync) is on for fullscreen games only. Browsers, video players and chat apps never switch it (or HDR) on, so fullscreen YouTube doesn't blank the screen while the monitor changes mode. Change it per monitor in Settings → Displays, and enable it in your monitor's own menu too. If VRR ever gets stuck on outside a game (the screen flickers or dims), a notification tells you; logging out and back in fixes it.
- **Memory:** swap is compressed RAM (zram). The biggest RAM users are apps left open in the background: quit Discord and Steam's background mode when you game, stop containers you don't need (`docker compose down`), and keep Chrome's Memory Saver on.
- **NVIDIA:** RTX 50-series cards need the open kernel modules, which the `drivers` step installs: Arch's prebuilt `nvidia-open` for the `linux` kernel (`nvidia-open-lts` for `linux-lts`). With any other kernel (`linux-zen`...) it uses `nvidia-open-dkms`, compiled on your PC, plus each kernel's `-headers`, and swaps between them by itself.
- **NVIDIA card plus AMD integrated graphics** (Ryzen 7000/9000 CPUs): keep `vulkan-radeon` installed. Vulkan games pick the NVIDIA card on their own; removing the AMD driver only hides the integrated GPU and fixes nothing. Check which GPU Vulkan sees with `vulkaninfo --summary`.

## Troubleshooting

- **Game shows "Launching…" and then stops, or Play does nothing:** after Proton makes a new prefix for a game (first launch, a Proton version change, a deleted prefix), Steam installs Windows runtimes into it first (Visual C++, DirectX), in the background with no window. This can take several minutes. Meanwhile every click on Play stops at once (exit code 125 in `~/.local/share/Steam/logs/gameprocess_log.txt`). Wait, and don't click Play again; `pgrep -af 'iscriptevaluator|VC_redist'` shows whether it's still installing. Only if it's still going after 10 minutes is it stuck: quit Steam, start it again and launch the game.
- **Game doesn't start and you want to see why:** set its launch options to `PROTON_LOG=1 %command%`; Proton then writes `~/steam-<app ID>.log`. The app ID is in the game's Store page address.
- **Start with a fresh prefix** (a game broke after an update): quit Steam and delete the game's folder `<library>/steamapps/compatdata/<app ID>`. The next launch builds a new one and installs the runtimes again (see the first item). Saves and settings kept only in the prefix are lost; Steam Cloud saves come back.
