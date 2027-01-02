{
  lib,
  pkgs,
  ...
}:
{
  services.colima = {
    enable = lib.mkDefault pkgs.stdenv.hostPlatform.isDarwin;
  };
}
