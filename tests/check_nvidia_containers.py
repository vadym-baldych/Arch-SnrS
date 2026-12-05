#!/usr/bin/env python3
"""Check that Docker containers get the GPU on NVIDIA PCs, and only there.

Checks:
- scripts/drivers.sh installs nvidia-container-toolkit inside its NVIDIA
  branch (`if grep -q 'nvidia' <<<"$gpus"`), after the driver itself, so it is
  installed on NVIDIA PCs only and finds the driver's libraries in place;
- nothing else installs it (packages/*.txt or another script), which would put
  it on PCs without an NVIDIA card;
- Docker itself is installed;
- the installer doesn't hide the GPU from Docker again: no "runtimes" /
  "default-runtime" / disabled "cdi" in what services.sh writes to
  /etc/docker/daemon.json (the toolkit's own refresh service and Docker's
  built-in support need no daemon.json entry).
Run: python3 tests/check_nvidia_containers.py   (exit code 1 on a problem)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_software_list import read_list  # noqa: E402

TOOLKIT = "nvidia-container-toolkit"
NVIDIA_IF = re.compile(r"""^if grep -q 'nvidia' <<<"\$gpus"; then$""")
DRIVER_INSTALL = 'pacman_install "${nvidia_all_pkgs[@]}"'


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as fh:
        return fh.read()


def code_lines(text):
    """Lines without comments (whole-line and trailing ` # ...`)."""
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            out.append("")
        else:
            out.append(re.sub(r"\s+#.*$", "", line))
    return out


def installs(line, name):
    return bool(re.search(r"\bpacman_install\b", line)) and name in line.split()


def nvidia_branch(lines):
    """(start, end) line indexes of the NVIDIA branch: from its `if` to the
    next top-level `elif`/`else`/`fi`."""
    for i, line in enumerate(lines):
        if NVIDIA_IF.match(line):
            for j in range(i + 1, len(lines)):
                if re.match(r"^(elif\b|else\b|fi\b)", lines[j]):
                    return i, j
            return i, len(lines)
    return None


def check():
    problems = []
    lines = code_lines(read("scripts", "drivers.sh"))
    branch = nvidia_branch(lines)
    if branch is None:
        return ["scripts/drivers.sh: NVIDIA branch (if grep -q 'nvidia' <<<\"$gpus\") not found"]
    start, end = branch

    toolkit_at = [i for i, l in enumerate(lines) if installs(l, TOOLKIT)]
    inside = [i for i in toolkit_at if start < i < end]
    outside = [i for i in toolkit_at if not start < i < end]
    if not inside:
        problems.append(f"scripts/drivers.sh: {TOOLKIT} isn't installed in the NVIDIA branch")
    for i in outside:
        problems.append(f"scripts/drivers.sh:{i + 1}: {TOOLKIT} installed outside the NVIDIA "
                        "branch (PCs without an NVIDIA card would get it)")

    driver_at = [i for i in range(start, end) if lines[i].strip() == DRIVER_INSTALL]
    if not driver_at:
        problems.append(f"scripts/drivers.sh: driver install ({DRIVER_INSTALL}) not found in the NVIDIA branch")
    elif inside and min(inside) < driver_at[0]:
        problems.append(f"scripts/drivers.sh:{min(inside) + 1}: {TOOLKIT} installed before the "
                        "NVIDIA driver")

    # Nowhere else: package lists and other scripts install on every PC.
    for path in glob.glob(os.path.join(ROOT, "packages", "*.txt")):
        if os.path.basename(path) != "removed.txt" and TOOLKIT in read_list(path):
            problems.append(f"packages/{os.path.basename(path)}: lists {TOOLKIT} "
                            "(every PC would get it; it belongs in the NVIDIA branch of drivers.sh)")
    for path in glob.glob(os.path.join(ROOT, "scripts", "*.sh")):
        name = os.path.basename(path)
        if name in ("drivers.sh", "lib.sh"):
            continue
        for n, line in enumerate(code_lines(open(path).read()), 1):
            if installs(line, TOOLKIT):
                problems.append(f"scripts/{name}:{n}: installs {TOOLKIT} on every PC")

    docker = False
    for path in glob.glob(os.path.join(ROOT, "packages", "*.txt")):
        if os.path.basename(path) != "removed.txt" and "docker" in read_list(path):
            docker = True
    if not docker:
        problems.append("docker isn't in any package list: the toolkit has nothing to give the GPU to")

    services = read("scripts", "services.sh")
    for key in ("runtimes", "default-runtime"):
        if re.search(rf"""["']{key}["']""", services):
            problems.append(f"scripts/services.sh: sets \"{key}\" in daemon.json; Docker finds the "
                            "GPU without it (CDI), and a wrong runtime breaks every container")
    if any(re.search(r"""["']cdi["']""", l) and re.search(r"\b(False|false)\b", l)
           for l in services.splitlines()):
        problems.append("scripts/services.sh: turns off CDI in daemon.json, which hides the GPU from containers")
    return problems


def main():
    problems = check()
    if problems:
        print("\n".join(problems))
        return 1
    print(f"NVIDIA containers OK: {TOOLKIT} installed on NVIDIA PCs only, after the driver")
    return 0


if __name__ == "__main__":
    sys.exit(main())
