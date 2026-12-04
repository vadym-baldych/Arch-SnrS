# Notes for Claude

- **SOFTWARE-LIST.md must always match what the installer installs.** Whenever a package is added, removed or moved (packages/*.txt, `pacman_install` in scripts/, packages/removed.txt), update SOFTWARE-LIST.md in the same change: put it in the right category with a short description and its source file, and move dropped packages to the Removed section. Then run `python3 tests/check_software_list.py`.
- **Every new app must have a themed tray icon if it can show one.** When adding an app package, check (in its source) whether it creates a tray icon (StatusNotifierItem / AppIndicator / Electron `Tray` / Qt `QSystemTrayIcon`) and how: its tray ID and whether it sends an icon name or a pixmap. Then make it match the bar:
  - icon name from the icon theme (Papirus panel icon, or a `-symbolic` one): nothing to do, arch-theme recolors Papirus's panel icons (`render_panel_icons`); Qt apps need the qt5ct/qt6ct icon theme (set in scripts/theme.sh);
  - pixmap or a full-color icon: add a one-color `arch-snrs-<app>-symbolic.svg` (e.g. from Simple Icons, CC0) to `dotfiles/local/share/icons/hicolor/scalable/apps/` and map the tray ID under `"icons"` in the tray section of `dotfiles/config/waybar/config.jsonc` (Electron IDs are `<productName>_status_icon_*`);
  - update the Tray row in README.md, and test it in the Arch container (Waybar + the real app, list tray IDs over D-Bus) when possible.
- Nerd Font icons in the Private Use Area (U+E000-F8FF) get stripped when written to files: use `\uXXXX` escapes in JSON/TOML/QML.
