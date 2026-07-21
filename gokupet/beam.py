"""A click through overlay that draws the Kamehameha beam.

The pet feeds it an origin (Goku's hand), a target (the cursor at the moment of
firing) and a phase t in 0..1. The overlay sizes itself to just the beam's
bounding box (not the whole desktop, which could interfere with the cursor),
rotates a tiled beam body from the hand toward the target, caps it with a bright
head, flares a small muzzle at the hand, and bursts an impact where it lands.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRect, Qt
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget


class BeamOverlay(QWidget):
    def __init__(self, assets):
        super().__init__(None)
        self.assets = assets
        self._beam = None
        self._t_anim = 0.0
        self._off = (0, 0)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

    def set_beam(self, beam: dict | None, unit: float, dt: float) -> None:
        self._unit = unit
        self._t_anim += dt
        if beam is None:
            if self.isVisible():
                self.hide()
            self._beam = None
            return
        self._beam = beam
        ox, oy = beam["origin"]
        tx, ty = beam["target"]
        pad = int(1.7 * unit)
        left = int(min(ox, tx)) - pad
        top = int(min(oy, ty)) - pad
        right = int(max(ox, tx)) + pad
        bottom = int(max(oy, ty)) + pad
        virt = QGuiApplication.primaryScreen().virtualGeometry()
        rect = QRect(left, top, right - left, bottom - top).intersected(
            virt.adjusted(-pad, -pad, pad, pad)
        )
        self._off = (rect.left(), rect.top())
        self.setGeometry(rect)
        if not self.isVisible():
            self.show()
            self.raise_()
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._beam:
            return
        u = self._unit
        ox, oy = self._beam["origin"]
        tx, ty = self._beam["target"]
        oxl, oyl = ox - self._off[0], oy - self._off[1]
        txl, tyl = tx - self._off[0], ty - self._off[1]

        dx, dy = txl - oxl, tyl - oyl
        full_len = math.hypot(dx, dy)
        if full_len < 1:
            return
        angle = math.degrees(math.atan2(dy, dx))
        t = self._beam["t"]
        grow = min(1.0, t / 0.18)
        length = full_len * grow
        thickness = max(4.0, 0.34 * u * (0.85 + 0.15 * math.sin(self._t_anim * 22)))

        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)

        # Beam body and muzzle, drawn in a rotated frame anchored at the hand.
        p.save()
        p.translate(oxl, oyl)
        p.rotate(angle)
        seg_w = thickness
        scroll = (self._t_anim * 3.0) % 1.0
        x = -scroll * seg_w
        i = 0
        while x < length:
            frame = self.assets.effect("beam_segment", (i + int(self._t_anim * 18)))
            if not frame.isNull():
                p.drawPixmap(
                    QPointF(x, -seg_w / 2),
                    frame.scaled(int(seg_w), int(seg_w), Qt.IgnoreAspectRatio, Qt.FastTransformation),
                )
            x += seg_w * 0.85
            i += 1
        muz = self.assets.effect("beam_muzzle")
        if not muz.isNull():
            ms = 0.5 * u
            p.drawPixmap(
                QPointF(-ms / 2, -ms / 2),
                muz.scaled(int(ms), int(ms), Qt.IgnoreAspectRatio, Qt.FastTransformation),
            )
        p.restore()

        # Head at the tip and impact at the target, in plain (unrotated) coords.
        tip_x = oxl + math.cos(math.radians(angle)) * length
        tip_y = oyl + math.sin(math.radians(angle)) * length
        head = self.assets.effect("beam_head", int(self._t_anim * 16))
        if not head.isNull():
            hs = 0.85 * u
            p.drawPixmap(
                QPointF(tip_x - hs / 2, tip_y - hs / 2),
                head.scaled(int(hs), int(hs), Qt.IgnoreAspectRatio, Qt.FastTransformation),
            )
        if grow >= 0.999:
            burst = self.assets.effect("impact", int(self._t_anim * 14))
            if not burst.isNull():
                bs = 1.25 * u * (0.85 + 0.15 * math.sin(self._t_anim * 18))
                p.drawPixmap(
                    QPointF(txl - bs / 2, tyl - bs / 2),
                    burst.scaled(int(bs), int(bs), Qt.IgnoreAspectRatio, Qt.FastTransformation),
                )
        p.end()
