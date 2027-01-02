{
  lib,
  pkgs,
  config,
  ...
}:
{
  services.colima = {
    enable = lib.mkDefault pkgs.stdenv.hostPlatform.isDarwin;
  };

  systemd.user.tmpfiles.rules = lib.mkIf (
    config.services.colima.enable && pkgs.stdenv.hostPlatform.isLinux
  ) [ "d ${dirOf config.services.colima.profiles.default.logFile}" ];
}
