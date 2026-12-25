{
  lib,
  pkgs,
  config,
  ...
}:
let
  googleMailAccount = address: {
    inherit address;
    userName = address;
    flavor = "gmail.com";
    realName = config.me.fullname;
    primary = address == config.me.email;
    passwordCommand = "${pkgs.pass}/bin/pass Email/${address}";

    gpg = {
      # https://support.google.com/mail/answer/185833?hl=en
      signByDefault = true;
      key = config.programs.gpg.settings.default-key;
    };

    signature = {
      showSignature = "append";
      text = ''
        Warm regards,
        ${config.me.fullname}
      '';
    };

    folders = {
      inbox = "Inbox";
      trash = "[Gmail]/Trash";
      drafts = "[Gmail]/Drafts";
      sent = "[Gmail]/Sent Mail";
    };

    mu.enable = true;
    msmtp.enable = true;
    neomutt.enable = true;

    mbsync = {
      enable = true;
      create = "both";
      remove = "none";
      expunge = "both";
      patterns = [
        "*"
        "![Gmail]/All Mail"
        "![Gmail]/Important"
        "![Gmail]/Starred"
      ];
    };

    imapnotify = {
      enable = true;
      boxes = [ "Inbox" ];
      onNotify = "${pkgs.isync}/bin/mbsync ${address}";
      onNotifyPost = "${pkgs.mu}/bin/mu index";
    };
  };
in
{
  accounts = {
    email = {
      maildirBasePath = "Maildir";

      accounts = lib.genAttrs [
        config.me.email
        "farabi@jsquared.com"
        "farabi@apidaesystems.ca"
        "farabi@tandemrobotics.ca"
      ] googleMailAccount;
    };

    # calendar = {
    #  accounts = {
    #    mfarabi = {
    #      khal = {
    #        enable = true;
    #      };

    #      qcal.enable = true;
    #      };
    #    };
    # };

    # contact = {
    #  # basePath = "";
    #  accounts = {
    #   mfarabi = {
    #     khard.enable = false;

    #     local ={
    #      type = "filesystem";
    #     };

    #     remote = {
    #      userName = "mfarabi";
    #       url = "";
    #       type = "carddav"; # http google_contacts
    #     };
    #   };
    #  };
    # };
  };
}
