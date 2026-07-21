"""Goku's behaviour: a state machine plus a weighted free time scheduler.

The brain owns the kinematic state (feet position, velocity, facing) and picks
what animation to show. It knows nothing about Qt. Each tick it is handed a
World snapshot (screen work area, cursor, window platforms, time) and it mutates
itself, emitting lightweight events (dust, flash) and effect descriptors (beam,
orb, zzz) that the widget layer renders.

Distances and speeds are expressed as multiples of `unit`, the on screen
character height, so behaviour looks the same at every zoom level.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .animation import Animator


# States
IDLE = "idle_s"
WALK = "walk_s"
JUMP = "jump_s"
FALL = "fall_s"
LAND = "land_s"
FLY = "fly_s"
CLIMB = "climb_s"
CEILING = "ceiling_s"
DRAG = "drag_s"
THROWN = "thrown_s"
SHADOWBOX = "shadowbox_s"
NAP = "nap_s"
POKE = "poke_s"
ULTRA = "ultra_s"
KAMEHAMEHA = "kame_s"


@dataclass
class World:
    screen: tuple = (0, 0, 1920, 1080)   # left, top, right, bottom of the work area
    cursor: tuple | None = None
    platforms: list = field(default_factory=list)
    now: float = 0.0
    unit: float = 120.0


@dataclass
class Render:
    anim: str = "idle"
    frame: int = 0
    mirror: bool = False
    flip_v: bool = False


class Brain:
    def __init__(self, assets, config):
        self.assets = assets
        self.config = config
        self.anim = Animator(assets)
        self.state = IDLE
        self.state_time = 0.0

        self.x = 0.0          # feet, global pixels
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = -1      # -1 shows the base art, 1 shows it mirrored

        self.ground_y = 0.0
        self.on_wid = None    # window id currently ridden, or None for the floor
        self.wall = 0         # -1 left wall, 1 right wall, while climbing

        self.last_interaction = 0.0
        self._next_behavior = 2.5
        self._nap_cooldown = 0.0
        self._fly_cooldown = 0.0

        # effect descriptors consumed by the widget
        self.beam = None
        self.orb = None
        self.zzz = False
        self.flash = 0.0
        self.events: list = []

        self._target_x = 0.0
        self._target = (0.0, 0.0)
        self._kame_target = None
        self._climb_to = 0.0
        self._prev_cursor = None
        self._started = False
        self._unit = 120.0
        self._sb_until = 2.6
        self._ceiling_dir = 1

    # helpers ---------------------------------------------------------------

    def _floor(self, world: World) -> float:
        return float(world.screen[3])

    def _surface_under(self, world: World, x: float):
        """Highest platform top at column x that sits above the floor, else floor."""
        floor = self._floor(world)
        best_top = floor
        best_wid = None
        for p in world.platforms:
            if p.covers(x, margin=2) and world.screen[1] + 4 <= p.top < best_top - 1:
                best_top = float(p.top)
                best_wid = p.wid
        return best_top, best_wid

    def _find_platform(self, world: World, wid):
        for p in world.platforms:
            if p.wid == wid:
                return p
        return None

    def touch(self, now: float) -> None:
        """Record any user interaction so the idle Kamehameha timer resets."""
        self.last_interaction = now
        if self.state == NAP:
            self._enter(IDLE)

    # state entry -----------------------------------------------------------

    def _enter(self, state: str, restart_anim: bool = True) -> None:
        self.state = state
        self.state_time = 0.0
        self.beam = None
        self.orb = None
        self.zzz = False
        if state == IDLE:
            self.anim.play("idle")
        elif state == WALK:
            self.anim.play("walk")
        elif state == FLY:
            self.anim.play("fly")
        elif state == SHADOWBOX:
            self.anim.play("shadowbox")
        elif state == CLIMB:
            self.anim.play("climb")
        elif state == CEILING:
            self.anim.play("idle")
        elif state == NAP:
            self.anim.play("idle")
        elif state == POKE:
            self.anim.play("stance")
        elif state == ULTRA:
            self.anim.play("ui_punch")
        elif state == DRAG:
            self.anim.play("dangle")
        elif state == KAMEHAMEHA:
            self.anim.play("kamehameha", restart=True)

    # public triggers -------------------------------------------------------

    def start_at(self, x: float, y: float) -> None:
        self.x, self.y = x, y
        self.ground_y = y
        self._started = True

    def begin_drag(self) -> None:
        self._enter(DRAG)

    def end_drag(self, vx: float, vy: float) -> None:
        self.vx, self.vy = vx, vy
        self._enter(THROWN)

    def poke(self) -> None:
        if self.state in (IDLE, WALK, SHADOWBOX, NAP):
            self._enter(POKE)

    def ultra(self) -> None:
        self._enter(ULTRA)
        self.events.append(("flash",))

    def do_jump(self) -> None:
        if self.state in (IDLE, WALK):
            self._begin_jump()

    def fire_kamehameha(self) -> None:
        if self.state not in (DRAG, THROWN, ULTRA):
            self._enter(KAMEHAMEHA)

    def _begin_jump(self, unit: float = None) -> None:
        self.vy = -2.35 * (unit or self._unit)
        self.vx = 0.0
        self.on_wid = None
        self._enter(JUMP, restart_anim=True)

    # main tick -------------------------------------------------------------

    def update(self, world: World, dt: float) -> Render:
        self._unit = world.unit
        self.state_time += dt
        self.flash = max(0.0, self.flash - dt * 2.2)
        self.anim.update(dt)

        handler = getattr(self, "_st_" + self.state.replace("_s", ""), None)
        if handler:
            handler(world, dt)

        # Idle Kamehameha check: only when calmly grounded.
        if self.state in (IDLE, WALK, SHADOWBOX):
            idle_secs = self.config.idle_minutes * 60.0
            if idle_secs > 0 and world.cursor and (world.now - self.last_interaction) >= idle_secs:
                self.fire_kamehameha()

        return self._render()

    # per state handlers ----------------------------------------------------

    def _watch_cursor(self, world: World) -> None:
        if world.cursor is None:
            return
        cx = world.cursor[0]
        if abs(cx - self.x) > 6:
            self.facing = 1 if cx > self.x else -1

    def _st_idle(self, world: World, dt: float) -> None:
        u = world.unit
        self._settle_on_ground(world, dt)
        if world.cursor and self._near_cursor(world, 2.4 * u):
            self._watch_cursor(world)
            self.touch(world.now)
        if self.config.follow_mouse and world.cursor:
            self._target_x = world.cursor[0]
            if abs(self._target_x - self.x) > 0.4 * u:
                self._enter(WALK)
            return
        if self.state_time >= self._next_behavior:
            self._pick_behavior(world)

    def _st_walk(self, world: World, dt: float) -> None:
        u = world.unit
        if self.config.follow_mouse and world.cursor:
            self._target_x = world.cursor[0]
        speed = 0.95 * u
        dx = self._target_x - self.x
        if abs(dx) < max(2.0, speed * dt):
            self.x = self._target_x
            self._enter(IDLE)
            self._schedule()
            return
        self.facing = 1 if dx > 0 else -1
        self.x += self.facing * speed * dt
        self._clamp_walls(world)
        # Follow the surface; step off an edge becomes a fall.
        top, wid = self._surface_under(world, self.x)
        if self.on_wid is not None and wid != self.on_wid:
            self.on_wid = wid
            self.ground_y = top
            if top > self.y + 2:
                self._enter(FALL)
                return
        self.y = self.ground_y
        if world.cursor and self._near_cursor(world, 2.0 * u):
            self.touch(world.now)

    def _st_jump(self, world: World, dt: float) -> None:
        self._ballistic(world, dt, air_anim="jump")

    def _st_fall(self, world: World, dt: float) -> None:
        self._ballistic(world, dt, air_anim="fall")

    def _st_thrown(self, world: World, dt: float) -> None:
        self._ballistic(world, dt, air_anim="fall", bounce=True)

    def _st_land(self, world: World, dt: float) -> None:
        if self.state_time > 0.28:
            if random.random() < 0.25:
                self._enter(SHADOWBOX)
                self._sb_until = 1.6
            else:
                self._enter(IDLE)
                self._schedule()

    def _st_fly(self, world: World, dt: float) -> None:
        u = world.unit
        tx, ty = self._target
        dx, dy = tx - self.x, ty - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        speed = 2.6 * u
        if dist < max(4.0, speed * dt):
            self.x, self.y = tx, ty
            top, wid = self._surface_under(world, self.x)
            self.ground_y, self.on_wid = top, wid
            self._enter(FALL)
            return
        self.facing = 1 if dx > 0 else -1
        self.x += dx / dist * speed * dt
        self.y += dy / dist * speed * dt

    def _st_climb(self, world: World, dt: float) -> None:
        u = world.unit
        self.x = world.screen[0] + 0.35 * u if self.wall < 0 else world.screen[2] - 0.35 * u
        self.facing = 1 if self.wall < 0 else -1
        self.y -= 1.1 * u * dt
        if self.y <= self._climb_to:
            self.y = self._climb_to
            self._enter(CEILING)
            self._ceiling_dir = 1 if self.wall < 0 else -1

    def _st_ceiling(self, world: World, dt: float) -> None:
        u = world.unit
        self.x += self._ceiling_dir * 0.7 * u * dt
        self.facing = self._ceiling_dir
        left, _, right, _ = world.screen
        if self.state_time > 3.5 or self.x <= left + 0.4 * u or self.x >= right - 0.4 * u:
            self.on_wid = None
            self._enter(FALL)

    def _st_drag(self, world: World, dt: float) -> None:
        self.zzz = False  # stay awake while held

    def _st_shadowbox(self, world: World, dt: float) -> None:
        self._settle_on_ground(world, dt)
        limit = getattr(self, "_sb_until", 2.6)
        if self.state_time > limit:
            self._enter(IDLE)
            self._schedule()

    def _st_nap(self, world: World, dt: float) -> None:
        self._settle_on_ground(world, dt)
        self.zzz = True
        if self.state_time > 8.0:
            self._enter(IDLE)
            self._schedule()

    def _st_poke(self, world: World, dt: float) -> None:
        if self.state_time > 0.6:
            self._enter(IDLE)
            self._schedule()

    def _st_ultra(self, world: World, dt: float) -> None:
        if self.state_time < 0.5 and random.random() < 0.3:
            self.flash = 1.0
        if self.state_time > 1.1:
            self._enter(IDLE)
            self._schedule()

    def _st_kame(self, world: World, dt: float) -> None:
        u = world.unit
        # Face the cursor during the wind up.
        if world.cursor and self.state_time < 2.2:
            self.facing = 1 if world.cursor[0] > self.x else -1
        hand = self._hand_point(u)
        charge_end = 2.2
        fire_end = 3.9
        if self.state_time < charge_end:
            grow = min(1.0, self.state_time / charge_end)
            self.orb = (hand[0], hand[1], grow)
            if self.state_time > 0.5:
                self.x += random.uniform(-1, 1) * 0.6  # tiny charge shake
        elif self.state_time < fire_end:
            if self._kame_target is None:
                self._kame_target = world.cursor or (hand[0] + self.facing * 6 * u, hand[1])
                self.events.append(("flash",))
            self.orb = None
            t = (self.state_time - charge_end) / (fire_end - charge_end)
            self.beam = {"origin": hand, "target": self._kame_target, "t": t}
            self.x -= self.facing * 0.4  # recoil drift
        else:
            self.beam = None
            self._kame_target = None
            self.last_interaction = world.now
            self._enter(IDLE)
            self._schedule()

    # physics helpers -------------------------------------------------------

    def _ballistic(self, world: World, dt: float, air_anim: str, bounce: bool = False) -> None:
        u = world.unit
        g = 4.2 * u
        self.vy += g * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self._clamp_walls(world, bounce=bounce)
        top, wid = self._surface_under(world, self.x)
        if self.vy >= 0 and self.y >= top:
            self.y = top
            self.ground_y, self.on_wid = top, wid
            if bounce and abs(self.vy) > 1.4 * u:
                self.vy = -self.vy * 0.42
                self.vx *= 0.5
                self.events.append(("dust", self.x, self.y))
                return
            self.vx = self.vy = 0.0
            self.events.append(("dust", self.x, self.y))
            self._enter(LAND)

    def _clamp_walls(self, world: World, bounce: bool = False) -> None:
        left, _, right, _ = world.screen
        if self.x < left:
            self.x = left
            if bounce:
                self.vx = abs(self.vx) * 0.5
        elif self.x > right:
            self.x = right
            if bounce:
                self.vx = -abs(self.vx) * 0.5

    def _settle_on_ground(self, world: World, dt: float) -> None:
        top, wid = self._surface_under(world, self.x)
        # Ride a moving window: if the surface we stand on shifted, move with it.
        if self.on_wid is not None:
            p = self._find_platform(world, self.on_wid)
            if p is None:
                self.on_wid = None
                self._enter(FALL)
                return
            self.ground_y = float(p.top)
            if not p.covers(self.x, margin=2):
                self.on_wid = None
                self._enter(FALL)
                return
            self.y = self.ground_y
            return
        self.ground_y = top
        self.on_wid = wid
        if self.y < top - 2:
            self._enter(FALL)
        else:
            self.y = top

    def _hand_point(self, unit: float) -> tuple:
        return (self.x + self.facing * 0.16 * unit, self.y - 0.56 * unit)

    def _near_cursor(self, world: World, radius: float) -> bool:
        if world.cursor is None:
            return False
        cx, cy = world.cursor
        return (cx - self.x) ** 2 + (cy - (self.y - 0.5 * world.unit)) ** 2 <= radius * radius

    # scheduler -------------------------------------------------------------

    def _schedule(self) -> None:
        self._next_behavior = random.uniform(2.0, 5.5)

    def _pick_behavior(self, world: World) -> None:
        u = world.unit
        self._nap_cooldown = max(0.0, self._nap_cooldown - self.state_time)
        self._fly_cooldown = max(0.0, self._fly_cooldown - self.state_time)
        left, top, right, bottom = world.screen

        choices = [("walk", 5), ("jump", 3), ("shadowbox", 2), ("celebrate", 1)]
        if self._fly_cooldown <= 0:
            choices.append(("fly", 2))
            choices.append(("climb", 2))
        if self._nap_cooldown <= 0:
            choices.append(("nap", 1))
        total = sum(w for _, w in choices)
        r = random.uniform(0, total)
        pick = choices[-1][0]
        acc = 0
        for name, w in choices:
            acc += w
            if r <= acc:
                pick = name
                break

        if pick == "walk":
            self._target_x = random.uniform(left + 0.5 * u, right - 0.5 * u)
            self._enter(WALK)
        elif pick == "jump":
            self._begin_jump(u)
        elif pick == "shadowbox":
            self._sb_until = random.uniform(1.8, 3.4)
            self._enter(SHADOWBOX)
        elif pick == "celebrate":
            self._sb_until = 1.4
            self._enter(SHADOWBOX)
            self.anim.play("celebrate")
        elif pick == "fly":
            self._fly_cooldown = 14.0
            self._target = (
                random.uniform(left + 0.5 * u, right - 0.5 * u),
                random.uniform(top + 0.5 * u, bottom - 2.0 * u),
            )
            self._enter(FLY)
        elif pick == "climb":
            self._fly_cooldown = 12.0
            self.wall = random.choice((-1, 1))
            self._climb_to = top + 0.6 * u
            self._enter(CLIMB)
        elif pick == "nap":
            self._nap_cooldown = 40.0
            self._enter(NAP)

    # render ----------------------------------------------------------------

    def _render(self) -> Render:
        r = Render()
        mirror_when_right = True
        r.mirror = (self.facing == 1) if mirror_when_right else (self.facing == -1)

        if self.state == JUMP:
            r.anim = "jump"
            prog = 0
            if self.vy < -0.4 * self._unit:
                prog = 1
            elif abs(self.vy) <= 0.4 * self._unit:
                prog = 2
            else:
                prog = 3
            r.frame = prog
        elif self.state == FALL or self.state == THROWN:
            r.anim = "fall"
            r.frame = 0
        elif self.state == CEILING:
            r.anim = "idle"
            r.frame = 0
            r.flip_v = True
        elif self.state == KAMEHAMEHA:
            r.anim = "kamehameha"
            if self.state_time < 0.5:
                r.frame = 0
            elif self.state_time < 2.2:
                r.frame = 1
            else:
                r.frame = 2
        else:
            r.anim = self.anim.name
            r.frame = self.anim.frame
        return r
