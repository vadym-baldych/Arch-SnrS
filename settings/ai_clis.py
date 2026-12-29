#!/usr/bin/env python3
"""AI command-line tools: install one, or remove it with everything it left.

Settings > CLIs shows this list and runs this file in a terminal; the `clis`
step (scripts/clis.sh) uses it to update the ones that are installed. None is
installed by default. From a terminal:

    ai_clis.py list               what there is, and what's installed
    ai_clis.py install NAME
    ai_clis.py remove NAME        asks first, unless --yes
    ai_clis.py installed          package names, for scripts/clis.sh
    ai_clis.py replace-old        swap packages of a dropped release line for
                                  the current one, for scripts/clis.sh

To add one, add it to CLIS and to SOFTWARE-LIST.md ("Optional AI CLIs").
Where each keeps its data must be rechecked now and then: see MAINTAINING.md.
"""
import glob
import os
import re
import shutil
import signal
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
HOME = os.path.expanduser("~")

# packages: the first is what gets installed; the others are builds of the same
#   tool that conflict with it, so one of those counts as installed too.
# old: those of them that stay on an old release line: updates replace them with
#   the first. (Always follow a tool's newest releases, not a "stable" line.)
# data: everything it keeps outside its package ({config}, {data}, {state} and
#   {cache} are the XDG folders; * works). In /tmp only your own files count.
# shared: like data, but kept while one of the named packages (or a command of
#   that name) is installed.
# sessions: (its session folders, a folder with a common name where it makes one
#   of the same name for each): only those are deleted there.
# root: folders of root's that can outlive the package (deleted with sudo).
# handler: the .desktop file it registers for its links, also deleted from
#   mimeapps.list.
# keyring: "service" names of logins it may save in the system keyring.
# units: systemd services it can create for itself.
ANTIGRAVITY_APPS = ["antigravity", "antigravity-ide", "antigravity-bin", "antigravity-ide-bin",
                    "antigravity-appimage"]
