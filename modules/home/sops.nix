{
  flake,
  config,
  ...
}:
{
  imports = [
    flake.inputs.sops-nix.homeManagerModules.sops
  ];

  sops = {
    defaultSopsFile = "${flake.self}/secrets.yaml";
    gnupg.home = "${config.home.homeDirectory}/.gnupg";

    secrets = {
      ATTIC_TOKEN = {};
      NIX_GITHUB_ACCESS_TOKEN = {};
      PULUMI_CONFIG_PASSPHRASE = {};
    };

    templates = {
      nix-access-tokens.content = "access-tokens = github.com=${config.sops.placeholder.NIX_GITHUB_ACCESS_TOKEN}";
    };
  };
}
