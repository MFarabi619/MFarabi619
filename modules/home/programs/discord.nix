{
  lib,
  pkgs,
  config,
  ...
}:
{
  programs.discord = {
    enable = lib.meta.availableOn pkgs.stdenv.hostPlatform config.programs.discord.package;
  };
}
