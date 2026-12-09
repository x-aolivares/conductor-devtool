from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[2]


def _pyproject_version() -> str:
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def test_read_version_from_pyproject():
    from horus_cli.cli import _read_version

    assert _read_version() == _pyproject_version()


def test_version_command_falls_back_to_pyproject(monkeypatch, capsys):
    import importlib.metadata as md

    from horus_cli.cli import version

    def _boom(distribution_name):
        raise md.PackageNotFoundError(distribution_name)

    monkeypatch.setattr(md, "version", _boom)

    version()

    out = capsys.readouterr().out
    assert f"v{_pyproject_version()}" in out


def test_readme_title_and_docs_fixed():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert readme.startswith("# Horus DevTool")
    assert "Nueva sintaxis (Docker-like)" in readme
    assert "horus run kafka server -d" in readme
    assert "horus logs kafka server -f" in readme


def test_readme_kafka_path_matches_config_default(monkeypatch):
    """README must document the default Kafka install location and config location."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    monkeypatch.delenv("HORUS_HOME", raising=False)
    monkeypatch.delenv("ODIN_HOME", raising=False)
    from horus_library.config import default_kafka_path

    default = default_kafka_path().replace("\\", "/")
    # Default install is managed by Odin under the odin tools dir.
    assert default.endswith("/.odin/tools/kafka")
    assert "~/.odin/tools/kafka" in readme
    # Config templates stay in the project (source of truth).
    assert "devkit/kafka/config" in readme


def test_readme_setup_claims_only_env_base_created():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "crea `env.base`, `env.dev`, `env.qa`" not in readme
    assert "crea `env.dev`" not in readme
    assert "crea `env.qa`" not in readme
    # Base config is created/validated; per-env files are manual / horus make environment.
    assert "env.base" in readme
