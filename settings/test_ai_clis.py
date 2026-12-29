#!/usr/bin/env python3
"""Tests for ai_clis.py. Nothing real is installed or removed: they run in a
temporary home, with stand-ins for pacman, sudo, paru, systemctl and secret-tool.
    python3 settings/test_ai_clis.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_clis  # noqa: E402

STUB = r"""#!/bin/bash
name="$(basename "$0")"
printf '%s\n' "$name $*" >>"$T/calls"
case "$name $*" in
  "pacman -Qq") cat "$T/installed" ;;
  "pacman -Qlq "*) echo "$T/pkg/bin/tool" ;;
  "pacman -Rs --print "*) printf '%s\n' "${@: -1}" ripgrep uv ;;
  "sudo -v") [[ ! -e "$T/no-password" ]] ;;
  "sudo pacman -Rns "*) [[ ! -e "$T/pacman-fails" ]] ;;
esac
"""


class Case(unittest.TestCase):
    def setUp(self):
        self.t = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t, True)
        self.home = os.path.join(self.t, "home")
        os.makedirs(os.path.join(self.t, "bin"))
        for name in ("pacman", "sudo", "paru", "systemctl", "secret-tool", "update-desktop-database"):
            path = os.path.join(self.t, "bin", name)
            with open(path, "w") as f:
                f.write(STUB)
            os.chmod(path, 0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
        env |= {"T": self.t, "HOME": self.home, "PATH": f"{self.t}/bin:{os.environ['PATH']}"}
        # Not the real /tmp: a session of yours may be using it
        self.tmp = os.path.join(self.t, "tmp")
        os.makedirs(self.tmp)
        real_expand = ai_clis.expand
        fake = mock.patch.object(ai_clis, "expand",
                                 lambda p: re.sub("^/tmp/", self.tmp + "/", p) if p.startswith("/tmp/")
                                 else real_expand(p))
        for patch in (fake, mock.patch.dict(os.environ, env, clear=True), mock.patch.object(ai_clis, "HOME", self.home)):
            patch.start()
            self.addCleanup(patch.stop)
        self.installed()

    def installed(self, *names):
        self.write("../installed", "\n".join(names))

    def write(self, path, text="x"):
        path = os.path.join(self.home, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def has(self, path):
        return os.path.lexists(os.path.join(self.home, path))

    def calls(self):
        with open(os.path.join(self.t, "calls")) as f:
            return f.read()

    def remove(self, name):
        return ai_clis.remove(ai_clis.CLIS[name], ask=False)


class Remove(Case):
    def test_removes_package_data_and_caches_only(self):
        self.installed("openai-codex", "ripgrep")
        for path in (".codex/auth.json", ".cache/paru/clone/openai-codex/PKGBUILD", ".claude/settings.json",
                     "project/.codex/config.toml"):
            self.write(path)
        self.assertTrue(self.remove("codex"))
        self.assertFalse(self.has(".codex"))
        self.assertFalse(self.has(".cache/paru/clone/openai-codex"))
        self.assertTrue(self.has(".claude/settings.json"))
        self.assertTrue(self.has("project/.codex/config.toml"))
        self.assertIn("sudo pacman -Rns --noconfirm openai-codex\n", self.calls())
        self.assertIn("secret-tool clear service Codex Auth", self.calls())

    def test_keeps_dependencies_the_installer_wants(self):
        self.installed("openai-codex", "ripgrep")
        with mock.patch.object(ai_clis, "repo_packages", return_value={"ripgrep", "git"}):
            self.assertTrue(self.remove("codex"))
        self.assertIn("sudo pacman -D --asexplicit ripgrep\n", self.calls())

    def test_downloads_of_removed_dependencies_go_too(self):
        self.installed("openai-codex", "uv", "git")
        looked_up = []
        with mock.patch.object(ai_clis, "installed_packages", side_effect=[{"openai-codex", "uv", "git"}, {"git"}]), \
                mock.patch.object(ai_clis, "cached_packages", side_effect=lambda n: looked_up.append(n) or []):
            self.assertTrue(self.remove("codex"))
        self.assertIn("uv", looked_up)
        self.assertNotIn("git", looked_up)

    def test_nothing_is_deleted_when_cancelled_or_failed(self):
        self.installed("grok-build")
        self.write(".grok/auth.json")
        for problem in ("no-password", "pacman-fails"):
            self.write(f"../{problem}")
            self.assertFalse(self.remove("grok"))
            self.assertTrue(self.has(".grok/auth.json"))
            os.unlink(os.path.join(self.t, problem))
        self.assertTrue(self.remove("grok"))
        self.assertFalse(self.has(".grok"))

    def test_shared_folder_stays_for_the_desktop_app(self):
        self.write(".gemini/config/config.json")
        self.write(".gemini/antigravity-cli/settings.json")
        self.installed("antigravity-cli", "antigravity")
        self.assertTrue(self.remove("antigravity"))
        self.assertTrue(self.has(".gemini/config/config.json"))
        self.assertFalse(self.has(".gemini/antigravity-cli"))
        self.installed("antigravity-cli")
        self.assertTrue(self.remove("antigravity"))
        self.assertFalse(self.has(".gemini"))

    def test_other_tools_in_the_shared_parent_stay(self):
        self.write(".gemini/settings.json")  # Gemini CLI's
        self.write(".gemini/config/config.json")
        self.installed("antigravity-cli")
        self.assertTrue(self.remove("antigravity"))
        self.assertTrue(self.has(".gemini/settings.json"))
        self.assertFalse(self.has(".gemini/config"))

    def test_link_is_deleted_but_not_its_target(self):
        self.write("dotfiles/grok/config.toml")
        os.symlink(os.path.join(self.home, "dotfiles/grok"), os.path.join(self.home, ".grok"))
        self.installed("grok-build-bin")
        self.assertTrue(self.remove("grok"))
        self.assertFalse(self.has(".grok"))
        self.assertTrue(self.has("dotfiles/grok/config.toml"))

    def test_commands_linked_to_its_folder(self):
        self.write(".grok/bin/agent-host")
        self.write(".local/bin/mine")
        for name, target in (("agent", "../../.grok/bin/agent-host"), ("other", "mine")):
            os.symlink(target, os.path.join(self.home, ".local/bin", name))
        self.installed("grok-build-cli-bin")
        self.assertTrue(self.remove("grok"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.home, ".local/bin"))), ["mine", "other"])

    def test_read_only_folders(self):
        self.write(".hermes/pkg/sub/file")
        for path in (".hermes/pkg/sub", ".hermes/pkg"):
            os.chmod(os.path.join(self.home, path), 0o500)
        self.installed("hermes-agent")
        self.assertTrue(self.remove("hermes"))
        self.assertFalse(self.has(".hermes"))

    def test_service_is_removed(self):
        self.write(".config/systemd/user/hermes-gateway.service")
        self.write(".config/systemd/user/other.service")
        self.installed("hermes-agent")
        self.assertTrue(self.remove("hermes"))
        self.assertFalse(self.has(".config/systemd/user/hermes-gateway.service"))
        self.assertTrue(self.has(".config/systemd/user/other.service"))
        self.assertIn("systemctl --user disable --now hermes-gateway.service", self.calls())

    def test_everything_claude_code_leaves(self):
        """Every kind of file found on a PC that used it."""
        gone = [".claude/projects/x.jsonl", ".claude.json", ".claude.json.backup.1", ".cache/claude-cli-nodejs/log",
                ".local/share/applications/claude-code-url-handler.desktop", "../tmp/claude-1000/x", "../tmp/cc-socks/x",
                ".config/google-chrome/NativeMessagingHosts/com.anthropic.claude_code_browser_extension.json",
                ".config/BraveSoftware/Brave-Browser/NativeMessagingHosts/"
                "com.anthropic.claude_code_browser_extension.json"]
        stay = [".config/google-chrome/NativeMessagingHosts/other.json", ".local/share/applications/other.desktop",
                "project/.claude/settings.json", "project/CLAUDE.md"]
        for path in gone + stay:
            self.write(path)
        mime = self.write(".config/mimeapps.list", "[Default Applications]\ntext/html=google-chrome.desktop\n"
                          "x-scheme-handler/claude-cli=claude-code-url-handler.desktop\n"
                          "text/x=a.desktop;claude-code-url-handler.desktop;\n")
        self.installed("claude-code")
        with mock.patch.dict(ai_clis.CLIS["claude"], root=[self.write("../opt/claude-code/x")]):
            self.assertTrue(self.remove("claude"))
        self.assertEqual([p for p in gone if self.has(p)], [])
        self.assertEqual([p for p in stay if not self.has(p)], [])
        with open(mime) as f:
            self.assertEqual(f.read(), "[Default Applications]\ntext/html=google-chrome.desktop\ntext/x=a.desktop;\n")
        self.assertIn(f"sudo rm -rf -- {self.home}/../opt/claude-code/x\n", self.calls())

    def test_pi(self):
        for path in (".pi/agent/auth.json", ".config/pi/mcp.json", "../tmp/pi-share-1/x", ".config/pip/pip.conf",
                     "project/.pi/settings.json"):
            self.write(path)
        self.installed("pi-coding-agent-bin")
        self.assertTrue(self.remove("pi"))
        self.assertEqual([self.has(p) for p in (".pi", ".config/pi", "../tmp/pi-share-1")], [False] * 3)
        self.assertTrue(self.has(".config/pip/pip.conf"))
        self.assertTrue(self.has("project/.pi/settings.json"))

    def test_grok_sessions_in_a_shared_temp_folder(self):
        self.write(".grok/sessions/%2Fhome/id-1/summary.json")
        self.write("../tmp/sessions/id-1/x")
        self.write("../tmp/sessions/not-groks/x")
        self.installed("grok-build-bin")
        self.assertTrue(self.remove("grok"))
        self.assertFalse(self.has("../tmp/sessions/id-1"))
        self.assertTrue(self.has("../tmp/sessions/not-groks/x"))

    def test_antigravity_login_files(self):
        for path in (".config/antigravity/credential-user-scope", ".gemini/antigravity-unified-session"):
            self.write(path)
        self.installed("antigravity-cli")
        self.assertTrue(self.remove("antigravity"))
        self.assertFalse(self.has(".config/antigravity"))
        self.assertFalse(self.has(".gemini"))
        self.assertTrue(self.has(".config"))

    def test_uv_cache_goes_only_with_uv(self):
        self.write(".cache/uv/x")
        self.installed("hermes-agent", "uv")
        with mock.patch.object(ai_clis, "repo_packages", return_value={"uv"}):
            self.assertTrue(self.remove("hermes"))
        self.assertTrue(self.has(".cache/uv/x"))
        self.assertTrue(self.remove("hermes"))
        self.assertFalse(self.has(".cache/uv"))

    def test_running_sessions_are_closed(self):
        tool = self.write(".grok/bin/grok")
        shutil.copy(shutil.which("sleep"), tool)
        os.chmod(tool, 0o755)
        session = subprocess.Popen([tool, "60"])
        other = subprocess.Popen(["sleep", "60"])
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        # Reap it as soon as it ends, or it stays in /proc as a zombie
        real_exists = os.path.exists
        with mock.patch("os.path.exists", side_effect=lambda p: (session.poll(), real_exists(p))[1]):
            self.installed("grok-build-bin")
            self.assertTrue(self.remove("grok"))
        self.assertIsNotNone(session.poll())
        self.assertIsNone(other.poll())


class Rest(Case):
    def test_installs_the_first_package_once(self):
        self.assertTrue(ai_clis.install(ai_clis.CLIS["copilot"]))
        self.assertIn("paru -S --needed --noconfirm --removemake github-copilot-cli-bin\n", self.calls())

    def test_old_release_line_is_replaced(self):
        self.installed("grok-build-bin", "openai-codex-bin")
        self.write(".grok/auth.json")
        self.assertEqual(ai_clis.main(["replace-old"]), 0)
        self.assertEqual([c for c in self.calls().splitlines() if c.startswith("paru")],
                         ["paru -S --noconfirm --useask --removemake grok-build-cli-bin"])
        self.assertTrue(self.has(".grok/auth.json"))

    def test_other_build_counts_as_installed(self):
        self.installed("openai-codex-bin")
        self.assertTrue(ai_clis.install(ai_clis.CLIS["codex"]))
        self.assertNotIn("paru", self.calls())

    def test_cached_files_of_exactly_this_package(self):
        cache = os.path.join(self.t, "cache")
        os.makedirs(cache)
        mine = ["openai-codex-0.180.0-1-x86_64.pkg.tar.zst", "openai-codex-0.180.0-1-x86_64.pkg.tar.zst.sig"]
        for name in [*mine, "openai-codex-bin-0.180.0-1-x86_64.pkg.tar.zst"]:
            open(os.path.join(cache, name), "w").close()
        self.assertEqual(ai_clis.cached_packages("openai-codex", cache), [os.path.join(cache, m) for m in mine])

    def test_data_is_always_inside_a_folder_of_its_own(self):
        """A typo in CLIS must never point at the home folder or an XDG folder."""
        for cli in ai_clis.CLIS.values():
            for pattern in [*cli["data"], *cli.get("shared", {})]:
                path = ai_clis.expand(pattern)
                if path.startswith(self.tmp + "/"):
                    self.assertRegex(path[len(self.tmp):], r"^/\.?[a-z]{2,}")
                    continue
                self.assertTrue(path.startswith(self.home + "/"), path)
                parts = path[len(self.home) + 1:].split("/")
                self.assertNotIn(parts, [[".config"], [".cache"], [".local"], [".gemini"], [".local", "share"], [".cache", "Microsoft"],
                                         [".local", "state"], [".local", "bin"]])
                self.assertNotIn("", parts)
                self.assertNotEqual(parts[-1].strip(".*"), "")


if __name__ == "__main__":
    unittest.main()
