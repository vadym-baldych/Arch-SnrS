#!/usr/bin/env python3
"""Check that the clipboard picker (hypr/scripts/clipboard) gives text
entries and "Clear history" PNG icons, and images their SVG thumbnails.

fuzzel draws the selected entry's icon large when only a few entries match,
but only for SVG icons: that's the image preview, and text entries showed a
huge blank page in it. Runs entries() on a fake `cliphist list` with a fake
icon theme (needs rsvg-convert, as the picker does).
Run: python3 tests/check_clipboard_icons.py   (exit code 1 on a problem)
"""
import importlib.machinery
import importlib.util
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "dotfiles", "config", "hypr", "scripts", "clipboard")

loader = importlib.machinery.SourceFileLoader("clipboard", SCRIPT)
spec = importlib.util.spec_from_loader("clipboard", loader)
cb = importlib.util.module_from_spec(spec)
loader.exec_module(cb)

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48"/></svg>'
problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


class Done:
    def __init__(self, stdout="", returncode=0):
        self.stdout, self.returncode = stdout, returncode


if not shutil.which("rsvg-convert"):
    print("SKIP: rsvg-convert not installed")
    sys.exit(0)

tmp = tempfile.mkdtemp()
try:
    theme = os.path.join(tmp, "Papirus-Dark")
    for rel in ("48x48/mimetypes/text-x-generic.svg", "24x24/actions/edit-clear-all.svg"):
        os.makedirs(os.path.dirname(os.path.join(theme, rel)), exist_ok=True)
        with open(os.path.join(theme, rel), "w") as fh:
            fh.write(SVG)
    cb.ICON_DIRS = [theme]
    cb.CACHE = os.path.join(tmp, "cache", "thumbnails")
    cb.ICONS = os.path.join(tmp, "cache", "icons")
    os.makedirs(cb.CACHE)
    with open(os.path.join(cb.CACHE, "2.svg"), "w") as fh:  # an image's thumbnail, already made
        fh.write(SVG)

    real_run = cb.run

    def fake_run(cmd, **kw):
        if cmd[:2] == ["cliphist", "list"]:
            return Done("1\thello   world\n2\t[[ binary data 10 KiB png 640x480 ]]\n")
        return real_run(cmd, **kw)

    cb.run = fake_run
    rows = dict(cb.entries())
    text_icon = rows["1"].split("\x1f")[1]
    image_icon = rows["2"].split("\x1f")[1]
    check(text_icon.endswith(".png") and os.path.isfile(text_icon),
          f"text entry icon isn't a PNG file: {text_icon}")
    check(rows["1"].startswith("1\thello world\0"), f"text label wrong: {rows['1']!r}")
    check(image_icon.endswith("2.svg"), f"image entry should keep its SVG thumbnail: {image_icon}")
    clear = cb.png_icon("edit-clear-all")
    check(clear.endswith(".png") and os.path.isfile(clear),
          f"Clear history icon (only in 24x24/actions) isn't a PNG: {clear}")
    check(cb.png_icon("no-such-icon") == "no-such-icon", "a missing icon should fall back to its name")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if problems:
    print("\n".join(f"FAIL: {p}" for p in problems))
    sys.exit(1)
print("Clipboard icons OK: PNG for text and Clear history (no large preview), SVG thumbnails for images")
