#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "opencv-python-headless", "pymupdf"]
# ///
"""Make simulated phone photos of every page of every score.

    ./simulate_photos.py                  # all scores: clean, good, careless
    ./simulate_photos.py 02 04            # only these scores
    ./simulate_photos.py 02 --only curl   # one effect at a time

Output: scores/<id>-<slug>/sim/<level>/page-NN.jpg
The same page and level always give the same image.
"""

import argparse
import hashlib
from pathlib import Path

import cv2
import fitz
import numpy as np

W, H = 3024, 4032  # 12 MP portrait phone photo

# tilt: corner movement and rotation, as fractions of page size / degrees
# curl: how far lines bow, as a fraction of page height
# light: brightness lost across the page      shadow: brightness lost inside a shadow
# blur: gaussian sigma in pixels              motion: camera shake length in pixels
# noise: sensor noise sigma, 0-255            jpeg: quality
LEVELS = {
    "clean": dict(tilt=0, rot=0, curl=0, light=0, shadow=0, blur=0, motion=0, noise=0, jpeg=95),
    "good": dict(tilt=0.02, rot=1.0, curl=0.006, light=0.15, shadow=0, blur=0.8, motion=0, noise=3, jpeg=88),
    "careless": dict(tilt=0.07, rot=4.0, curl=0.018, light=0.35, shadow=0.3, blur=1.3, motion=7, noise=7, jpeg=72),
}
EFFECTS = ["tilt", "curl", "light", "shadow", "blur", "noise"]  # for --only


def render(page):
    """The PDF page as a grey image that nearly fills the photo."""
    zoom = min(W * 0.92 / page.rect.width, H * 0.92 / page.rect.height)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY, alpha=False)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.stride)[:, : pix.width].copy()


def curl(img, mask, amount, rng):
    """Bow the lines and squeeze the text towards one edge, like a page near a book's spine."""
    h, w = img.shape
    pad = int(amount * h) + 2
    img = cv2.copyMakeBorder(img, pad, pad, 0, 0, cv2.BORDER_CONSTANT, value=0)
    mask = cv2.copyMakeBorder(mask, pad, pad, 0, 0, cv2.BORDER_CONSTANT, value=0)
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(img.shape[0], dtype=np.float32))
    u = x / (w - 1)
    spine_left = rng.random() < 0.5
    d = u if spine_left else 1 - u  # distance from the spine, 0..1
    bend = (1 - d) ** 2 * np.sin(np.pi * np.clip(d * 1.5, 0, 1)) * 3 + 0.4 * np.sin(np.pi * u)
    map_y = (y + amount * h * bend).astype(np.float32)
    squeeze = amount * 2 * d * (1 - d) ** 2
    map_x = (x + (squeeze if spine_left else -squeeze) * w).astype(np.float32)
    out = cv2.remap(img, map_x, map_y, cv2.INTER_CUBIC)
    mask = cv2.remap(mask, map_x, map_y, cv2.INTER_LINEAR)
    # the paper darkens where it turns into the spine
    out = out * (1 - amount * 14 * np.clip(1 - d / 0.25, 0, 1) ** 2)
    return np.clip(out, 0, 255).astype(np.uint8), mask


