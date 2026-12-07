def test_init_powershell_uses_command_type_application(capsys):
    from horus_cli.cli import init

    init("powershell")

    out = capsys.readouterr().out
    assert "-CommandType Application" in out
    assert "$script:HorusExe" in out
    assert "(horus workspace)" not in out
    assert "horus workspace" not in out
    assert "horus home" not in out
    assert "horus @args" not in out
