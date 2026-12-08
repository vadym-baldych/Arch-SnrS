#!/usr/bin/env python3
"""Check gaming/arch-snrs-steam-prefixes, which keeps Proton prefixes
(steamapps/compatdata) of Steam libraries on NTFS drives on the Linux drive, and that scripts/gaming.sh installs and enables it.

Runs the script on fake libraries in a temp folder, with `findmnt` and
`pgrep` replaced by stubs (so no real drives or Steam are needed):
- NTFS library without compatdata: a link is made, even with Steam open;
- NTFS library with prefixes, Steam closed: they move to
  ~/.local/share/Steam/compatdata-<UUID> and a link takes their place;
- the same with Steam open: nothing moves;
- a prefix already at the destination: neither copy is touched, exit 1;
- a library on a Linux file system: left alone;
- a broken link (drive from another PC, or a reinstall): deleted and made again;
- a library where no link can be made (exFAT/FAT): a warning, nothing moved;
- run twice: the second run changes nothing.
Run: python3 tests/check_steam_prefixes.py   (exit code 1 on a problem)
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "gaming", "arch-snrs-steam-prefixes")

FINDMNT = r"""#!/bin/bash
# findmnt -no FSTYPE|UUID -T <path>: answers from $FAKE_MOUNTS
# (lines "<path prefix> <fstype> <uuid>").
field="$2"; path="$4"
while read -r prefix fs uuid; do
  if [[ "$path" == "$prefix" || "$path" == "$prefix"/* ]]; then
    [[ "$field" == FSTYPE ]] && echo "$fs" || echo "$uuid"; exit 0
  fi
done < "$FAKE_MOUNTS"
echo ext4
"""
PGREP = """#!/bin/bash
# pgrep -x steam: "running" when $FAKE_STEAM_RUNNING is 1.
[[ "$FAKE_STEAM_RUNNING" == 1 && "$*" == *" steam" ]]
"""

problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


def setup(tmp):
    home = os.path.join(tmp, "home")
    steam = os.path.join(home, ".local/share/Steam")
    ntfs = os.path.join(tmp, "mnt/ntfs/SteamLibrary")
    ext4 = os.path.join(tmp, "mnt/ext4/SteamLibrary")
    for lib in (steam, ntfs, ext4):
        os.makedirs(os.path.join(lib, "steamapps"))
    with open(os.path.join(steam, "steamapps/libraryfolders.vdf"), "w") as fh:
        fh.write('"libraryfolders"\n{\n')
        for i, lib in enumerate((steam, ntfs, ext4)):
            fh.write(f'\t"{i}"\n\t{{\n\t\t"path"\t\t"{lib}"\n\t}}\n')
        fh.write("}\n")
    bin_dir = os.path.join(tmp, "bin")
    os.makedirs(bin_dir)
    for name, body in (("findmnt", FINDMNT), ("pgrep", PGREP)):
        p = os.path.join(bin_dir, name)
        with open(p, "w") as fh:
            fh.write(body)
        os.chmod(p, 0o755)
    mounts = os.path.join(tmp, "mounts")
    with open(mounts, "w") as fh:
        fh.write(f"{os.path.join(tmp, 'mnt/ntfs')} ntfs3 ABCD1234\n")
        fh.write(f"{os.path.join(tmp, 'mnt/ext4')} ext4 EEEE\n")
        fh.write(f"{os.path.join(tmp, 'mnt/exfat')} exfat 1A2B-3C4D\n")
    return home, steam, ntfs, ext4, bin_dir, mounts


def run(home, steam, bin_dir, mounts, steam_running=False):
    env = dict(os.environ, HOME=home, ARCH_SNRS_STEAM_DIR=steam,
               PATH=bin_dir + os.pathsep + os.environ["PATH"],
               FAKE_MOUNTS=mounts, FAKE_STEAM_RUNNING="1" if steam_running else "0")
    return subprocess.run(["bash", SCRIPT], env=env, capture_output=True, text=True)


def make_prefix(compat, appid):
    pfx = os.path.join(compat, appid, "pfx")
    os.makedirs(os.path.join(pfx, "drive_c"))
    with open(os.path.join(compat, appid, "version"), "w") as fh:
        fh.write("11.0-100\n")
    os.symlink("../drive_c", os.path.join(pfx, "dosdevices_c"))


def scenario(name, fn):
    tmp = tempfile.mkdtemp(prefix="steam-prefixes-")
    try:
        fn(*setup(tmp))
    except Exception as e:  # report and go on with the other scenarios
        problems.append(f"{name}: {e!r}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def no_compatdata(home, steam, ntfs, ext4, bin_dir, mounts):
    r = run(home, steam, bin_dir, mounts, steam_running=True)
    compat = os.path.join(ntfs, "steamapps/compatdata")
    target = os.path.join(steam, "compatdata-ABCD1234")
    check(r.returncode == 0, f"no compatdata: exit {r.returncode}: {r.stderr}")
    check(os.path.islink(compat) and os.readlink(compat) == target,
          "no compatdata: NTFS library's compatdata isn't a link to compatdata-<UUID>")
    check(os.path.isdir(target), "no compatdata: link target folder not created")
    check(not os.path.exists(os.path.join(ext4, "steamapps/compatdata")),
          "no compatdata: ext4 library was touched")
    check(not os.path.islink(os.path.join(steam, "steamapps/compatdata")),
          "no compatdata: Steam's own library was touched")


def move_closed(home, steam, ntfs, ext4, bin_dir, mounts):
    compat = os.path.join(ntfs, "steamapps/compatdata")
    ext_compat = os.path.join(ext4, "steamapps/compatdata")
    make_prefix(compat, "1422450")
    make_prefix(ext_compat, "570")
    r = run(home, steam, bin_dir, mounts)
    target = os.path.join(steam, "compatdata-ABCD1234")
    check(r.returncode == 0, f"move: exit {r.returncode}: {r.stderr}")
    check(os.path.islink(compat) and os.readlink(compat) == target,
          "move: compatdata not replaced by a link")
    check(os.path.isfile(os.path.join(target, "1422450/version")), "move: prefix not moved")
    check(os.path.islink(os.path.join(target, "1422450/pfx/dosdevices_c")),
          "move: symlinks inside the prefix not kept")
    check(not any(n.endswith(".partial") for n in os.listdir(target)),
          "move: .partial copy left behind")
    check(os.path.isdir(ext_compat) and not os.path.islink(ext_compat),
          "move: ext4 library's compatdata was moved")
    r2 = run(home, steam, bin_dir, mounts)
    check(r2.returncode == 0 and r2.stdout == "", f"move: second run did something: {r2.stdout}{r2.stderr}")


def move_open(home, steam, ntfs, ext4, bin_dir, mounts):
    compat = os.path.join(ntfs, "steamapps/compatdata")
    make_prefix(compat, "1422450")
    r = run(home, steam, bin_dir, mounts, steam_running=True)
    check(r.returncode == 0, f"steam open: exit {r.returncode}")
    check(os.path.isdir(compat) and not os.path.islink(compat)
          and os.path.isfile(os.path.join(compat, "1422450/version")),
          "steam open: prefixes moved while Steam was running")


def clash(home, steam, ntfs, ext4, bin_dir, mounts):
    compat = os.path.join(ntfs, "steamapps/compatdata")
    target = os.path.join(steam, "compatdata-ABCD1234")
    make_prefix(compat, "1422450")
    make_prefix(compat, "730")
    make_prefix(target, "1422450")
    r = run(home, steam, bin_dir, mounts)
    check(r.returncode == 1, f"clash: exit {r.returncode}, expected 1")
    check(os.path.isfile(os.path.join(compat, "1422450/version"))
          and os.path.isfile(os.path.join(target, "1422450/version")),
          "clash: a copy of the clashing prefix was lost")
    check(not os.path.islink(compat), "clash: compatdata replaced by a link despite the clash")


def broken_link(home, steam, ntfs, ext4, bin_dir, mounts):
    compat = os.path.join(ntfs, "steamapps/compatdata")
    target = os.path.join(steam, "compatdata-ABCD1234")
    os.symlink("/home/someone-else/.local/share/Steam/compatdata-ABCD1234", compat)
    r = run(home, steam, bin_dir, mounts, steam_running=True)
    check(r.returncode == 0, f"broken link: exit {r.returncode}: {r.stderr}")
    check(os.path.islink(compat) and os.readlink(compat) == target,
          "broken link: not replaced by a link to this PC's compatdata-<UUID>")
    check(os.path.isdir(target), "broken link: link target folder not created")
    check("Removing broken link" in r.stdout, "broken link: removal not reported")
    r2 = run(home, steam, bin_dir, mounts)
    check(r2.returncode == 0 and r2.stdout == "", f"broken link: second run did something: {r2.stdout}{r2.stderr}")


def no_links(home, steam, ntfs, ext4, bin_dir, mounts):
    # A folder no link can be made in stands in for exFAT/FAT.
    lib = os.path.join(os.path.dirname(os.path.dirname(ntfs)), "exfat/SteamLibrary")
    steamapps = os.path.join(lib, "steamapps")
    compat = os.path.join(steamapps, "compatdata")
    make_prefix(compat, "1422450")
    vdf = os.path.join(steam, "steamapps/libraryfolders.vdf")
    with open(vdf) as fh:
        text = fh.read()
    with open(vdf, "w") as fh:
        fh.write(text.replace(f'"{ext4}"', f'"{lib}"'))
    os.chmod(steamapps, 0o555)
    try:
        r = run(home, steam, bin_dir, mounts)
    finally:
        os.chmod(steamapps, 0o755)
    check(r.returncode == 0, f"exFAT: exit {r.returncode}: {r.stderr}")
    check("can't hold a link" in r.stderr, f"exFAT: no warning: {r.stdout}{r.stderr}")
    check(os.path.isdir(compat) and not os.path.islink(compat)
          and os.path.isfile(os.path.join(compat, "1422450/version")),
          "exFAT: prefixes were moved although no link can be made")
    check(not os.path.exists(os.path.join(steam, "compatdata-1A2B-3C4D")),
          "exFAT: a target folder was created")


scenario("no compatdata", no_compatdata)
scenario("broken link", broken_link)
if os.geteuid() != 0:  # root can write into a read-only folder
    scenario("exFAT", no_links)
scenario("move", move_closed)
scenario("steam open", move_open)
scenario("clash", clash)

with open(os.path.join(ROOT, "scripts", "gaming.sh")) as fh:
    gaming = fh.read()
for needle in ("gaming/arch-snrs-steam-prefixes\"", "arch-snrs-steam-prefixes.{service,path}",
               "default.target.wants/arch-snrs-steam-prefixes.service",
               "default.target.wants/arch-snrs-steam-prefixes.path"):
    check(needle in gaming, f"scripts/gaming.sh doesn't install/enable it ({needle})")

if problems:
    print("\n".join(f"FAIL: {p}" for p in problems))
    sys.exit(1)
print("OK: Proton prefixes on NTFS libraries are kept on the Linux drive")
