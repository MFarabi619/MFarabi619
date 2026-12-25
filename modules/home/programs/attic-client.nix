{
  config,
  ...
}:
{
  programs.attic-client = {
    enable = true;
    settings = {
      default-server = "mfarabi";
      servers.mfarabi = {
        endpoint = "http://framework-desktop:7070";
        token-file = config.sops.secrets.ATTIC_TOKEN.path;
      };
    };
  };
}
