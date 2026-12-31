{
  lib,
  pkgs,
  flake,
  config,
  ...
}:
{
  imports = [ flake.inputs.nix-doom-emacs-unstraightened.homeModule ];

  programs.doom-emacs = {
    enable = true;
    doomDir = ./.;
    experimentalFetchTree = config.targets.genericLinux.enable;

    emacsPackageOverrides = _eself: esuper: {
      nand2tetris = esuper.nand2tetris.overrideAttrs (_: {
        patches = [ ];
        recipe = ''
          (nand2tetris :fetcher github :repo "MFarabi619/nand2tetris.el"
                       :files ("nand2tetris.el" "nand2tetris-chips.el" "nand2tetris.mjs"))
        '';
      });
    };

    extraPackages =
      epkgs:
      let
        treesitWithAllExceptQuint = epkgs.treesit-grammars.with-grammars (
          grammars: builtins.attrValues (builtins.removeAttrs grammars [ "tree-sitter-quint" ])
        );
      in
      with epkgs;
      lib.optionals pkgs.stdenv.hostPlatform.isDarwin [ consult-spotlight ]
      ++ [
        mu4e
        pdf-tools
        treesitWithAllExceptQuint
        # treesit-grammars.with-all-grammars
      ];
  };
}
