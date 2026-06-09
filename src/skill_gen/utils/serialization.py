"""JSON/YAML read-write helpers with Path and datetime serialization."""
from __future__ import annotations
import json
import yaml
from datetime import datetime
from pathlib import Path
from typing import Any
from pydantic import BaseModel
from skill_gen.models.workspace_profile import WorkspaceProfile


def _default_serializer(obj: Any) -> Any:
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def write_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, BaseModel):
        path.write_text(data.model_dump_json(indent=2), encoding="utf-8")
    else:
        path.write_text(
            json.dumps(data, default=_default_serializer, indent=2), encoding="utf-8"
        )


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_profile(profile: WorkspaceProfile, path: Path) -> None:
    write_json(profile, path)


def read_profile(path: Path) -> WorkspaceProfile:
    return WorkspaceProfile.model_validate_json(path.read_text(encoding="utf-8"))


def write_yaml(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.dump(data, default_flow_style=False), encoding="utf-8")


def read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))
