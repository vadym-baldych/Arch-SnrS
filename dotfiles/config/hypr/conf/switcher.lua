-- ALT + Tab: switch between open windows on every workspace.
--
-- Hold the modifier and press Tab to go through the windows, most recently
-- used first; let go to switch. SHIFT goes back, Escape cancels, and the mouse
-- can point at a window or click it. A quick
-- ALT + Tab goes straight to the previous window, without showing the list.
--
-- Everything is decided here, inside Hyprland. What you see is drawn from the
-- STATE file by scripts/window-switcher (a grid with a picture of each window);
-- without it the keys still switch. conf/binds.lua sets the keys.

local M = {}

local RUN      = os.getenv("XDG_RUNTIME_DIR") or "/tmp"
local STATE    = RUN .. "/arch-snrs-switcher"   -- what the overlay shows; empty = closed
local OVERLAY  = "~/.config/hypr/scripts/window-switcher"
local SHOW_MS  = 120    -- let go before this and the overlay isn't shown
local CHECK_MS = 20     -- how often the held modifier is checked

local HELD = {
    ALT = { "Alt_L", "Alt_R" }, SUPER = { "Super_L", "Super_R" }, CTRL = { "Control_L", "Control_R" },
}

local ok, colors = pcall(require, "colors")
if not ok or type(colors) ~= "table" then colors = {} end

local windows, index = nil, 1    -- windows: addresses and labels while open
local held = HELD.ALT
local checkTimer, showTimer, shown, escape

local function app_name(class)
    if class:match("^steam_app_") then return "Game" end
    local site = class:match("^chrome%-(.-)__")    -- a web app window
    if site then return (site:gsub("^www%.", "")) end
    local parts = {}
    for p in class:gmatch("[^.]+") do parts[#parts + 1] = p end
    local name = parts[#parts] or "Window"
    if name:lower() == "desktop" and #parts > 1 then name = parts[#parts - 1] end
    name = name:gsub("[-_]", " ")
    return name:sub(1, 1):upper() .. name:sub(2)
end

local function open_windows()
    local list = {}
    for _, w in ipairs(hl.get_windows()) do
        local class, title = w.class or "", w.title or ""
        -- Hidden ones are swallowed by another window, unless they're a tab of a group.
        if w.mapped and (not w.hidden or w.group) and (class ~= "" or title ~= "") then
            local ws = w.workspace
            list[#list + 1] = {
                address = w.address, active = w.active, id = w.stable_id,
                width = w.size.x, height = w.size.y,
                order = w.focus_history_id >= 0 and w.focus_history_id or math.huge,
                name = app_name(class), title = title,
                workspace = ws and (ws.special and "S" or ws.name) or "",
            }
        end
    end
    table.sort(list, function(a, b)
        if a.order ~= b.order then return a.order < b.order end
        return a.address < b.address
    end)
    return list
end

-- Replaced as a whole, so the overlay never reads half of it.
local function write_state(text)
    local f = io.open(STATE .. ".new", "w")
    if not f then return end
    f:write(text)
    f:close()
    os.rename(STATE .. ".new", STATE)
end

-- The first line is settings, then one line per window.
local function render()
    local m = hl.get_active_monitor()
    if not m then return end
    local width, height = m.width / m.scale, m.height / m.scale
    if m.transform % 2 == 1 then width, height = height, width end    -- a rotated monitor
    local first = {
        "index=" .. (index - 1), "width=" .. width, "height=" .. height, "scale=" .. m.scale,
    }
    for name, default in pairs({ bg = "140f0d", surface = "1e1714", muted = "4a3a32", fg = "ead9cd", accent = "f2a477" }) do
        first[#first + 1] = name .. "=" .. (colors[name] or default)
    end
    local lines = { table.concat(first, "\t") }
    for _, w in ipairs(windows) do
        local fields = { w.address, w.id, w.width, w.height, w.workspace, w.name, w.title }
        for i, field in ipairs(fields) do fields[i] = tostring(field):gsub("%c", " ") end
        lines[#lines + 1] = table.concat(fields, "\t")
    end
    write_state(table.concat(lines, "\n"))
end

local function close()
    windows = nil
    checkTimer:set_enabled(false)
    showTimer:set_enabled(false)
    escape:set_enabled(false)
    if shown then
        shown = false
        write_state("")
    end
end

local function switch()
    local target = windows[index]
    close()
    if target and hl.get_window("address:" .. target.address) then
        hl.dispatch(hl.dsp.focus({ window = "address:" .. target.address }))
    end
end

local function check()
    if not windows then return end
    for _, key in ipairs(held) do
        if hl.is_key_down(key) then return end
    end
    switch()
end

local function step(by)
    if not windows then
        local list = open_windows()
        if #list == 0 then return end
        windows = list
        -- On an empty workspace the last used window is the first step.
        index = (by > 0 and not list[1].active) and 0 or 1
        checkTimer:set_enabled(true)
        showTimer:set_enabled(true)
        escape:set_enabled(true)
    end
    index = (index - 1 + by) % #windows + 1
    if shown then render() end
end

function M.next() step(1) end
function M.previous() step(-1) end

-- The mouse moved onto a card in the overlay: letting go switches to it.
function M.point(address)
    for i, w in ipairs(windows or {}) do
        if w.address == address then
            index = i
            render()
            return true
        end
    end
end

-- A click on a card switches at once.
function M.pick(address)
    if M.point(address) then switch() end
end

-- keys: the shortcut ("ALT + Tab"); its modifier is the one to hold.
function M.setup(keys)
    local mod = "ALT"
    for part in keys:gmatch("[^+%s]+") do
        if HELD[part:upper()] then mod = part:upper() break end
    end
    held = HELD[mod]
    checkTimer = hl.timer(check, { timeout = CHECK_MS, type = "repeat" })
    checkTimer:set_enabled(false)
    showTimer = hl.timer(function()
        showTimer:set_enabled(false)
        if windows then
            shown = true
            render()
            hl.exec_cmd(OVERLAY)    -- in case it isn't running; does nothing if it is
        end
    end, { timeout = SHOW_MS, type = "repeat" })
    showTimer:set_enabled(false)
    escape = hl.bind(mod .. " + Escape", close, { description = "Close the window switcher", ignore_mods = true })
    escape:set_enabled(false)
    write_state("")    -- a config reload while it was open would leave it on the screen
end

return M
