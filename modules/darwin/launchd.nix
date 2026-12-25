{
  lib,
  pkgs,
  ...
}:
{
  launchd = {
    # user.agents.attic-watch-store.serviceConfig = {
    #   KeepAlive = true;
    #   RunAtLoad = true;
    #   ProcessType = "Background";
    #   StandardErrorPath = "/tmp/attic-watch-store.err.log";
    #   ProgramArguments = [
    #     (lib.getExe pkgs.attic-client)
    #     "watch-store"
    #     "mfarabi"
    #     "--jobs"
    #     "24"
    #   ];
    # };

    daemons = {
      # kanata = {
      #   command = "sudo ${pkgs.kanata-with-cmd}/bin/kanata -c /Users/mfarabi/MFarabi619/modules/darwin/kanata.kbd";
      #   serviceConfig = {
      #     KeepAlive = true;
      #     RunAtLoad = true;
      #     StandardOutPath = "/tmp/kanata.out.log";
      #     StandardErrorPath = "/tmp/kanata.err.log";
      #   };
      # };
    };
  };
}
