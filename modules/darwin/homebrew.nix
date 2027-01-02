{
  # /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  # eval "$(/opt/homebrew/bin/brew shellenv)"
  homebrew = {
    enable = true;
    greedyCasks = true;
    enableZshIntegration = true;
    enableBashIntegration = true;

    onActivation = {
      upgrade = true;
      autoUpdate = true;
      cleanup = "uninstall";
    };

    cargoPackages = [
      "espup"
      "comchan"
      "mcumgrctl"
      "cargo-binstall"
      "wasm-bindgen-cli"
    ];

    taps = [
      {
        trusted = true;
        name = "osrf/simulation";
      }
      {
        trusted = true;
        name = "PX4/px4";
      }
      # "quickemu-project/quickemu"
    ];

    brews = [
      "px4-dev"
      "px4-sim-gazebo"
    ]
    ++ [
      "zig"
      "pixi"
      "rustup" # rustup toolchain link system "$(brew --prefix rust)"
      "pulumi"
    ]
    ++ [
      "dfu-util"
      "u-boot-tools"
      "espressif/eim/eim"
    ]
    ++ [
      "mlx"
      "ollama"
    ]
    ++ [
      "qemu"
      "nemu"
      {
        name = "libvirt";
        start_service = true;
      }
      # "quickemu"
      # "galaxy-io/tap/gnat" # NATS tui
      # "renode/tap/renode-nightly"
      # "ferron" # rust-based caddy-like web server
    ]
    ++ [
      "qwt"
      "tbb"
      "qt@6"
      "boost"
      "flann"
      "assimp"
      "bullet"
      "dartsim"
      "ogre1.9"
      "ogre2.3"
      "urdfdom"
      "tinyxml2"
      "freetype"
      "ossp-uuid"
      "open-scene-graph"
    ]
    ++ [
      "f3d"
      "bbrew"
      "libgcrypt"
      "netscanner"
      "opencascade"
      "atopile/tap/atopile"
    ];

    casks = [
      "kicad"
      "etcher"
      "freecad"
      "vivaldi"
      "openrocket"
      "claude-code"
      "bambu-studio"
      "tailscale-app"
      "docker-desktop"
      "qgroundcontrol"
      "visual-studio-code"
      "raspberry-pi-imager"
      "meta-vr-developer-hub"
    ]
    ++ [
      "gcc-arm-embedded"
      "binary-ninja-free"
      "silicon-labs-vcp-driver"
      "wch-ch34x-usb-serial-driver"
    ]
    ++ [ "xquartz" ]
    ++ [ "leader-key" ];
  };
}
