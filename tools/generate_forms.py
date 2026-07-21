"""Generate Super Saiyan and Ultra Instinct variants of every Goku animation.

Rather than hunt for separate art in a different style, we recolour the hair of
the existing animated frames so the transformed Goku is unmistakably the same
character. Hair is the dark mass in the upper part of each sprite. We recolour
the interior dark pixels there with a vertical gradient (bright at the tips) and
leave the silhouette outline dark so the shape still reads.

Run after prepare_assets.py, from the repo root:
    python tools/generate_forms.py

It writes <anim>__ssj and <anim>__ui frame folders and appends matching entries
to the manifest.
"""

from __future__ import annotations

import json
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "gokupet", "assets", "sprites")

# Hair colour ramps: (roots, mid, tips). Dark outline is preserved separately.
SSJ = ((150, 108, 8), (232, 176, 24), (255, 232, 96))
UI = ((120, 132, 150), (190, 202, 216), (238, 244, 250))

HAIR_BAND = 0.40      # recolour dark pixels within this fraction from the top
DARK = 78             # a pixel is "hair dark" if every channel is below this


def is_edge(alpha: np.ndarray) -> np.ndarray:
    """True where an opaque pixel borders a transparent one (the silhouette)."""
    a = alpha > 0
    edge = np.zeros_like(a)
    edge[:-1, :] |= a[:-1, :] & ~a[1:, :]
    edge[1:, :] |= a[1:, :] & ~a[:-1, :]
    edge[:, :-1] |= a[:, :-1] & ~a[:, 1:]
    edge[:, 1:] |= a[:, 1:] & ~a[:, :-1]
    return edge


def recolour(img: Image.Image, ramp) -> Image.Image:
    arr = np.asarray(img.convert("RGBA")).copy()
    rgb = arr[:, :, :3].astype(np.int16)
    alpha = arr[:, :, 3]
    h, w = alpha.shape

    opaque = alpha > 0
    ys, xs = np.where(opaque)
    if ys.size == 0:
        return img
    top, bottom = ys.min(), ys.max()
    band_end = top + int((bottom - top) * HAIR_BAND)

    dark = (rgb[:, :, 0] < DARK) & (rgb[:, :, 1] < DARK) & (rgb[:, :, 2] < DARK) & opaque
    rows = np.arange(h)[:, None]
    in_band = rows <= band_end
    edge = is_edge(alpha)

    hair = dark & in_band & ~edge
    hair_ys = np.where(hair.any(axis=1))[0]
    if hair_ys.size == 0:
        return img
    hair_top, hair_bot = hair_ys.min(), hair_ys.max()
    span = max(1, hair_bot - hair_top)

    roots, mid, tips = (np.array(c, dtype=np.float32) for c in ramp)
    for y in range(hair_top, hair_bot + 1):
        row = hair[y]
        if not row.any():
            continue
        t = 1.0 - (y - hair_top) / span   # 1 at the tips (top), 0 at the roots
        if t > 0.5:
            col = mid + (tips - mid) * ((t - 0.5) * 2)
        else:
            col = roots + (mid - roots) * (t * 2)
        arr[y, row, 0] = int(col[0])
        arr[y, row, 1] = int(col[1])
        arr[y, row, 2] = int(col[2])
    return Image.fromarray(arr, "RGBA")


def main() -> None:
    with open(os.path.join(SPR, "manifest.json"), "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    base_anims = {k: v for k, v in manifest["animations"].items() if "__" not in k}
    added = 0
    for name, spec in base_anims.items():
        for form, ramp in (("ssj", SSJ), ("ui", UI)):
            out_name = f"{name}__{form}"
            folder = os.path.join(SPR, out_name)
            os.makedirs(folder, exist_ok=True)
            for f in os.listdir(folder):
                if f.endswith(".png"):
                    os.remove(os.path.join(folder, f))
            frames_meta = []
            for i, fr in enumerate(spec["frames"]):
                src = Image.open(os.path.join(SPR, fr["file"]))
                out = recolour(src, ramp)
                fn = f"{i:02d}.png"
                out.save(os.path.join(folder, fn))
                frames_meta.append({"file": f"{out_name}/{fn}", "w": out.width, "h": out.height})
            manifest["animations"][out_name] = {
                "frames": frames_meta,
                "fps": spec["fps"],
                "loop": spec["loop"],
                "native": spec["native"],
            }
            added += 1

    with open(os.path.join(SPR, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"generated {added} transformed animation sets")


if __name__ == "__main__":
    main()
