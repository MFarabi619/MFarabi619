{
  lib,
  config,
  ...
}:
{
  imports = [ ../hypridle.nix ];

  # HyDE's wallbash kitty.sh adds this include when missing and runs `sed -i` on kitty.conf every time it runs, which replaces the link with a plain file.
  programs.kitty.extraConfig = lib.mkBefore "include hyde.conf";
  xdg.configFile."kitty/kitty.conf" = lib.mkIf config.programs.kitty.enable { force = true; };

  # Shells outside Hyprland (SSH, TTY) only get HyDE's PATH and variables from its env.zsh, and HyDE's restore overwrites both .zshenv files on every update.
  programs.zsh = {
    envExtra = "source ${config.xdg.configHome}/zsh/conf.d/hyde/env.zsh";
    initContent = "[[ -r ${config.xdg.configHome}/zsh/completions/hydectl.zsh ]] && source ${config.xdg.configHome}/zsh/completions/hydectl.zsh";
  };

  home.file = lib.mkIf config.programs.zsh.enable {
    ".zshenv".force = true;
    ".config/zsh/.zshenv".force = true;
  };

  # HyDE themes GTK, Hyprland, kitty, Qt/KDE and X resources itself; Stylix's KDE target also hides /etc/xdg by setting XDG_CONFIG_DIRS on non-NixOS.
  stylix.targets = {
    qt.enable = false;
    gtk.enable = false;
    kde.enable = false;
    sxiv.enable = false;
    gnome.enable = false;
    kitty.enable = false;
    hyprland.enable = false;
    xresources.enable = false;
  };

  services.hypridle.settings.general = {
    lock_cmd = "hyde-shell lockscreen.sh";
    unlock_cmd = "sh -c 'sleep 3 && pkill -9 $(hyde-shell lockscreen --get)'";
  };

  wayland.windowManager.hyprland = {
    enable = true;
    package = null;
    configType = "lua";
    systemd.enable = false;
    portalPackage = lib.mkIf config.targets.genericLinux.enable null;

    extraLuaFiles = {
      hyde = ./hyde.lua;
      hypridle = ''hyde.config.start.idle_daemon = ""'';

      binds = {
        autoLoad = false;
        content = ../binds.lua;
      };
    };
  };
}
