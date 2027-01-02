{ flake, ... }:
{
  imports = [
    ./hardware-configuration.nix
  ];

  home-manager.users.mfarabi.imports = [
    (flake.inputs.self.homeModules.programs + "/hyprland")
  ];

  system.stateVersion = "25.11";
  networking.hostName = "nixos-vm";
  nixpkgs.config.allowUnfree = true;

  services = {
    qemuGuest.enable = true;
    spice-webdavd.enable = true;
    spice-vdagentd.enable = true;
  };
}
