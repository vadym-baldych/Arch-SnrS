------------------
---- MONITORS ----
------------------
-- Fallback for any monitor without its own rule. Per-monitor rules are
-- written to ~/.config/hypr/monitors.lua by Settings > Displays.
-- mode = "highres": the highest resolution, at its highest refresh rate
--   (e.g. 3840x2160@240 rather than the monitor's advertised 4K@60).
-- vrr = 2: adaptive sync (G-Sync/FreeSync) only for fullscreen apps, i.e. games.
hl.monitor({
    output   = "",
    mode     = "highres",
    position = "auto",
    scale    = "auto",
    vrr      = 2,
})

-------------------
---- AUTOSTART ----
-------------------
hl.on("hyprland.start", function()
    hl.exec_cmd("uwsm app -- waybar")
    hl.exec_cmd("uwsm app -- mako")
    hl.exec_cmd("uwsm app -- hypridle")
    -- Network and Bluetooth tray icons, started together so they sit side by side.
    hl.exec_cmd("uwsm app -- nm-applet --indicator")
    hl.exec_cmd("uwsm app -- blueman-applet")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    -- A new session starts with gaming mode off (restores the power profile).
    hl.exec_cmd("~/.config/hypr/scripts/gaming-mode login")
    -- Main monitor for XWayland, so games render at its resolution (see the script).
    hl.exec_cmd("uwsm app -- ~/.config/hypr/scripts/xwayland-primary")
    -- Warns if adaptive sync gets stuck on outside games (see the script).
    hl.exec_cmd("uwsm app -- ~/.config/hypr/scripts/vrr-watch")
    -- The ALT + Tab overlay, kept ready so it opens at once (conf/switcher.lua).
    hl.exec_cmd("uwsm app -- ~/.config/hypr/scripts/window-switcher")
    -- Wallpaper: awww daemon, then the last wallpaper picked in Settings > Wallpaper
    -- (waits up to 10 s for the daemon so the restore isn't lost).
    hl.exec_cmd("uwsm app -- awww-daemon")
    hl.exec_cmd("sh -c 'for i in $(seq 50); do awww query >/dev/null 2>&1 && break; sleep 0.2; done; waypaper --restore'")
end)

-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("QT_QPA_PLATFORMTHEME", "qt6ct")
hl.env("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")
-- Electron apps (Discord, VS Code) run natively on Wayland: sharp on scaled screens.
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")

----------------
---- LAYOUT ----
----------------
-- Colors, gaps, borders, blur and animations live in conf/theme.lua.
hl.config({
    general = {
        resize_on_border = true,
        layout = "dwindle",
    },
    dwindle = {
        preserve_split = true,
    },
    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo   = true,
    },
})

---------------
---- INPUT ----
---------------
hl.config({
    input = {
        -- English + Ukrainian. SUPER + Space or the EN/UA button in the bar
        -- switches (conf/binds.lua; changeable in Settings > Keyboard shortcuts).
        kb_layout    = "us,ua",
        follow_mouse = 1,
        sensitivity  = 0, -- -1.0 to 1.0, 0 = unchanged
        touchpad = {
            natural_scroll = true,
        },
    },
})

-- 3-finger horizontal swipe switches workspaces (touchpads).
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

------------------------
---- WINDOW RULES ----
------------------------
-- Ignore maximize requests from apps (tiling handles sizing).
hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

-- Fix some dragging issues with XWayland.
hl.window_rule({
    name  = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})

-- Fullscreen video (YouTube, mpv...) keeps the display as it is. Going
-- fullscreen in these apps used to blank the screen for a second while the
-- monitor changed mode:
--   no_auto_hdr: Hyprland offers HDR to fullscreen windows on an HDR monitor;
--                browsers accept and the monitor switches into HDR mode.
--   no_vrr:      with VRR "fullscreen only" (vrr = 2) any fullscreen window
--                turns adaptive sync on, which some monitors re-sync for.
-- Games keep both.
hl.window_rule({
    name  = "no-mode-switch-browsers-video",
    match = { class = "(?i)(.*(google-chrome|chromium|firefox|librewolf|brave|mpv|vlc|celluloid|discord|telegram|notion|thunderbird).*|com\\.microsoft\\.VSCode)" },
    no_vrr      = true,
    no_auto_hdr = true,
})

-- Settings-type tools open as floating windows.
-- Class patterns must match the whole class (dev.archsnrs.Settings,
-- org.pulseaudio.pavucontrol...), not just a part of it.
hl.window_rule({
    name  = "float-settings-tools",
    match = { class = "(dev\\.archsnrs\\.Settings|.*pavucontrol|\\.?blueman-.*|nm-connection-editor|waypaper|nwg-look|qt6ct)" },
    float = true,
})

-- SUPER + I cheat sheet: a floating panel in the middle of the screen.
hl.window_rule({
    name  = "cheatsheet",
    match = { class = "dev\\.archsnrs\\.Cheatsheet" },
    float  = true,
    center = true,
    pin    = true,
})
