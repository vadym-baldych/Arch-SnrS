#!/usr/bin/env python3
"""AI command-line tools: install one, update it, or remove it with everything
it left.

Settings > CLIs shows this list and runs this file in a terminal; the `clis`
step (scripts/clis.sh) uses it to update the ones that are installed. None is
installed by default. From a terminal:

    ai_clis.py list               what there is, and what's installed
    ai_clis.py check              are the installed ones up to date?
    ai_clis.py install NAME
    ai_clis.py update NAME
    ai_clis.py update-all         every installed one, for scripts/clis.sh
    ai_clis.py remove NAME        asks first, unless --yes

Each is installed with its maker's own install script, into your home folder,
so its own updater works. These scripts are not pinned or checked against a
SHA-256, unlike the repo's other downloads: they always install the newest
release, and the tools then replace themselves, so a pin would only cover the
first minutes. They run as your user, never as root.

To add one, add it to CLIS and to SOFTWARE-LIST.md ("Optional AI CLIs").
Where each keeps its data must be rechecked now and then: see MAINTAINING.md.
"""
import contextlib
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
HOME = os.path.expanduser("~")

# script: its maker's install script (https), and `args` for it. It must put the
#   command in ~/.local/bin; `link` is for one that doesn't: what to link there.
#   (Always follow a tool's newest release line, not a "stable" one.)
# update: the arguments that make the command update itself.
# latest: where its newest version is published (the address its own installer
#   reads), and a pattern to find it there or in the address that redirects to.
# needs: packages the script or the tool can't do without.
# packages: Arch and AUR packages of the same tool. They were installed here
#   before; updates replace them with the maker's build and keep the data.
# package_first: the script refuses to run while such a package is installed.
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
VERSION = r"(\d+\.\d+\.\d+)"
JSON_VERSION = r'"version":\s*"(\d+\.\d+\.\d+)"'
GITHUB_TAG = r"/releases/tag/v(\d+\.\d+\.\d+)"
CLIS = {
    "claude": {
        "title": "Claude Code", "about": "Anthropic's coding agent", "command": "claude",
        "script": "https://claude.ai/install.sh", "update": ["update"],
        "latest": ("https://downloads.claude.ai/claude-code-releases/latest",
                   VERSION),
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
        "script": "https://opencode.ai/install", "update": ["upgrade"],
        "latest": ("https://opencode.ai/update/api/latest/cli/npm",
                   JSON_VERSION),
        "args": ["--no-modify-path"], "link": "~/.opencode/bin/opencode",
        "packages": ["opencode", "opencode-bin"],
        "data": ["{config}/opencode", "{data}/opencode", "{state}/opencode", "{cache}/opencode", "~/.opencode",
                 "{data}/opentui", "/tmp/opencode", "/tmp/opencode-*"],
        "root": ["/etc/opencode"],
    },
    "codex": {
        "title": "Codex", "about": "OpenAI's coding agent", "command": "codex",
        "script": "https://chatgpt.com/codex/install.sh", "update": ["update"],
        "latest": ("https://releases.openai.com/codex/channels/latest",
                   r'"tag_name":\s*"rust-v(\d+\.\d+\.\d+)"'),
        "packages": ["openai-codex", "openai-codex-bin"],
        "data": ["~/.codex", "{cache}/codex-runtimes", "/tmp/codex-*", "/tmp/codex_*"],
        "root": ["/etc/codex"],
        "keyring": ["Codex Auth", "Codex MCP Credentials"],
        "note": "The Codex extension for VS Code uses the same settings and login.",
    },
    "copilot": {
        "title": "GitHub Copilot", "about": "GitHub's coding agent", "command": "copilot",
        "script": "https://gh.io/copilot-install", "update": ["update"],
        "latest": ("https://github.com/github/copilot-cli/releases/latest",
                   GITHUB_TAG),
        "packages": ["github-copilot-cli-bin", "github-copilot-cli"],
        "data": ["~/.local/bin/copilot", "~/.copilot", "{config}/.copilot", "{state}/.copilot", "{cache}/copilot", "/tmp/copilot-*"],
        "shared": {"{cache}/Microsoft/DeveloperTools": ["visual-studio-code-bin", "code"]},  # a device ID
        "keyring": ["copilot-cli"],
        "note": "Copilot in VS Code keeps chats and plugins in the same folder.",
    },
    "antigravity": {
        "title": "Antigravity", "about": "Google's coding agent", "command": "agy",
        "script": "https://antigravity.google/cli/install.sh", "update": ["update"],
        "latest": ("https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json",
                   JSON_VERSION),
        "packages": ["antigravity-cli"],
        "data": ["~/.gemini/antigravity-cli", "~/.local/bin/agy", "/tmp/agy-*"],
        "shared": {"{cache}/antigravity": ANTIGRAVITY_APPS, "~/.gemini/config": ANTIGRAVITY_APPS, "~/.gemini/antigravity": ANTIGRAVITY_APPS,
                   "~/.gemini/antigravity-unified-session": ANTIGRAVITY_APPS,
                   "{config}/antigravity": ANTIGRAVITY_APPS,
                   # your instructions for all projects, which Gemini CLI reads too
                   "~/.gemini/GEMINI.md": [*ANTIGRAVITY_APPS, "gemini-cli", "gemini"],
                   "~/.gemini/AGENTS.md": [*ANTIGRAVITY_APPS, "gemini-cli", "gemini"]},
    },
    "grok": {
        "title": "Grok", "about": "xAI's coding agent (Grok Build)", "command": "grok",
        "script": "https://x.ai/cli/unified/install.sh", "update": ["update"],
        "latest": ("https://x.ai/cli/unified/latest",
                   VERSION),
        # x.ai/cli/install.sh, without unified/, is the old 1.x line
        "packages": ["grok-build-cli-bin", "grok-build-bin", "grok-build", "grok-build-git"],
        "data": ["~/.grok", "/tmp/grok.log", "/tmp/grok-*"],
        "sessions": ("~/.grok/sessions/*/*", "/tmp/sessions"),
        "root": ["/etc/grok"],
    },
    "pi": {
        "title": "Pi", "about": "Small, extensible open-source agent for many models", "command": "pi",
        "script": "https://pi.dev/install.sh", "update": ["update"],
        "latest": ("https://pi.dev/api/installer/releases/latest",
                   JSON_VERSION),
        "needs": ["nodejs", "npm"], "package_first": True,
        "packages": ["pi-coding-agent-bin", "pi-coding-agent", "pi-bin", "pi-coding-agent-git"],
        # ~/.pi today; the others are the layout Pi's tools are moving to
        "data": ["~/.pi", "{config}/pi", "{data}/pi", "{state}/pi", "{cache}/pi", "/tmp/pi-*"],
        "root": ["/opt/pi-coding-agent"],
    },
    "hermes": {
        "title": "Hermes", "about": "Nous Research's agent. A large download (2 GB)",
        "command": "hermes",
        "script": "https://hermes-agent.nousresearch.com/install.sh", "update": ["update"],
        "latest": ("https://github.com/NousResearch/hermes-agent/releases/latest",
                   GITHUB_TAG),
        "args": ["--non-interactive"],
        "needs": ["git", "libatomic"],  # its own Node.js needs libatomic
        "packages": ["hermes-agent", "hermes-agent-bin", "python-hermes-agent"],
        "data": ["~/.hermes", "{cache}/hermes", "{cache}/hermes-*", "{data}/hermes", "{state}/hermes",
                 "~/.local/bin/hermes",
                 "~/.local/bin/hermes-agent", "~/.local/bin/hermes-acp", "/tmp/hermes-*", "/tmp/.hermes_*"],
        # it brings its own uv, which fills uv's usual folders
        "shared": {"{cache}/uv": ["uv"], "{data}/uv/python": ["uv"]},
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


def run_quiet(argv):
    return subprocess.run(argv, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def installed_packages():
    return set(output(["pacman", "-Qq"]).split())


def package_of(cli, installed):
    """The installed package of this CLI, or None."""
    return next((p for p in cli["packages"] if p in installed), None)


def command_path(cli):
    """Where its maker's build has its command."""
    return expand(f"~/.local/bin/{cli['command']}")


def installed_as(cli, installed):
    """"vendor" (its maker's build), the name of its package, or None."""
    return "vendor" if os.access(command_path(cli), os.X_OK) else package_of(cli, installed)


def find_version(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else None


def current_version(cli):
    """The installed version, or None if the command doesn't tell."""
    path = command_path(cli)
    try:
        text = subprocess.run([path if os.access(path, os.X_OK) else cli["command"], "--version"],
                              capture_output=True, text=True, errors="replace", check=False, timeout=30,
                              stdin=subprocess.DEVNULL, env=os.environ | {"NODE_DISABLE_COMPILE_CACHE": "1"}).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    return find_version(VERSION, text)


def latest_version(cli):
    """The newest published version, or None if that can't be read (offline)."""
    url, pattern = cli["latest"]
    if cli["command"] == "claude":  # it has a slower channel too, set in its settings
        with contextlib.suppress(OSError, ValueError, AttributeError):
            with open(expand("~/.claude/settings.json")) as f:
                if json.load(f).get("autoUpdatesChannel") == "stable":
                    url = os.path.dirname(url) + "/stable"
    return find_version(pattern, output(["curl", "-fsS", "--proto", "=https", "--max-time", "15",
                                         "-w", "\n%{redirect_url}", url]))


def check(cli):
    """(installed version, newest version, whether it's up to date). The last
    is None if either is unknown."""
    current, latest = current_version(cli), latest_version(cli)
    if not current or not latest:
        return current, latest, None
    number = [tuple(map(int, v.split("."))) for v in (current, latest)]
    return current, latest, number[0] >= number[1]


def check_text(current, latest, fresh):
    if fresh is None:
        return f"{current} · couldn't check" if current else "Couldn't check"
    return f"{current} · up to date" if fresh else f"{current} → {latest} available"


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
    links = [p for p in sorted(glob.glob(os.path.join(HOME, ".local/bin/*"))
                               + glob.glob(os.path.join(HOME, ".local/bin/.*"))) if os.path.islink(p)]
    more = True
    while more:  # again, for links to such links
        more = False
        for link in links:
            target = os.path.normpath(os.path.join(os.path.dirname(link), os.readlink(link)))
            if link not in found and any(target == p or target.startswith(p + "/") for p in found):
                found.append(link)
                more = True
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


SHELL_FILES = ["~/.zshrc", "~/.zshenv", "~/.zprofile", "~/.zlogin", "~/.bashrc", "~/.bash_profile",
               "~/.bash_login", "~/.profile", "{config}/fish/config.fish"]


@contextlib.contextmanager
def shell_files_kept():
    """Undo what an install script does to your shell's startup files. Several
    add ~/.local/bin to PATH there even when it's in it, and ~/.zshrc is a link
    to this repo's."""
    def look(path):
        link = os.readlink(path) if os.path.islink(path) else None
        try:
            with open(path, "rb") as f:
                return link, f.read(), os.stat(path).st_mode & 0o7777
        except OSError:
            return link, None, None

    before = {path: look(path) for path in map(expand, SHELL_FILES)}
    try:
        yield
    finally:
        for path, old in before.items():
            link, text, mode = old
            if look(path) == old:
                continue
            try:
                if os.path.lexists(path) and (os.readlink(path) if os.path.islink(path) else None) != link:
                    os.unlink(path)
                if link is not None and not os.path.lexists(path):
                    os.symlink(link, path)
                if text is not None:
                    with open(path, "wb") as f:
                        f.write(text)
                    os.chmod(path, mode)
                elif link is None and os.path.lexists(path):
                    os.unlink(path)
            except OSError as e:
                warn(f"Couldn't restore {path}: {e.strerror}")


def run_vendor(argv):
    """Run a maker's install script or updater, without letting it ask anything
    (in a session of its own it has no terminal to ask on) or edit your shell's
    startup files. True if it succeeded."""
    env = {k: v for k, v in os.environ.items() if k not in ("VERSION", "PREFIX")}  # some scripts read these
    env |= {"PATH": expand("~/.local/bin") + ":" + env.get("PATH", "/usr/bin"), "SHELL": "/bin/sh"}
    with shell_files_kept(), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cache:
        # npm's and Node.js's shared caches: Remove couldn't tell what in them is whose
        env |= {"npm_config_cache": cache, "NODE_DISABLE_COMPILE_CACHE": "1"}
        try:
            proc = subprocess.Popen(argv, env=env, cwd=HOME, stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            warn(f"{argv[0]}: {e.strerror}")
            return False
        try:
            return proc.wait() == 0
        except KeyboardInterrupt:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGTERM)
            proc.wait()
            raise


def run_script(cli):
    """Download the maker's install script completely, then run it."""
    with tempfile.TemporaryDirectory() as folder:
        script = os.path.join(folder, "install.sh")
        if not run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "20",
                    "--retry", "2", "-o", script, cli["script"]]):
            warn(f"Couldn't download {cli['script']}")
            return False
        with open(script, "rb") as f:
            if f.read(2) != b"#!":
                warn(f"{cli['script']} isn't a script (a web page?)")
                return False
        os.makedirs(expand("~/.local/bin"), exist_ok=True)  # some only use it if it's there
        if not run_vendor(["bash", script, *cli.get("args", [])]):
            return False
    command = command_path(cli)
    if cli.get("link") and (os.path.islink(command) or not os.path.exists(command)):
        with contextlib.suppress(FileNotFoundError):
            os.unlink(command)
        os.symlink(expand(cli["link"]), command)
    return os.access(command, os.X_OK)


def remove_package(package, installed):
    """Uninstall it with the dependencies nothing else needs. Keep those the
    installer wants anyway: marked as explicitly installed, they stay."""
    going = set(output(["pacman", "-Rs", "--print", "--print-format", "%n", package]).split())
    keep = sorted((going - {package}) & repo_packages())
    if keep:
        run(["sudo", "pacman", "-D", "--asexplicit", *keep])
    targets = [package] + [p for p in (f"{package}-debug",) if p in installed]
    return run(["sudo", "pacman", "-Rns", "--noconfirm", *targets])


def install(cli):
    """Install the maker's build, in place of a package of the same tool. Its
    data (settings, login) stays."""
    installed = installed_packages()
    package = package_of(cli, installed)
    done = installed_as(cli, installed) == "vendor"
    if done and not package:
        log(f"{cli['title']} is already installed")
        return True
    missing = [p for p in cli.get("needs", []) if not run_quiet(["pacman", "-T", p])]
    if missing and not run(["sudo", "pacman", "-S", "--needed", "--noconfirm", *missing]):
        warn(f"{cli['title']} needs {' '.join(missing)}, which didn't install (see above)")
        return False
    if package:
        log(f"{cli['title']}: replacing the package {package} with its maker's build")
    first = package and not done and cli.get("package_first")
    if first and not remove_package(package, installed):
        warn(f"The package {package} couldn't be removed (see above), so nothing changed")
        return False
    if not done:
        log(f"Installing {cli['title']} from {cli['script']}")
        if not run_script(cli):
            warn(f"{cli['title']} didn't install (see above)")
            if first:
                log(f"Putting the package {package} back")
                run(["paru", "-S", "--needed", "--noconfirm", "--removemake", package])
            return False
    if package and not first and not remove_package(package, installed):
        warn(f"The package {package} couldn't be removed (see above). Its maker's build is used from now on.")
        return False
    log(f"{cli['title']} is installed. Run it in a terminal: {cli['command']}")
    return True


def update(cli):
    installed = installed_packages()
    if package_of(cli, installed):
        return install(cli)  # replaces it with the newest release
    if not installed_as(cli, installed):
        warn(f"{cli['title']} isn't installed")
        return False
    log(f"Updating {cli['title']}")
    if run_vendor([command_path(cli), *cli["update"]]):
        return True
    warn(f"{cli['title']} didn't update (see above)")
    return False


def update_all():
    installed = installed_packages()
    here = [cli for cli in CLIS.values() if installed_as(cli, installed)]
    if not here:
        log("No AI CLIs installed (add them in Settings > CLIs)")
    return all([update(cli) for cli in here])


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
    files |= set(paths)  # a command can be a single file in ~/.local/bin
    running = processes(files, paths)
    if ancestors().intersection(running):
        warn(f"This runs inside {cli['title']}. Use Settings > CLIs or another terminal.")
        return False
    # The password first, if it's needed: if it's cancelled, nothing has changed yet
    downloads = [f for name in cli["packages"] for f in cached_packages(name)]
    system_units = cli.get("units") and glob.glob(os.path.join("/etc/systemd/system", cli["units"]))
    if (package or root or downloads or system_units) and not run(["sudo", "-v"]):
        warn("Cancelled. Nothing was removed.")
        return False

    if cli.get("units"):
        remove_units(cli["units"])
    # A session still open would write its files again
    if running:
        log("Closing its running sessions")
        stop(processes(files, paths))

    if package:
        if not remove_package(package, installed):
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
            print(f"{name:12} {installed_as(cli, installed) or '-':24} {cli['title']}: {cli['about']}")
        return 0
    if args == ["check"]:
        installed = installed_packages()
        for name, cli in CLIS.items():
            if installed_as(cli, installed):
                print(f"{name:12} {check_text(*check(cli))}")
        return 0
    if args == ["update-all"] and os.getuid() != 0:
        return 0 if update_all() else 1
    if len(args) == 2 and args[0] in ("install", "update", "remove") and args[1] in CLIS:
        if os.getuid() == 0:
            warn("Run this as your user, not root.")
            return 1
        cli = CLIS[args[1]]
        actions = {"install": lambda: install(cli), "update": lambda: update(cli), "remove": lambda: remove(cli, ask)}
        return 0 if actions[args[0]]() else 1
    print(__doc__.strip(), file=sys.stderr)
    print(f"\nNAME is one of: {', '.join(CLIS)}", file=sys.stderr)
    return 2


def interrupted(_signal, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    # Closing the terminal must stop an install and restore your files too
    signal.signal(signal.SIGHUP, interrupted)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        status = main(sys.argv[1:])
        # --window (from Settings): the terminal closes when this ends, so
        # leave it open while there's an error, or an update's result, to read
        if "--window" in sys.argv and (status or "update" in sys.argv):
            input("\nPress Enter to close")
    except (KeyboardInterrupt, EOFError):
        status = 130
    sys.exit(status)