CLIS = {
    "claude": {
        "title": "Claude Code", "about": "Anthropic's coding agent", "command": "claude",
        "packages": ["claude-code"],
        "data": ["~/.claude", "~/.claude.json", "~/.claude.json.*", "{data}/claude", "{state}/claude",
                 "{cache}/claude", "{cache}/claude-cli-nodejs", "{data}/claude-agent-proxy",
                 "~/.local/bin/claude", "/tmp/claude", "/tmp/claude-*", "/tmp/cc-socks",
                 "{data}/applications/claude-code-url-handler.desktop",
                 # its link to the Chrome extension, per browser
                 "{config}/*/NativeMessagingHosts/com.anthropic.claude_code_browser_extension.json",
                 "{config}/*/*/NativeMessagingHosts/com.anthropic.claude_code_browser_extension.json"],
        "handler": "claude-code-url-handler.desktop",
        "root": ["/opt/claude-code", "/etc/claude-code"],
        "note": "The Claude Code extension for VS Code uses the same settings and login.",
    },
    "opencode": {
        "title": "OpenCode", "about": "Open-source agent for any model, also local ones", "command": "opencode",
        "packages": ["opencode", "opencode-bin"],
        "data": ["{config}/opencode", "{data}/opencode", "{state}/opencode", "{cache}/opencode", "~/.opencode",
                 "{data}/opentui", "/tmp/opencode", "/tmp/opencode-*"],
        "root": ["/etc/opencode"],
    },
    "codex": {
        "title": "Codex", "about": "OpenAI's coding agent", "command": "codex",
        "packages": ["openai-codex", "openai-codex-bin"],
        "data": ["~/.codex", "{cache}/codex-runtimes", "/tmp/codex-*", "/tmp/codex_*"],
        "root": ["/etc/codex"],
        "keyring": ["Codex Auth", "Codex MCP Credentials"],
        "note": "The Codex extension for VS Code uses the same settings and login.",
    },
    "copilot": {
        "title": "GitHub Copilot", "about": "GitHub's coding agent", "command": "copilot",
        "packages": ["github-copilot-cli-bin", "github-copilot-cli"],
        "data": ["~/.copilot", "{config}/.copilot", "{state}/.copilot", "{cache}/copilot", "/tmp/copilot-*"],
        "shared": {"{cache}/Microsoft/DeveloperTools": ["visual-studio-code-bin", "code"]},  # a device ID
        "keyring": ["copilot-cli"],
        "note": "Copilot in VS Code keeps chats and plugins in the same folder.",
    },
    "antigravity": {
        "title": "Antigravity", "about": "Google's coding agent", "command": "agy",
        "packages": ["antigravity-cli"],
        "data": ["~/.gemini/antigravity-cli", "~/.local/bin/agy", "/tmp/agy-*"],
        "shared": {"~/.gemini/config": ANTIGRAVITY_APPS, "~/.gemini/antigravity": ANTIGRAVITY_APPS,
                   "~/.gemini/antigravity-unified-session": ANTIGRAVITY_APPS,
                   "{config}/antigravity": ANTIGRAVITY_APPS,
                   # your instructions for all projects, which Gemini CLI reads too
                   "~/.gemini/GEMINI.md": [*ANTIGRAVITY_APPS, "gemini-cli", "gemini"],
                   "~/.gemini/AGENTS.md": [*ANTIGRAVITY_APPS, "gemini-cli", "gemini"]},
    },
    "grok": {
        "title": "Grok", "about": "xAI's coding agent (Grok Build)", "command": "grok",
        "packages": ["grok-build-cli-bin", "grok-build-bin", "grok-build", "grok-build-git"],
        "old": ["grok-build-bin", "grok-build", "grok-build-git"],  # 1.x
        "data": ["~/.grok", "/tmp/grok.log", "/tmp/grok-*"],
        "sessions": ("~/.grok/sessions/*/*", "/tmp/sessions"),
        "root": ["/etc/grok"],
    },
    "pi": {
        "title": "Pi", "about": "Small, extensible open-source agent for many models", "command": "pi",
        "packages": ["pi-coding-agent-bin", "pi-coding-agent", "pi-bin", "pi-coding-agent-git"],
        # ~/.pi today; the others are the layout Pi's tools are moving to
        "data": ["~/.pi", "{config}/pi", "{data}/pi", "{state}/pi", "{cache}/pi", "/tmp/pi-*"],
        "root": ["/opt/pi-coding-agent"],
    },
    "hermes": {
        "title": "Hermes", "about": "Nous Research's agent. Builds from source, so installing takes a while",
        "command": "hermes",
        "packages": ["hermes-agent", "hermes-agent-bin", "python-hermes-agent"],
        "data": ["~/.hermes", "{cache}/hermes", "{cache}/hermes-*", "{data}/hermes", "{state}/hermes",
                 "~/.local/bin/hermes",
                 "~/.local/bin/hermes-agent", "~/.local/bin/hermes-acp", "/tmp/hermes-*", "/tmp/.hermes_*"],
        # uv comes with it, and building it fills uv's cache (0.5 GB)
        "shared": {"{cache}/uv": ["uv"]},
        "root": ["/opt/hermes-agent", "/etc/hermes"],
        "units": "hermes-gateway*.service",
        "note": "The Hermes desktop app uses the same data.",
    },
}


def log(text):
    print(f"\033[1;34m[+]\033[0m {text}", flush=True)


def warn(text):
    print(f"\033[1;33m[!]\033[0m {text}", file=sys.stderr, flush=True)


def output(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, check=False).stdout
    except OSError:
        return ""


def run(argv):
    return subprocess.run(argv, check=False).returncode == 0


def installed_packages():
    return set(output(["pacman", "-Qq"]).split())


def package_of(cli, installed):
    """The installed package of this CLI, or None."""
    return next((p for p in cli["packages"] if p in installed), None)


