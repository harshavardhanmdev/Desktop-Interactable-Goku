"""Frame timing for the current animation clip."""

from __future__ import annotations


class Animator:
    def __init__(self, assets):
        self.assets = assets
        self.name = "idle"
        self._t = 0.0
        self._frame = 0
        self._finished = False

    def play(self, name: str, restart: bool = False) -> None:
        if name == self.name and not restart:
            return
        self.name = name
        self._t = 0.0
        self._frame = 0
        self._finished = False

    def update(self, dt: float) -> None:
        asset = self.assets.animations.get(self.name)
        if asset is None or asset.count <= 1:
            return
        self._t += dt
        step = 1.0 / max(asset.fps, 0.001)
        while self._t >= step:
            self._t -= step
            if self._frame + 1 >= asset.count:
                if asset.loop:
                    self._frame = 0
                else:
                    self._finished = True
                    return
            else:
                self._frame += 1

    @property
    def frame(self) -> int:
        return self._frame

    @property
    def finished(self) -> bool:
        return self._finished

    def progress(self) -> float:
        asset = self.assets.animations.get(self.name)
        if asset is None or asset.count <= 1:
            return 1.0
        return self._frame / (asset.count - 1)
