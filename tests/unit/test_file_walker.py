"""Tests for .gitignore-aware file walker (G1)."""
import asyncio
import pytest
from pathlib import Path


def _collect(root: Path, max_files: int = 10_000) -> list[Path]:
    from skill_gen.utils.file_walker import walk_files

    async def _run():
        results = []
        async for p in walk_files(root, max_files=max_files):
            results.append(p)
        return results

    return asyncio.run(_run())


class TestFileWalker:
    def test_yields_regular_files(self, tmp_path):
        (tmp_path / "a.py").write_text("print('hi')")
        (tmp_path / "b.txt").write_text("text")
        results = _collect(tmp_path)
        names = {p.name for p in results}
        assert "a.py" in names
        assert "b.txt" in names

    def test_skips_hardcoded_ignore_dirs(self, tmp_path):
        node_modules = tmp_path / "node_modules"
        node_modules.mkdir()
        (node_modules / "index.js").write_text("module.exports = {}")
        results = _collect(tmp_path)
        assert not any("node_modules" in str(p) for p in results)

    def test_skips_gitignore_patterns(self, tmp_path):
        """G1: Files matching .gitignore patterns are excluded."""
        (tmp_path / ".gitignore").write_text("*.pyc\nbuild/\nsecrets.env\n")
        (tmp_path / "app.py").write_text("print('ok')")
        (tmp_path / "app.pyc").write_bytes(b"\x00")
        (tmp_path / "secrets.env").write_text("SECRET=123")
        build_dir = tmp_path / "build"
        build_dir.mkdir()
        (build_dir / "output.js").write_text("// built")

        results = _collect(tmp_path)
        names = {p.name for p in results}

        assert "app.py" in names          # kept
        assert "app.pyc" not in names     # excluded by *.pyc
        assert "secrets.env" not in names  # excluded by name
        assert "output.js" not in names   # excluded by build/ dir

    def test_no_gitignore_includes_all_files(self, tmp_path):
        """Without .gitignore all non-ignored files are yielded."""
        (tmp_path / "readme.md").write_text("# Hello")
        (tmp_path / "config.yaml").write_text("key: value")
        results = _collect(tmp_path)
        names = {p.name for p in results}
        assert {"readme.md", "config.yaml"}.issubset(names)

    def test_max_files_limit(self, tmp_path):
        for i in range(20):
            (tmp_path / f"file_{i}.txt").write_text(str(i))
        results = _collect(tmp_path, max_files=5)
        assert len(results) <= 5
