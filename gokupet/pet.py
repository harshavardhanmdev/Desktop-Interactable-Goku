"""The Goku window: rendering, input, and the per frame update loop."""

from __future__ import annotations

import time
from collections import deque

from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

from .brain import Brain, World, DRAG, THROWN
from .beam import BeamOverlay
from .bubbles import SpeechBubble

TICK_MS = 33
FOOT = 6           # pixels of canvas kept below the feet
TOP_PAD = 8        # headroom for Zzz and hair

AURA_COLORS = {"ssj": (255, 214, 64), "ui": (170, 224, 255)}


class PetWidget(QWidget):
    def __init__(self, assets, config, provider, menu_factory):
        super().__init__(None)
        self.assets = assets
        self.config = config
        self.provider = provider
        self.menu_factory = menu_factory

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        self.brain = Brain(assets, config)
        self.beam = BeamOverlay(assets)
        self.bubble = SpeechBubble()

        self._render = None
        self._particles: list[dict] = []
        self._drag = False
        self._pressed = False
        self._press_pos = None
        self._grab_off = (0, 0)
        self._samples: deque = deque(maxlen=6)
        self._clicks: deque = deque(maxlen=5)

        self._platforms: list = []
        self._last_platform_poll = 0.0
        self._last_bubble = 0.0
        self._last_t = time.monotonic()
        self._debug = False

        self._resize_canvas()
        self._init_position()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(TICK_MS)

    # setup -----------------------------------------------------------------

    def _resize_canvas(self) -> None:
        mw = self.assets.max_frame_width()
        mh = self.assets.max_frame_height()
        self.canvas_w = mw + 60
        self.canvas_h = mh + 50
        self.resize(self.canvas_w, self.canvas_h)
        base = self.assets.animations["idle"]
        self.unit = max(40.0, base.base(0).height() * self.assets.render_scale * base.native)

    def _init_position(self) -> None:
        scr = QGuiApplication.primaryScreen().availableGeometry()
        self.brain.start_at(scr.center().x(), scr.bottom())
        self.brain.last_interaction = time.monotonic()

    def rescale(self) -> None:
        self.assets.set_scale(self.config.scale)
        self._resize_canvas()

    # world snapshot --------------------------------------------------------

    def _current_screen_rect(self):
        pt = QCursor.pos()
        gx, gy = int(self.brain.x), int(self.brain.y)
        screen = QGuiApplication.screenAt(QPointF(gx, gy).toPoint()) or QGuiApplication.primaryScreen()
        r = screen.availableGeometry()
        return (r.left(), r.top(), r.right(), r.bottom())

    def _poll_platforms(self, now: float) -> None:
        if not self.config.window_platforms:
            self._platforms = []
            return
        if now - self._last_platform_poll >= 0.25:
            self._last_platform_poll = now
            try:
                self._platforms = self.provider.platforms()
            except Exception:
                self._platforms = []

    # main loop -------------------------------------------------------------

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(0.05, now - self._last_t)
        self._last_t = now

        cur = QCursor.pos()
        cursor = (cur.x(), cur.y())
        self._poll_platforms(now)

        world = World(
            screen=self._current_screen_rect(),
            cursor=cursor,
            platforms=self._platforms,
            now=now,
            unit=self.unit,
        )

        if self._drag:
            self._update_drag(cursor, now)
            self.brain.update(world, dt)
        elif self.config.paused:
            self.brain.anim.update(dt)
            self._render = self.brain._render()
        else:
            self._render = self.brain.update(world, dt)

        self._consume_events(now)
        self._update_particles(dt)
        self.beam.set_beam(self.brain.beam, self.unit, dt)
        self._maybe_bubble(now)
        self._place_window()
        self.update()

    def _consume_events(self, now: float) -> None:
        for ev in self.brain.events:
            if ev[0] == "dust":
                self._particles.append({"key": "dust", "t": 0.0, "life": 0.42})
            elif ev[0] == "flash":
                self._particles.append({"key": "flash", "t": 0.0, "life": 0.3})
            # "aura" events need no particle; the aura follows brain.form.
        self.brain.events.clear()

    def _update_particles(self, dt: float) -> None:
        for pt in self._particles:
            pt["t"] += dt
        self._particles = [pt for pt in self._particles if pt["t"] < pt["life"]]

    def _maybe_bubble(self, now: float) -> None:
        if not self.config.speech_bubbles:
            return
        from .brain import IDLE, WALK, SHADOWBOX

        if self.brain.state in (IDLE, WALK, SHADOWBOX) and now - self._last_bubble > 22:
            import random

            if random.random() < 0.02:
                self._last_bubble = now
                hx = int(self.brain.x)
                hy = int(self.brain.y - self.unit * 1.05)
                self.bubble.say(hx, hy)

    def _place_window(self) -> None:
        flip = bool(self._render and self._render.flip_v)
        x = int(self.brain.x - self.canvas_w / 2)
        if flip:
            y = int(self.brain.y - TOP_PAD)
        else:
            y = int(self.brain.y - (self.canvas_h - FOOT))
        self.move(x, y)

    # rendering -------------------------------------------------------------

    def paintEvent(self, _event) -> None:
        if self._render is None:
            return
        import math

        p = QPainter(self)
        r = self._render
        pix = self.assets.frame(r.anim, r.frame, r.mirror, r.flip_v, r.form)
        sx = (self.canvas_w - pix.width()) // 2
        if r.flip_v:
            sy = TOP_PAD
        else:
            sy = self.canvas_h - FOOT - pix.height()

        # Climbing rope, drawn behind Goku from the top of the canvas to his grip.
        if self.brain.state == "climb_s":
            self._paint_rope(p, sx, sy, pix)

        # Transformation aura, a pulsing coloured glow behind the sprite.
        if r.form != "base":
            color = AURA_COLORS.get(r.form, (255, 255, 255))
            sil = self.assets.silhouette(r.anim, r.frame, r.mirror, r.flip_v, r.form, color)
            pulse = 0.08 + 0.04 * math.sin(self._last_t * 9)
            for grow, alpha in ((1.30 + pulse, 0.16), (1.12 + pulse, 0.30)):
                aw, ah = int(pix.width() * grow), int(pix.height() * grow)
                ax = sx - (aw - pix.width()) // 2
                ay = sy - (ah - pix.height()) // 2
                p.setOpacity(alpha)
                p.drawPixmap(ax, ay, sil.scaled(aw, ah, Qt.IgnoreAspectRatio, Qt.FastTransformation))
            p.setOpacity(1.0)

        p.drawPixmap(sx, sy, pix)

        if self.brain.zzz:
            z = self.assets.effect("zzz")
            if not z.isNull():
                p.drawPixmap(int(self.canvas_w / 2 + pix.width() * 0.2), sy - 4, z)

        for pt in self._particles:
            if pt["key"] == "dust":
                frame = min(2, int(pt["t"] / pt["life"] * 3))
                d = self.assets.effect("dust", frame)
                if not d.isNull():
                    dw = int(self.unit * 0.9)
                    dh = int(dw * d.height() / d.width())
                    p.drawPixmap(
                        (self.canvas_w - dw) // 2,
                        self.canvas_h - FOOT - dh,
                        d.scaled(dw, dh, Qt.IgnoreAspectRatio, Qt.FastTransformation),
                    )
            elif pt["key"] == "flash":
                a = int(180 * (1 - pt["t"] / pt["life"]))
                p.fillRect(self.rect(), QColor(255, 255, 255, a))

        if self._debug:
            p.setPen(QColor(0, 200, 0))
            p.drawText(4, 14, f"{self.brain.state} f{self._render.frame}")
        p.end()

    def _paint_rope(self, p, sx, sy, pix) -> None:
        rope = self.assets.effect("rope")
        if rope.isNull():
            return
        rw = max(6, int(self.unit * 0.16))
        rh = int(rw * rope.height() / rope.width())
        scaled = rope.scaled(rw, rh, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        rx = (self.canvas_w - rw) // 2
        grip = sy + int(pix.height() * 0.45)
        # Scroll the rope so it looks like he is pulling himself up.
        offset = int(self._last_t * self.unit * 1.15) % rh
        y = grip - rh + offset
        while y > -rh:
            p.drawPixmap(rx, y, scaled)
            y -= rh

    # input -----------------------------------------------------------------

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.RightButton:
            self._show_menu(e.globalPosition().toPoint())
            return
        if e.button() == Qt.LeftButton:
            self._pressed = True
            self._press_pos = e.globalPosition().toPoint()
            self._samples.clear()
            self.brain.touch(time.monotonic())

    def mouseMoveEvent(self, e) -> None:
        if not self._pressed:
            return
        gp = e.globalPosition().toPoint()
        if not self._drag:
            if (gp - self._press_pos).manhattanLength() > 6:
                self._start_drag(gp)
        if self._drag:
            self._samples.append((time.monotonic(), gp.x(), gp.y()))

    def mouseReleaseEvent(self, e) -> None:
        if e.button() != Qt.LeftButton:
            return
        now = time.monotonic()
        if self._drag:
            self._finish_drag(now)
        else:
            self._register_click(now)
        self._pressed = False

    def _start_drag(self, gp) -> None:
        self._drag = True
        self._grab_off = (self.brain.x - gp.x(), self.brain.y - gp.y())
        self.brain.begin_drag()

    def _update_drag(self, cursor, now: float) -> None:
        self.brain.x = cursor[0] + self._grab_off[0]
        self.brain.y = cursor[1] + self._grab_off[1]
        self.brain.touch(now)

    def _finish_drag(self, now: float) -> None:
        vx = vy = 0.0
        if len(self._samples) >= 2:
            t0, x0, y0 = self._samples[0]
            t1, x1, y1 = self._samples[-1]
            span = max(1e-3, t1 - t0)
            vx = (x1 - x0) / span
            vy = (y1 - y0) / span
        cap = 6.0 * self.unit
        vx = max(-cap, min(cap, vx))
        vy = max(-cap, min(cap, vy))
        self._drag = False
        self.brain.end_drag(vx, vy)

    def _register_click(self, now: float) -> None:
        self._clicks.append(now)
        recent = [t for t in self._clicks if now - t <= 1.2]
        if len(recent) >= 3:
            self._clicks.clear()
            self.brain.ultra()
        else:
            self.brain.poke()

    # menu ------------------------------------------------------------------

    def _show_menu(self, global_pos) -> None:
        menu = self.menu_factory()
        menu.exec(global_pos)

    def kamehameha_now(self) -> None:
        self.brain.fire_kamehameha()

    def jump_now(self) -> None:
        self.brain.do_jump()

    def move_to_next_monitor(self) -> None:
        screens = QGuiApplication.screens()
        if len(screens) < 2:
            return
        cur = QGuiApplication.screenAt(QPointF(self.brain.x, self.brain.y).toPoint())
        idx = screens.index(cur) if cur in screens else 0
        target = screens[(idx + 1) % len(screens)].availableGeometry()
        # Teleport with a flash so he never glides diagonally across the gap.
        from .brain import IDLE

        self.brain.x = target.center().x()
        self.brain.y = target.bottom()
        self.brain.on_wid = None
        self.brain.events.append(("flash",))
        self.brain._enter(IDLE)

    def set_debug(self, on: bool) -> None:
        self._debug = on

    def shutdown(self) -> None:
        self._timer.stop()
        self.beam.hide()
        self.bubble.hide()
        try:
            self.provider.close()
        except Exception:
            pass
