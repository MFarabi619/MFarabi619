{
  pkgs,
  ...
}:
{
  console = {
    earlySetup = true;
    font = "${pkgs.terminus_font}/share/consolefonts/ter-u16n.psf.gz";
  };
}
