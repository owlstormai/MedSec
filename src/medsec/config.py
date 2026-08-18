"""Configuration loading. Thresholds live in config.yaml, not in code."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "config.yaml"


def load_config(path: Path | None = None) -> dict:
    with open(path or DEFAULT_CONFIG) as f:
        return yaml.safe_load(f)


def resolve_provider(cfg: dict) -> str:
    """'auto' -> claude when a key is present, offline otherwise."""
    provider = cfg.get("provider", "auto")
    if provider == "auto":
        return "claude" if os.environ.get("ANTHROPIC_API_KEY") else "offline"
    return provider
