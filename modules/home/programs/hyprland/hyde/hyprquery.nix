{
  lib,
  cmake,
  cli11,
  stdenv,
  hyprlang,
  hyprutils,
  pkg-config,
  libxkbcommon,
  nlohmann_json,
  fetchFromGitHub,
}:
stdenv.mkDerivation {
  pname = "hyprquery";
  meta.mainProgram = "hyq";
  version = "0.6.8-unstable-2026-06-13";

  src = fetchFromGitHub {
    owner = "HyDE-Project";
    repo = "hyprquery";
    rev = "002af783eeb8c487a4bf90d75e5a804340557967";
    hash = "sha256-nGvpj4vbhUX2Xh6usUPQghKdj2Wy6ADMU16SSrKwzkA=";
  };

  nativeBuildInputs = [
    cmake
    pkg-config
  ];

  buildInputs = [
    cli11
    hyprlang
    hyprutils
    libxkbcommon
    nlohmann_json
  ];

  cmakeFlags = [ (lib.cmakeBool "HYPRQUERY_DISTRO_BUILD" true) ];
}
