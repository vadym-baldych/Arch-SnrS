#!/usr/bin/env bash
# Default apps: what opens when you click a file in Thunar (or any app).
# Each app is made default for every file type its .desktop file declares.
# Later entries win, so specific apps come after broad ones (mpv also claims
# audio, so audacious goes after it).
# Writes ~/.config/mimeapps.list via xdg-mime.

DEFAULT_APPS=(
  mpv.desktop                          # video
  audacious.desktop                    # music
  org.gnome.Loupe.desktop              # images
  org.pwmt.zathura-pdf-mupdf.desktop   # PDF, EPUB, XPS
  libreoffice-writer.desktop           # documents
  libreoffice-calc.desktop             # spreadsheets
  libreoffice-impress.desktop          # presentations
  org.xfce.mousepad.desktop            # text
  org.gnome.FileRoller.desktop         # archives
  thunar.desktop                       # folders
  org.mozilla.Thunderbird.desktop      # email links and .eml files
)
# The web browser is set separately below (Settings > Default browser can change it).

find_desktop() {
  local f
  for dir in "$HOME/.local/share/applications" /usr/local/share/applications /usr/share/applications; do
    f="$dir/$1"
    [[ -f "$f" ]] && { echo "$f"; return 0; }
  done
  return 1
}

for app in "${DEFAULT_APPS[@]}"; do
  file="$(find_desktop "$app")" || { warn "$app not installed; skipping"; continue; }
  mimes="$(grep -m1 '^MimeType=' "$file" | cut -d= -f2 | tr ';' ' ')"
  [[ -n "${mimes// }" ]] || continue
  log "Default for ${app%.desktop}"
  # shellcheck disable=SC2086
  xdg-mime default "$app" $mimes
done

# Text-ish types that no editor's .desktop lists explicitly.
xdg-mime default org.xfce.mousepad.desktop \
  text/plain text/markdown text/x-log application/x-shellscript application/json application/xml application/toml application/x-yaml

# Web browser: your pick in Settings (remembered in the state file), else
# Chrome, else LibreWolf. Updates keep your pick (unless it's uninstalled).
BROWSER_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/arch-snrs/browser"
browser="$(cat "$BROWSER_STATE" 2>/dev/null || true)"
if [[ -z "$browser" ]] || ! find_desktop "$browser" >/dev/null; then
  browser=""
  for b in google-chrome.desktop librewolf.desktop; do
    find_desktop "$b" >/dev/null && { browser="$b"; break; }
  done
fi
if [[ -n "$browser" ]]; then
  log "Default browser: ${browser%.desktop}"
  xdg-mime default "$browser" text/html application/xhtml+xml \
    x-scheme-handler/http x-scheme-handler/https x-scheme-handler/about x-scheme-handler/unknown
fi

# Rebuild the cache so file managers pick up the changes.
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

# Thunar: middle-click on a folder opens it in a new tab (Thunar's default is a
# new window). Set once, so if you change it in Preferences > Behavior,
# updates keep your choice.
THUNAR_MARK="${XDG_STATE_HOME:-$HOME/.local/state}/arch-snrs/thunar-middle-click-tab"
if [[ ! -f "$THUNAR_MARK" ]] && command -v thunar >/dev/null; then
  log "Thunar: middle-click opens folders in a new tab"
  # Through xfconf when its service is reachable (it caches settings and would
  # overwrite a file edit); otherwise straight into its settings file.
  if xfconf-query -c thunar -p /misc-middle-click-in-tab -n -t bool -s true 2>/dev/null \
     || python3 - "${XDG_CONFIG_HOME:-$HOME/.config}/xfce4/xfconf/xfce-perchannel-xml/thunar.xml" <<'PYEOF'
import os, sys
import xml.etree.ElementTree as ET
path = sys.argv[1]
if os.path.exists(path):
    tree = ET.parse(path)
    root = tree.getroot()
else:
    root = ET.Element("channel", name="thunar", version="1.0")
    tree = ET.ElementTree(root)
prop = next((p for p in root.findall("property") if p.get("name") == "misc-middle-click-in-tab"), None)
if prop is None:
    prop = ET.SubElement(root, "property", name="misc-middle-click-in-tab")
prop.set("type", "bool")
prop.set("value", "true")
os.makedirs(os.path.dirname(path), exist_ok=True)
ET.indent(tree)
tree.write(path, encoding="UTF-8", xml_declaration=True)
PYEOF
  then
    mkdir -p "$(dirname "$THUNAR_MARK")" && touch "$THUNAR_MARK"
  else
    warn "Could not set Thunar's middle-click to open tabs"
  fi
fi
