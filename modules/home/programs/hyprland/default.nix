{
  lib,
  pkgs,
  # flake,
  config,
  ...
}:
{
  imports = [
    ./awww.nix
    ./waybar.nix
    ./hypridle.nix
  ];

  systemd.user.targets.hyprland-session.Unit.Wants = lib.mkIf pkgs.stdenv.hostPlatform.isLinux [
    "xdg-desktop-autostart.target"
  ];

  wayland.windowManager.hyprland = lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
    enable = true;
    configType = "lua";
    package = if config.targets.genericLinux.enable then pkgs.hyprland else null;

    extraLuaFiles = {
      wayland = ./wayland.lua;

      binds = {
        autoLoad = false;
        content = ./binds.lua;
      };
    };

    # portalPackage =
    #   lib.mkIf config.targets.genericLinux.enable
    #     flake.inputs.hyprland.packages.${pkgs.stdenv.hostPlatform.system}.xdg-desktop-portal-hyprland;

    xwayland = {
      enable = true;
    };

    systemd = {
      enable = true;
      enableXdgAutostart = true;
      variables = [
        "--all"
      ];

      extraCommands = [
        "wl-paste --type text --watch cliphist store"
        "wl-paste --type image --watch cliphist store"
        "dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP"
        "dbus-update-activation-environment --systemd --all"
        "systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP"
      ];
    };

    settings.config = {
      animations.enabled = false;
      render.direct_scanout = 0;
      dwindle.preserve_split = true;
      master.new_status = "master";
      xwayland.force_zero_scaling = true;

      general = {
        gaps_in = 0;
        gaps_out = 0;
        border_size = 2;
        layout = "dwindle";
        allow_tearing = false;
        resize_on_border = true;
      };

      decoration = {
        rounding = 2;
        rounding_power = 2;
        active_opacity = 1;
        inactive_opacity = 0.95;

        shadow = {
          enabled = true;
          range = 4;
          render_power = 3;
        };

        blur = {
          size = 4;
          passes = 3;
          xray = false;
          enabled = true;
          vibrancy = 0.1696;
          ignore_opacity = true;
          new_optimizations = true;
        };
      };

      input = {
        kb_layout = "us";
        follow_mouse = 1;
        kb_options = "ctrl:nocaps";
        touchpad.natural_scroll = true;
      };

      misc = {
        vrr = 2; # Variable Refresh Rate  Might need to set to 0 for NVIDIA/AQ_DRM_DEVICES
        enable_swallow = false;
        force_default_wallpaper = 0;
        disable_hyprland_logo = true;
        disable_splash_rendering = true;
      };
    };
  };
}
