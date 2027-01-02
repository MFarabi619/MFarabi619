{
  lib,
  pkgs,
  config,
  ...
}:
{
  environment.systemPackages = lib.mkIf config.programs.hyprland.enable [ pkgs.hyprlock ];
  security.pam.services.hyprlock = lib.mkIf config.programs.hyprland.enable { };
}
