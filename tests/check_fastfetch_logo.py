#!/usr/bin/env python3
"""Check the kitty logo of `ff` (fastfetch) moves with the text on resize.

The logo is printed as kitty Unicode placeholder text, not placed over the
screen (fastfetch's kitty / kitty-direct logo types), which stays put when kitty
rewraps the text and ends up on top of the prompt. Checks:
- ~/.zshrc's ff sends the picture (.kitty-image) and prints the placeholder
  text with --logo-type file-raw, at the size arch-theme writes it;
- the placeholder text (themes/arch-theme): one line per row, each setting the
  image's color, cols cells of U+10EEEE with the right row/column marks, and no
  graphics escape codes (fastfetch would count them as text width);
- the picture's escape codes: one image with U=1 (shown only through the
  placeholders), quiet (q=2, or kitty answers into the shell), chunks of at
  most 4096 bytes, and the PNG intact.
Run: python3 tests/check_fastfetch_logo.py   (exit code 1 on a problem)
"""
import base64
import importlib.machinery
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The start of kitty's gen/rowcolumn-diacritics.txt (v0.51.1).
KITTY_TABLE_START = [0x0305, 0x030D, 0x030E, 0x0310, 0x0312, 0x033D, 0x033E, 0x033F,
                     0x0346, 0x034A, 0x034B, 0x034C, 0x0350, 0x0351, 0x0352, 0x0357,
                     0x035B, 0x0363, 0x0364, 0x0365, 0x0366, 0x0367, 0x0368, 0x0369,
                     0x036A, 0x036B, 0x036C, 0x036D, 0x036E, 0x036F, 0x0483, 0x0484,
                     0x0485, 0x0486, 0x0487, 0x0592, 0x0593, 0x0594, 0x0595, 0x0597]


def load_arch_theme():
    path = os.path.join(ROOT, "themes", "arch-theme")
    loader = importlib.machinery.SourceFileLoader("arch_theme", path)
    spec = importlib.util.spec_from_loader("arch_theme", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def check():
    problems = []
    t = load_arch_theme()
    cols, rows = t.FASTFETCH_LOGO_CELLS
    image_id = t.FASTFETCH_LOGO_ID

    # ~/.zshrc's ff
    zshrc = open(os.path.join(ROOT, "dotfiles", "home", ".zshrc")).read()
    m = re.search(r"^ff\(\) \{\n(.*?)^\}", zshrc, re.S | re.M)
    if not m:
        problems.append(".zshrc: no ff() function")
    else:
        body = re.sub(r"\\\n\s*", " ", m.group(1))
        kitty = os.path.basename(t.FASTFETCH_LOGO_KITTY)
        image = os.path.basename(t.FASTFETCH_LOGO_KITTY_IMAGE)
        if re.search(r"--logo-type (kitty|kitty-direct|kitty-icat)\b", body):
            problems.append(".zshrc ff: places the logo over the screen (kitty logo type); "
                            "it ends up over the prompt when the window is resized")
        if "--logo-type file-raw" not in body:
            problems.append(".zshrc ff: doesn't print the placeholder logo with --logo-type file-raw")
        if kitty not in body:
            problems.append(f".zshrc ff: doesn't use {kitty}")
        sends = re.search(r"^\s*(print|printf|echo)\b[^\n]*\$\(<\s*\"?(\$\{?logo\}?-image|[^)]*"
                          + re.escape(image) + r")", body, re.M)
        if not sends:
            problems.append(f".zshrc ff: doesn't send the picture ({image}) to kitty first")
        if re.search(r"^\s*cat\b", body, re.M):
            problems.append(".zshrc ff: `cat` is aliased to bat in .zshrc; use $(<file)")
        w = re.search(r"--logo-width (\d+)", body)
        h = re.search(r"--logo-height (\d+)", body)
        if not (w and h and (int(w.group(1)), int(h.group(1))) == (cols, rows)):
            problems.append(f".zshrc ff: --logo-width/--logo-height must be {cols}/{rows} "
                            "(FASTFETCH_LOGO_CELLS in themes/arch-theme)")

    # Diacritics: arch-theme's table must be the start of kitty's.
    n = len(t.KITTY_DIACRITICS)
    if t.KITTY_DIACRITICS != KITTY_TABLE_START[:n] or n > len(KITTY_TABLE_START):
        problems.append("arch-theme: KITTY_DIACRITICS isn't the start of kitty's rowcolumn-diacritics table")

    # Placeholder text
    text = t.kitty_placeholders(cols, rows, image_id)
    lines = text.split("\n")
    color = "\x1b[38;2;{};{};{}m".format((image_id >> 16) & 255, (image_id >> 8) & 255, image_id & 255)
    if len(lines) != rows:
        problems.append(f"placeholder text: {len(lines)} lines, want {rows}")
    if "\x1b_G" in text:
        problems.append("placeholder text: has graphics escape codes (fastfetch counts them as width)")
    for r, line in enumerate(lines):
        if not line.startswith(color):
            problems.append(f"placeholder line {r + 1}: doesn't start by setting the image's color")
            break
        cells = line[len(color):].split("\x1b[")[0].split("\U0010EEEE")[1:]
        want = [chr(KITTY_TABLE_START[r]) + chr(KITTY_TABLE_START[c]) for c in range(cols)]
        if cells != want:
            problems.append(f"placeholder line {r + 1}: want {cols} cells marked row {r}, columns 0..{cols - 1}")
            break

    # Picture escape codes
    png = b"\x89PNG\r\n\x1a\n" + os.urandom(9000)
    esc = t.kitty_image(png, cols, rows, image_id)
    parts = re.findall(r"\x1b_G([^;]*);([^\x1b]*)\x1b\\", esc)
    if "".join(f"\x1b_G{k};{d}\x1b\\" for k, d in parts) != esc:
        problems.append("picture: not just graphics escape codes")
    elif parts:
        first = dict(kv.split("=") for kv in parts[0][0].split(","))
        want = {"a": "T", "f": "100", "U": "1", "i": str(image_id), "c": str(cols), "r": str(rows)}
        for k, v in want.items():
            if first.get(k) != v:
                problems.append(f"picture: first chunk needs {k}={v} (has {first.get(k)})")
        for i, (keys, data) in enumerate(parts):
            kv = dict(x.split("=") for x in keys.split(","))
            if kv.get("q") != "2":
                problems.append(f"picture chunk {i + 1}: no q=2, kitty would answer into the shell")
            if len(data) > 4096:
                problems.append(f"picture chunk {i + 1}: {len(data)} bytes (kitty takes at most 4096)")
            if kv.get("m") != ("0" if i == len(parts) - 1 else "1"):
                problems.append(f"picture chunk {i + 1}: wrong m= (more chunks follow) flag")
        if base64.b64decode("".join(d for _, d in parts)) != png:
            problems.append("picture: the PNG doesn't come back intact")
    return problems


def main():
    problems = check()
    if problems:
        print("\n".join(problems))
        return 1
    print("fastfetch logo OK: kitty placeholder text, moves with the text on resize")
    return 0


if __name__ == "__main__":
    sys.exit(main())
