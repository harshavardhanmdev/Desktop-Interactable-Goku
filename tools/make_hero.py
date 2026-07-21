"""Compose the README hero banner from the game sprites.

Draws a night sky gradient, a ground line, a row of Goku poses, and a generated
Kamehameha beam, with a title. Output: art/hero.png. Run from the repo root.
"""

from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "gokupet", "assets", "sprites")

W, H = 1280, 420
GROUND = H - 70


def load(sub, name):
    return Image.open(os.path.join(SPR, sub, name)).convert("RGBA")


def scaled(im, target_h):
    s = target_h / im.height
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)


def font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def sky() -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    top = (14, 18, 44)
    bot = (46, 36, 74)
    for y in range(H):
        t = y / H
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        ImageDraw.Draw(img).line([(0, y), (W, y)], fill=(r, g, b, 255))
    d = ImageDraw.Draw(img)
    # A few stars.
    import random

    random.seed(7)
    for _ in range(90):
        x = random.randint(0, W)
        y = random.randint(0, GROUND - 40)
        c = random.choice([(255, 255, 255), (200, 220, 255), (255, 245, 210)])
        d.point((x, y), fill=c + (255,))
    # Ground.
    d.rectangle([0, GROUND, W, H], fill=(22, 26, 34, 255))
    d.line([(0, GROUND), (W, GROUND)], fill=(90, 130, 90, 255), width=2)
    return img


def draw_beam(img, ox, oy, tx, ty, unit):
    seg = load("beam", "segment_0.png")
    length = math.hypot(tx - ox, ty - oy)
    angle = math.atan2(ty - oy, tx - ox)
    thick = int(0.42 * unit)
    seg = seg.resize((thick, thick), Image.NEAREST)
    n = int(length / (thick * 0.85))
    for i in range(n):
        x = ox + math.cos(angle) * i * thick * 0.85
        y = oy + math.sin(angle) * i * thick * 0.85
        img.alpha_composite(seg, (int(x - thick / 2), int(y - thick / 2)))
    muz = scaled(load("beam", "muzzle.png"), int(0.9 * unit))
    img.alpha_composite(muz, (int(ox - muz.width / 2), int(oy - muz.height / 2)))
    head = scaled(load("beam", "head_0.png"), int(unit))
    img.alpha_composite(head, (int(tx - head.width / 2), int(ty - head.height / 2)))
    imp = scaled(load("impact", "02.png"), int(1.2 * unit))
    img.alpha_composite(imp, (int(tx - imp.width / 2), int(ty - imp.height / 2)))


def main():
    img = sky()
    body_h = 190

    # Firing Goku on the left aiming up and across.
    fire = scaled(load("kamehameha", "02.png"), body_h)
    fx = 90
    img.alpha_composite(fire, (fx, GROUND - fire.height))
    hands = (fx + int(fire.width * 0.72), GROUND - int(fire.height * 0.55))
    draw_beam(img, hands[0], hands[1], W - 250, 150, unit=body_h * 0.7)

    # A couple of poses along the ground.
    idle = scaled(load("idle", "00.png"), int(body_h * 0.95))
    img.alpha_composite(idle, (int(W * 0.52), GROUND - idle.height))
    stance = scaled(load("stance", "00.png"), int(body_h * 0.95))
    img.alpha_composite(stance, (int(W * 0.66), GROUND - stance.height))

    d = ImageDraw.Draw(img)
    title = "Goku Desktop Pet"
    tf = font(66)
    sf = font(26)
    tx, ty = 60, 40
    d.text((tx + 3, ty + 3), title, font=tf, fill=(0, 0, 0, 180))
    d.text((tx, ty), title, font=tf, fill=(255, 210, 70, 255))
    d.text((tx + 2, ty + 84), "He walks, climbs, rides your windows, and Kamehamehas your cursor.",
           font=sf, fill=(210, 220, 240, 255))
    img.convert("RGB").save(os.path.join(ROOT, "art", "hero.png"))
    print("hero saved to art/hero.png")


if __name__ == "__main__":
    main()
