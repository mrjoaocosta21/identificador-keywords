"""Verifica as dependências usadas na instalação local e na Vercel."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_vercel_runtime_dependencies_match_local_requirements():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    local_requirements = {item for line in lines if (item := line.partition("#")[0].strip())}

    assert set(project["project"]["dependencies"]) == local_requirements
