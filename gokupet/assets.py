"""Load sprite frames and effect art as scaled, cached QPixmaps.

The manifest written by tools/prepare_assets.py lists every animation with its
frames, fps, loop flag, and a per family "native" scale. At runtime we multiply
native by the global render scale and cache the resulting pixmaps (plus their
horizontally mirrored twins) so painting is cheap.
"""

from __future__ import annotations

import json
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QTransform

ASSET_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
SPRITE_ROOT = os.path.join(ASSET_ROOT, "sprites")


def _scaled(pix: QPixmap, factor: float) -> QPixmap:
    if abs(factor - 1.0) < 1e-3:
        return pix
    w = max(1, round(pix.width() * factor))
    h = max(1, round(pix.height() * factor))
    return pix.scaled(w, h, Qt.IgnoreAspectRatio, Qt.FastTransformation)


class AnimationAsset:
    def __init__(self, name: str, spec: dict):
        self.name = name
        self.fps = float(spec.get("fps", 8))
        self.loop = bool(spec.get("loop", True))
        self.native = float(spec.get("native", 1.0))
        self.files = [f["file"] for f in spec["frames"]]
        self._base: list[QPixmap] = []

    def load(self) -> None:
        self._base = []
        for rel in self.files:
            img = QImage(os.path.join(SPRITE_ROOT, rel))
            self._base.append(QPixmap.fromImage(img))

    @property
    def count(self) -> int:
        return len(self._base)

    def base(self, i: int) -> QPixmap:
        return self._base[i % len(self._base)]


class AssetManager:
    """Owns all animations plus loose effect pixmaps and a scaled pixmap cache."""

    def __init__(self, render_scale: float):
        self.render_scale = render_scale
        self.animations: dict[str, AnimationAsset] = {}
        self._cache: dict[tuple, QPixmap] = {}
        self._effects: dict[str, list[QPixmap]] = {}

    def load(self) -> None:
        with open(os.path.join(SPRITE_ROOT, "manifest.json"), "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        for name, spec in manifest["animations"].items():
            asset = AnimationAsset(name, spec)
            asset.load()
            self.animations[name] = asset
        self._load_effects()

    def _load_effects(self) -> None:
        groups = {
            "beam_segment": [f"beam/segment_{i}.png" for i in range(4)],
            "beam_head": [f"beam/head_{i}.png" for i in range(4)],
            "beam_muzzle": ["beam/muzzle.png"],
            "orb": [f"orb/{i:02d}.png" for i in range(4)],
            "impact": [f"impact/{i:02d}.png" for i in range(3)],
            "dust": [f"dust/{i:02d}.png" for i in range(3)],
            "zzz": ["fx/zzz.png"],
            "rope": ["fx/rope.png"],
        }
        for key, files in groups.items():
            pix = []
            for rel in files:
                path = os.path.join(SPRITE_ROOT, rel)
                if os.path.exists(path):
                    pix.append(QPixmap.fromImage(QImage(path)))
            self._effects[key] = pix

    def set_scale(self, render_scale: float) -> None:
        self.render_scale = render_scale
        self._cache.clear()

    def resolve(self, anim: str, form: str = "base") -> str:
        """Map an animation plus form to a concrete animation name."""
        if form and form != "base":
            cand = f"{anim}__{form}"
            if cand in self.animations:
                return cand
        return anim

    def frame(
        self,
        anim: str,
        index: int,
        mirror: bool = False,
        flip_v: bool = False,
        form: str = "base",
    ) -> QPixmap:
        name = self.resolve(anim, form)
        asset = self.animations[name]
        key = (name, index % asset.count, mirror, flip_v, round(self.render_scale, 4))
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        pix = _scaled(asset.base(index), self.render_scale * asset.native)
        if mirror or flip_v:
            pix = pix.transformed(QTransform().scale(-1 if mirror else 1, -1 if flip_v else 1))
        self._cache[key] = pix
        return pix

    def silhouette(self, anim, index, mirror, flip_v, form, rgba) -> QPixmap:
        """A solid colour copy of a frame, used to paint a transformation aura."""
        name = self.resolve(anim, form)
        key = ("sil", name, index % self.animations[name].count, mirror, flip_v, rgba,
               round(self.render_scale, 4))
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        src = self.frame(anim, index, mirror, flip_v, form)
        pm = QPixmap(src.size())
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.drawPixmap(0, 0, src)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(pm.rect(), QColor(*rgba))
        p.end()
        self._cache[key] = pm
        return pm

    def effect(self, key: str, index: int = 0) -> QPixmap:
        seq = self._effects.get(key) or []
        if not seq:
            return QPixmap()
        return seq[index % len(seq)]

    def effect_count(self, key: str) -> int:
        return len(self._effects.get(key) or [])

    def max_frame_height(self) -> int:
        h = 1
        for asset in self.animations.values():
            for i in range(asset.count):
                ph = round(asset.base(i).height() * self.render_scale * asset.native)
                h = max(h, ph)
        return h

    def max_frame_width(self) -> int:
        w = 1
        for asset in self.animations.values():
            for i in range(asset.count):
                pw = round(asset.base(i).width() * self.render_scale * asset.native)
                w = max(w, pw)
        return w
