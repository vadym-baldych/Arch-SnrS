-- Keybinds. Every shortcut is a named action with a default below.
--
-- Change them in Settings > Keyboard shortcuts: your changes are saved to
-- ~/.config/hypr/keybinds.lua (git-ignored, kept across updates) and override
-- the defaults here. SUPER + I shows a cheat sheet of the current shortcuts.
--
-- On every load this file also writes ~/.cache/arch-snrs/keybinds.json, the
-- list Settings and the cheat sheet read.

local mainMod     = "SUPER"
local terminal    = "kitty"
local fileManager = "thunar"
-- Pressing the launcher key again closes it.
local menu        = "pkill -x fuzzel || fuzzel"

local function exec(cmd) return hl.dsp.exec_cmd(cmd) end

-- Your changes: { [action id] = "MODS + KEY" }, "" = turned off.
local ok, user = pcall(require, "keybinds")
if not ok or type(user) ~= "table" then user = {} end

local catalog = {}

local function hlbind(keys, dispatcher, flags, desc)
    local opts = { description = desc }
    for k, v in pairs(flags or {}) do opts[k] = v end
    -- A bad key name only drops that one shortcut, not the rest of the file.
    local fine, err = pcall(hl.bind, keys, dispatcher, opts)
    if not fine then print("keybind '" .. keys .. "' skipped: " .. tostring(err)) end
end

