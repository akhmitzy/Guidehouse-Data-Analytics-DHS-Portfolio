"""Load settings from config/settings.yaml with environment overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "config" / "settings.yaml"


@dataclass(frozen=True)
class Settings:
    raw: dict[str, Any]
    data_dir: Path

    def section(self, name: str) -> dict[str, Any]:
        return self.raw.get(name, {})


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader so we don't need python-dotenv."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@lru_cache(maxsize=4)
def load_settings(config_path: str | None = None, data_dir: str | None = None) -> Settings:
    _load_dotenv(REPO_ROOT / ".env")
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    raw = yaml.safe_load(path.read_text()) if path.exists() else {}
    chosen = data_dir or os.environ.get("HMA_DATA_DIR") or raw.get("data_dir", "data")
    root = Path(chosen)
    if not root.is_absolute():
        root = REPO_ROOT / root
    return Settings(raw=raw, data_dir=root)
