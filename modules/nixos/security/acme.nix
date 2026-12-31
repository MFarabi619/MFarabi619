{
  lib,
  config,
  ...
}:
{
  security.acme = {
    acceptTerms = true;
    defaults.email = "mfarabi619@gmail.com";

    certs = lib.mkIf (config.networking.hostName == "framework-desktop") {
      "openws.org" = {
        domain = "openws.org";
        dnsProvider = "cloudflare";
        dnsResolver = "1.1.1.1:53";
        group = config.services.caddy.group;
        extraDomainNames = [ "*.openws.org" ];
        environmentFile = "/etc/cloudflared/.env";
        extraLegoRenewFlags = [ "--ari-disable" ];
      };
    };
  };
}
