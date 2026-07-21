"""A full desktop, click through overlay that draws the Kamehameha beam.

The pet feeds it an origin (Goku's hands), a target (the cursor at the moment of
firing) and a phase t in 0..1. The overlay rotates a tiled beam body from origin
toward target, caps it with a bright head, flares a muzzle at the hands and
bursts an impact where it lands. It is shown only while firing.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget


class BeamOverlay(QWidget):
    def __init__(self, assets):
        super().__init__(None)
        self.assets = assets
        self._beam = None
        self._t_anim = 0.0
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._place_over_desktop()

    def _place_over_desktop(self) -> None:
        geo = QGuiApplication.primaryScreen().virtualGeometry()
        self._origin_offset = geo.topLeft()
        self.setGeometry(geo)

    def set_beam(self, beam: dict | None, unit: float, dt: float) -> None:
        self._unit = unit
        self._t_anim += dt
        if beam is None:
            if self.isVisible():
                self.hide()
            self._beam = None
            return
        self._beam = beam
        if not self.isVisible():
            self._place_over_desktop()
            self.show()
            self.raise_()
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._beam:
            return
        u = self._unit
        ox, oy = self._beam["origin"]
        tx, ty = self._beam["target"]
        off = self._origin_offset
        ox -= off.x(); oy -= off.y()
        tx -= off.x(); ty -= off.y()

        dx, dy = tx - ox, ty - oy
        full_len = math.hypot(dx, dy)
        if full_len < 1:
            return
        angle = math.degrees(math.atan2(dy, dx))
        t = self._beam["t"]
        grow = min(1.0, t / 0.18)
        length = full_len * grow

        thickness = 0.40 * u * (0.85 + 0.15 * math.sin(self._t_anim * 22))

        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.translate(ox, oy)
        p.save()
        p.rotate(angle)

        seg = self.assets.effect("beam_segment", int(self._t_anim * 20))
        if not seg.isNull():
            seg_w = max(2, thickness)
            scale = seg_w / seg.width()
            drawn = 0.0
            i = 0
            scroll = (self._t_anim * 3.0) % 1.0
            start = -scroll * seg_w
            x = start
            while x < length:
                frame = self.assets.effect("beam_segment", (i + int(self._t_anim * 18)))
                p.drawPixmap(
                    QPointF(x, -seg_w / 2),
                    frame.scaled(int(seg_w), int(seg_w), Qt.IgnoreAspectRatio, Qt.FastTransformation),
                )
                x += seg_w * 0.85
                i += 1

        # Muzzle flare at the hands.
        muz = self.assets.effect("beam_muzzle")
        if not muz.isNull():
            ms = 0.85 * u
            p.drawPixmap(
                QPointF(-ms / 2, -ms / 2),
                muz.scaled(int(ms), int(ms), Qt.IgnoreAspectRatio, Qt.FastTransformation),
            )
        p.restore()

        # Head at the tip and impact at the cursor, drawn upright (no rotation).
        tip_x = ox + math.cos(math.radians(angle)) * length
        tip_y = oy + math.sin(math.radians(angle)) * length
        head = self.assets.effect("beam_head", int(self._t_anim * 16))
        if not head.isNull():
            hs = 1.0 * u
            p.drawPixmap(
                QPointF(tip_x - hs / 2, tip_y - hs / 2),
                head.scaled(int(hs), int(hs), Qt.IgnoreAspectRatio, Qt.FastTransformation),
            )
        if grow >= 0.999:
            burst = self.assets.effect("impact", int(self._t_anim * 14))
            if not burst.isNull():
                bs = 1.2 * u * (0.8 + 0.2 * math.sin(self._t_anim * 18))
                p.drawPixmap(
                    QPointF(tx - bs / 2, ty - bs / 2),
                    burst.scaled(int(bs), int(bs), Qt.IgnoreAspectRatio, Qt.FastTransformation),
                )
        p.end()
