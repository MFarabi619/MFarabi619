{
  lib,
  pkgs,
  config,
  ...
}:
{
  home = {
    shell = {
      enableZshIntegration = true;
      enableBashIntegration = true;
      enableShellIntegration = true;
    };

    shellAliases = {
      cat = "bat";
      man = "batman";
      lg = "lazygit";
      lj = "lazyjournal";
      mkdir = "mkdir -p";
      # mic = "tv microvisor";
      # grep = "batgrep";
      # TODO: add batpipe
    }
    // lib.optionalAttrs pkgs.stdenv.hostPlatform.isDarwin {
      # zig = "~/.zvm/bin/zig";
      # stmcli = "/Applications/STMicroelectronics/STM32Cube/STM32CubeProgrammer/STM32CubeProgrammer.app/Contents/MacOs/bin/STM32_Programmer_CLI";
    };

    sessionVariables =
      lib.mkIf
        (
          pkgs.stdenv.hostPlatform.isLinux
          && pkgs.stdenv.hostPlatform.isx86_64
          && config.wayland.windowManager.hyprland.enable
        )
        {
          XDG_BACKEND = "wayland";
          NIXOS_OZONE_WL = "1";
          MOZ_ENABLE_WAYLAND = "1";
          XDG_RUNTIME_DIR = "/run/user/$(id -u)";
        };

    sessionPath =
      lib.optionals pkgs.stdenv.hostPlatform.isLinux [
        # "/home/mfarabi/.zvm/bin"
      ]
      ++ lib.optionals pkgs.stdenv.hostPlatform.isDarwin [
        # For macOS, $PATH must contain these.
        "/usr/local/bin" # Some macOS GUI programs install here
        "/etc/profiles/per-user/$USER/bin" # To access home-manager binaries
        "/nix/var/nix/profiles/system/sw/bin" # To access nix-darwin binaries
      ];
  };
}
