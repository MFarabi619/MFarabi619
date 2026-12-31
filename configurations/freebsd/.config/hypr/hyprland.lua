local repository = os.getenv("HOME") .. "/MFarabi619"

-- TODO: remove once kitty 1.0 ships gpu_driver, along with the terminal fallback in wayland.lua
terminal = "env LIBGL_ALWAYS_SOFTWARE=1 kitty"

package.path = repository .. "/modules/home/programs/hyprland/?.lua;" .. package.path
require("wayland")

hl.config({
  animations = {
    enabled = false,
  },
  decoration = {
    active_opacity = 1,
    blur = {
      enabled = true,
      ignore_opacity = true,
      new_optimizations = true,
      passes = 3,
      size = 4,
      vibrancy = 0.1696,
      xray = false,
    },
    inactive_opacity = 0.95,
    rounding = 2,
    rounding_power = 2,
    shadow = {
      color = "rgba(1d202199)",
      enabled = true,
      range = 4,
      render_power = 3,
    },
  },
  dwindle = {
    preserve_split = true,
  },
  general = {
    allow_tearing = false,
    border_size = 2,
    ["col.active_border"] = "rgb(83a598)",
    ["col.inactive_border"] = "rgb(665c54)",
    gaps_in = 0,
    gaps_out = 0,
    layout = "dwindle",
    resize_on_border = true,
  },
  group = {
    ["col.border_active"] = "rgb(83a598)",
    ["col.border_inactive"] = "rgb(665c54)",
    ["col.border_locked_active"] = "rgb(8ec07c)",
    groupbar = {
      ["col.active"] = "rgb(83a598)",
      ["col.inactive"] = "rgb(665c54)",
      text_color = "rgb(d5c4a1)",
    },
  },
  input = {
    follow_mouse = 1,
    kb_layout = "us",
    kb_options = "ctrl:nocaps",
    touchpad = {
      natural_scroll = true,
    },
  },
  master = {
    new_status = "master",
  },
  misc = {
    background_color = "rgb(1d2021)",
    disable_hyprland_logo = true,
    disable_splash_rendering = true,
    enable_swallow = false,
    force_default_wallpaper = 0,
    vrr = 2,
  },
  render = {
    direct_scanout = 0,
  },
  xwayland = {
    force_zero_scaling = true,
  },
})

hl.monitor({ output = "Virtual-1", mode = "preferred", position = "auto", scale = "auto" })

hl.env("GOTELEMETRY", "off")
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("NIX_CONF_DIR", repository .. "/configurations/freebsd")
hl.env("DOOMDIR", repository .. "/modules/home/programs/emacs")
hl.env("KITTY_CONFIG_DIRECTORY", repository .. "/modules/home/programs/kitty")
hl.env("YAZI_CONFIG_HOME", repository .. "/configurations/freebsd/.config/yazi")
hl.env("ZELLIJ_CONFIG_DIR", repository .. "/configurations/freebsd/.config/zellij")
hl.env("TELEVISION_CONFIG", repository .. "/configurations/freebsd/.config/television")

hl.on("hyprland.start", function()
  hl.exec_cmd("dunst")
  hl.exec_cmd("swww-daemon")
  hl.exec_cmd("dbus-launch waybar")
  hl.exec_cmd("hyprsunset -t 4000")
  hl.exec_cmd("doom run", { workspace = "2" })
end)
