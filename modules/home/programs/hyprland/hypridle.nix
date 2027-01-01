{
  lib,
  pkgs,
  config,
  ...
}:
{
  services.hypridle = lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
    enable = config.wayland.windowManager.hyprland.enable;
    package = null;

    settings = {
      general = {
        before_sleep_cmd = "loginctl lock-session";
        lock_cmd = lib.mkDefault "pidof hyprlock || hyprlock";
      };

      listener = [
        {
          timeout = 60;
          on-resume = "brightnessctl -r";
          on-timeout = "brightnessctl -s && brightnessctl s 1%";
        }
        {
          timeout = 120;
          on-timeout = "loginctl lock-session";
        }
        {
          timeout = 300;
          on-resume = "hyprctl dispatch 'hl.dsp.dpms({ action = \"enable\" })'";
          on-timeout = "hyprctl dispatch 'hl.dsp.dpms({ action = \"disable\" })'";
        }
      ];
    };
  };
}
