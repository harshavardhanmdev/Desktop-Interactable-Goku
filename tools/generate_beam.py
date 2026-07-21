"""Generate the Kamehameha beam and effect sprites as chunky pixel art.

Everything here is drawn on a small pixel grid and scaled up with nearest
neighbour so the blocks match the size of the Goku sprites. Classic palette:
dark navy outline, blue outer, cyan mid, white hot core.

Run from the repo root:
    python tools/generate_beam.py

Outputs to gokupet/assets/sprites/{beam,orb,impact,dust,fx}/ and the tray icon
to gokupet/assets/icon.png / icon.ico. This is a build time tool.
"""

from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPR = os.path.join(ROOT, "gokupet", "assets", "sprites")
ASSETS = os.path.join(ROOT, "gokupet", "assets")

PX = 4  # size of one art pixel when upscaled

OUTLINE = (18, 26, 60, 255)
BLUE = (46, 120, 232, 255)
CYAN = (120, 208, 255, 255)
WHITE = (240, 252, 255, 255)
CLEAR = (0, 0, 0, 0)


def grid(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), CLEAR)


def ellipse(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, col: tuple) -> None:
    """Draw a filled circle, skipping degenerate radii."""
    if r < 0.5:
        return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)


def upscale(img: Image.Image, factor: int = PX) -> Image.Image:
    return img.resize((img.width * factor, img.height * factor), Image.NEAREST)


def save(img: Image.Image, sub: str, name: str) -> None:
    folder = os.path.join(SPR, sub)
    os.makedirs(folder, exist_ok=True)
    upscale(img).save(os.path.join(folder, name))


def band_color(dist: float, half: float) -> tuple:
    """Colour for a pixel at vertical distance dist from the beam centreline."""
    if dist > half:
        return CLEAR
    t = dist / max(half, 0.001)
    if t > 0.86:
        return OUTLINE
    if t > 0.60:
        return BLUE
    if t > 0.32:
        return CYAN
    return WHITE


def beam_segment(phase: float, gw: int = 16, gh: int = 16) -> Image.Image:
    """A horizontally tiling beam body slice. The rope like envelope is a sine
    with period gw so left and right edges line up seamlessly."""
    img = grid(gw, gh)
    px = img.load()
    cy = (gh - 1) / 2.0
    base = gh * 0.30
    amp = gh * 0.10
    for x in range(gw):
        half = base + amp * math.sin(2 * math.pi * x / gw + phase)
        for y in range(gh):
            c = band_color(abs(y - cy), half)
            if c != CLEAR:
                px[x, y] = c
    return img


def beam_head(phase: float, g: int = 30) -> Image.Image:
    """Bright rounded leading bulb with a few energy spikes."""
    img = grid(g, g)
    d = ImageDraw.Draw(img)
    c = (g - 1) / 2.0
    for radius, col in ((g * 0.46, OUTLINE), (g * 0.42, BLUE), (g * 0.32, CYAN), (g * 0.20, WHITE)):
        ellipse(d, c, c, radius, col)
    # Spikes radiating out, rotating with phase.
    for k in range(6):
        ang = phase + k * math.pi / 3
        for step in range(int(g * 0.42), int(g * 0.60)):
            x = int(round(c + math.cos(ang) * step))
            y = int(round(c + math.sin(ang) * step))
            if 0 <= x < g and 0 <= y < g:
                img.putpixel((x, y), CYAN if step % 2 else WHITE)
    return img


def muzzle(g: int = 24) -> Image.Image:
    """Flare where the beam leaves the hands."""
    img = grid(g, g)
    d = ImageDraw.Draw(img)
    c = (g - 1) / 2.0
    for radius, col in ((g * 0.48, BLUE), (g * 0.34, CYAN), (g * 0.20, WHITE)):
        ellipse(d, c, c, radius, col)
    for k in range(8):
        ang = k * math.pi / 4
        for step in range(int(g * 0.30), int(g * 0.52)):
            x = int(round(c + math.cos(ang) * step))
            y = int(round(c + math.sin(ang) * step))
            if 0 <= x < g and 0 <= y < g:
                img.putpixel((x, y), WHITE if step % 2 else CYAN)
    return img


def orb(frame: int, g: int = 16) -> Image.Image:
    """Charging energy sphere held between the cupped hands, 4 flicker frames."""
    img = grid(g, g)
    d = ImageDraw.Draw(img)
    c = (g - 1) / 2.0
    wobble = 0.9 + 0.1 * math.sin(frame * math.pi / 2)
    for radius, col in (
        (g * 0.44 * wobble, OUTLINE),
        (g * 0.38 * wobble, BLUE),
        (g * 0.27 * wobble, CYAN),
        (g * 0.15 * wobble, WHITE),
    ):
        ellipse(d, c, c, radius, col)
    # Orbiting sparks.
    for k in range(3):
        ang = frame * math.pi / 2 + k * 2 * math.pi / 3
        r = g * 0.40
        x = int(round(c + math.cos(ang) * r))
        y = int(round(c + math.sin(ang) * r))
        if 0 <= x < g and 0 <= y < g:
            img.putpixel((x, y), WHITE)
    return img


