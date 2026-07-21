"""Interface for discovering other windows Goku can stand on.

A Platform is the top edge of a visible top level window, expressed in global
screen pixels. Providers return them in top of stack first order so callers can
resolve occlusion by taking the first surface that covers a given x.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Platform:
    wid: int          # stable window id, used to ride a window as it moves
    left: int
    right: int
    top: int
    title: str = ""

    @property
    def width(self) -> int:
        return self.right - self.left

    def covers(self, x: float, margin: int = 0) -> bool:
        return self.left - margin <= x <= self.right + margin


class PlatformProvider:
    def platforms(self) -> list[Platform]:
        raise NotImplementedError

    def close(self) -> None:
        pass


def get_provider(enabled: bool) -> PlatformProvider:
    """Pick the best provider for this OS, or a no op if disabled or unsupported."""
    if not enabled:
        from .null import NullProvider

        return NullProvider()
    import sys

    try:
        if sys.platform.startswith("win"):
            from .windows import WindowsProvider

            return WindowsProvider()
        if sys.platform.startswith("linux"):
            from .linux_x11 import X11Provider

            return X11Provider()
    except Exception:
        pass
    from .null import NullProvider

    return NullProvider()
