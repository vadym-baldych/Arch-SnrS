-- Gaming mode (SUPER + F1, scripts/gaming-mode): while its flag file exists,
-- the desktop drops its effects so the GPU only works on the game and nothing
-- moves on screen. Loaded after conf/theme.lua, so these win; every
-- `hyprctl reload` (Settings, arch-theme) reads the flag again, so the mode
-- stays as it is.

local run = os.getenv("XDG_RUNTIME_DIR")
if not run then return end
local f = io.open(run .. "/arch-snrs/gaming-mode", "r")
if not f then return end
f:close()

hl.config({
    general = {
        gaps_in  = 0,
        gaps_out = 0,
    },
    decoration = {
        rounding         = 0,
        inactive_opacity = 1.0,
        shadow = { enabled = false },
        blur   = { enabled = false },
    },
    animations = {
        enabled = false,
    },
})
