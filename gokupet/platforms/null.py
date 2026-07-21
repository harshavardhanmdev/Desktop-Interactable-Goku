"""Fallback provider used when window standing is off or unsupported."""

from __future__ import annotations

from .base import Platform, PlatformProvider


class NullProvider(PlatformProvider):
    def platforms(self) -> list[Platform]:
        return []
