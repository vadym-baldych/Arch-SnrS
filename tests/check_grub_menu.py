#!/usr/bin/env python3
"""Check the GRUB menu scripts in boot/ on fake firmware entries.

boot/29_arch-snrs-other-systems (run on a copy whose 31_efi_bootnext is a
stub that prints one menu entry per firmware entry; efibootmgr and findmnt
are stubs too):
- other Linux systems first, then Windows, then the rest of 31's output;
- USB sticks and network boot left out;
- the fallback loader (\\EFI\\BOOT\\BOOTX64.EFI) on this system's own EFI
  partition ("UEFI OS", this same GRUB) left out, but kept on another disk;
- the output passes grub-script-check (when GRUB is installed).

boot/arch-snrs-grub-update (on a copy pointed at a temp /boot): with the boot
partition's GRUB older than the package it doesn't rebuild the menu and
prints the grub-install command: --bootloader-id=<id> for \\EFI\\<id>\\, and
--removable when GRUB is only the fallback loader.
Run: python3 tests/check_grub_menu.py   (exit code 1 on a problem)
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OTHER = os.path.join(ROOT, "boot", "29_arch-snrs-other-systems")
UPDATE = os.path.join(ROOT, "boot", "arch-snrs-grub-update")

OWN = "aaee49b0-c928-45b2-9741-f8de599763bb"     # this system's EFI partition
WIN = "3a448668-410b-433d-bcde-36680701b8b4"     # Windows' EFI partition
OTHER_DISK = "11111111-2222-3333-4444-555555555555"

FIRMWARE = f"""BootCurrent: 0002
BootOrder: 0002,0000,0003,0004,0005,0006
Boot0000* Windows Boot Manager\tHD(1,GPT,{WIN},0x800,0x64000)/\\EFI\\Microsoft\\Boot\\bootmgfw.efi
Boot0002* UEFI OS\tHD(1,GPT,{OWN},0x800,0x200000)/\\EFI\\BOOT\\BOOTX64.EFI0000424f
Boot0003* Fedora\tHD(1,GPT,{OTHER_DISK},0x800,0x200000)/\\EFI\\fedora\\shimx64.efi
Boot0004* USB Stick\tPciRoot(0x0)/Pci(0x14,0x0)/USB(3,0)/HD(1,MBR,0x1234,0x800,0x1000)
Boot0005* UEFI PXEv4\tPciRoot(0x0)/Pci(0x1c,0x0)/MAC(001122334455,0)/IPv4(0.0.0.0,0,DHCP)
Boot0006* Other disk fallback\tHD(1,GPT,{OTHER_DISK},0x800,0x200000)/\\EFI\\BOOT\\BOOTX64.EFI
"""

EFIBOOTMGR = """#!/bin/bash
cat "$FAKE_FIRMWARE"
"""
FINDMNT = """#!/bin/bash
# findmnt -no FSTYPE|PARTUUID --mountpoint /boot: vfat with $FAKE_OWN_UUID.
case "$*" in
  *FSTYPE*--mountpoint\\ /boot) echo vfat ;;
  *PARTUUID*--mountpoint\\ /boot) echo "$FAKE_OWN_UUID" ;;
  *FSTYPE*--target*) echo vfat ;;
esac
"""
# Stand-in for GRUB's 31_efi_bootnext: one if-block per firmware entry, plus
# a trailing line of its own.
BOOTNEXT = """#!/bin/sh
sed -n 's/^Boot\\([0-9A-F]\\{4\\}\\)\\* \\([^\t]*\\)\t.*/\\1 \\2/p' "$FAKE_FIRMWARE" |
while read -r num label; do
  cat <<EOF
if [ "\\$grub_platform" = "efi" ]; then
  menuentry '$label (EFI BootNext)' \\$menuentry_id_option 'efi-bootnext-$num' {
    if bootnext $num; then
      reboot
    fi
  }
