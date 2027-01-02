{
  config,
  ...
}:
{
  services.wivrn = {
    enable = config.networking.hostName == "framework-desktop";
    openFirewall = true;
    steam.importOXRRuntimes = true;
  };
}
