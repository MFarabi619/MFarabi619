{
  flake,
  ...
}:
{
  imports = [ flake.inputs.disko.nixosModules.disko ];

  disko = {
    checkScripts = true;

    devices.disk.main.content = {
      type = "gpt";

      partitions = {
        ESP = {
          size = "1G";
          type = "EF00";

          content = {
            format = "vfat";
            type = "filesystem";
            mountpoint = "/boot";
            mountOptions = [ "umask=0077" ];
          };
        };

        root = {
          size = "100%";

          content = {
            type = "btrfs";
            extraArgs = [ "-f" ];

            subvolumes = {
              "@root" = {
                mountpoint = "/";
                mountOptions = [
                  "noatime"
                  "compress=zstd"
                ];
              };

              "@home" = {
                mountpoint = "/home";
                mountOptions = [
                  "noatime"
                  "compress=zstd"
                ];
              };

              "@nix" = {
                mountpoint = "/nix";
                mountOptions = [
                  "noatime"
                  "compress=zstd"
                ];
              };

              "@log" = {
                mountpoint = "/var/log";
                mountOptions = [
                  "noatime"
                  "compress=zstd"
                ];
              };
            };
          };
        };
      };
    };
  };
}
