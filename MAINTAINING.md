# Maintaining

Things in this repo that need a look from time to time, because nothing updates them by itself: patched packages, workarounds for other projects' bugs, version checks. When you add one, add an entry here in the same change; when you drop it, remove the entry.

Each entry says what it is, why it exists, how to update it, and when it can go.

## Patched packages

### fuzzel (app launcher)

- **What:** `fuzzel-arch-snrs`, fuzzel 1.15.1 plus `mouse.patch`, in `packages/fuzzel-arch-snrs/`. `scripts/packages.sh` builds and installs it in place of `fuzzel` / `fuzzel-git`. Added 2026-12-28.
- **Why:** in fuzzel the mouse wheel moves the selection one entry at a time instead of scrolling, and any mouse movement selects the entry under the pointer. Its only mouse setting (`enable-mouse`) turns the mouse off. With the patch:
  - the list slides row by row instead of being split in pages: the wheel moves it one row per notch (the highlight keeps its place on the screen) and stops at both ends, and the arrow keys slide it at the edges;
  - hovering selects only after the pointer moved 24 px without a 300 ms rest; the wheel or a key press starts that over.
- **If left alone:** it stays at this version; `pacman -Syu` doesn't update it. If a library update breaks the build, the next `./update.sh` rebuilds it, and installs the official `fuzzel` if that fails.
- **Check:** when Arch has a newer fuzzel (`pacman -Si fuzzel`), read its [changelog](https://codeberg.org/dnkl/fuzzel/src/branch/master/CHANGELOG.md).
- **Update to a new version:**
  1. In `PKGBUILD`, set `pkgver`, `pkgrel=1` and the release's SHA-256 (the same as in [Arch's PKGBUILD](https://gitlab.archlinux.org/archlinux/packaging/packages/fuzzel/-/blob/main/PKGBUILD); take over changes to its dependencies and build options too).
  2. If the patch no longer applies, redo it in `match.c`, `match.h`, `wayland.c` and `wayland.h`, and update its SHA-256.
  3. Run `./install.sh packages`, then try the launcher: wheel, a small nudge, a real move, a click.
- **Change only the patch:** update its SHA-256 and raise `pkgrel`, or PCs that have it won't rebuild. The numbers to tune: rows per wheel notch (the `1` / `-1` in the `matches_scroll()` calls), and `distance` and `rest_ms` in `hover_active()`.
- **Drop it when:** fuzzel gets settings for this. Then install `fuzzel` again, with swap code in `scripts/packages.sh` that removes `fuzzel-arch-snrs` first (they conflict).

## Lists that go out of date

### AI CLIs (Settings → CLIs)

- **What:** `CLIS` in `settings/ai_clis.py`: the package of each AI CLI, and the folders, keyring entries and services **Remove** deletes. Checked against each tool's docs, source or binary on 2026-12-29.
- **Why:** pacman only knows the package's own files; what a tool writes in the home folder has to be listed by hand.
- **If left alone:** a tool that moves its data leaves files behind after **Remove**; an AUR package that's renamed or dropped no longer installs or updates.
- **Check:** every few months, and when a tool gets a new major version: its docs on config folders and uninstalling, and that the AUR packages are maintained (`paru -Si`). Follow the newest release line, not a "stable" one: vendors start new lines under another package (Grok 2.x is `grok-build-cli-bin`, while `grok-build-bin` stays on 1.x).
- **Update:** edit `CLIS` (when switching packages, put the new one first and keep the old name after it, so existing installs are still recognized; list it under `old` too and updates swap it) and the table in SOFTWARE-LIST.md, then run `python3 settings/test_ai_clis.py` and `python3 tests/check_software_list.py`. List only folders that belong to that tool alone; use `shared` for others.
- **Drop an entry when:** the tool is discontinued. First remove it from your PCs in Settings, which can't do it afterwards.
