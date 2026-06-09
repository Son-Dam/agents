"""RefinementHistory persistence."""
from __future__ import annotations
import json
from pathlib import Path
from skill_gen.models.critique import RefinementHistory


def write_history(histories: list[RefinementHistory], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = [h.model_dump(mode="json") for h in histories]
    output_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def read_history(path: Path) -> list[RefinementHistory]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [RefinementHistory.model_validate(d) for d in data]
