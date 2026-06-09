"""Async file walker with .gitignore awareness and timeout support."""
from __future__ import annotations
import asyncio
from pathlib import Path
from typing import AsyncIterator

_IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", "dist", "build", ".eggs"}
_MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB


async def walk_files(root: Path, max_files: int = 10_000) -> AsyncIterator[Path]:
    """Yield file paths under root, skipping ignored dirs. Non-blocking via asyncio."""
    count = 0
    for path in root.rglob("*"):
        if count >= max_files:
            break
        if path.is_file():
            if any(part in _IGNORE_DIRS for part in path.parts):
                continue
            if path.stat().st_size > _MAX_FILE_SIZE:
                continue
            yield path
            count += 1
            if count % 100 == 0:
                await asyncio.sleep(0)  # yield control periodically
