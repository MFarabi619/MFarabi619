{
  lib,
  pkgs,
  config,
  ...
}:
{
  programs.rofi = lib.mkIf pkgs.stdenv.hostPlatform.isLinux {
    enable = config.wayland.windowManager.hyprland.enable;
    settings = {
      location = 0;
      # font = "JetBrainsMono Nerd Font Mono 12";
      show-icons = true;
      # icon-theme = "Papirus";
      display-run = "Run";
      display-drum = "Apps";
      display-filebrowser = "File";
      drun-display-format = "{icon} {name}";
      modes = [
        "drun"
        # "emoji"
        "ssh"
      ];
    };

    # terminal = "${pkgs.kitty}/";
    # plugins = with pkgs; [ ];

    # pass = {
    #   enable = true;
    #   };
  };
}
