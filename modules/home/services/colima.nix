{
  lib,
  pkgs,
  config,
  osConfig,
  ...
}:
{
  services.colima = {
    enable = pkgs.stdenv.hostPlatform.isDarwin || osConfig.networking.hostName == "framework-desktop";
  };

  systemd.user.tmpfiles.rules = lib.mkIf (
    config.services.colima.enable && pkgs.stdenv.hostPlatform.isLinux
  ) [ "d ${dirOf config.services.colima.profiles.default.logFile}" ];
}
