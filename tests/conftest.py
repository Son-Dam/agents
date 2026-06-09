"""Root conftest — shared fixtures for all test suites."""
import pytest
from pathlib import Path


@pytest.fixture
def sample_repo_root() -> Path:
    return Path(__file__).parent / "fixtures" / "sample_repo"


@pytest.fixture
def profiles_dir() -> Path:
    return Path(__file__).parent / "fixtures" / "profiles"


@pytest.fixture
def skills_valid_dir() -> Path:
    return Path(__file__).parent / "fixtures" / "skills_valid"


@pytest.fixture
def skills_malformed_dir() -> Path:
    return Path(__file__).parent / "fixtures" / "skills_malformed"
