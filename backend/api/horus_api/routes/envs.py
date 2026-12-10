"""Environment metadata router."""

from __future__ import annotations

import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException

from horus_library.config import Config
from ..schemas import DeleteResponse, EnvFileResponse, EnvFileUpsertRequest, EnvironmentsResponse

router = APIRouter(tags=["envs"])

_ENV_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _config_dir() -> Path:
    return Config._get_config_dir()


def _validate_env_name(env: str) -> str:
    name = (env or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="El nombre es obligatorio.")
    if name.endswith(".example"):
        raise HTTPException(status_code=400, detail="Los archivos .example no se administran desde este CRUD.")
    allowed = name == "base" or _ENV_NAME_RE.fullmatch(name)
    if not allowed or ".." in name or "/" in name or "\\" in name:
        raise HTTPException(
            status_code=400,
            detail="Nombre inválido. Usa letras, números, punto, guion o guion bajo (o 'base').",
        )
    return name


def _env_file(name: str) -> Path:
    config_dir = _config_dir().resolve()
    path = (config_dir / f"env.{name}").resolve()
    if path.parent != config_dir:
        raise HTTPException(status_code=400, detail="Ruta de ambiente inválida.")
    return path


@router.get("/api/envs", operation_id="list_environments", response_model=EnvironmentsResponse)
def api_envs():
    config_dir = _config_dir()
    found = Config.known_environments()
    environments = []
    for env in found:
        entry = {
            "env": env,
            "aws_environment": None,
            "region": None,
            "profile": None,
            "load_error": None,
            "is_local": False,
        }
        try:
            cfg = Config.with_env(env)
            entry["aws_environment"] = (cfg.get("AWS_ENVIRONMENT") or "").strip() or None
            entry["region"] = cfg.region
            entry["profile"] = cfg.profile
            entry["is_local"] = getattr(cfg, "is_local", False)
        except Exception as exc:
            # Never drop an environment: keep it visible and explain the failure.
            entry["load_error"] = str(exc)
        environments.append(entry)
    base_exists = config_dir is not None and (config_dir / "env.base").exists()
    return {
        "config_dir": str(config_dir),
        "override_set": bool(os.environ.get("HORUS_CONFIG_DIR")),
        "base_exists": base_exists,
        "environments": environments,
    }


@router.get("/api/envs/{env}", operation_id="get_env_file", response_model=EnvFileResponse)
def api_env_get(env: str):
    name = _validate_env_name(env)
    path = _env_file(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No existe la configuración del ambiente '{name}'.")
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo leer env.{name}: {exc}") from exc
    return {"env": name, "content": content}


@router.put("/api/envs/{env}", operation_id="upsert_env_file", response_model=EnvFileResponse)
def api_env_put(env: str, req: EnvFileUpsertRequest):
    name = _validate_env_name(env)
    path = _env_file(name)
    content = req.content or ""
    # Normaliza saltos de línea para evitar mezclas CRLF/LF accidentales al guardar desde la web.
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo guardar env.{name}: {exc}") from exc
    return {"env": name, "content": content}


@router.delete("/api/envs/{env}", operation_id="delete_env_file", response_model=DeleteResponse)
def api_env_delete(env: str):
    name = _validate_env_name(env)
    path = _env_file(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No existe la configuración del ambiente '{name}'.")
    try:
        path.unlink()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"No se pudo eliminar env.{name}: {exc}") from exc
    return {"ok": True}
