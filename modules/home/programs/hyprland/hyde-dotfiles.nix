{
  lib,
  pkgs,
  config,
  ...
}:
let
  lua-environment = pkgs.lua5_4.buildEnv.override {
    makeWrapperArgs = [ "--prefix GI_TYPELIB_PATH : ${pkgs.glib.out}/lib/girepository-1.0" ];

    extraLibs = with pkgs.lua5_4.pkgs; [
      lgi
      dkjson
      luasec
      argparse
      luasocket
      luafilesystem
    ];
  };

  hyde = pkgs.stdenvNoCC.mkDerivation {
    pname = "hyde";
    version = "26.08.21-unstable-2026-11-12";

    src = pkgs.fetchFromGitHub {
      owner = "HyDE-Project";
      repo = "HyDE";
      rev = "cc824554ac63417d58253ea6764dc0045d963dce";
      hash = "sha256-WpsZmb4R9aePm958Xck50EOB0w36Xf7mFBbt+flB74o=";
    };

    buildInputs = [
      pkgs.bash
      lua-environment
      (pkgs.callPackage ./hyde-python-venv.nix { })
    ];

    patches = [
      ./hyde-keep-user-themes-dir-on-nixos.patch
      ./hyde-match-nix-wrapped-kitty-and-waybar.patch
      ./hyde-skip-managing-read-only-environments.patch
      ./hyde-detect-lua-behind-nix-wrapped-hyprland.patch
    ];

    installPhase = ''
      runHook preInstall
      cp -r Configs "$out"
      rm "$out/.local/bin/hydectl" "$out/.local/bin/hyde-ipc"
      mkdir -p "$out/.local/share/themes" "$out/.local/share/icons"
      tar -xzf Source/arcs/Gtk_Wallbash.tar.gz -C "$out/.local/share/themes"
      tar -xzf Source/arcs/Icon_Wallbash.tar.gz -C "$out/.local/share/icons"
      runHook postInstall
    '';
  };

  rsync = "${lib.getExe pkgs.rsync} --recursive --links --chmod=u+w";
in
{
  imports = [ ./hyde.nix ];

  disabledModules = [
    ./systemd.nix
    ./wayland.nix
    ../waybar.nix
    ../../services/awww.nix
  ];

  stylix.targets = {
    qt.enable = false;
    gnome.enable = false;
  };

  wayland.windowManager.hyprland.extraLuaFiles.hypridle = ''hyde.config.start.idle_daemon = ""'';

  qt = {
    enable = true;
    style.name = "kvantum";

    platformTheme = {
      name = "qt6ct";

      package = with pkgs; [
        libsForQt5.qt5ct
        qt6Packages.qt6ct
      ];
    };
  };

  home.packages = with pkgs; [
    jq
    grim
    awww
    unzip
    slurp
    satty
    waybar
    pamixer
    udiskie
    wlogout
    app2unit
    cliphist
    nwg-look
    parallel
    libnotify
    playerctl
    hyprpicker
    hyprsunset
    imagemagick
    pavucontrol
    nwg-displays
    brightnessctl
    lua-environment
    wl-clip-persist
    lua5_4.pkgs.luarocks
    (callPackage ./hyprquery.nix { })
  ];

  home.file =
    lib.genAttrs
      [
        ".local/lib/hyde"
        ".local/share/hyde"
        ".local/share/hypr"
        ".local/share/waybar"
        ".local/bin/hyde-shell"
        ".local/share/wallbash"
      ]
      (path: {
        source = "${hyde}/${path}";
      })
    // {
      ".local/state/hyde/lua_env".source = lua-environment;
      ".local/state/hyde/python_env".source = pkgs.callPackage ./hyde-python-venv.nix { };
    };

  home.activation.hydeDotfiles = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
    keep=
    [ "$(cat "$HOME/.local/state/hyde/nix-install" 2>/dev/null)" = ${hyde} ] && keep=--ignore-existing
    run ${rsync} $keep --relative ${
      lib.concatMapStringsSep " " (path: lib.escapeShellArg "${hyde}/./${path}") [
        ".gtkrc-2.0"
        ".config/uwsm"
        ".config/qt5ct"
        ".config/qt6ct"
        ".config/Kvantum"
        ".config/gtk-3.0"
        ".config/nwg-look"
        ".config/xsettingsd"
        ".config/hypr/hyprlock"
        ".config/hyde/wallbash"
        ".config/kitty/hyde.conf"
        ".config/zsh/conf.d/hyde"
        ".config/kitty/theme.conf"
        ".config/zsh/completions/hydectl.zsh"
      ]
    } "$HOME/"
    run ${rsync} --ignore-existing --relative ${
      lib.concatMapStringsSep " " (path: lib.escapeShellArg "${hyde}/./${path}") [
        ".config/rofi"
        ".config/hypr/themes"
        ".config/hyde/config.toml"
        ".config/waybar/style.css"
        ".config/waybar/theme.css"
        ".config/hypr/hyprlock.conf"
        ".config/xdg-terminals.list"
        ".config/waybar/config.jsonc"
        ".config/hypr/hyprsunset.conf"
        ".config/waybar/user-style.css"
        ".local/share/icons/Wallbash-Icon"
        ".local/share/themes/Wallbash-Gtk"
      ]
    } "$HOME/"
    run ${rsync} --ignore-existing ${
      pkgs.runCommand "hyde-theme-gruvbox-retro"
        {
          src = pkgs.fetchFromGitHub {
            owner = "HyDE-Project";
            repo = "hyde-themes";
            rev = "a00ab7d183c877152c997fdac5d877a38dea30f1";
            hash = "sha256-GJ3Y9b36mPZMzzIlBx6S862KS3mOB9ItCKIZf5qKIeo=";
          };
        }
        ''
          mkdir -p "$out/.local/share/themes" "$out/.local/share/icons"
          cp -r "$src/Configs/." "$out"
          tar -xzf "$src/Source/Icon_Gruvbox.tar.gz" -C "$out/.local/share/icons"
          tar -xzf "$src/Source/Cursor_Gruvbox.tar.gz" -C "$out/.local/share/icons"
          tar -xzf "$src/Source/Gtk_GruvboxRetro.tar.gz" -C "$out/.local/share/themes"
        ''
    }/ "$HOME/"
  '';

  systemd.user.services.hyde-install = {
    Install.WantedBy = [ "graphical-session.target" ];

    Unit = {
      Description = "HyDE post-install theme step";
      After = [ "graphical-session.target" ];
      PartOf = [ "graphical-session.target" ];
    };

    Service = {
      Type = "oneshot";
      ExecStart = pkgs.writeShellScript "hyde-install" ''
        stamp="$HOME/.local/state/hyde/nix-install"
        [ "$(cat "$stamp" 2>/dev/null)" = ${hyde} ] && exit 0
        export LIB_DIR="$HOME/.local/lib" SHARE_DIR="$HOME/.local/share" HYDE_SHELL_INIT=1
        export PATH="$HOME/.local/lib/hyde:$HOME/.local/bin:${config.home.profileDirectory}/bin:/run/current-system/sw/bin"
        source "$LIB_DIR/hyde/globalcontrol.sh" &&
          "$LIB_DIR/hyde/wallpaper/cache.sh" commence -t "" &&
          "$LIB_DIR/hyde/theme.switch.sh" -q &&
          "$LIB_DIR/hyde/waybar.py" --update &&
          printf '%s\n' ${hyde} > "$stamp"
      '';
    };
  };
}
