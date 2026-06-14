"""Async file walker with .gitignore awareness and timeout support."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import AsyncIterator

try:
    import pathspec as _pathspec
    _PATHSPEC_AVAILABLE = True
except ImportError:  # pragma: no cover
    _PATHSPEC_AVAILABLE = False

_IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", "dist", "build", ".eggs"}
_MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB


def _load_gitignore(root: Path):
    """Return a pathspec matcher for .gitignore in root, or None if unavailable."""
    if not _PATHSPEC_AVAILABLE:
        return None
    gitignore = root / ".gitignore"
    if not gitignore.exists():
        return None
    lines = gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
    return _pathspec.PathSpec.from_lines("gitignore", lines)


async def walk_files(root: Path, max_files: int = 10_000) -> AsyncIterator[Path]:
    """Yield file paths under root, skipping .gitignore-matched and ignored dirs."""
    spec = _load_gitignore(root)
    count = 0
    for path in root.rglob("*"):
        if count >= max_files:
            break
        if path.is_file():
            if any(part in _IGNORE_DIRS for part in path.parts):
                continue
            if path.stat().st_size > _MAX_FILE_SIZE:
                continue
            if spec is not None:
                rel = path.relative_to(root).as_posix()
                if spec.match_file(rel):
                    continue
            yield path
            count += 1
            if count % 100 == 0:
                await asyncio.sleep(0)  # yield control periodically
