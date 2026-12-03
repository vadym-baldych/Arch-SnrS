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
  firefox.desktop                      # web pages
)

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

# Rebuild the cache so file managers pick up the changes.
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
