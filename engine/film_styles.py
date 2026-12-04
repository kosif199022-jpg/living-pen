"""Film-style image recipes for the Living Pen engine.

Re-implements the *ideas* of four Lemo-Opuscar styles
(``teach/repos/lemo-opuscar.md`` — lemomo-ai/lemo-opuscar; code MIT,
docs CC BY-NC 4.0) as pure Pillow/NumPy image transforms, written from
scratch. No code or pixels are copied from the source repository; every
parameter below is our own choice.

Styles:
- ``ink_wash``    — Chinese Ink Wash: five ink tones on rice paper,
                    one vermilion seal.
- ``watercolor``  — Watercolor Brush: translucent washes, quantised
                    bands, paper as the white.
- ``chalkboard``  — Chalkboard: white chalk on deep green slate.
- ``ukiyoe``      — Ukiyo-e: flat pigment blocks, misregistration,
                    bokashi sky, paper as the white.

Each function takes a PIL RGB image and returns a new PIL RGB image;
``apply_style(name, img)`` dispatches by name. Deterministic: pass a
``seed`` for the grain.

Run:  PYTHONPATH=engine python3 engine/film_styles.py
Output: engine/film_style_demo_*.png (one per style) + a report line.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

PAPER_WARM = (242, 236, 222)
VERMILION = (176, 46, 34)
INK_WARM = (19, 17, 16)
SLATE_GREEN = (28, 58, 46)

# Five ink tones (lesson rule 3): opacities over paper.
INK_TONES = (0.16, 0.34, 0.60, 0.82, 0.96)


def _paper_texture(size, base=PAPER_WARM, seed=7, strength=1.0):
    """Procedural paper: warm base + mottling + fibres + grain + vignette."""
    rng = np.random.default_rng(seed)
    w, h = size
    paper = np.zeros((h, w, 3), dtype=np.float64)
    paper[:] = base
    yy, xx = np.mgrid[0:h, 0:w]
    mott = np.zeros((h, w), dtype=np.float64)
    for _ in range(12):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(40, 140)
        mott += np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / r) ** 2)) \
            * rng.uniform(-0.05, 0.05)
    grain = rng.normal(0, 0.010, (h, w))
    paper += (mott + grain)[..., None] * 255.0 * strength
    vig = 1.0 - 0.08 * (((xx - w / 2) / (w / 2)) ** 2 +
                        ((yy - h / 2) / (h / 2)) ** 2) / 2
    paper *= vig[..., None]
    return np.clip(paper, 0, 255).astype(np.uint8)


def _quantize_to_tones(grey, tones=INK_TONES):
    """Map a 0..1 grey array onto the nearest of the five ink tones."""
    out = np.zeros_like(grey)
    edges = np.linspace(0, 1, len(tones) + 1)
    for i, t in enumerate(tones):
        out[(grey >= edges[i]) & (grey < edges[i + 1])] = t
    out[grey >= edges[-1]] = tones[-1]
    return out


def ink_wash(img, seed=7, seal=True):
    """Chinese Ink Wash: grey -> five ink tones, multiplied onto rice
    paper; one vermilion seal in the corner. Paper stays the white."""
    img = img.convert("RGB")
    grey = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    tones = _quantize_to_tones(grey)
    paper = _paper_texture(img.size, seed=seed).astype(np.float64)
    out = paper * (1 - tones[..., None]) + np.array(INK_WARM) * tones[..., None]
    out = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if seal:
        d = ImageDraw.Draw(out)
        s = max(8, img.size[0] // 24)
        x0, y0 = img.size[0] - s - 20, 20
        d.rectangle([x0, y0, x0 + s, y0 + s], fill=VERMILION)
        d.rectangle([x0 + s // 4, y0 + s // 4, x0 + 3 * s // 4, y0 + 3 * s // 4],
                    outline=PAPER_WARM, width=2)
    return out


def watercolor(img, seed=7, bands=5):
    """Watercolor Brush: translucent washes in quantised bands over warm
    paper; edges darken where passes disagree (small blur - large blur);
    paper is the white — nothing is painted pure white."""
    img = img.convert("RGB")
    arr = np.asarray(img, dtype=np.float64)
    # quantise each channel into `bands` levels: paint, not software ramp
    q = np.floor(arr / 255.0 * bands) / bands
    q = q * 255.0
    # pooled edge: where the blurred image differs from the sharp one,
    # darken slightly (the watercolour edge)
    pil = Image.fromarray(q.astype(np.uint8))
    small = np.asarray(pil.filter(ImageFilter.GaussianBlur(1)), dtype=np.float64)
    large = np.asarray(pil.filter(ImageFilter.GaussianBlur(6)), dtype=np.float64)
    edge = np.clip((small - large) * 0.8, 0, 60)
    q = np.clip(q - edge, 0, 255)
    # translucent: blend the wash back toward paper (paper shows through)
    paper = _paper_texture(img.size, seed=seed).astype(np.float64)
    out = paper * 0.25 + q * 0.75
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def chalkboard(img, seed=7):
    """Chalkboard: the picture becomes white chalk on deep green slate;
    dark areas stay slate, bright areas become chalk, with slate grain."""
    img = img.convert("RGB")
    grey = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    # chalk is the *light* of the picture, on slate, not a negative
    chalk = np.clip(grey ** 0.8, 0, 1)
    rng = np.random.default_rng(seed)
    w, h = img.size
    grain = rng.normal(0, 0.02, (h, w))
    slate = np.array(SLATE_GREEN, dtype=np.float64)
    white = np.array((245, 245, 238), dtype=np.float64)
    out = slate * (1 - chalk[..., None]) + white * chalk[..., None]
    out += grain[..., None] * 255.0
    # a faint wooden frame, like the classroom board
    pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    d.rectangle([0, 0, w - 1, h - 1], outline=(96, 62, 32), width=8)
    return pil


def ukiyoe(img, seed=7, hues=6, misregister=2):
    """Ukiyo-e: flat pigment blocks (posterised to a few hues), each block
    shifted 1.5–2.5 px out of register with the key line; a bokashi
    gradient in the sky; paper is the white."""
    img = img.convert("RGB")
    arr = np.asarray(img, dtype=np.float64)
    # flat blocks: posterise to `hues` levels per channel
    q = np.floor(arr / 255.0 * hues) / hues * 255.0
    q = np.clip(q, 0, 255).astype(np.uint8)
    # misregistration: shift the colour blocks slightly vs the key line
    shifted = Image.fromarray(q)
    shifted = shifted.transform(img.size, Image.AFFINE,
                                (1, 0, misregister, 0, 1, -misregister))
    out = np.asarray(shifted, dtype=np.float64)
    # bokashi: per-pixel vertical gradient in the top third, wandering edge
    rng = np.random.default_rng(seed)
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    wander = 20 * np.sin(xx / 90.0 + rng.uniform(0, 6)) + \
        12 * np.sin(xx / 31.0)
    top = np.clip((yy - (h * 0.05 + wander)) / (h * 0.28), 0, 1)
    indigo = np.array((38, 68, 110), dtype=np.float64)
    out[:h // 3] = out[:h // 3] * (1 - top[:h // 3, ..., None] * 0.55) + \
        indigo * (top[:h // 3, ..., None] * 0.55)
    # key line: dark edges over everything (FIND_EDGES, thin)
    edges = np.asarray(img.convert("L").filter(ImageFilter.FIND_EDGES),
                       dtype=np.float64) / 255.0
    edges = np.clip(edges * 2.2, 0, 1)
    out = out * (1 - edges[..., None] * 0.85) + \
        np.array((20, 18, 16)) * (edges[..., None] * 0.85)
    # paper showing through: lift the lightest areas toward paper
    light = np.mean(out, axis=2, keepdims=True) > 225
    out = np.where(light, np.array(PAPER_WARM), out)
    pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    # the print's double border
    d = ImageDraw.Draw(pil)
    d.rectangle([6, 6, w - 7, h - 7], outline=(20, 18, 16), width=3)
    d.rectangle([14, 14, w - 15, h - 15], outline=(20, 18, 16), width=1)
    return pil


STYLES = {
    "ink_wash": ink_wash,
    "watercolor": watercolor,
    "chalkboard": chalkboard,
    "ukiyoe": ukiyoe,
}


def apply_style(name, img, **kw):
    """Apply a named film style. Raises ValueError for unknown names."""
    if name not in STYLES:
        raise ValueError("unknown style %r; known: %s"
                         % (name, ", ".join(sorted(STYLES))))
    return STYLES[name](img, **kw)


def _test_image(size=(480, 270)):
    """A synthetic test picture: sky gradient, sun, mountains, water."""
    w, h = size
    img = Image.new("RGB", size, (135, 180, 210))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)],
               fill=(int(135 + 100 * t), int(180 - 40 * t), int(210 - 90 * t)))
    d.ellipse([w - 130, 30, w - 70, 90], fill=(250, 220, 120))
    d.polygon([(0, h), (120, 90), (260, h)], fill=(60, 90, 70))
    d.polygon([(180, h), (330, 70), (480, h)], fill=(40, 70, 55))
    d.rectangle([0, int(h * 0.78), w, h], fill=(70, 110, 140))
    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = _test_image()
    for name in sorted(STYLES):
        out = apply_style(name, src)
        assert out.size == src.size and out.mode == "RGB"
        assert np.asarray(out).sum() != np.asarray(src).sum(), \
            "%s did not change the image" % name
        path = os.path.join(here, "film_style_demo_%s.png" % name)
        out.save(path)
        print("wrote", path, out.size)
    # unknown style must fail loudly
    try:
        apply_style("no-such-style", src)
    except ValueError as e:
        print("unknown style correctly rejected:", e)
    else:
        raise AssertionError("unknown style was not rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