fi
EOF
done
echo "# end of 31"
"""

problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


def write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    os.chmod(path, mode)


def stubs(tmp):
    bin_dir = os.path.join(tmp, "bin")
    write(os.path.join(bin_dir, "efibootmgr"), EFIBOOTMGR, 0o755)
    write(os.path.join(bin_dir, "findmnt"), FINDMNT, 0o755)
    write(os.path.join(tmp, "firmware"), FIRMWARE)
    env = dict(os.environ, PATH=bin_dir + ":" + os.environ["PATH"],
               FAKE_FIRMWARE=os.path.join(tmp, "firmware"), FAKE_OWN_UUID=OWN)
    return bin_dir, env


def check_other_systems(tmp):
    _, env = stubs(tmp)
    fake31 = os.path.join(tmp, "31_efi_bootnext")
    write(fake31, BOOTNEXT, 0o755)
    efidir = os.path.join(tmp, "sys-firmware-efi")
    os.makedirs(efidir)
    script = open(OTHER).read()
    check("BOOTNEXT=/etc/grub.d/31_efi_bootnext" in script and "/sys/firmware/efi" in script,
          "29_arch-snrs-other-systems: paths this test replaces have changed")
    script = script.replace("/etc/grub.d/31_efi_bootnext", fake31).replace("/sys/firmware/efi", efidir)
    copy = os.path.join(tmp, "29_other")
    write(copy, script, 0o755)
    r = subprocess.run(["sh", copy], capture_output=True, text=True, env=env)
    check(r.returncode == 0, f"29_arch-snrs-other-systems failed: {r.stderr}")
    out = r.stdout
    order = [line.split("'")[1] for line in out.splitlines() if "menuentry '" in line]
    check(order == ["Fedora (EFI BootNext)", "Other disk fallback (EFI BootNext)",
                    "Windows Boot Manager (EFI BootNext)"],
          f"menu entries/order wrong: {order}")
    check(out.rstrip().endswith("# end of 31"), "31's other output isn't kept after the entries")
    check("UEFI OS" not in r.stderr and "USB Stick" not in r.stderr,
          f"'Adding' lines name left-out entries: {r.stderr}")
    if shutil.which("grub-script-check"):
        g = subprocess.run(["grub-script-check"], input=out, capture_output=True, text=True)
        check(g.returncode == 0, f"grub-script-check: {g.stderr or g.stdout}")


def check_update_hint(tmp, layout, expect):
    """layout: files to create under the fake EFI partition."""
    case = tempfile.mkdtemp(dir=tmp)
    _, env = stubs(case)
    boot = os.path.join(case, "boot")
    write(os.path.join(boot, "grub", "x86_64-efi", "modinfo.sh"), "grub_package_version='2.12'\n")
    write(os.path.join(case, "usr-lib-grub", "x86_64-efi", "modinfo.sh"), "grub_package_version='2.14'\n")
    write(os.path.join(case, "default-grub"), "GRUB_TIMEOUT=5\n")
    for rel, content in layout.items():
        write(os.path.join(boot, rel), content)
    write(os.path.join(case, "bin", "grub-mkconfig"), "#!/bin/sh\necho MKCONFIG-RAN\n", 0o755)
    script = open(UPDATE).read()
    for old in ("/etc/default/grub", "/usr/lib/grub/", "/boot/grub", "[[ $EUID -eq 0 ]]",
                "for mp in /boot /efi /boot/efi"):
        check(old in script, f"arch-snrs-grub-update: '{old}' (replaced by this test) is gone")
    script = (script.replace("/etc/default/grub", os.path.join(case, "default-grub"))
              .replace("/usr/lib/grub/", os.path.join(case, "usr-lib-grub") + "/")
              .replace("/boot/grub", os.path.join(boot, "grub"))
              .replace("[[ $EUID -eq 0 ]]", "true")
              .replace("for mp in /boot /efi /boot/efi", f"for mp in {boot}"))
    copy = os.path.join(case, "update")
    write(copy, script, 0o755)
    r = subprocess.run(["bash", copy], capture_output=True, text=True, env=env)
    check(r.returncode == 0, f"grub-update ({expect}) failed: {r.stderr}")
    check("MKCONFIG-RAN" not in r.stdout, "grub-update rebuilt the menu for an old GRUB on the boot partition")
    check(expect in r.stderr, f"grub-update hint should contain '{expect}', got: {r.stderr}")


def main():
    tmp = tempfile.mkdtemp()
    try:
        check_other_systems(tmp)
        check_update_hint(tmp, {"EFI/arch/grubx64.efi": "GRUB", "EFI/BOOT/BOOTX64.EFI": "GRUB"},
                          "--bootloader-id=arch")
        check_update_hint(tmp, {"EFI/BOOT/BOOTX64.EFI": "...GRUB..."}, "--removable")
        check_update_hint(tmp, {"EFI/Microsoft/Boot/bootmgfw.efi": "MS"}, "wiki.archlinux.org")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        for p in problems:
            print("FAIL:", p)
        sys.exit(1)
    print("GRUB menu OK: order, no USB/PXE, no entry for this GRUB's fallback loader; "
          "grub-install hint for named and --removable installs")


if __name__ == "__main__":
    main()
