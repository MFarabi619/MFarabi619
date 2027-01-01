{
  pkgs,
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

  nixpkgs = {
    config.allowUnfree = true;
    hostPlatform = "aarch64-linux";
  };

  disko.devices.disk.main.device = "/dev/vda";
  nixos-unified.sshTarget = config.networking.hostName;

  home-manager.users.mfarabi.programs.kitty.package = pkgs.symlinkJoin {
    paths = [ pkgs.kitty ];
    meta.mainProgram = pkgs.kitty.meta.mainProgram;
    nativeBuildInputs = [ pkgs.makeBinaryWrapper ];
    name = "kitty-software-gl-${pkgs.kitty.version}";
    postBuild = "wrapProgram $out/bin/kitty --set LIBGL_ALWAYS_SOFTWARE 1";
  };
}
