{
  pkgs,
  ...
}:
{
  programs.steam = {
    enable = pkgs.stdenv.hostPlatform.isLinux && pkgs.stdenv.hostPlatform.isx86_64;
    extest.enable = true;
  };
}