def impact(frame: int, g: int = 40) -> Image.Image:
    """Expanding starburst where the beam meets the cursor, 3 frames."""
    img = grid(g, g)
    d = ImageDraw.Draw(img)
    c = (g - 1) / 2.0
    grow = 0.45 + 0.22 * frame
    for radius, col in (
        (g * 0.30 * grow, OUTLINE),
        (g * 0.24 * grow, BLUE),
        (g * 0.16 * grow, CYAN),
        (g * 0.09 * grow, WHITE),
    ):
        ellipse(d, c, c, radius, col)
    rays = 8
    for k in range(rays):
        ang = k * 2 * math.pi / rays + frame * 0.3
        length = g * (0.30 + 0.16 * grow)
        for step in range(int(g * 0.18 * grow), int(length)):
            x = int(round(c + math.cos(ang) * step))
            y = int(round(c + math.sin(ang) * step))
            if 0 <= x < g and 0 <= y < g:
                img.putpixel((x, y), CYAN if step % 2 else WHITE)
    return img


def dust(frame: int, gw: int = 22, gh: int = 10) -> Image.Image:
    """Little landing dust puff, three expanding frames, warm grey."""
    img = grid(gw, gh)
    d = ImageDraw.Draw(img)
    grey_o = (70, 66, 60, 255)
    grey = (150, 144, 132, 255)
    grey_l = (206, 200, 188, 255)
    cy = gh - 2
    spread = 0.4 + 0.3 * frame
    puffs = [(-7, 0, 3), (-3, -1, 4), (3, -1, 4), (7, 0, 3), (0, -2, 3)]
    for dx, dy, r in puffs:
        rr = r * spread
        cx = gw / 2 + dx * spread
        yy = cy + dy
        ellipse(d, cx, yy, rr, grey_o)
        ellipse(d, cx, yy, rr - 1, grey)
        ellipse(d, cx, yy, rr - 2, grey_l)
    return img


def rope(gw: int = 8, gh: int = 16) -> Image.Image:
    """A vertically tiling twisted rope for climbing."""
    img = grid(gw, gh)
    px = img.load()
    outline = (74, 48, 22, 255)
    tan = (150, 104, 52, 255)
    light = (196, 150, 92, 255)
    for y in range(gh):
        # Two diagonal strands that wrap, offset by half a period.
        for phase, base in ((0.0, tan), (gh / 2, tan)):
            fx = 1.5 + 2.0 * math.sin((y + phase) * 2 * math.pi / gh)
            cx = gw / 2 + fx
            for x in range(gw):
                if abs(x - cx) <= 1.4:
                    px[x, y] = light if (x - cx) < 0 else base
        # Side outline.
        px[1, y] = outline
        px[gw - 2, y] = outline
    return img


def zzz() -> Image.Image:
    """Three rising Z glyphs for napping."""
    img = grid(20, 20)
    d = ImageDraw.Draw(img)
    col = (150, 190, 240, 255)
    edge = (30, 50, 90, 255)

    def draw_z(ox, oy, s):
        pts = [(0, 0), (s, 0), (0, s), (s, s)]
        d.line([(ox, oy), (ox + s, oy)], fill=col)
        d.line([(ox + s, oy), (ox, oy + s)], fill=col)
        d.line([(ox, oy + s), (ox + s, oy + s)], fill=col)

    draw_z(1, 12, 4)
    draw_z(7, 6, 5)
    draw_z(13, 0, 6)
    return img


def make_icon() -> None:
    """Crop Goku's head from the idle sprite for the tray and app icon."""
    idle_path = os.path.join(SPR, "idle", "00.png")
    src = Image.open(idle_path).convert("RGBA")
    # Head is roughly the top 45 percent of the standing sprite.
    head = src.crop((0, 0, src.width, int(src.height * 0.46)))
    # Trim to content.
    bbox = head.getbbox()
    if bbox:
        head = head.crop(bbox)
    size = max(head.size)
    canvas = Image.new("RGBA", (size, size), CLEAR)
    canvas.alpha_composite(head, ((size - head.width) // 2, (size - head.height) // 2))
    icon = canvas.resize((256, 256), Image.NEAREST)
    icon.save(os.path.join(ASSETS, "icon.png"))
    icon.save(
        os.path.join(ASSETS, "icon.ico"),
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main() -> None:
    for i in range(4):
        save(beam_segment(i * math.pi / 2), "beam", f"segment_{i}.png")
        save(beam_head(i * math.pi / 3), "beam", f"head_{i}.png")
    save(muzzle(), "beam", "muzzle.png")
    for i in range(4):
        save(orb(i), "orb", f"{i:02d}.png")
    for i in range(3):
        save(impact(i), "impact", f"{i:02d}.png")
    for i in range(3):
        save(dust(i), "dust", f"{i:02d}.png")
    save(zzz(), "fx", "zzz.png")
    save(rope(), "fx", "rope.png")
    make_icon()
    print("beam and effect sprites generated")


if __name__ == "__main__":
    main()
