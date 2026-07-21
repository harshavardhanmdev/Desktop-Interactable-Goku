"""A small click through speech bubble that floats above Goku."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

LINES = [
    "Kamehameha!",
    "Let's train!",
    "I'm getting stronger!",
    "Wanna spar?",
    "Feeling great today.",
    "Time for a nap...",
    "Watch this!",
    "Ha!",
    "Need a senzu bean.",
    "Is that all you got?",
    "Power up!",
]


class SpeechBubble(QWidget):
    def __init__(self):
        super().__init__(None)
        self._text = ""
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._font = QFont("Segoe UI", 10, QFont.DemiBold)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def say(self, anchor_x: int, anchor_y: int, text: str | None = None, ms: int = 2600) -> None:
        self._text = text or random.choice(LINES)
        fm = self.fontMetrics()
        self.setFont(self._font)
        tw = self.fontMetrics().horizontalAdvance(self._text)
        w = max(60, tw + 24)
        h = 44
        self.resize(w, h)
        self.move(int(anchor_x - w / 2), int(anchor_y - h))
        self.show()
        self.raise_()
        self._timer.start(ms)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        body = QRectF(2, 2, w - 4, h - 16)
        path = QPainterPath()
        path.addRoundedRect(body, 10, 10)
        tail = QPainterPath()
        cx = w / 2
        tail.moveTo(cx - 8, h - 14)
        tail.lineTo(cx, h - 2)
        tail.lineTo(cx + 8, h - 14)
        path.addPath(tail)
        p.setPen(QPen(QColor(30, 40, 80), 2))
        p.setBrush(QColor(250, 252, 255, 235))
        p.drawPath(path.simplified())
        p.setPen(QColor(20, 28, 60))
        p.setFont(self._font)
        p.drawText(body, Qt.AlignCenter, self._text)
        p.end()
