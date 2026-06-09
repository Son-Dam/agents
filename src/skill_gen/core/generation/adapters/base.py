"""Abstract base class for output adapters."""
from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from skill_gen.models.skill import SkillFile
from skill_gen.models.registry import SkillRegistry


class OutputAdapter(ABC):
    @abstractmethod
    def get_output_path(self, skill: SkillFile, output_root: Path) -> Path: ...

    @abstractmethod
    def get_registry_path(self, output_root: Path) -> Path: ...

    @abstractmethod
    def write_skill(self, skill: SkillFile, output_root: Path) -> Path: ...

    @abstractmethod
    def format_skill_content(self, skill: SkillFile) -> str: ...
