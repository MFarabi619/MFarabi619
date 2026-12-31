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
        lock_cmd = "hyde-shell lockscreen.sh";
        before_sleep_cmd = "loginctl lock-session";
        unlock_cmd = "sh -c 'sleep 3 && pkill -9 $(hyde-shell lockscreen --get)'";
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
