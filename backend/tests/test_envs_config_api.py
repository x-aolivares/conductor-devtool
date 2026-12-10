from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from horus_api.app import app
from horus_library.config import Config


def _client(tmp_path: Path, monkeypatch) -> TestClient:
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir()
    (cfg_dir / "env.base").write_text("AWS_PROFILE=base-profile\nAWS_REGION=us-west-2\n", encoding="utf-8")
    (cfg_dir / "env.qa").write_text("AWS_PROFILE=qa-profile\nAWS_REGION=us-east-1\n", encoding="utf-8")
    monkeypatch.setenv("HORUS_CONFIG_DIR", str(cfg_dir))
    monkeypatch.setattr(Config, "_config_dir", None)
    return TestClient(app)


def test_list_envs(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.get("/api/envs")
    assert res.status_code == 200
    data = res.json()
    names = [e["env"] for e in data["environments"]]
    assert "qa" in names


def test_get_env_file(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.get("/api/envs/qa")
    assert res.status_code == 200
    data = res.json()
    assert data["env"] == "qa"
    assert "AWS_PROFILE=qa-profile" in data["content"]


def test_get_env_file_not_found(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.get("/api/envs/nope")
    assert res.status_code == 404


def test_put_creates_env_file(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.put("/api/envs/dev", json={"content": "AWS_PROFILE=dev\nAWS_REGION=us-west-2\n"})
    assert res.status_code == 200
    assert res.json()["env"] == "dev"
    p = tmp_path / "config" / "env.dev"
    assert p.exists()
    assert "AWS_PROFILE=dev" in p.read_text(encoding="utf-8")


def test_put_rejects_invalid_name(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    # nombres que llegan al handler y deben rechazarse
    for name in ["base", "foo.bar.example", ".hidden"]:
        # base ahora se permite en PUT/GET pero DELETE no; PUT base es válido.
        if name == "base":
            continue
        res = client.put(f"/api/envs/{name}", json={"content": "X=1\n"})
        assert res.status_code == 400, (name, res.status_code, res.text)
    # traversal / separadores: pueden ser rechazados por el handler o no matchear la ruta
    for name in ["..%2Fx", "a%2Fb", "a%5Cb"]:
        res = client.put(f"/api/envs/{name}", json={"content": "X=1\n"})
        assert res.status_code in (400, 404, 405), (name, res.status_code)


def test_delete_env_file(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.delete("/api/envs/qa")
    assert res.status_code == 200
    assert not (tmp_path / "config" / "env.qa").exists()


def test_delete_base(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    # ensure exists (fixture created it)
    res = client.delete("/api/envs/base")
    assert res.status_code == 200
    assert not (tmp_path / "config" / "env.base").exists()


def test_get_and_put_base(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    res = client.get("/api/envs/base")
    assert res.status_code == 200
    assert res.json()["env"] == "base"
    assert "AWS_PROFILE=base-profile" in res.json()["content"]

    res = client.put("/api/envs/base", json={"content": "AWS_PROFILE=base-profile\nFOO=bar\n"})
    assert res.status_code == 200
    p = tmp_path / "config" / "env.base"
    assert "FOO=bar" in p.read_text(encoding="utf-8")
