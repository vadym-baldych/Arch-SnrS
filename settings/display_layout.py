"""Display model and layout logic for Settings > Displays.

Pure Python (no GTK), so it can be tested anywhere:
    python3 settings/test_display_layout.py

Coordinates are Hyprland layout coordinates: logical pixels, i.e. a
2560x1440 monitor at scale 1.25 is 2048x1152 wide in the layout, and a
rotated (90/270 degree) monitor swaps width and height.
"""
import re

SCALES = ["1", "1.25", "1.5", "1.6", "1.75", "2"]
VRR_MODES = [("Off", 0), ("Always on", 1), ("Fullscreen only (games)", 2)]
# Index = Hyprland transform value (wl_output transform 0-7).
TRANSFORMS = ["Normal", "90°", "180°", "270°",
              "Flipped", "Flipped 90°", "Flipped 180°", "Flipped 270°"]
DEFAULT_VRR = 2


class Display:
    """One monitor, built from an entry of `hyprctl monitors all -j`."""

    def __init__(self, m, saved_vrr=None):
        self.name = m["name"]
        self.desc = " ".join(x for x in (m.get("make"), m.get("model")) if x)

        self.modes = []
        for s in m.get("availableModes", []):
            s = s.removesuffix("Hz")
            if s not in self.modes:
                self.modes.append(s)
        current = f'{m["width"]}x{m["height"]}@{float(m["refreshRate"]):.2f}'
        if current not in self.modes:
            self.modes.insert(0, current)
        self.mode = current

        self.scales = list(SCALES)
        scale = f'{float(m.get("scale", 1)):g}'
        if scale not in self.scales:
            self.scales.insert(0, scale)
        self.scale = scale

        self.transform = int(m.get("transform", 0)) % 8
        self.vrr = saved_vrr if saved_vrr in (0, 1, 2) else DEFAULT_VRR
        self.enabled = not m.get("disabled", False)
        mirror = m.get("mirrorOf") or "none"
        self.mirror = "" if mirror == "none" else mirror
        self.x, self.y = int(m.get("x", 0)), int(m.get("y", 0))

    @property
    def shown(self):
        """Takes its own place in the layout (enabled and not mirroring)."""
        return self.enabled and not self.mirror

    @property
    def size(self):
        w, h = (int(v) for v in self.mode.split("@")[0].split("x"))
        s = float(self.scale)
        w, h = round(w / s), round(h / s)
        return (h, w) if self.transform % 2 else (w, h)

    @property
    def resolution(self):
        return self.mode.split("@")[0]


def overlaps(x, y, w, h, other):
    ow, oh = other.size
    return x < other.x + ow and other.x < x + w and y < other.y + oh and other.y < y + h


def _snap(value, targets, threshold):
    best = min(targets, key=lambda t: abs(t - value))
    return best if abs(best - value) <= threshold else value


def place(d, others, threshold=0):
    """Move d to the nearest spot that shares an edge with another display
    and overlaps none. Along the shared edge, it snaps to aligned edges or
    centers within `threshold`. A position that is already valid is kept."""
    others = [o for o in others if o is not d]
    if not others:
        d.x, d.y = 0, 0
        return
    w, h = d.size
    best = None
    for o in others:
        ow, oh = o.size
        candidates = []
        for x in (o.x + ow, o.x - w):  # right of o, left of o
            y = min(max(d.y, o.y - h + 1), o.y + oh - 1)
            candidates.append((x, _snap(y, [o.y, o.y + oh - h, o.y + (oh - h) // 2], threshold)))
        for y in (o.y + oh, o.y - h):  # below o, above o
            x = min(max(d.x, o.x - w + 1), o.x + ow - 1)
            candidates.append((_snap(x, [o.x, o.x + ow - w, o.x + (ow - w) // 2], threshold), y))
        for cx, cy in candidates:
            if any(overlaps(cx, cy, w, h, p) for p in others):
                continue
            dist = (cx - d.x) ** 2 + (cy - d.y) ** 2
            if best is None or dist < best[0]:
                best = (dist, cx, cy)
    if best:
        d.x, d.y = int(best[1]), int(best[2])


def normalize(displays):
    """Shift the layout so its top-left corner is at 0x0."""
    shown = [d for d in displays if d.shown]
    if not shown:
        return
    mx, my = min(d.x for d in shown), min(d.y for d in shown)
    for d in shown:
        d.x -= mx
        d.y -= my


def validate(displays, primary):
    """Return an error message, or None if the configuration can be applied."""
    by_name = {d.name: d for d in displays}
    if not any(d.shown for d in displays):
        return "At least one display must stay enabled and not mirrored"
    for d in displays:
        if d.enabled and d.mirror:
            target = by_name.get(d.mirror)
            if target is None or not target.shown:
                return f"{d.name} mirrors {d.mirror}, which is off or mirroring itself"
    p = by_name.get(primary)
    if p is None or not p.shown:
        return "The primary display must be enabled and not mirroring"
    return None


def render_monitors_lua(displays, primary):
    lines = ["-- Written by Settings > Displays. Changes here are overwritten.", ""]
    for d in displays:
        if not d.enabled:
            lines.append(f'hl.monitor({{ output = "{d.name}", disabled = true }})')
            continue
        fields = [f'output = "{d.name}"', f'mode = "{d.mode}"']
        if d.mirror:
            fields += ['position = "auto"', f'mirror = "{d.mirror}"']
        else:
            fields.append(f'position = "{d.x}x{d.y}"')
        fields += [f"scale = {d.scale}", f"transform = {d.transform}",
                   f"vrr = {VRR_MODES[d.vrr][1]}"]
        lines.append("hl.monitor({ " + ", ".join(fields) + " })")
    lines += ["", "-- Primary display: workspace 1 opens here.",
              f'hl.workspace_rule({{ workspace = "1", monitor = "{primary}", default = true }})']
    return "\n".join(lines) + "\n"


def parse_saved(text):
    """Read back primary display and per-display VRR from a monitors.lua we wrote."""
    primary = re.search(r'workspace = "1", monitor = "([^"]+)"', text or "")
    vrr = {name: int(v) for name, v in
           re.findall(r'output = "([^"]+)"[^\n]*vrr = (\d)', text or "")}
    return (primary.group(1) if primary else None), vrr