def expand(path):
    def xdg(var, default):
        value = os.environ.get(var, "")
        return value if os.path.isabs(value) else os.path.join(HOME, default)

    path = path.format(config=xdg("XDG_CONFIG_HOME", ".config"), data=xdg("XDG_DATA_HOME", ".local/share"),
                       state=xdg("XDG_STATE_HOME", ".local/state"), cache=xdg("XDG_CACHE_HOME", ".cache"))
    return os.path.join(HOME, path[2:]) if path.startswith("~/") else path


def going_with(package):
    """The packages that removing this one removes: itself and dependencies
    nothing else needs, but not ones the installer wants."""
    if not package:
        return set()
    going = set(output(["pacman", "-Rs", "--print", "--print-format", "%n", package]).split())
    return going - (repo_packages() - {package})


def data_paths(cli, installed):
    """What removing the CLI deletes from the disk, outside its package."""
    going = going_with(package_of(cli, installed))
    left = installed - going

    def in_use(user):
        if user in left:
            return True
        program = shutil.which(user)  # not from pacman: npm, a vendor's installer...
        return bool(program) and user not in going

    patterns = list(cli["data"])
    for path, users in cli.get("shared", {}).items():
        if not any(map(in_use, users)):
            patterns.append(path)
    if cli.get("sessions"):
        own, elsewhere = cli["sessions"]
        patterns += [f"{elsewhere}/{os.path.basename(s)}" for s in glob.glob(expand(own)) if os.path.isdir(s)]
    found = []
    for pattern in map(expand, patterns):
        for path in sorted(glob.glob(pattern)) or [pattern]:  # glob skips broken links
            if not os.path.lexists(path) or path in found:
                continue
            if path.startswith("/tmp/") and os.lstat(path).st_uid != os.getuid():
                continue
            found.append(path)
    # Commands a tool's own installer or updater linked to its folder
    for link in sorted(glob.glob(os.path.join(HOME, ".local/bin/*"))):
        if os.path.islink(link) and link not in found:
            target = os.path.join(os.path.dirname(link), os.readlink(link))
            if any(os.path.normpath(target).startswith(p + "/") for p in found):
                found.append(link)
    return found


def forget_handler(desktop):
    """Take a deleted .desktop file out of your default apps."""
    path = expand("{config}/mimeapps.list")
    try:
        with open(path) as f:
            lines = f.readlines()
    except OSError:
        return
    kept = []
    for line in lines:
        kind, sep, apps = line.rstrip("\n").partition("=")
        if sep and desktop in apps.split(";"):
            apps = ";".join(a for a in apps.split(";") if a != desktop)
            if not apps.strip(";"):
                continue
            line = f"{kind}={apps}\n"
        kept.append(line)
    if kept != lines:
        with open(path, "w") as f:
            f.writelines(kept)
    run(["update-desktop-database", "-q", expand("{data}/applications")])


def delete(path):
    """Delete a file, link (not what it points to) or folder. True if it's gone."""
    try:
        if os.path.islink(path) or not os.path.isdir(path):
            os.unlink(path)
        else:
            def unlock(func, name, _exc):  # read-only folders, e.g. package caches
                os.chmod(os.path.dirname(name), 0o700)
                if os.path.isdir(name) and not os.path.islink(name):
                    os.chmod(name, 0o700)
                    shutil.rmtree(name)
                else:
                    os.unlink(name)
            shutil.rmtree(path, onexc=unlock)
    except FileNotFoundError:
        pass
    except OSError as e:
        warn(f"Couldn't delete {path}: {e.strerror}")
    return not os.path.lexists(path)


