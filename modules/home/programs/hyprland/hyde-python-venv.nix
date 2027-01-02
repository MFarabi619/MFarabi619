{
  python3,
  symlinkJoin,
}:
symlinkJoin {
  name = "hyde-python-venv";
  paths = [
    (python3.withPackages (
      packages: with packages; [
        loguru
        pulsectl
        requests
        websockets
        inotify-simple
      ]
    ))
  ];

  postBuild = ''
    printf 'VIRTUAL_ENV=%s\nPATH="$VIRTUAL_ENV/bin:$PATH"\nexport VIRTUAL_ENV PATH\n' "$out" > "$out/bin/activate"
  '';
}
