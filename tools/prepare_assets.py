"""Turn the raw Goku JPGs into clean transparent PNG frames.

The source art is a set of JPEGs on white backgrounds. Some are single poses,
some are sprite sheets with an uneven, non grid layout. This tool removes the
white background (including JPEG ringing), slices sheets into individual frames
using connected component analysis, trims a one pixel halo, and writes cropped
PNGs plus a manifest that the game reads at runtime.

Run from the repo root:
    python tools/prepare_assets.py

Outputs go to gokupet/assets/sprites/. Debug overlays go to art/debug/.
This is a build time tool. End users never run it; the PNGs are committed.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from scipy import ndimage

from frame_map import SHEETS, SINGLES

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "art", "raw")
OUT = os.path.join(ROOT, "gokupet", "assets", "sprites")
DEBUG = os.path.join(ROOT, "art", "debug")


@dataclass
class Blob:
    """One sliced region from a sheet, in source pixel coordinates."""

    x0: int
    y0: int
    x1: int
    y1: int
    cx: float = 0.0
    cy: float = 0.0

    @property
    def w(self) -> int:
        return self.x1 - self.x0

    @property
    def h(self) -> int:
        return self.y1 - self.y0


def load_rgb(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def background_mask(rgb: np.ndarray, tol: int = 32) -> np.ndarray:
    """Return a boolean mask that is True where a pixel is background.

    We flood fill inward from every border pixel, treating near white pixels
    as background. This eats the white surround plus the soft JPEG halo, while
    leaving interior white details (eye glints, Ultra Instinct hair) intact
    because they are fenced off by the dark outline of the character.
    """

    h, w, _ = rgb.shape
    # A pixel is "whitish" if all channels are bright and close to each other.
    channel_min = rgb.min(axis=2).astype(np.int16)
    channel_max = rgb.max(axis=2).astype(np.int16)
    whitish = (channel_min >= 255 - tol) & ((channel_max - channel_min) <= tol)

    # Flood fill from the border through the whitish region.
    seed = np.zeros((h, w), dtype=bool)
    seed[0, :] = True
    seed[-1, :] = True
    seed[:, 0] = True
    seed[:, -1] = True
    seed &= whitish

    structure = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
    bg = ndimage.binary_propagation(seed, mask=whitish, structure=structure)
    return bg


def alpha_from_rgb(rgb: np.ndarray, tol: int = 32) -> np.ndarray:
    bg = background_mask(rgb, tol=tol)
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # Fill any tiny fully enclosed transparent specks inside the body.
    solid = alpha > 0
    filled = ndimage.binary_fill_holes(solid)
    alpha = np.where(filled, 255, alpha).astype(np.uint8)
    return alpha


def trim_halo(rgba: np.ndarray, passes: int = 1) -> np.ndarray:
    """Erode the alpha edge slightly to drop leftover white fringe pixels."""

    alpha = rgba[:, :, 3]
    solid = alpha > 0
    structure = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
    for _ in range(passes):
        solid = ndimage.binary_erosion(solid, structure=structure, border_value=0)
    out = rgba.copy()
    out[:, :, 3] = np.where(solid, alpha, 0)
    return out


def find_blobs(
    alpha: np.ndarray,
    min_area: int,
    close_iters: int,
) -> list[Blob]:
    """Label connected components and return their bounding boxes.

    close_iters dilates before labelling so a character whose limbs or hair
    spikes are separated by a thin transparent gap still merges into one blob.
    """

    solid = alpha > 0
    if close_iters > 0:
        structure = np.ones((3, 3), dtype=bool)
        grown = ndimage.binary_dilation(solid, structure=structure, iterations=close_iters)
    else:
        grown = solid

    labels, count = ndimage.label(grown, structure=np.ones((3, 3), dtype=bool))
    blobs: list[Blob] = []
    for idx in range(1, count + 1):
        ys, xs = np.where(labels == idx)
        if xs.size < min_area:
            continue
        b = Blob(int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        b.cx = float(xs.mean())
        b.cy = float(ys.mean())
        blobs.append(b)
    return blobs


def sort_row_major(blobs: list[Blob], row_tol: float) -> list[Blob]:
    """Sort blobs top to bottom, then left to right, grouping into rows."""

    if not blobs:
        return []
    remaining = sorted(blobs, key=lambda b: b.cy)
    rows: list[list[Blob]] = []
    for b in remaining:
        placed = False
        for row in rows:
            if abs(row[0].cy - b.cy) <= row_tol:
                row.append(b)
                placed = True
                break
        if not placed:
            rows.append([b])
    rows.sort(key=lambda r: min(bl.cy for bl in r))
    ordered: list[Blob] = []
    for row in rows:
        row.sort(key=lambda bl: bl.cx)
        ordered.extend(row)
    return ordered


def crop_frame(rgb: np.ndarray, alpha: np.ndarray, b: Blob, pad: int = 2) -> Image.Image:
    h, w, _ = rgb.shape
    x0 = max(0, b.x0 - pad)
    y0 = max(0, b.y0 - pad)
    x1 = min(w, b.x1 + pad)
    y1 = min(h, b.y1 + pad)
    sub_rgb = rgb[y0:y1, x0:x1]
    sub_a = alpha[y0:y1, x0:x1]
    rgba = np.dstack([sub_rgb, sub_a]).astype(np.uint8)
    rgba = trim_halo(rgba, passes=1)
    # Re-crop tightly to the trimmed alpha so anchors stay accurate.
    solid = rgba[:, :, 3] > 0
    if solid.any():
        ys, xs = np.where(solid)
        rgba = rgba[ys.min(): ys.max() + 1, xs.min(): xs.max() + 1]
    return Image.fromarray(rgba, "RGBA")


def process_single(name: str, spec: dict) -> dict:
    rgb = load_rgb(os.path.join(RAW, spec["file"]))
    alpha = alpha_from_rgb(rgb, tol=spec.get("tol", 32))
    blobs = find_blobs(alpha, min_area=spec.get("min_area", 400), close_iters=spec.get("close", 6))
    blobs.sort(key=lambda b: b.w * b.h, reverse=True)
    if not blobs:
        raise RuntimeError(f"No sprite found in {spec['file']}")
    img = crop_frame(rgb, alpha, blobs[0])
    return {"image": img}


def process_sheet(name: str, spec: dict) -> list[Image.Image]:
    rgb = load_rgb(os.path.join(RAW, spec["file"]))
    alpha = alpha_from_rgb(rgb, tol=spec.get("tol", 32))
    blobs = find_blobs(
        alpha,
        min_area=spec.get("min_area", 600),
        close_iters=spec.get("close", 4),
    )
    blobs = sort_row_major(blobs, row_tol=spec.get("row_tol", 40))
    imgs = [crop_frame(rgb, alpha, b) for b in blobs]
    return imgs


def save_frames(anim: str, frames: list[Image.Image]) -> list[dict]:
    folder = os.path.join(OUT, anim)
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".png"):
            os.remove(os.path.join(folder, f))
    meta = []
    for i, img in enumerate(frames):
        fn = f"{i:02d}.png"
        img.save(os.path.join(folder, fn))
        meta.append({"file": f"{anim}/{fn}", "w": img.width, "h": img.height})
    return meta


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DEBUG, exist_ok=True)

    # Slice every sheet once, cache the raw frame list keyed by sheet name.
    sliced: dict[str, list[Image.Image]] = {}
    for sheet_name, spec in SHEETS.items():
        frames = process_sheet(sheet_name, spec)
        sliced[sheet_name] = frames
        # Debug contact sheet so we can eyeball indices.
        contact = _contact_sheet(frames)
        contact.save(os.path.join(DEBUG, f"{sheet_name}_indexed.png"))
        print(f"sheet {sheet_name}: {len(frames)} frames -> art/debug/{sheet_name}_indexed.png")

    manifest: dict = {"animations": {}}

    # Singles become one frame animations.
    for name, spec in SINGLES.items():
        res = process_single(name, spec)
        meta = save_frames(name, [res["image"]])
        manifest["animations"][name] = {
            "frames": meta,
            "fps": spec.get("fps", 1),
            "loop": spec.get("loop", True),
            "native": spec.get("native", 1.0),
        }
        print(f"single {name}: saved")

    # Animations assembled from sheet frame indices.
    from frame_map import ANIMATIONS

    for anim, spec in ANIMATIONS.items():
        sheet = spec["sheet"]
        idxs = spec["frames"]
        pool = sliced[sheet]
        chosen = []
        for i in idxs:
            if i < 0 or i >= len(pool):
                print(f"  WARN {anim}: index {i} out of range (have {len(pool)})")
                continue
            chosen.append(pool[i])
        if not chosen:
            print(f"  SKIP {anim}: no valid frames")
            continue
        meta = save_frames(anim, chosen)
        manifest["animations"][anim] = {
            "frames": meta,
            "fps": spec.get("fps", 8),
            "loop": spec.get("loop", True),
            "native": spec.get("native", 1.0),
        }
        print(f"anim {anim}: {len(chosen)} frames")

    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"\nmanifest written with {len(manifest['animations'])} animations")


def _contact_sheet(frames: list[Image.Image], cols: int = 6, cell: int = 130) -> Image.Image:
    from PIL import ImageDraw

    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (40, 40, 48, 255))
    draw = ImageDraw.Draw(sheet)
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        thumb = fr.copy()
        thumb.thumbnail((cell - 20, cell - 24))
        px = c * cell + (cell - thumb.width) // 2
        py = r * cell + (cell - thumb.height) // 2
        sheet.alpha_composite(thumb, (px, py))
        draw.rectangle([c * cell, r * cell, c * cell + cell - 1, r * cell + cell - 1], outline=(90, 90, 110, 255))
        draw.text((c * cell + 4, r * cell + 4), str(i), fill=(255, 220, 60, 255))
    return sheet


if __name__ == "__main__":
    main()
