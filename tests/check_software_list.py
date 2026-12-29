#!/usr/bin/env python3
"""Check that SOFTWARE-LIST.md lists exactly what the installer installs/removes.

Installed: packages/*.txt (except removed.txt), `pacman_install` calls and
`*_pkgs=(...)` / `*_pkgs+=(...)` arrays in scripts/*.sh, and paru-bin
(scripts/aur.sh).
Optional: the AI CLIs of Settings > CLIs (settings/ai_clis.py), in the table
headed `| CLI package |`.
Removed: packages/removed.txt and `pacman -R`/`-Rn`/`-Rns` calls in scripts/*.sh
(not `-Rdd`: those swap a package for another and are documented as installs).
Run: python3 tests/check_software_list.py   (exit code 1 on mismatch)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = re.compile(r"^[a-z0-9@._+-]+$")


def read_list(path):
    names = set()
    with open(path) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if line:
                names.add(line)
    return names


def script_packages(pattern):
    """Package names following `pattern` in scripts, across `\\` continuations."""
    names = set()
    for path in glob.glob(os.path.join(ROOT, "scripts", "*.sh")):
        if os.path.basename(path) == "lib.sh":  # helper definitions, not installs
            continue
        text = open(path).read().replace("\\\n", " ")
        for line in text.splitlines():
            line = line.split("#", 1)[0]
            m = re.search(pattern, line)
            if not m:
                continue
            for word in line[m.end():].split():
                if word.startswith(("2>", ">", "|", "&", ";", ")")):
                    break
                last = ")" in word  # end of an array: name_pkgs=(a b)
                word = word.split(")", 1)[0]
                if PKG.match(word):
                    names.add(word)
                if last:
                    break
    return names


def package_rows(text, header="| Package |"):
    """Names in the first column of tables headed `| Package |`. Other tables
    (`| App |`: apps from their makers' downloads; `| Tool |`) aren't packages."""
    names, in_packages = set(), False
    row = re.compile(r"^\| `([^`]+)` \|")
    for line in text.splitlines():
        if not line.startswith("|"):
            in_packages = False  # a table ends at the first non-table line
        elif line.startswith(header):
            in_packages = True
        elif in_packages:
            m = row.match(line)
            if m:
                names.add(m.group(1))
    return names


def documented():
    text = open(os.path.join(ROOT, "SOFTWARE-LIST.md")).read()
    installed_part, _, rest = text.partition("## Built into this repo")
    removed_part = rest.partition("## Removed")[2]
    return package_rows(installed_part), package_rows(removed_part)


def main():
    installed = script_packages(r"\bpacman_install\b") | {"paru-bin"}
    # Packages picked at install time go into an array named *_pkgs that a
    # pacman_install call then installs (scripts/drivers.sh: nvidia_pkgs).
    installed |= script_packages(r"\b\w+_pkgs\+?=\(")
    for path in glob.glob(os.path.join(ROOT, "packages", "*.txt")):
        if os.path.basename(path) != "removed.txt":
            installed |= read_list(path)
    removed = read_list(os.path.join(ROOT, "packages", "removed.txt"))
    removed |= script_packages(r"pacman -Rn?s?( --noconfirm)?(?= )")

    doc_installed, doc_removed = documented()
    problems = []
    for name in sorted(installed - doc_installed):
        problems.append(f"installed but missing from SOFTWARE-LIST.md: {name}")
    for name in sorted(doc_installed - installed):
        problems.append(f"in SOFTWARE-LIST.md but not installed by any script/list: {name}")
    for name in sorted(removed - doc_removed):
        problems.append(f"removed but missing from SOFTWARE-LIST.md > Removed: {name}")
    for name in sorted(doc_removed - removed):
        problems.append(f"in SOFTWARE-LIST.md > Removed but not removed anywhere: {name}")

    sys.path.insert(0, os.path.join(ROOT, "settings"))
    import ai_clis
    optional = {cli["packages"][0] for cli in ai_clis.CLIS.values()}
    doc_optional = package_rows(open(os.path.join(ROOT, "SOFTWARE-LIST.md")).read(), "| CLI package |")
    for name in sorted(optional ^ doc_optional):
        problems.append(f"in only one of settings/ai_clis.py and SOFTWARE-LIST.md > Optional AI CLIs: {name}")
    # The installer must not install (or uninstall) what's chosen in Settings
    every_build = {p for cli in ai_clis.CLIS.values() for p in cli["packages"]}
    for name in sorted(every_build & (installed | removed)):
        problems.append(f"optional in Settings > CLIs, but also in the installer's lists: {name}")

    if problems:
        print("\n".join(problems))
        return 1
    print(f"SOFTWARE-LIST.md is up to date ({len(installed)} installed, {len(removed)} removed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
