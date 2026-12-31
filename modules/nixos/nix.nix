{
  lib,
  pkgs,
  config,
  ...
}:
{
  nix = {
    gc.automatic = true;
    optimise.automatic = true;
    channel.enable = pkgs.stdenv.hostPlatform.isDarwin;
    distributedBuilds = pkgs.stdenv.hostPlatform.isDarwin;
    buildMachines = lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
      {
        maxJobs = 8;
        sshUser = "mfarabi";
        protocol = "ssh-ng";
        hostName = "framework-desktop";
        sshKey = "/Users/mfarabi/.ssh/id_ed25519";

        systems = [
          "i686-linux"
          "x86_64-linux"
          "aarch64-linux"
        ];

        supportedFeatures = [
          "kvm"
          "benchmark"
          "big-parallel"
        ];
      }
    ];

    settings = rec {
      cores = 0;
      show-trace = true;
      keep-outputs = true;
      trace-verbose = true;
      http-connections = 40;
      keep-derivations = true;
      max-substitution-jobs = 32;
      builders-use-substitutes = true;
      # builders-use-substitutes = pkgs.stdenv.hostPlatform.isLinux;
      # FIXME: showing as unknown option despite - https://nix.dev/manual/nix/2.24/command-ref/conf-file.html#conf-download-buffer-size
      # download-buffer-size = 6710886400;
      # download-buffer-size = 17179869184;
      auto-optimise-store = pkgs.stdenv.hostPlatform.isLinux;

      experimental-features = [
        "flakes"
        "nix-command"
        "pipe-operators"
      ];

      trusted-users =
        lib.optionals pkgs.stdenv.hostPlatform.isLinux [ "root" ]
        ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [ "@admin" ]
        ++ config.myusers;

      substituters =
        lib.optionals (!(config.services.atticd.enable or false)) [
          "http://framework-desktop:7070/mfarabi"
        ]
        ++ [ "https://nix-community.cachix.org" ]
        ++ lib.optionals (lib.any (user: user.programs.doom-emacs.enable or false) (
          lib.attrValues config.home-manager.users
        )) [ "https://doom-emacs-unstraightened.cachix.org" ]
        ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [ "https://nix-darwin.cachix.org" ];

      trusted-substituters =
        substituters
        ++ lib.optionals (config.services.proxmox-ve.enable or false) [
          "https://cache.saumon.network/proxmox-nixos"
        ];

      trusted-public-keys = [
        "mfarabi:cjwJz/YeE658/5qWzdKljQ6h7FOr/SuH8KC1DYzBnR0="
        "nix-community.cachix.org-1:mB9FSh9qf2dCimDSUo8Zy7bkq5CX+/rkCWyvRCYg3Fs="
      ]
      ++ lib.optionals (lib.any (user: user.programs.doom-emacs.enable or false) (
        lib.attrValues config.home-manager.users
      )) [ "doom-emacs-unstraightened.cachix.org-1:O5oOlRPnmQEvVaFyuMTmthCEooHbrg54WgSLR07tmg4=" ]
      ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
        "nix-darwin.cachix.org-1:LxMyKzQk7Uqkc1Pfq5uhm9GSn07xkERpy+7cpwc006A="
      ]
      ++ lib.optionals (config.services.proxmox-ve.enable or false) [
        "proxmox-nixos:D9RYSWpQQC/msZUWphOY2I5RLH5Dd6yQcaHIuug7dWM="
      ];

      extra-substituters = [
        "https://emacs-ci.cachix.org"
      ]
      ++ lib.optionals (config.programs.hyprland.enable or false) [
        "https://hyprland.cachix.org"
      ];

      extra-trusted-public-keys = [
        "emacs-ci.cachix.org-1:B5FVOrxhXXrOL0S+tQ7USrhjMT5iOPH+QN9q0NItom4="
      ]
      ++ lib.optionals (config.programs.hyprland.enable or false) [
        "hyprland.cachix.org-1:a7pgxzMz7+chwVL3/pzj6jIBMioiJM7ypFP8PwtkuGc="
      ];
    };
  };
}