-- One shortcut.
local function bind(id, group, desc, keys, dispatcher, flags)
    local current = user[id]
    if type(current) ~= "string" then current = keys end
    catalog[#catalog + 1] = { id = id, group = group, desc = desc, default = keys, keys = current }
    if current ~= "" then hlbind(current, dispatcher, flags, desc) end
end

-- A family: the same modifiers with several keys (arrows, 1..0, mouse).
-- Only the modifiers can be changed; `label` is how the keys are shown.
local function family(id, group, desc, mods, label, entries, flags)
    local current = user[id]
    if type(current) ~= "string" then current = mods end
    local members = {}
    for _, e in ipairs(entries) do members[#members + 1] = e[1] end
    catalog[#catalog + 1] = { id = id, group = group, desc = desc, default = mods, keys = current,
                              family = label, members = members }
    if current == "" then return end
    for _, e in ipairs(entries) do
        hlbind(current .. " + " .. e[1], e[2], flags, desc)
    end
end

-- Apps
bind("terminal",    "Apps", "Terminal",            mainMod .. " + Return",    exec(terminal))
bind("files",       "Apps", "File manager",        mainMod .. " + E",         exec(fileManager))
bind("launcher",    "Apps", "App launcher",        mainMod .. " + D",         exec(menu))
bind("cheatsheet",  "Apps", "Shortcut cheat sheet", mainMod .. " + I",        exec("hypr-settings --cheatsheet"))
bind("settings",    "Apps", "Settings",            mainMod .. " + comma",     exec("hypr-settings"))
bind("lock",        "Apps", "Lock screen",         mainMod .. " + L",         exec("hyprlock"))
bind("power",       "Apps", "Power menu",          mainMod .. " + SHIFT + E", exec("~/.config/hypr/scripts/power-menu"))
bind("clipboard",   "Apps", "Clipboard history",   mainMod .. " + SHIFT + V",
     exec("~/.config/hypr/scripts/clipboard"))
bind("notifications", "Apps", "Recent notifications, Do Not Disturb", mainMod .. " + N",
     exec("~/.config/hypr/scripts/notifications"))
bind("theme",       "Apps", "Pick a theme",        mainMod .. " + SHIFT + T", exec("arch-theme pick"))
bind("colorpicker", "Apps", "Color picker (copies hex)", mainMod .. " + SHIFT + C", exec("hyprpicker --autocopy"))
bind("layout",      "Apps", "Switch keyboard layout (EN / UA)", mainMod .. " + Space",
     exec("hyprctl switchxkblayout all next"))
bind("gamingmode",  "Apps", "Gaming mode on / off (effects, notifications, screen lock)", mainMod .. " + G",
     exec("~/.config/hypr/scripts/gaming-mode toggle"))

-- Windows
bind("close",       "Windows", "Close window",      mainMod .. " + Q", hl.dsp.window.close())
bind("fullscreen",  "Windows", "Fullscreen",        mainMod .. " + F", hl.dsp.window.fullscreen({ action = "toggle" }))
bind("float",       "Windows", "Float / tile",      mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))
bind("pseudo",      "Windows", "Pseudo-tile",       mainMod .. " + P", hl.dsp.window.pseudo())
bind("split",       "Windows", "Swap split direction", mainMod .. " + J", hl.dsp.layout("togglesplit"))

-- The window switcher works while its modifier is held (conf/switcher.lua).
local switcher = require("conf.switcher")
local switchKeys = "ALT + Tab"
bind("switcher",     "Windows", "Switch windows on all workspaces (hold, let go to pick)", switchKeys,
     switcher.next, { repeating = true })
bind("switcherback", "Windows", "Switch windows, backwards", "ALT + SHIFT + Tab",
     switcher.previous, { repeating = true })
switcher.setup((type(user.switcher) == "string" and user.switcher ~= "") and user.switcher or switchKeys)

local focusKeys, moveKeys = {}, {}
for _, dir in ipairs({ "left", "right", "up", "down" }) do
    focusKeys[#focusKeys + 1] = { dir, hl.dsp.focus({ direction = dir }) }
    moveKeys[#moveKeys + 1]   = { dir, hl.dsp.window.move({ direction = dir }) }
end
family("focus",      "Windows", "Focus window",  mainMod,              "Arrows", focusKeys)
family("movewindow", "Windows", "Move window",   mainMod .. " + SHIFT", "Arrows", moveKeys)
family("mousemove",   "Windows", "Move window with the mouse",   mainMod, "Left drag",
       { { "mouse:272", hl.dsp.window.drag() } },   { mouse = true })
family("mouseresize", "Windows", "Resize window with the mouse", mainMod, "Right drag",
       { { "mouse:273", hl.dsp.window.resize() } }, { mouse = true })

-- Workspaces
local wsKeys, wsMoveKeys = {}, {}
for i = 1, 10 do
    local key = tostring(i % 10)
    wsKeys[#wsKeys + 1]         = { key, hl.dsp.focus({ workspace = i }) }
    wsMoveKeys[#wsMoveKeys + 1] = { key, hl.dsp.window.move({ workspace = i }) }
end
family("workspace",     "Workspaces", "Go to workspace 1-10",          mainMod,              "1…0", wsKeys)
family("workspacemove", "Workspaces", "Move window to workspace 1-10", mainMod .. " + SHIFT", "1…0", wsMoveKeys)
family("workspacescroll", "Workspaces", "Next / previous workspace",   mainMod, "Scroll",
       { { "mouse_down", hl.dsp.focus({ workspace = "e+1" }) },
         { "mouse_up",   hl.dsp.focus({ workspace = "e-1" }) } })
bind("scratchpad",     "Workspaces", "Show / hide scratchpad",    mainMod .. " + S",
     hl.dsp.workspace.toggle_special("magic"))
bind("scratchpadmove", "Workspaces", "Move window to scratchpad", mainMod .. " + SHIFT + S",
     hl.dsp.window.move({ workspace = "special:magic" }))

-- Screenshots
local shotDir = "~/Pictures/Screenshots/$(date +%F_%H-%M-%S).png"
bind("shotcopy", "Screenshots", "Screenshot an area to the clipboard", "ALT + SHIFT + 4",
     exec('grim -g "$(slurp)" - | wl-copy --type image/png && notify-send -i camera-photo "Screenshot copied" "Paste it anywhere"'))
bind("shotsave", "Screenshots", "Screenshot an area to Pictures/Screenshots", "CTRL + ALT + SHIFT + 4",
     exec('f=' .. shotDir .. '; grim -g "$(slurp)" "$f" && notify-send -i camera-photo "Screenshot saved" "$f"'))
bind("shotarea", "Screenshots", "Screenshot an area (then annotate)", "Print",
     exec('grim -g "$(slurp)" - | swappy -f -'))
bind("shotfull", "Screenshots", "Screenshot the whole screen (saved to Pictures)", "SHIFT + Print",
     exec('grim ~/Pictures/Screenshots/$(date +%F_%H-%M-%S).png'))

-- Media keys (work on the lock screen too). scripts/osd changes the level and shows it.
local held = { locked = true, repeating = true }
local lock = { locked = true }
bind("volup",     "Media keys", "Volume up",        "XF86AudioRaiseVolume",  exec("~/.config/hypr/scripts/osd volume up"), held)
bind("voldown",   "Media keys", "Volume down",      "XF86AudioLowerVolume",  exec("~/.config/hypr/scripts/osd volume down"), held)
bind("mute",      "Media keys", "Mute",             "XF86AudioMute",         exec("~/.config/hypr/scripts/osd volume mute"), lock)
bind("micmute",   "Media keys", "Mute microphone",  "XF86AudioMicMute",      exec("~/.config/hypr/scripts/osd mic mute"), lock)
bind("brightup",  "Media keys", "Brightness up",    "XF86MonBrightnessUp",   exec("~/.config/hypr/scripts/osd brightness up"), held)
bind("brightdown","Media keys", "Brightness down",  "XF86MonBrightnessDown", exec("~/.config/hypr/scripts/osd brightness down"), held)
bind("next",      "Media keys", "Next track",       "XF86AudioNext",         exec("playerctl next"),       lock)
bind("pause",     "Media keys", "Play / pause",     "XF86AudioPause",        exec("playerctl play-pause"), lock)
bind("play",      "Media keys", "Play / pause (Play key)", "XF86AudioPlay",  exec("playerctl play-pause"), lock)
bind("prev",      "Media keys", "Previous track",   "XF86AudioPrev",         exec("playerctl previous"),   lock)

-- While Settings records a new shortcut, every other shortcut is paused so the
-- keys reach Settings. Escape always ends it (and still reaches Settings).
hl.define_submap("keycapture", function()
    hl.bind("Escape", hl.dsp.submap("reset"), { non_consuming = true })
end)

-- Write the catalog for Settings and the cheat sheet.
local function json(v)
    if type(v) == "table" then
        local parts = {}
        if #v > 0 then
            for _, item in ipairs(v) do parts[#parts + 1] = json(item) end
            return "[" .. table.concat(parts, ",") .. "]"
        end
        for k, item in pairs(v) do parts[#parts + 1] = json(tostring(k)) .. ":" .. json(item) end
        return "{" .. table.concat(parts, ",") .. "}"
    end
    return '"' .. tostring(v):gsub('[%c"\\]', function(c)
        return string.format("\\u%04x", c:byte())
    end) .. '"'
end

local home = os.getenv("HOME")
if home then
    local dir = (os.getenv("XDG_CACHE_HOME") or (home .. "/.cache")) .. "/arch-snrs"
    local f = io.open(dir .. "/keybinds.json", "w")
    if not f then
        os.execute("mkdir -p '" .. dir .. "'")
        f = io.open(dir .. "/keybinds.json", "w")
    end
    if f then
        f:write(json(catalog), "\n")
        f:close()
    end
end