def processes(files, folders):
    """Your processes that run a program from `files` or from inside `folders`."""
    def ours(path):
        return path in files or any(path.startswith(f + "/") for f in folders)

    found = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{pid}").st_uid != os.getuid():
                continue
            exe = os.readlink(f"/proc/{pid}/exe").removesuffix(" (deleted)")
            with open(f"/proc/{pid}/cmdline") as f:
                args = f.read().split("\0")[:2]  # program, or interpreter and script
        except OSError:
            continue
        if ours(exe) or any(ours(a) for a in args):
            found.append(int(pid))
    return found


def ancestors():
    pids, pid = set(), os.getpid()
    while pid > 1:
        pids.add(pid)
        try:
            with open(f"/proc/{pid}/stat") as f:
                pid = int(f.read().rpartition(")")[2].split()[1])
        except OSError:
            break
    return pids


def stop(pids):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in pids:
            try:
                os.kill(pid, sig)
            except ProcessLookupError:
                pass
        for _ in range(30):
            pids = [p for p in pids if os.path.exists(f"/proc/{p}")]
            if not pids:
                return
            time.sleep(0.1)


def remove_units(pattern):
    for folder, ctl, sudo in ((expand("{config}/systemd/user"), ["systemctl", "--user"], []),
                              ("/etc/systemd/system", ["sudo", "systemctl"], ["sudo"])):
        units = [u for u in glob.glob(os.path.join(folder, pattern))]
        if units:
            run([*ctl, "disable", "--now", *map(os.path.basename, units)])
            run([*sudo, "rm", "-f", "--", *units])
            run([*ctl, "daemon-reload"])


def repo_packages():
    """Everything the installer's package lists want on the PC."""
    names = set()
    for path in glob.glob(os.path.join(REPO, "packages", "*.txt")):
        if os.path.basename(path) != "removed.txt":
            with open(path) as f:
                names |= {line.split("#", 1)[0].strip() for line in f}
    return names - {""}


def cached_packages(package, folder="/var/cache/pacman/pkg"):
    """Downloaded files of exactly this package (name-version-release-arch)."""
    name = re.compile(re.escape(package) + r"-[^-]+-[^-]+-[^-]+\.pkg\.tar\.\w+(\.sig)?$")
    try:
        return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if name.match(f)]
    except OSError:
        return []


def replace_old(cli, installed):
    """Swap a package of an old release line for the current one. Its data stays."""
    have = package_of(cli, installed)
    if have not in cli.get("old", []):
        return True
    new = cli["packages"][0]
    log(f"{cli['title']}: replacing {have} with {new}")
    # They conflict, and --noconfirm alone never removes a conflicting package.
    # --useask answers yes to that, in the transaction that installs the new
    # one: if it doesn't build, the old one stays.
    if run(["paru", "-S", "--noconfirm", "--useask", "--removemake", new]):
        return True
    warn(f"{new} didn't install (see above); keeping {have}")
    return False


def install(cli):
    have = package_of(cli, installed_packages())
    if have:
        log(f"{cli['title']} is already installed ({have})")
        return True
    log(f"Installing {cli['title']}")
    # --removemake: tools needed only to build it don't stay behind
    if not run(["paru", "-S", "--needed", "--noconfirm", "--removemake", cli["packages"][0]]):
        warn(f"{cli['title']} didn't install (see above)")
        return False
    log(f"{cli['title']} is installed. Run it in a terminal: {cli['command']}")
    return True


