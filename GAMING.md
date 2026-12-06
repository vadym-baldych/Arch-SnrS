# Gaming

Steam with Proton, Heroic, Lutris, GameMode, MangoHud and Gamescope, installed by the `gaming` step (`./install.sh gaming`). Back to the [README](README.md).

- [Steam and other stores](#steam-and-other-stores)
- [Games on an NTFS drive](#games-on-an-ntfs-drive)
- [Dual-booting with Windows](#dual-booting-with-windows)
- [Display, memory and drivers](#display-memory-and-drivers)
- [Troubleshooting](#troubleshooting)

## Steam and other stores

- **Steam:** set each game's launch options to `gamemoderun mangohud %command%` for the performance mode and FPS overlay.
- **Proton:** install GE-Proton through **ProtonUp-Qt** for games that need it.
- **Other stores:** **Heroic** (Epic, GOG, Amazon) and **Lutris**.

## Games on an NTFS drive

Steam and Heroic can install games on a Windows (NTFS) drive, but mount it at boot on a fixed path so the library is always found. Get its UUID with `lsblk -f`, then add a line to `/etc/fstab` (`nofail` lets the PC boot without it):

```
UUID=<uuid>  /mnt/games  ntfs3  uid=1000,gid=1000,iocharset=utf8,prealloc,nofail,x-gvfs-show  0 0
```

(`uid`/`gid`: your `id -u` and `id -g`), then `sudo mkdir -p /mnt/games && sudo systemctl daemon-reload && sudo mount /mnt/games` and add `/mnt/games/SteamLibrary` in Steam → Settings → Storage.

**Proton's Windows folders stay on your Linux drive by themselves.** Proton keeps a Windows folder ("prefix") per game in the library's `steamapps/compatdata`. Prefixes need symlinks, case-sensitive file names and Linux permissions, which NTFS, exFAT and FAT don't handle well (Valve doesn't support them there), so games can fail to start or break after an update. `arch-snrs-steam-prefixes` makes `steamapps/compatdata` of each library on such a drive a link to `~/.local/share/Steam/compatdata-<drive UUID>`; the game files themselves stay on the drive.
- It runs at login and whenever Steam's library list changes (`~/.config/systemd/user/arch-snrs-steam-prefixes.{service,path}`), so a library you add later is covered too.
- A library with no prefixes yet is linked right away. Prefixes already on the drive are moved only while Steam is closed (with Steam open they're moved at the next login). To move them now, quit Steam and run `arch-snrs-steam-prefixes`.
- It never overwrites a prefix: if a game has one in both places, it says so and leaves both; delete the one you don't need and run it again.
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
