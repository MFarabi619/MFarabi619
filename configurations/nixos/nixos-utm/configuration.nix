{
  config,
  modulesPath,
  ...
}:
{
  imports = [ (modulesPath + "/profiles/qemu-guest.nix") ];

  zramSwap.enable = true;
  system.stateVersion = "27.05";
  hardware.graphics.enable = true;
  services.qemuGuest.enable = true;
  networking.hostName = "nixos-utm";
  nixpkgs.config.allowUnfree = true;
  nixpkgs.hostPlatform = "aarch64-linux";
  disko.devices.disk.main.device = "/dev/vda";
  nixos-unified.sshTarget = config.networking.hostName;
}
