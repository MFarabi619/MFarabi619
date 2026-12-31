-- Hyprland starts from hyprland.lua rather than HyDE's hyde.lua, so HyDE has to load before these binds.
if not hyde then
  local share = os.getenv("XDG_DATA_HOME") or (os.getenv("HOME") .. "/.local/share")
  local entry = share .. "/hypr/hyde.lua"
  local handle = io.open(entry, "r")
  if not handle then
    error("HyDE is not installed at " .. entry .. ". Run install.sh -r, or point Hyprland at your own config.")
  end
  handle:close()
  dofile(entry)
end

local main_modifier = hyde.config.modifiers.main

local function toggle_fullscreen()
  local active_window = hl.get_active_window()
  if not active_window then
    return
  end
  local next_state = (tonumber(active_window.fullscreen) or 0) == 2 and 0 or 2
  hl.dispatch(hl.dsp.window.fullscreen_state({ internal = next_state, client = next_state, window = active_window }))
end

local function move_window(direction)
  local offsets = { l = { -30, 0 }, r = { 30, 0 }, u = { 0, -30 }, d = { 0, 30 } }
  return function()
    local active_window = hl.get_active_window()
    if not active_window then
      return
    end
    local offset = offsets[direction]
    local arguments = active_window.floating and { x = offset[1], y = offset[2], relative = true }
      or { direction = direction }
    hl.dispatch(hl.dsp.window.move(arguments))
  end
end

local function focus_next_window()
  hl.dispatch(hl.dsp.window.cycle_next())
  hl.dispatch(hl.dsp.window.bring_to_top())
end

hl.bind(main_modifier .. " + H", hl.dsp.focus({ workspace = "r-1" }), {
  description = "[Workspaces|Navigation|Relative workspace] previous workspace",
})
hl.bind(main_modifier .. " + L", hl.dsp.focus({ workspace = "r+1" }), {
  description = "[Workspaces|Navigation|Relative workspace] next workspace",
})
hl.bind(main_modifier .. " + 5", hl.dsp.focus({ workspace = 5, on_current_monitor = true }), {
  description = "[Workspaces|Navigation] navigate to workspace 5 on the current monitor",
})

hl.bind(main_modifier .. " + ALT + H", hl.dsp.window.move({ workspace = "r-1" }), {
  description = "[Workspaces|Move window to workspace|Relative workspace] move focused window to previous workspace",
})
hl.bind(main_modifier .. " + ALT + L", hl.dsp.window.move({ workspace = "r+1" }), {
  description = "[Workspaces|Move window to workspace|Relative workspace] move focused window to next workspace",
})

hl.bind(main_modifier .. " + CONTROL + SHIFT + H", move_window("l"), {
  description = "[Window Management|Move active window] left",
})
hl.bind(main_modifier .. " + CONTROL + SHIFT + J", move_window("d"), {
  description = "[Window Management|Move active window] down",
})
hl.bind(main_modifier .. " + CONTROL + SHIFT + K", move_window("u"), {
  description = "[Window Management|Move active window] up",
})
hl.bind(main_modifier .. " + CONTROL + SHIFT + L", move_window("r"), {
  description = "[Window Management|Move active window] right",
})

hl.bind(main_modifier .. " + space", focus_next_window, {
  description = "[Window Management|Change focus] next window, brought to the top",
})

hl.bind("ALT + Return", toggle_fullscreen, { description = "[Window Management] toggle fullscreen" })
hl.bind(main_modifier .. " + Return", toggle_fullscreen, { description = "[Window Management] toggle fullscreen" })

hl.bind(main_modifier .. " + BackSpace", hl.dsp.exec_cmd(hyde.sh.session.logout.launcher()), {
  description = "[Window Management] logout menu",
})
hl.bind(main_modifier .. " + CONTROL + ALT + L", hl.dsp.exec_cmd(hyde.sh.session.lock()), {
  description = "[Window Management] lock session",
})

hl.bind(main_modifier .. " + F", hyde.config.exec("app.browser"), { description = "[Launcher|Apps] web browser" })
hl.bind(main_modifier .. " + ALT + Tab", hl.dsp.exec_cmd(hyde.sh.menu.windows()), {
  description = "[Launcher|Rofi menus] window switcher",
})
hl.bind("ALT + CONTROL + W", hl.dsp.exec_cmd(hyde.sh.waybar("--hide")), {
  description = "[Theming and Wallpaper] toggle Waybar",
})
