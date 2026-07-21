"""Headless checks for the brain state machine and physics.

These run without Qt or a display by feeding the brain a stub asset set and
stepping it with synthetic World snapshots.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gokupet.animation import Animator
from gokupet.brain import (
    Brain, World, IDLE, WALK, JUMP, FALL, LAND, DRAG, THROWN, KAMEHAMEHA, NAP, POKE,
)


class StubAnim:
    def __init__(self, count=3, fps=8, loop=True, native=1.0):
        self.count = count
        self.fps = fps
        self.loop = loop
        self.native = native

    def base(self, i):  # not used headless
        return None


class StubAssets:
    def __init__(self):
        names = [
            "idle", "walk", "fly", "jump", "crouch", "rise", "fall", "land",
            "dangle", "climb", "shadowbox", "celebrate", "kamehameha", "stance", "ui_punch",
        ]
        self.animations = {n: StubAnim() for n in names}


class StubConfig:
    idle_minutes = 240.0
    follow_mouse = False


def make_brain():
    b = Brain(StubAssets(), StubConfig())
    b.anim = Animator(StubAssets())
    b.start_at(500, 1000)
    return b


def world(now, cursor=(50, 50), platforms=None):
    return World(screen=(0, 0, 1920, 1000), cursor=cursor, platforms=platforms or [], now=now, unit=120.0)


def step(b, secs, start=0.0, cursor=(50, 50), platforms=None, dt=1 / 30):
    t = start
    end = start + secs
    while t < end:
        t += dt
        b.update(world(t, cursor=cursor, platforms=platforms), dt)
    return t


def test_starts_idle():
    b = make_brain()
    b.update(world(0.1), 1 / 30)
    assert b.state in (IDLE, WALK, JUMP, KAMEHAMEHA), b.state


def test_jump_lands_on_floor():
    b = make_brain()
    b.last_interaction = 1e9  # keep the idle Kamehameha from firing
    b.do_jump()
    assert b.state == JUMP
    # He should rise above the floor and then come back down to it.
    rose = False
    landed = False
    t = 1.0
    dt = 1 / 30
    while t < 4.0:
        t += dt
        b.update(world(t, cursor=(1900, 20)), dt)
        if b.y < 999:
            rose = True
        if rose and b.y >= 999:
            landed = True
            break
    assert rose, "never left the floor"
    assert landed, "never returned to the floor"


def test_drag_and_throw():
    b = make_brain()
    b.begin_drag()
    assert b.state == DRAG
    b.x, b.y = 800, 300
    b.end_drag(200, -100)
    assert b.state == THROWN
    step(b, 5.0, start=1.0)
    assert b.y <= 1000
    assert b.state in (LAND, IDLE, WALK), b.state


def test_poke():
    b = make_brain()
    b.last_interaction = 1e9
    b.poke()
    assert b.state == POKE
    step(b, 1.0, start=1.0)
    assert b.state in (IDLE, WALK)


def test_idle_kamehameha_fires():
    b = make_brain()
    b.config = StubConfig()
    b.config.idle_minutes = 0.01  # about 0.6 seconds
    b.last_interaction = 0.0
    # cursor far away so it is not treated as interaction
    step(b, 2.0, start=0.0, cursor=(1900, 20))
    fired = b.state == KAMEHAMEHA or b._kame_target is not None or b.last_interaction > 0.5
    assert fired, (b.state, b.last_interaction)


def test_rides_moving_platform():
    from gokupet.platforms.base import Platform
    b = make_brain()
    b.last_interaction = 1e9
    b.x, b.y = 500, 400
    plat = [Platform(wid=1, left=300, right=700, top=400)]
    b._enter(IDLE)
    b.update(world(0.1, cursor=(1900, 20), platforms=plat), 1 / 30)
    assert b.on_wid == 1, b.on_wid
    plat2 = [Platform(wid=1, left=300, right=700, top=350)]
    b.update(world(0.2, cursor=(1900, 20), platforms=plat2), 1 / 30)
    assert b.y == 350, b.y  # rode the window up


def run_all():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        fn()
        passed += 1
        print(f"ok  {fn.__name__}")
    print(f"\n{passed}/{len(fns)} passed")


if __name__ == "__main__":
    run_all()
