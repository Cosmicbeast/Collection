"""YAML prompt loader for agent system prompts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "agents" / "prompts"


def load_prompt(prompt_file: str, key: str, **variables: Any) -> str:
    """Load a named prompt template from YAML and substitute any variables."""
    path = PROMPTS_DIR / prompt_file
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    if key not in data or "system" not in data[key]:
        raise KeyError(f"Prompt '{key}.system' not found in {path}")

    template = str(data[key]["system"])
    return template.format(**variables) if variables else template
