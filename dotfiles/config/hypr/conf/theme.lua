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

-- Smooth, calm animations
hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1}, {0.32, 1} } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5}, {0.75, 1} } })
hl.curve("easy",         { type = "spring", mass = 1, stiffness = 238.1191, damping = 24.21279333 })

hl.animation({ leaf = "global",     enabled = true, speed = 10,  bezier = "default" })
hl.animation({ leaf = "border",     enabled = true, speed = 5,   bezier = "easeOutQuint" })
hl.animation({ leaf = "windows",    enabled = true, speed = 4.5, spring = "easy" })
hl.animation({ leaf = "windowsIn",  enabled = true, speed = 4,   spring = "easy", style = "popin 90%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 1.5, bezier = "almostLinear", style = "popin 90%" })
hl.animation({ leaf = "fade",       enabled = true, speed = 3,   bezier = "almostLinear" })
hl.animation({ leaf = "layers",     enabled = true, speed = 3.5, bezier = "easeOutQuint", style = "fade" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 2,   bezier = "almostLinear", style = "fade" })

-- Frosted glass behind the bar, launcher (fuzzel's layer is "launcher"), notifications and logout menu.
-- (Lua key names follow the hyprlang ones; verify with `hyprctl configerrors`.)
hl.layer_rule({
    name  = "blur-shell-surfaces",
    match = { namespace = "^(waybar|launcher|notifications|logout_dialog)$" },
    blur         = true,
    ignore_alpha = 0.3,
})