def remove(cli, ask=True):
    installed = installed_packages()
    package = package_of(cli, installed)
    paths = data_paths(cli, installed)
    root = [p for p in cli.get("root", []) if os.path.lexists(p)]
    if not package and not paths and not root:
        log(f"{cli['title']} isn't installed, and left nothing behind")
        return True

    print(f"Removing {cli['title']} deletes, for good:")
    for item in ([f"package {package}"] if package else []) + paths + root:
        print(f"  {item}")
    if cli.get("note"):
        print(cli["note"])
    if ask and input("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
        return False

    files = set(output(["pacman", "-Qlq", package]).split("\n")) if package else set()
    files = {f for f in files if f and not f.endswith("/")}
    running = processes(files, paths)
    if ancestors().intersection(running):
        warn(f"This runs inside {cli['title']}. Use Settings > CLIs or another terminal.")
        return False
    # The password first: if it's cancelled, nothing has changed yet
    if not run(["sudo", "-v"]):
        warn("Cancelled. Nothing was removed.")
        return False

    if cli.get("units"):
        remove_units(cli["units"])
    # A session still open would write its files again
    if running:
        log("Closing its running sessions")
        stop(processes(files, paths))

    if package:
        # -s also removes dependencies nothing else needs. Keep the ones the
        # installer wants anyway: marked as explicitly installed, they stay.
        going = set(output(["pacman", "-Rs", "--print", "--print-format", "%n", package]).split())
        keep = sorted((going - {package}) & repo_packages())
        if keep:
            run(["sudo", "pacman", "-D", "--asexplicit", *keep])
        targets = [package] + [p for p in (f"{package}-debug",) if p in installed]
        if not run(["sudo", "pacman", "-Rns", "--noconfirm", *targets]):
            warn("The package couldn't be removed (see above), so its data was kept.")
            return False

    log("Deleting its data")
    gone = [delete(p) for p in paths]
    root = [p for p in root if os.path.lexists(p)]  # what the package didn't take with it
    if root:
        gone.append(run(["sudo", "rm", "-rf", "--", *root]))
    if cli.get("handler"):
        forget_handler(cli["handler"])
    for name in cli["packages"]:
        gone.append(delete(expand(f"{{cache}}/paru/clone/{name}")))
    # Downloads of the package, and of the dependencies that went with it
    for name in sorted({*cli["packages"], *(installed - installed_packages() if package else ())}):
        cached = cached_packages(name)
        if cached:
            gone.append(run(["sudo", "rm", "-f", "--", *cached]))
    for service in cli.get("keyring", []):
        try:  # fails without a keyring, where there's nothing to delete
            subprocess.run(["secret-tool", "clear", "service", service], timeout=10, check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            pass
    parents = {os.path.dirname(expand(p)) for p in cli.get("shared", {}) if p.startswith(("~/.gemini/", "{cache}/Microsoft/"))}
    parents |= {expand(p) for p in cli.get("sessions", ())[1:]}
    for path in parents:
        try:
            os.rmdir(path)  # only if it's empty now
        except OSError:
            pass
    if not all(gone):
        warn(f"{cli['title']} is uninstalled, but some files are still there (see above)")
        return False
    log(f"{cli['title']} is completely removed")
    return True


def main(argv):
    ask = "--yes" not in argv
    args = [a for a in argv if a not in ("--yes", "--window")]
    if args == ["list"]:
        installed = installed_packages()
        for name, cli in CLIS.items():
            print(f"{name:12} {package_of(cli, installed) or '-':24} {cli['title']}: {cli['about']}")
        return 0
    if args == ["installed"]:
        installed = installed_packages()
        print("\n".join(filter(None, (package_of(c, installed) for c in CLIS.values()))))
        return 0
    if args == ["replace-old"]:
        installed = installed_packages()
        return 0 if all([replace_old(c, installed) for c in CLIS.values()]) else 1
    if len(args) == 2 and args[0] in ("install", "remove") and args[1] in CLIS:
        if os.getuid() == 0:
            warn("Run this as your user, not root.")
            return 1
        cli = CLIS[args[1]]
        return 0 if (install(cli) if args[0] == "install" else remove(cli, ask)) else 1
    print(__doc__.strip(), file=sys.stderr)
    print(f"\nNAME is one of: {', '.join(CLIS)}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        status = main(sys.argv[1:])
        # --window (from Settings): the terminal closes when this ends, so
        # leave it open while there's an error to read
        if status and "--window" in sys.argv:
            input("\nPress Enter to close")
    except (KeyboardInterrupt, EOFError):
        status = 130
    sys.exit(status)
