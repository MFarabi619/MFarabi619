# Edit this configuration file to define what should be installed on
# your system.  Help is available in the configuration.nix(5) man page
# and in the NixOS manual (accessible by running ‘nixos-help’).

{
  flake,
  config,
  ...
}:
{

  imports = [ ./hardware-configuration.nix ];
  home-manager.users.mfarabi.imports = [
    (flake.inputs.self.homeModules.programs + "/hyprland")
  ];

  system.stateVersion = "25.05";
  nixpkgs.config.allowUnfree = true;
  networking.hostName = "framework-desktop";
  nixos-unified.sshTarget = config.networking.hostName;

  boot.binfmt.emulatedSystems = [ "aarch64-linux" ];
}
