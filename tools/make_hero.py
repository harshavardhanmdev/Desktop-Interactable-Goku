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
    muz = scaled(load("beam", "muzzle.png"), int(0.55 * unit))
    img.alpha_composite(muz, (int(ox - muz.width / 2), int(oy - muz.height / 2)))
    head = scaled(load("beam", "head_0.png"), int(0.85 * unit))
    img.alpha_composite(head, (int(tx - head.width / 2), int(ty - head.height / 2)))
    imp = scaled(load("impact", "02.png"), int(1.3 * unit))
    img.alpha_composite(imp, (int(tx - imp.width / 2), int(ty - imp.height / 2)))


def aura(img, cx, foot_y, sprite, color, unit):
    """Soft coloured glow behind a transformed sprite."""
    from PIL import ImageFilter

    sil = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    px_s = sprite.load()
    px_o = sil.load()
    for y in range(sprite.height):
        for x in range(sprite.width):
            if px_s[x, y][3] > 40:
                px_o[x, y] = color + (255,)
    big = sil.resize((int(sprite.width * 1.35), int(sprite.height * 1.3)), Image.NEAREST)
    big = big.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(big, (int(cx - big.width / 2), int(foot_y - big.height)))


def main():
    img = sky()
    body_h = 200

    # Super Saiyan Goku on the left firing a Kamehameha up and across.
    fire = scaled(load("kamehameha__ssj", "02.png"), body_h)
    fx = 110
    aura(img, fx + fire.width // 2, GROUND, fire, (255, 214, 64), body_h)
    img.alpha_composite(fire, (fx, GROUND - fire.height))
    hands = (fx + int(fire.width * 0.82), GROUND - int(fire.height * 0.52))
    draw_beam(img, hands[0], hands[1], W - 230, 150, unit=body_h * 0.62)

    # Base and Ultra Instinct poses standing on the ground.
    idle = scaled(load("idle", "00.png"), int(body_h * 0.92))
    img.alpha_composite(idle, (int(W * 0.55), GROUND - idle.height))
    ui = scaled(load("idle__ui", "00.png"), int(body_h * 0.92))
    uix = int(W * 0.68)
    aura(img, uix + ui.width // 2, GROUND, ui, (170, 224, 255), body_h)
    img.alpha_composite(ui, (uix, GROUND - ui.height))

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
    make_showcase()


def make_showcase():
    """A clean strip showing the normal, Super Saiyan, Ultra Instinct, and
    climbing states, for the README feature section."""
    cells = [
        ("idle", "00.png", None, "Normal"),
        ("idle__ssj", "00.png", (255, 214, 64), "Super Saiyan"),
        ("idle__ui", "00.png", (170, 224, 255), "Ultra Instinct"),
        ("climb", "00.png", None, "Climbing"),
    ]
    cw, ch = 220, 300
    strip = Image.new("RGBA", (cw * len(cells), ch), (18, 22, 40, 255))
    d = ImageDraw.Draw(strip)
    ground = ch - 46
    body = 190
    lf = font(22)
    for i, (folder, fn, glow, label) in enumerate(cells):
        ox = i * cw
        d.rectangle([ox, 0, ox + cw - 1, ch - 1], outline=(44, 52, 78, 255))
        sp = scaled(load(folder, fn), body)
        cx = ox + cw // 2
        if folder == "climb":
            rope = scaled(load("fx", "rope.png"), int(body * 0.12))
            ry = 20
            while ry < ground - body * 0.45:
                strip.alpha_composite(rope, (cx - rope.width // 2, ry))
                ry += rope.height
        if glow:
            aura(strip, cx, ground, sp, glow, body)
        strip.alpha_composite(sp, (cx - sp.width // 2, ground - sp.height))
        tw = d.textlength(label, font=lf)
        d.text((cx - tw / 2, ground + 12), label, font=lf, fill=(220, 228, 245, 255))
    strip.convert("RGB").save(os.path.join(ROOT, "art", "showcase.png"))
    print("showcase saved to art/showcase.png")


if __name__ == "__main__":
    main()
