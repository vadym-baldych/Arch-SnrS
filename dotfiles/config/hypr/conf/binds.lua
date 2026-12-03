local mainMod     = "SUPER"
local terminal    = "kitty"
local fileManager = "thunar"
-- Pressing the launcher key again closes it.
local menu        = "pkill -x fuzzel || fuzzel"

local function bind(keys, dispatcher, flags)
    hl.bind(keys, dispatcher, flags)
end
local function exec(cmd) return hl.dsp.exec_cmd(cmd) end

-- Apps
bind(mainMod .. " + Return",      exec(terminal))
bind(mainMod .. " + E",           exec(fileManager))
bind(mainMod .. " + D",           exec(menu))
bind(mainMod .. " + I",           exec("hypr-settings"))
bind(mainMod .. " + L",           exec("hyprlock"))
bind(mainMod .. " + SHIFT + E",   exec("wlogout"))
bind(mainMod .. " + SHIFT + V",   exec("cliphist list | fuzzel --dmenu --prompt 'Clipboard ❯ ' --placeholder 'Search history…' | cliphist decode | wl-copy"))
bind(mainMod .. " + SHIFT + T",   exec("arch-theme pick"))
bind(mainMod .. " + SHIFT + C",   exec("hyprpicker --autocopy"))

-- Windows
bind(mainMod .. " + Q",           hl.dsp.window.close())
bind(mainMod .. " + F",           hl.dsp.window.fullscreen({ action = "toggle" }))
bind(mainMod .. " + V",           hl.dsp.window.float({ action = "toggle" }))
bind(mainMod .. " + P",           hl.dsp.window.pseudo())
bind(mainMod .. " + J",           hl.dsp.layout("togglesplit"))

-- Focus / move with arrows
for _, dir in ipairs({ "left", "right", "up", "down" }) do
    bind(mainMod .. " + " .. dir,             hl.dsp.focus({ direction = dir }))
    bind(mainMod .. " + SHIFT + " .. dir,     hl.dsp.window.move({ direction = dir }))
end

-- Workspaces: SUPER + 1..0 switch, SUPER + SHIFT + 1..0 move window
for i = 1, 10 do
    local key = i % 10
    bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i }))
    bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end

-- Scratchpad
bind(mainMod .. " + S",           hl.dsp.workspace.toggle_special("magic"))
bind(mainMod .. " + SHIFT + S",   hl.dsp.window.move({ workspace = "special:magic" }))

-- Scroll through workspaces
bind(mainMod .. " + mouse_down",  hl.dsp.focus({ workspace = "e+1" }))
bind(mainMod .. " + mouse_up",    hl.dsp.focus({ workspace = "e-1" }))

-- Move / resize with SUPER + left / right mouse drag
bind(mainMod .. " + mouse:272",   hl.dsp.window.drag(),   { mouse = true })
bind(mainMod .. " + mouse:273",   hl.dsp.window.resize(), { mouse = true })

-- Screenshots: Print = select area and annotate, SHIFT + Print = full screen to file
bind("Print",                     exec('grim -g "$(slurp)" - | swappy -f -'))
bind("SHIFT + Print",             exec('grim ~/Pictures/Screenshots/$(date +%F_%H-%M-%S).png'))

-- Media keys (work on the lock screen too)
local held = { locked = true, repeating = true }
bind("XF86AudioRaiseVolume",  exec("wpctl set-volume -l 1.5 @DEFAULT_AUDIO_SINK@ 5%+"), held)
bind("XF86AudioLowerVolume",  exec("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),        held)
bind("XF86AudioMute",         exec("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),       { locked = true })
bind("XF86AudioMicMute",      exec("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),     { locked = true })
bind("XF86MonBrightnessUp",   exec("brightnessctl -e4 -n2 set 5%+"),                    held)
bind("XF86MonBrightnessDown", exec("brightnessctl -e4 -n2 set 5%-"),                    held)
bind("XF86AudioNext",         exec("playerctl next"),       { locked = true })
bind("XF86AudioPause",        exec("playerctl play-pause"), { locked = true })
bind("XF86AudioPlay",         exec("playerctl play-pause"), { locked = true })
bind("XF86AudioPrev",         exec("playerctl previous"),   { locked = true })