def table(rng):
    """A mid-toned, slightly mottled surface behind the page."""
    base = np.array(rng.choice([(70, 90, 120), (60, 60, 65), (110, 135, 160), (45, 55, 80)]), np.float32)
    # even mottling: long streaks here are taken for staff lines and spoil the reading
    grain = rng.normal(0, 1, (H // 16, W // 16)).astype(np.float32)
    grain = cv2.resize(grain, (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(base + grain[..., None] * 5, 0, 255)


def place(img, mask, tilt, rot, rng):
    """Where the page's corners land in the photo. The whole page stays in frame."""
    h, w = img.shape
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = src + rng.uniform(-tilt, tilt, (4, 2)).astype(np.float32) * np.float32([w, h])
    a = np.radians(rng.uniform(-rot, rot))
    centre = dst.mean(axis=0)
    dst = (dst - centre) @ np.float32([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    lo, hi = dst.min(axis=0), dst.max(axis=0)
    scale = min(1.0, W * 0.97 / (hi - lo)[0], H * 0.97 / (hi - lo)[1])
    dst = (dst - (lo + hi) / 2) * scale + np.float32([W / 2, H / 2])
    m = cv2.getPerspectiveTransform(src, dst.astype(np.float32))
    page = cv2.warpPerspective(img, m, (W, H), flags=cv2.INTER_AREA if scale < 0.8 else cv2.INTER_LINEAR)
    alpha = cv2.warpPerspective(mask, m, (W, H), flags=cv2.INTER_LINEAR)
    return page, alpha


def lighting(photo, light, shadow, rng):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = x / W - 0.5, y / H - 0.5
    if light:
        a = rng.uniform(0, 2 * np.pi)
        ramp = np.clip((x * np.cos(a) + y * np.sin(a)) + 0.5, 0, 1)
        photo *= (1 - light * ramp)[..., None]
    if shadow:
        # a soft-edged shadow (phone, hand or head) coming in from one side
        a = rng.uniform(0, 2 * np.pi)
        edge = x * np.cos(a) + y * np.sin(a) - rng.uniform(0.0, 0.2)
        photo *= (1 - shadow * np.clip(edge / 0.08 + 0.5, 0, 1))[..., None]
    return photo


def simulate(grey, p, seed):
    rng = np.random.default_rng(seed)
    mask = np.full(grey.shape, 255, np.uint8)
    if p["curl"]:
        grey, mask = curl(grey, mask, p["curl"], rng)
    page, alpha = place(grey, mask, p["tilt"], p["rot"], rng)
    realistic = any(p[k] for k in ("tilt", "curl", "light", "shadow", "noise"))
    paper = np.array([228, 236, 240] if realistic else [255, 255, 255], np.float32)  # BGR
    ink = page.astype(np.float32)[..., None] / 255 * paper
    a = alpha.astype(np.float32)[..., None] / 255
    behind = table(rng) if realistic else np.full((H, W, 3), 255, np.float32)
    photo = (ink * a + behind * (1 - a)).astype(np.float32)
    photo = lighting(photo, p["light"], p["shadow"], rng)
    if p["motion"]:
        n = p["motion"]
        kernel = np.zeros((n, n), np.float32)
        kernel[n // 2, :] = 1 / n
        turn = cv2.getRotationMatrix2D((n / 2 - 0.5, n / 2 - 0.5), rng.uniform(0, 180), 1)
        kernel = cv2.warpAffine(kernel, turn, (n, n))
        photo = cv2.filter2D(photo, -1, kernel / kernel.sum())
    if p["blur"]:
        photo = cv2.GaussianBlur(photo, (0, 0), p["blur"])
    if p["noise"]:
        photo += rng.normal(0, p["noise"], photo.shape[:2]).astype(np.float32)[..., None]
    return np.clip(photo, 0, 255).astype(np.uint8)


def only(effect):
    """The careless level's strength for one effect, everything else off."""
    p = dict(LEVELS["clean"])
    keys = {"tilt": ["tilt", "rot"], "blur": ["blur", "motion"]}.get(effect, [effect])
    for k in keys:
        p[k] = LEVELS["careless"][k]
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*", help="score numbers, e.g. 02 04 (default: all)")
    ap.add_argument("--only", choices=EFFECTS, help="apply just this effect, at careless strength")
    args = ap.parse_args()
    levels = {f"only-{args.only}": only(args.only)} if args.only else LEVELS

    root = Path(__file__).resolve().parent / "scores"
    scores = sorted(d for d in root.iterdir() if (d / "score.pdf").exists())
    if args.ids:
        unknown = set(args.ids) - {d.name.split("-")[0] for d in scores}
        if unknown:
            ap.error(f"no such score: {', '.join(sorted(unknown))}")
        scores = [d for d in scores if d.name.split("-")[0] in args.ids]

    total = 0
    for score in scores:
        with fitz.open(score / "score.pdf") as doc:
            for n, page in enumerate(doc, 1):
                grey = render(page)
                for level, params in levels.items():
                    key = f"{score.name}/{n}/{level}".encode()
                    seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "little")
                    out = score / "sim" / level / f"page-{n:02d}.jpg"
                    out.parent.mkdir(parents=True, exist_ok=True)
                    if not cv2.imwrite(str(out), simulate(grey, params, seed), [cv2.IMWRITE_JPEG_QUALITY, params["jpeg"]]):
                        raise OSError(f"could not write {out}")
                    total += 1
            print(f"{score.name}: {len(doc)} pages")
    print(f"{total} images")


if __name__ == "__main__":
    main()
