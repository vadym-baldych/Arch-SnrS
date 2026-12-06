-- Hyprland config (Lua). Hyprland 0.55+ reads hyprland.lua; .conf is
-- unsupported since 0.57. Docs: https://wiki.hypr.land/configuring/
--
-- Modules live in conf/. Each require() runs in its own scope, so an error
-- in one file does not stop the others.

require("conf.main")
require("conf.theme")   -- look & feel (warm "Ember" palette)
pcall(require, "conf.gamemode") -- gaming mode (SUPER + F1): effects off while it is on
require("conf.binds")

-- Optional modules (load only if the file exists):
pcall(require, "conf.nvidia") -- copied in by install.sh when an NVIDIA GPU is found
pcall(require, "monitors")    -- written by Settings > Displays
pcall(require, "input")       -- written by Settings > Mouse & touchpad
