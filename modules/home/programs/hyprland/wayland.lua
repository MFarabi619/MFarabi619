local main_modifier = "SUPER"
local menu = "rofi -show drun"
local editor = "nvim"
local browser = "vivaldi"
local terminal = terminal or "kitty"
local file_manager = "dolphin"

hl.monitor({ output = "", mode = "highres", position = "auto", scale = "1.6" })
hl.monitor({ output = "Virtual-1", mode = "4096x2160@165", position = "auto", scale = "3.2" })
hl.monitor({ output = "desc:HP Inc. HP 24x 1CR0020NHD", mode = "1920x1080@143.85", position = "auto", scale = "1.6" })

hl.env("GDK_SCALE", "2")
hl.env("MOZ_ENABLE_WAYLAND", "1")
hl.env("XDG_SESSION_TYPE", "wayland")
hl.env("QT_QPA_PLATFORMTHEME", "qt6ct")
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("XDG_SESSION_DESKTOP", "Hyprland")
hl.env("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
hl.env("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")

hl.on("hyprland.start", function()
  hl.exec_cmd(terminal .. " --hold fastfetch")
  hl.exec_cmd(browser)
end)

hl.bind(main_modifier .. " + T", hl.dsp.exec_cmd(terminal))
hl.bind(main_modifier .. " + C", hl.dsp.exec_cmd(editor))
hl.bind(main_modifier .. " + F", hl.dsp.exec_cmd(browser))
hl.bind(main_modifier .. " + E", hl.dsp.exec_cmd(file_manager))

hl.bind(main_modifier .. " + L", hl.dsp.focus({ workspace = "r+1" }))
hl.bind(main_modifier .. " + H", hl.dsp.focus({ workspace = "r-1" }))

hl.bind(main_modifier .. " + Q", hl.dsp.window.close())
hl.bind(main_modifier .. " + G", hl.dsp.group.toggle())
hl.bind("ALT + Return", hl.dsp.window.fullscreen())
hl.bind(main_modifier .. " + W", hl.dsp.window.float({ action = "toggle" }))
hl.bind("CONTROL + ALT + W", hl.dsp.exec_cmd("killall waybar || waybar"))

hl.bind(main_modifier .. " + CONTROL + SHIFT + K", hl.dsp.window.move({ direction = "up" }))
hl.bind(main_modifier .. " + CONTROL + SHIFT + J", hl.dsp.window.move({ direction = "down" }))
hl.bind(main_modifier .. " + CONTROL + SHIFT + H", hl.dsp.window.move({ direction = "left" }))
hl.bind(main_modifier .. " + CONTROL + SHIFT + L", hl.dsp.window.move({ direction = "right" }))

hl.bind(main_modifier .. " + ALT + L", hl.dsp.window.move({ workspace = "r+1" }))
hl.bind(main_modifier .. " + ALT + H", hl.dsp.window.move({ workspace = "r-1" }))

hl.bind(main_modifier .. " + Up", hl.dsp.focus({ direction = "up" }))
hl.bind(main_modifier .. " + Down", hl.dsp.focus({ direction = "down" }))
hl.bind(main_modifier .. " + Left", hl.dsp.focus({ direction = "left" }))
hl.bind(main_modifier .. " + Right", hl.dsp.focus({ direction = "right" }))

hl.bind("ALT + Tab", function()
  hl.dispatch(hl.dsp.window.cycle_next())
  hl.dispatch(hl.dsp.window.bring_to_top())
end)

hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("brightnessctl set +5%"))
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl set 5%-"))

hl.bind(main_modifier .. " + A", hl.dsp.exec_cmd("pkill -x rofi || " .. menu))
hl.bind(main_modifier .. " + R", hl.dsp.exec_cmd("pkill -x rofi || rofi -show run"))
hl.bind(main_modifier .. " + slash", hl.dsp.exec_cmd("pkill -x rofi || rofi -show keys"))

hl.bind(main_modifier .. " + Z", hl.dsp.window.drag(), { mouse = true })
hl.bind(main_modifier .. " + X", hl.dsp.window.resize(), { mouse = true })
hl.bind(main_modifier .. " + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind(main_modifier .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

for workspace = 1, 9 do
  hl.bind(main_modifier .. " + " .. workspace, hl.dsp.focus({ workspace = workspace }))
  hl.bind(main_modifier .. " + SHIFT + " .. workspace, hl.dsp.window.move({ workspace = workspace }))
end
