{
  lib,
  modulesPath,
  ...
}:
{
  imports = [ (modulesPath + "/installer/cd-dvd/installation-cd-minimal.nix") ];

  services.qemuGuest.enable = true;
  nixpkgs.hostPlatform = "aarch64-linux";

  # boot.loader.timeout = lib.mkForce 0; # skip the boot menu

  nix.settings.experimental-features = [
    "flakes"
    "nix-command"
  ];

  users.users.root.openssh.authorizedKeys.keys = [
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKz3Y58uXWAd7qPUfm+pcEPfCw484gt9Agjl+0hmZuU3 mfarabi@macos"
  ];
}
