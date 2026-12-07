#!/usr/bin/env python3
"""Check gaming/stretch, the launch option that runs a game at another aspect
ratio in Gamescope, stretched to the monitor:
- `4:3` on a 2560x1440 165 Hz monitor: game 1920x1440, gamescope -W 2560
  -H 1440 -r 165 -f -S stretch;
- an exact size (1280x960) is used as is; odd widths from a ratio are rounded
  to even;
- `mangohud` before the game becomes --mangoapp; options before the ratio go
  to Gamescope;
- the focused monitor is used, read from Hyprland's socket (hyprctl only as
  a fallback: Steam's libraries can stop it from running);
- no ratio, no Hyprland or no Gamescope: the game itself starts;
- scripts/gaming.sh installs it to /usr/local/bin (Steam's PATH).
Run: python3 tests/check_stretch.py   (exit code 1 on a problem)
"""
import importlib.machinery
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "gaming", "stretch")

loader = importlib.machinery.SourceFileLoader("stretch", SCRIPT)
spec = importlib.util.spec_from_loader("stretch", loader)
st = importlib.util.module_from_spec(spec)
loader.exec_module(st)

problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


MON = (2560, 1440, 165)
GAME = ["/steam/reaper", "SteamLaunch", "--", "game.exe"]
base = ["gamescope", "-W", "2560", "-H", "1440"]

c = st.build(["4:3"] + GAME, MON)
check(c == base + ["-w", "1920", "-h", "1440", "-r", "165", "-f", "-S", "stretch", "--"] + GAME,
      f"4:3 command wrong: {c}")
c = st.build(["1280x960"] + GAME, MON)
check(c and c[5:9] == ["-w", "1280", "-h", "960"], f"exact size not used: {c}")
c = st.build(["5:4", "mangohud"] + GAME, MON)
check(c and c[5:9] == ["-w", "1800", "-h", "1440"] and "--mangoapp" in c
      and c[c.index("--") + 1:] == GAME, f"5:4 + mangohud wrong: {c}")
c = st.build(["4:3"] + GAME, (1366, 768, 60))
check(c and c[5:9] == ["-w", "1024", "-h", "768"], f"4:3 on 768p wrong: {c}")
c = st.build(["16:10"] + GAME, (1920, 1080, 144))
check(c and int(c[6]) % 2 == 0, f"width from a ratio should be even: {c}")
c = st.build(["--force-grab-cursor", "4:3"] + GAME, MON)
check(c and "--force-grab-cursor" in c[:c.index("--")], f"gamescope option not passed: {c}")
check(st.build(GAME, MON) is None, "no ratio should mean no gamescope")
check(st.build(["4:3"], MON) is None, "a ratio without a game should mean no gamescope")
check(st.without_stretch(["4:3"] + GAME) == GAME, "game command not found after the ratio")

# Focused monitor from hyprctl.
class Done:
    stdout = ('[{"name":"HDMI-A-1","width":1920,"height":1080,"refreshRate":144.001,"focused":false},'
              '{"name":"DP-3","width":2560,"height":1440,"refreshRate":164.999,"focused":true}]')

real = st.subprocess.run
st.subprocess.run = lambda *a, **k: Done()
try:
    check(st.focused_monitor() == (2560, 1440, 165), f"focused monitor wrong: {st.focused_monitor()}")
finally:
    st.subprocess.run = real

# Focused monitor from Hyprland's socket (no hyprctl: Steam's libraries can
# stop it from running).
import socket, tempfile, threading
with tempfile.TemporaryDirectory(dir="/tmp") as run:
    os.makedirs(os.path.join(run, "hypr", "sig"))
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(os.path.join(run, "hypr", "sig", ".socket.sock"))
    srv.listen(1)
    asked = []

    def serve():
        conn, _ = srv.accept()
        asked.append(conn.recv(100))
        conn.sendall(Done.stdout.encode())
        conn.close()
    threading.Thread(target=serve, daemon=True).start()
    old_env = dict(os.environ)
    os.environ.update(HYPRLAND_INSTANCE_SIGNATURE="sig", XDG_RUNTIME_DIR=run)
    st.subprocess.run = lambda *a, **k: (_ for _ in ()).throw(OSError("hyprctl broken"))
    try:
        got = st.focused_monitor()
    finally:
        st.subprocess.run = real
        os.environ.clear()
        os.environ.update(old_env)
        srv.close()
    check(got == (2560, 1440, 165), f"focused monitor from the socket wrong: {got}")
    check(asked == [b"j/monitors"], f"socket asked {asked}")

# Without Hyprland / Gamescope: the game starts on its own.
ran = []
st.os.execvp = lambda f, args: ran.append(args)
real_focus, real_which = st.focused_monitor, st.shutil.which
for focus, which, label in [(lambda: None, real_which, "without Hyprland"),
                            (lambda: MON, lambda name: None, "without gamescope")]:
    ran.clear()
    st.focused_monitor, st.shutil.which = focus, which
    sys.argv = ["stretch", "4:3"] + GAME
    try:
        st.main()
    finally:
        st.focused_monitor, st.shutil.which = real_focus, real_which
    check(ran == [GAME], f"{label}: the game should start by itself, ran {ran}")

check(os.access(SCRIPT, os.X_OK), "gaming/stretch isn't executable")
gaming = open(os.path.join(ROOT, "scripts", "gaming.sh")).read()
check('install -m755 "$ROOT/gaming/stretch" /usr/local/bin/stretch' in gaming,
      "scripts/gaming.sh doesn't install stretch to /usr/local/bin")

if problems:
    print("\n".join(f"FAIL: {p}" for p in problems))
    sys.exit(1)
print("stretch OK: ratio/size to gamescope -S stretch on the focused monitor, game starts without it")
