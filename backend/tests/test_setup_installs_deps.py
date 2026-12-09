"""Setup owns dependency installation (single source of truth).

install.sh must stay bootstrap-only: no npm, no dep list. These tests lock
that contract in so the two cannot drift apart silently.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import horus_cli.cli as cli

REPO_ROOT = Path(__file__).resolve().parents[2]
INSTALL_SH = REPO_ROOT / "install.sh"


def _record(calls):
    def _run(cmd, **kw):
        calls.append(cmd)
        return SimpleNamespace(returncode=0, stderr="", stdout="")
    return _run


def test_install_frontend_deps_runs_npm_install_in_frontend(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(cli.subprocess, "run", _record(calls))
    monkeypatch.setattr(cli.shutil, "which", lambda name: "npm")

    fe = tmp_path / "frontend"
    fe.mkdir()
    (fe / "package.json").write_text("{}")
    cli._install_frontend_deps(fe)

    assert len(calls) == 1
    assert calls[0][0] == "npm"
    assert calls[0][1] == "install", "must use npm install, not npm ci"
    assert calls[0][2:] == [], "no extra args expected"


def test_install_frontend_deps_uses_npm_install_not_ci_even_with_lockfile(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(cli.subprocess, "run", _record(calls))
    monkeypatch.setattr(cli.shutil, "which", lambda name: "npm")

    fe = tmp_path / "frontend"
    fe.mkdir()
    (fe / "package.json").write_text("{}")
    (fe / "package-lock.json").write_text("{}")
    cli._install_frontend_deps(fe)

    assert calls[0][1] == "install"


def test_install_frontend_deps_warns_when_npm_missing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)

    fe = tmp_path / "frontend"
    fe.mkdir()
    (fe / "package.json").write_text("{}")
    cli._install_frontend_deps(fe)

    assert "npm not found" in capsys.readouterr().out


def test_install_frontend_deps_skips_without_package_json(monkeypatch, tmp_path, capsys):
    calls = []
    monkeypatch.setattr(cli.subprocess, "run", _record(calls))
    monkeypatch.setattr(cli.shutil, "which", lambda name: "npm")

    fe = tmp_path / "frontend"
    fe.mkdir()
    cli._install_frontend_deps(fe)

    assert calls == []
    assert "package.json not found" in capsys.readouterr().out


def test_install_frontend_deps_never_dies_on_failure(monkeypatch, tmp_path, capsys):
    """A failed npm install must warn, not abort the rest of setup."""
    monkeypatch.setattr(cli.shutil, "which", lambda name: "npm")
    monkeypatch.setattr(
        cli.subprocess,
        "run",
        lambda cmd, **kw: SimpleNamespace(returncode=1, stderr="boom", stdout=""),
    )

    fe = tmp_path / "frontend"
    fe.mkdir()
    (fe / "package.json").write_text("{}")
    cli._install_frontend_deps(fe)  # must not raise SystemExit

    assert "Frontend install failed" in capsys.readouterr().out


def test_install_sh_owns_toolchain_and_deps():
    """install.sh is the bootstrap owner for toolchain and project dependencies."""
    text = INSTALL_SH.read_text(encoding="utf-8")
    assert "npm install" in text
    assert '-m pip install -e "$REPO_DIR"' in text or "-m pip install -e" in text


def test_install_sh_uses_python_m_pip_not_bare_pip():
    """Bare `pip` can resolve to a different interpreter than the script's python."""
    text = INSTALL_SH.read_text(encoding="utf-8")
    assert '-m pip install' in text
    assert '-e "$REPO_DIR"' in text
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("pip "):
            raise AssertionError(f"bare pip found in install.sh: {stripped}")


def test_install_sh_owns_maven_installation():
    """Maven is a horus-managed tool: installed user-level and put on PATH."""
    text = INSTALL_SH.read_text(encoding="utf-8")
    assert "ensure_maven()" in text
    assert "apache-maven-${MAVEN_VERSION}-bin.tar.gz" in text
    assert "dlcdn.apache.org/maven" in text
    # PATH must be persisted (session prepend alone does not survive the installer).
    assert 'persist_path "$(win_to_posix "$bin_dir")" "Maven"' in text
    assert "MAVEN_HOME" in text


def test_install_sh_maven_locals_do_not_self_reference():
    """`local dest=... bin_dir="$dest/bin"` dies under `set -u` (unbound dest)."""
    text = INSTALL_SH.read_text(encoding="utf-8")
    for line in text.splitlines():
        stripped = line.strip()
        assert not (
            stripped.startswith("local dest=")
            and 'bin_dir="$dest/bin"' in stripped
        ), f"self-referencing local in install.sh: {stripped}"


def test_install_sh_verifies_mvn_on_path():
    """verify() must fail loud when mvn is missing (Java builds need it)."""
    text = INSTALL_SH.read_text(encoding="utf-8")
    assert "command -v mvn" in text
    assert "mvn -v" in text


def test_env_example_pins_maven_version():
    env_example = (
        REPO_ROOT / "backend" / "config" / "env.base.example"
    ).read_text(encoding="utf-8")
    assert "MAVEN_VERSION=" in env_example


def test_install_sh_points_to_setup_for_config():
    text = INSTALL_SH.read_text(encoding="utf-8")
    assert "horus setup" in text


def test_backend_deps_install_targets_running_interpreter(monkeypatch, tmp_path):
    """Must use `python -m pip`, so deps land in the env that runs horus."""
    calls = []
    monkeypatch.setattr(cli.subprocess, "run", _record(calls))

    root = tmp_path / "repo"
    root.mkdir()
    (root / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    cli._install_backend_deps(root)

    assert len(calls) == 1
    argv = calls[0]
    assert argv[:4] == [sys.executable, "-m", "pip", "install"]
    assert argv[4] == "-e"
    assert argv[5] == str(root)


def test_backend_deps_install_skips_without_pyproject(monkeypatch, tmp_path, capsys):
    calls = []
    monkeypatch.setattr(cli.subprocess, "run", _record(calls))

    root = tmp_path / "not-a-repo"
    root.mkdir()
    cli._install_backend_deps(root)

    assert calls == []
    assert "pyproject.toml not found" in capsys.readouterr().out


def test_backend_deps_install_warns_on_failure(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(
        cli.subprocess,
        "run",
        lambda cmd, **kw: SimpleNamespace(returncode=1, stderr="boom", stdout=""),
    )

    root = tmp_path / "repo"
    root.mkdir()
    (root / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    cli._install_backend_deps(root)  # must not raise SystemExit

    assert "Backend install failed" in capsys.readouterr().out
