def test_init_powershell_uses_command_type_application(capsys):
    from conductor_cli.cli import init

    init("powershell")

    out = capsys.readouterr().out
    assert "-CommandType Application" in out
    assert "$script:ConductorExe" in out
    assert "(conductor workspace)" not in out
    assert "conductor workspace" not in out
    assert "conductor home" not in out
    assert "conductor @args" not in out


def test_cli_alias_reads_project_cli_alias_from_env_base(tmp_path, monkeypatch):
    from conductor_cli.cli import _cli_alias
    from conductor_library.config import Config

    (tmp_path / "env.base").write_text("PROJECT_CLI_ALIAS=yappy\n", encoding="utf-8")
    monkeypatch.setattr(Config, "_config_dir", tmp_path)
    monkeypatch.delenv("PROJECT_CLI_ALIAS", raising=False)

    assert _cli_alias() == "yappy"


def test_cli_alias_env_var_wins_over_env_base(tmp_path, monkeypatch):
    from conductor_cli.cli import _cli_alias
    from conductor_library.config import Config

    (tmp_path / "env.base").write_text("PROJECT_CLI_ALIAS=from-base\n", encoding="utf-8")
    monkeypatch.setattr(Config, "_config_dir", tmp_path)
    monkeypatch.setenv("PROJECT_CLI_ALIAS", "from-shell")

    assert _cli_alias() == "from-shell"


def test_cli_alias_defaults_to_conductor_when_unset(tmp_path, monkeypatch):
    from conductor_cli.cli import _cli_alias
    from conductor_library.config import Config

    (tmp_path / "env.base").write_text("ORG_DOMAIN=example\n", encoding="utf-8")
    monkeypatch.setattr(Config, "_config_dir", tmp_path)
    monkeypatch.delenv("PROJECT_CLI_ALIAS", raising=False)

    assert _cli_alias() == "conductor"
