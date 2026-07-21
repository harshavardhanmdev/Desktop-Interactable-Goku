"""User settings, persisted as JSON in the platform config directory."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field


def config_dir() -> str:
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "GokuPet")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "goku-pet")


def config_path() -> str:
    return os.path.join(config_dir(), "settings.json")


# Named render scales. The value multiplies the normalised sprite height.
SCALE_PRESETS = {"small": 0.52, "medium": 0.7, "large": 0.95}


@dataclass
class Config:
    scale_name: str = "medium"
    idle_minutes: float = 240.0  # minutes of no interaction before a Kamehameha
    window_platforms: bool = True  # stand on and ride other windows
    speech_bubbles: bool = True
    follow_mouse: bool = False  # chase the cursor instead of wandering
    sound: bool = False  # reserved for a future release
    paused: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def scale(self) -> float:
        return SCALE_PRESETS.get(self.scale_name, SCALE_PRESETS["medium"])

    @classmethod
    def load(cls) -> "Config":
        try:
            with open(config_path(), "r", encoding="utf-8") as fh:
                data = json.load(fh)
            known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
            return cls(**known)
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self) -> None:
        try:
            os.makedirs(config_dir(), exist_ok=True)
            with open(config_path(), "w", encoding="utf-8") as fh:
                json.dump(asdict(self), fh, indent=2)
        except OSError:
            pass
