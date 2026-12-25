{
  config,
  ...
}:
{
  programs.git = {
    enable = true;

    settings = {
      alias.gama = "";
      pull.rebase = false;
      init.defaultBranch = "main";
      user.email = config.me.email;
      user.name = config.me.fullname;
    };

    signing = {
      format = "openpgp";
      signByDefault = true;
      key = config.accounts.email.accounts.${config.me.email}.gpg.key or null;
    };

    ignores = [
      "*~"
      "*.swp"
    ];
  };
}
