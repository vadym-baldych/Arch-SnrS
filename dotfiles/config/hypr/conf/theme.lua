-- Layout and effects for every theme. Colors come from ~/.config/hypr/colors.lua,
-- which `arch-theme` writes for the chosen theme (Ember fallback below).
--
-- Kept in its own module: if a key here is wrong for your Hyprland version,
-- only the look is affected; binds and autostart still load.

local ok, c = pcall(require, "colors")
if not ok or type(c) ~= "table" then
    c = { accent = "f2a477", accent2 = "d9653b", muted = "3a2c25" }
end

hl.config({
    general = {
        gaps_in     = 6,
        gaps_out    = 12,
        border_size = 2,
        col = {
            active_border   = { colors = { "rgba(" .. c.accent .. "ee)", "rgba(" .. c.accent2 .. "ee)" }, angle = 45 },
            inactive_border = "rgba(" .. c.muted .. "cc)",
        },
    },

    decoration = {
        rounding       = 12,
        rounding_power = 2,
        active_opacity   = 1.0,
        inactive_opacity = 0.94,

        shadow = {
            enabled      = true,
            range        = 14,
            render_power = 3,
            color        = 0x88000000,
        },

        blur = {
            enabled  = true,
            size     = 6,
            passes   = 3,
            vibrancy = 0.17,
        },
    },

    animations = {
        enabled = true,
    },
})

-- Smooth, calm animations. Speed is in tenths of a second (3.5 = 350 ms).
-- Opening: the window grows from 94% and fades in on an ease-out curve, so
-- most of the motion happens in the first ~120 ms and the rest settles
-- softly, with no bounce. Closing is quicker than opening and eases in.
-- Moving/resizing uses a spring that stops without overshoot and picks up
-- smoothly when interrupted (e.g. tiling while windows still move).
hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1}, {0.32, 1} } })
hl.curve("easeInQuad",   { type = "bezier", points = { {0.11, 0}, {0.5, 0} } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5}, {0.75, 1} } })
-- damping a bit under 2 * sqrt(stiffness * mass): settles in ~300 ms, no visible overshoot
hl.curve("glide",        { type = "spring", mass = 1, stiffness = 300, damping = 32 })

hl.animation({ leaf = "global",       enabled = true, speed = 10,  bezier = "default" })
hl.animation({ leaf = "border",       enabled = true, speed = 5,   bezier = "easeOutQuint" })
-- every fade not set below (screen fading off/on, window glow)
hl.animation({ leaf = "fade",         enabled = true, speed = 3,   bezier = "easeOutQuint" })
-- windows
hl.animation({ leaf = "windowsIn",    enabled = true, speed = 3.5, bezier = "easeOutQuint", style = "popin 94%" })
hl.animation({ leaf = "fadeIn",       enabled = true, speed = 2.5, bezier = "easeOutQuint" })
hl.animation({ leaf = "windowsOut",   enabled = true, speed = 1.6, bezier = "easeInQuad",   style = "popin 95%" })
hl.animation({ leaf = "fadeOut",      enabled = true, speed = 1.6, bezier = "easeInQuad" })
hl.animation({ leaf = "windowsMove",  enabled = true, speed = 4,   spring = "glide" })
-- focus change (inactive windows are slightly see-through) and dimming
hl.animation({ leaf = "fadeSwitch",   enabled = true, speed = 3,   bezier = "easeOutQuint" })
hl.animation({ leaf = "fadeShadow",   enabled = true, speed = 3,   bezier = "easeOutQuint" })
hl.animation({ leaf = "fadeDim",      enabled = true, speed = 3,   bezier = "easeOutQuint" })
-- right-click menus and tooltips: quick, so they never feel laggy
hl.animation({ leaf = "fadePopupsIn",  enabled = true, speed = 1.5, bezier = "easeOutQuint" })
hl.animation({ leaf = "fadePopupsOut", enabled = true, speed = 1,   bezier = "easeInQuad" })
-- launcher, notifications, logout menu: same feel as windows, a bit subtler
hl.animation({ leaf = "layersIn",      enabled = true, speed = 3,   bezier = "easeOutQuint", style = "popin 96%" })
hl.animation({ leaf = "fadeLayersIn",  enabled = true, speed = 2.5, bezier = "easeOutQuint" })
hl.animation({ leaf = "layersOut",     enabled = true, speed = 1.5, bezier = "easeInQuad",   style = "fade" })
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 1.5, bezier = "easeInQuad" })
hl.animation({ leaf = "workspaces",    enabled = true, speed = 2,   bezier = "almostLinear", style = "fade" })

-- Frosted glass behind the bar, launcher (fuzzel's layer is "launcher"), notifications, logout menu
-- and window switcher.
-- (Lua key names follow the hyprlang ones; verify with `hyprctl configerrors`.)
hl.layer_rule({
    name  = "blur-shell-surfaces",
    match = { namespace = "^(waybar|launcher|notifications|logout_dialog|arch-snrs-switcher)$" },
    blur         = true,
    ignore_alpha = 0.3,
})
