"""Stage 4, real part: inverse painting - find brush strokes that repaint a target image.

Method: coarse-to-fine greedy stroke placement after Hertzmann 1998 ("Painterly Rendering with
Curved Brush Strokes of Multiple Sizes"), with straight strokes:

1. for each brush radius R (large to small) the target is blurred to that scale;
2. on a grid of spacing R, a cell whose mean error |canvas - blurred target| exceeds `threshold`
   gets one stroke at its worst pixel;
3. the stroke follows the isophote there (perpendicular to the image gradient), its length grows
   with the local flatness, its colour is the blurred target's colour at the start point;
4. a stroke is kept only if it lowers the error (``greedy=True``).

The result is a stroke list (replayable by the qalam / brush stages: x, y, angle, length, radius,
colour) and the painted canvas, with the error before and after.

`paint_curved` is Hertzmann's full curved-stroke method: each stroke starts like the straight one
and then walks along the isophotes of the blurred target in steps of the brush radius, bending
with the image, until the colour under it drifts further from the stroke colour than from the
canvas, or it reaches its maximum length. The result is a list of polylines (`points`), which
`replay` draws with round joins; `pro.document` can redraw them with any brush.

Not done (still prose): differentiable rasterisation, gradient-based stroke optimisation.
Numpy + Pillow, deterministic for a seed.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _err(a, b):
    return np.sqrt(((a.astype(np.float64) - b.astype(np.float64)) ** 2).sum(-1))


def _stroke_box(x, y, ang, length, r, w, h):
    dx, dy = math.cos(ang) * length / 2, math.sin(ang) * length / 2
    x0, x1 = sorted((x - dx, x + dx))
    y0, y1 = sorted((y - dy, y + dy))
    return (max(0, int(x0 - r - 1)), max(0, int(y0 - r - 1)), min(w, int(x1 + r + 2)), min(h, int(y1 + r + 2)))


def _draw(canvas, s):
    d = ImageDraw.Draw(canvas)
    if "points" in s:                                         # curved stroke: polyline with round joins
        c = tuple(int(v) for v in s["color"])
        r = s["radius"]
        pts = [tuple(p) for p in s["points"]]
        if len(pts) > 1:
            d.line(pts, fill=c, width=max(1, int(round(2 * r))), joint="curve")
        for px, py in (pts[0], pts[-1]):
            d.ellipse([px - r, py - r, px + r, py + r], fill=c)
        return
    dx, dy = math.cos(s["angle"]) * s["length"] / 2, math.sin(s["angle"]) * s["length"] / 2
    c = tuple(int(v) for v in s["color"])
    r = s["radius"]
    p0, p1 = (s["x"] - dx, s["y"] - dy), (s["x"] + dx, s["y"] + dy)
    d.line([p0, p1], fill=c, width=int(2 * r))
    for px, py in (p0, p1):                                   # round caps
        d.ellipse([px - r, py - r, px + r, py + r], fill=c)


def paint(target, radii=(16, 8, 4, 2), threshold=24.0, length_factor=3.0, greedy=True, seed=0,
          background=(255, 255, 255), max_strokes=20000):
    """Repaint `target` (PIL image or HxWx3 uint8). Returns dict(strokes, canvas, error_before, error_after,
    per_layer)."""
    tgt = target if isinstance(target, Image.Image) else Image.fromarray(np.asarray(target, np.uint8))
    tgt = tgt.convert("RGB")
    W, H = tgt.size
    canvas = Image.new("RGB", (W, H), background)
    T = np.asarray(tgt)
    rng = np.random.default_rng(seed)
    e0 = float(_err(np.asarray(canvas), T).mean())
    strokes, per_layer = [], []
    for R in radii:
        ref_img = tgt.filter(ImageFilter.GaussianBlur(R / 2))
        ref = np.asarray(ref_img).astype(np.float64)
        lum = ref @ np.array([.299, .587, .114])
        gy, gx = np.gradient(lum)
        C = np.asarray(canvas)
        E = _err(C, ref)
        cells = [(y, x) for y in range(0, H, R) for x in range(0, W, R)]
        rng.shuffle(cells)
        kept = 0
        for (cy, cx) in cells:
            if len(strokes) >= max_strokes:
                break
            blk = E[cy:cy + R, cx:cx + R]
            if blk.size == 0 or blk.mean() <= threshold:
                continue
            iy, ix = np.unravel_index(int(np.argmax(blk)), blk.shape)
            y, x = cy + iy, cx + ix
            g = math.hypot(gx[y, x], gy[y, x])
            ang = math.atan2(gy[y, x], gx[y, x]) + math.pi / 2       # along the isophote
            length = R * length_factor / (1.0 + g / 8.0)
            s = dict(x=float(x), y=float(y), angle=round(ang, 4), length=round(max(length, R * .5), 2), radius=R / 2,
                     color=[int(v) for v in ref[y, x]])
            box = _stroke_box(s["x"], s["y"], s["angle"], s["length"], s["radius"], W, H)
            if greedy:
                before = canvas.crop(box)
                old = _err(np.asarray(before), T[box[1]:box[3], box[0]:box[2]]).sum()
                _draw(canvas, s)
                new = _err(np.asarray(canvas.crop(box)), T[box[1]:box[3], box[0]:box[2]]).sum()
                if new >= old:
                    canvas.paste(before, box[:2])
                    continue
            else:
                _draw(canvas, s)
            strokes.append(s)
            kept += 1
            C2 = np.asarray(canvas.crop(box))
            E[box[1]:box[3], box[0]:box[2]] = _err(C2, ref[box[1]:box[3], box[0]:box[2]])
        per_layer.append(dict(radius=R, strokes=kept))
    e1 = float(_err(np.asarray(canvas), T).mean())
    return dict(strokes=strokes, canvas=canvas, error_before=round(e0, 3), error_after=round(e1, 3),
                per_layer=per_layer, method="greedy coarse-to-fine (Hertzmann 1998, straight strokes)")


def replay(strokes, size, background=(255, 255, 255), upto=None):
    """Draw the first `upto` strokes again on a fresh canvas (for a time-lapse of the painting)."""
    c = Image.new("RGB", size, background)
    for s in strokes[:upto]:
        _draw(c, s)
    return c


def _curve(x, y, R, ref, canvas_arr, gx, gy, min_len, max_len, curvature):
    """Hertzmann 1998, procedure makeSplineStroke: control points of one curved stroke."""
    H, W = ref.shape[:2]
    color = ref[int(y), int(x)]
    pts = [(float(x), float(y))]
    lx = ly = 0.0
    for i in range(1, max_len + 1):
        xi, yi = min(W - 1, max(0, int(round(x)))), min(H - 1, max(0, int(round(y))))
        if i > min_len and np.abs(ref[yi, xi] - canvas_arr[yi, xi]).sum() < np.abs(ref[yi, xi] - color).sum():
            break
        g0, g1 = gx[yi, xi], gy[yi, xi]
        if math.hypot(g0, g1) < 1e-4:                         # flat area: keep going straight
            if i == 1:
                break
            dx, dy = lx, ly
        else:
            dx, dy = -g1, g0                                  # normal to the gradient
            if i > 1 and lx * dx + ly * dy < 0:
                dx, dy = -dx, -dy
            n = math.hypot(dx, dy)
            dx, dy = dx / n, dy / n
            if i > 1:                                         # limit the bend per step
                dx, dy = curvature * dx + (1 - curvature) * lx, curvature * dy + (1 - curvature) * ly
                n = math.hypot(dx, dy) or 1.0
                dx, dy = dx / n, dy / n
        x, y = x + R * dx, y + R * dy
        if not (0 <= x < W and 0 <= y < H):
            break
        lx, ly = dx, dy
        pts.append((round(float(x), 2), round(float(y), 2)))
    return pts, [int(v) for v in color]


def paint_curved(target, radii=(16, 8, 4, 2), threshold=24.0, min_len=2, max_len=12, curvature=0.7, greedy=True,
                 seed=0, background=(255, 255, 255), max_strokes=20000):
    """Repaint `target` with curved strokes (Hertzmann 1998). Same return shape as `paint`; each
    stroke is dict(points=[(x, y), ...], radius, color)."""
    tgt = target if isinstance(target, Image.Image) else Image.fromarray(np.asarray(target, np.uint8))
    tgt = tgt.convert("RGB")
    W, H = tgt.size
    canvas = Image.new("RGB", (W, H), background)
    T = np.asarray(tgt)
    rng = np.random.default_rng(seed)
    e0 = float(_err(np.asarray(canvas), T).mean())
    strokes, per_layer = [], []
    for R in radii:
        ref = np.asarray(tgt.filter(ImageFilter.GaussianBlur(R / 2))).astype(np.float64)
        gy, gx = np.gradient(ref @ np.array([.299, .587, .114]))
        E = _err(np.asarray(canvas), ref)
        cells = [(y, x) for y in range(0, H, R) for x in range(0, W, R)]
        rng.shuffle(cells)
        kept = 0
        for (cy, cx) in cells:
            if len(strokes) >= max_strokes:
                break
            blk = E[cy:cy + R, cx:cx + R]
            if blk.size == 0 or blk.mean() <= threshold:
                continue
            iy, ix = np.unravel_index(int(np.argmax(blk)), blk.shape)
            C = np.asarray(canvas).astype(np.float64)
            pts, color = _curve(cx + ix, cy + iy, R, ref, C, gx, gy, min_len, max_len, curvature)
            s = dict(points=pts, radius=R / 2, color=color)
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            box = (max(0, int(min(xs) - R)), max(0, int(min(ys) - R)), min(W, int(max(xs) + R + 2)), min(H, int(max(ys) + R + 2)))
            before = canvas.crop(box)
            if greedy:
                old = _err(np.asarray(before), T[box[1]:box[3], box[0]:box[2]]).sum()
                _draw(canvas, s)
                if _err(np.asarray(canvas.crop(box)), T[box[1]:box[3], box[0]:box[2]]).sum() >= old:
                    canvas.paste(before, box[:2])
                    continue
            else:
                _draw(canvas, s)
            strokes.append(s)
            kept += 1
            E[box[1]:box[3], box[0]:box[2]] = _err(np.asarray(canvas.crop(box)), ref[box[1]:box[3], box[0]:box[2]])
        per_layer.append(dict(radius=R, strokes=kept))
    e1 = float(_err(np.asarray(canvas), T).mean())
    return dict(strokes=strokes, canvas=canvas, error_before=round(e0, 3), error_after=round(e1, 3),
                per_layer=per_layer, method="curved strokes along isophotes (Hertzmann 1998)")
