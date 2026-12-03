# Notes for Claude

- **SOFTWARE-LIST.md must always match what the installer installs.** Whenever a package is added, removed or moved (packages/*.txt, `pacman_install` in scripts/, packages/removed.txt), update SOFTWARE-LIST.md in the same change: put it in the right category with a short description and its source file, and move dropped packages to the Removed section. Then run `python3 tests/check_software_list.py`.
- Nerd Font icons in the Private Use Area (U+E000-F8FF) get stripped when written to files: use `\uXXXX` escapes in JSON/TOML/QML.
