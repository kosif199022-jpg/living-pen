"""Whiteboard doodle renderer for the Living Pen (whiteboard-animation-prompt skill).

Draws whiteboard doodles as deterministic stroke polylines — the Pen's own
hand-drawn line language — and rasterizes them on a white board with PIL.

Design (from the skill's rules):
  - One drawable idea per scene: lightbulb, arrow, stick figure, bar chart,
    check mark, heart, scale, ladder, mind map.
  - Drawing verbs only: every doodle is a list of strokes (move/draw polylines),
    never a pasted image.
  - Colour discipline: black for everything; accent only for emphasis —
    red = problems/warnings, blue = facts/data, green = solutions/positive;
    at most 2 accent colours per scene.
  - Hand-drawn wobble: a deterministic seeded wobble perpendicular to each
    stroke, so the same scene always renders byte-identical (Pen principle:
    same input -> same output), while the line stays imperfect like a marker.
  - Whitespace rule: 30-40% of the board stays empty white; render_board
    reports the ink coverage so the caller can check it.

No network, no fonts, no engine imports: numpy + Pillow only.
Self-test: python3 whiteboard_doodle.py  (exit 0)
"""
from __future__ import annotations

import hashlib
import math
import os

import numpy as np
from PIL import Image, ImageDraw

BLACK = (20, 20, 20)
RED = (200, 40, 40)
BLUE = (40, 90, 200)
GREEN = (40, 160, 70)
ACCENTS = {"red": RED, "blue": BLUE, "green": GREEN}
WHITE = (255, 255, 255)


def _wobble(points, seed, amp=1.6):
    """Deterministic perpendicular wobble (seeded by the doodle id)."""
    rng = np.random.default_rng(seed)
    pts = np.asarray(points, dtype=float)
    out = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        L = float(np.hypot(*d))
        if L < 1:
            out.append(tuple(b))
            continue
        n = max(2, int(L / 14))
        perp = np.array([-d[1], d[0]]) / L
        for i in range(1, n):
            t = i / n
            p = a + d * t + perp * rng.normal(0, amp)
            out.append((float(p[0]), float(p[1])))
        out.append(tuple(b))
    return out


def _circle(cx, cy, r, n=48):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n + 1)]


def doodle_strokes(kind, x, y, s=1.0, seed=0):
    """Return a list of stroke polylines (each a list of (x, y)) for one doodle
    centred near (x, y), scaled by s. Kinds: bulb, arrow, stick, bars, check,
    heart, scale, ladder."""
    S = lambda v: v * s
    if kind == "bulb":
        cx, cy, r = x, y, S(60)
        strokes = [_circle(cx, cy, r)]
        strokes.append([(cx - S(18), cy + r + S(6)), (cx + S(18), cy + r + S(6))])
        strokes.append([(cx - S(13), cy + r + S(20)), (cx + S(13), cy + r + S(20))])
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            strokes.append([(cx + (r + S(12)) * math.cos(a), cy + (r + S(12)) * math.sin(a)),
                            (cx + (r + S(26)) * math.cos(a), cy + (r + S(26)) * math.sin(a))])
        return [_wobble(p, seed + i) for i, p in enumerate(strokes)]
    if kind == "arrow":
        return [_wobble([(x - S(90), y), (x + S(70), y)], seed),
                _wobble([(x + S(70), y), (x + S(40), y - S(18))], seed + 1),
                _wobble([(x + S(70), y), (x + S(40), y + S(18))], seed + 2)]
    if kind == "stick":
        hx, hy = x, y - S(55)
        return [_wobble(_circle(hx, hy, S(16), 32), seed),
                _wobble([(hx, hy + S(16)), (hx, hy + S(75))], seed + 1),
                _wobble([(hx, hy + S(35)), (hx - S(30), hy + S(65))], seed + 2),
                _wobble([(hx, hy + S(35)), (hx + S(30), hy + S(60))], seed + 3),
                _wobble([(hx, hy + S(75)), (hx - S(25), hy + S(130))], seed + 4),
                _wobble([(hx, hy + S(75)), (hx + S(25), hy + S(130))], seed + 5)]
    if kind == "bars":
        strokes = [[(x - S(110), y + S(70)), (x + S(110), y + S(70))]]
        for i, h in enumerate((45, 80, 60, 105)):
            bx = x - S(95) + i * S(55)
            strokes.append([(bx, y + S(70)), (bx, y + S(70) - h),
                            (bx + S(35), y + S(70) - h), (bx + S(35), y + S(70))])
        return [_wobble(p, seed + i) for i, p in enumerate(strokes)]
    if kind == "check":
        return [_wobble([(x - S(60), y), (x - S(15), y + S(45)), (x + S(70), y - S(55))], seed)]
    if kind == "heart":
        pts = []
        for t in np.linspace(0, 2 * math.pi, 64):
            px = 16 * math.sin(t) ** 3
            py = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((x + S(3.2) * px, y - S(3.2) * py))
        return [_wobble(pts, seed)]
    if kind == "scale":
        return [_wobble([(x, y - S(70)), (x, y + S(70))], seed),
                _wobble([(x - S(70), y - S(70)), (x + S(70), y - S(70))], seed + 1),
                _wobble([(x - S(70), y - S(70)), (x - S(95), y - S(20)), (x - S(45), y - S(20))], seed + 2),
                _wobble([(x + S(70), y - S(70)), (x + S(45), y - S(20)), (x + S(95), y - S(20))], seed + 3)]
    if kind == "ladder":
        return [_wobble([(x - S(35), y - S(80)), (x - S(35), y + S(80))], seed),
                _wobble([(x + S(35), y - S(80)), (x + S(35), y + S(80))], seed + 1),
                *[_wobble([(x - S(35), y - S(60) + i * S(40)), (x + S(35), y - S(60) + i * S(40))],
                          seed + 2 + i) for i in range(4)]]
    raise ValueError(f"unknown doodle kind: {kind}")


def render_board(scenes, path, width=1280, height=720):
    """scenes: list of dicts {kind, x, y, s, accent (None|'red'|'blue'|'green'),
    seed}. Draws the board, returns (ink_coverage, sha256)."""
    img = Image.new("RGB", (width, height), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([8, 8, width - 8, height - 8], outline=BLACK, width=4)
    for sc in scenes:
        colour = ACCENTS.get(sc.get("accent") or "", BLACK)
        for stroke in doodle_strokes(sc["kind"], sc["x"], sc["y"],
                                     s=sc.get("s", 1.0), seed=sc.get("seed", 0)):
            d.line(stroke, fill=colour, width=5, joint="curve")
    arr = np.asarray(img)
    ink = float((arr.mean(axis=2) < 200).mean())
    img.save(path)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return ink, digest


def selftest():
    """Render the example board twice; assert determinism, ink in every doodle
    region, and the whitespace rule (ink coverage < 70%, > 1%)."""
    scenes = [
        {"kind": "bulb", "x": 250, "y": 220, "s": 1.0, "seed": 1},
        {"kind": "arrow", "x": 500, "y": 220, "s": 1.0, "accent": "blue", "seed": 2},
        {"kind": "stick", "x": 700, "y": 260, "s": 1.0, "seed": 3},
        {"kind": "bars", "x": 1000, "y": 300, "s": 1.0, "accent": "blue", "seed": 4},
        {"kind": "check", "x": 250, "y": 560, "s": 1.0, "accent": "green", "seed": 5},
        {"kind": "scale", "x": 550, "y": 540, "s": 0.9, "seed": 6},
        {"kind": "ladder", "x": 850, "y": 540, "s": 0.9, "seed": 7},
        {"kind": "heart", "x": 1100, "y": 560, "s": 1.0, "accent": "red", "seed": 8},
    ]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whiteboard_doodle_board.png")
    cov1, h1 = render_board(scenes, out)
    cov2, h2 = render_board(scenes, out)
    checks = []
    checks.append(("deterministic: identical sha256 on re-render", h1 == h2, h1[:12]))
    checks.append(("ink coverage %.1f%% < 70%% (whitespace rule)" % (cov1 * 100), cov1 < 0.70, round(cov1, 4)))
    checks.append(("ink coverage > 1%% (board is not empty)", cov1 > 0.01, round(cov1, 4)))
    # ink present in every doodle's region
    arr = np.asarray(Image.open(out))
    regions = {"bulb": (150, 120, 350, 320), "arrow": (400, 200, 600, 240),
               "stick": (620, 150, 780, 400), "bars": (880, 180, 1120, 380),
               "check": (170, 480, 330, 620), "scale": (440, 440, 660, 640),
               "ladder": (760, 440, 940, 640), "heart": (1020, 480, 1180, 640)}
    for name, (x0, y0, x1, y1) in regions.items():
        region = arr[y0:y1, x0:x1].mean(axis=2)
        frac = float((region < 200).mean())
        checks.append((f"ink in {name} region ({frac:.3f})", frac > 0.005, round(frac, 4)))
    # accent colours present (blue arrow/bars, green check, red heart)
    px = arr.reshape(-1, 3).astype(int)
    blue = ((np.abs(px[:, 2] - 200) < 40) & (px[:, 0] < 100)).sum()
    green = ((np.abs(px[:, 1] - 160) < 40) & (px[:, 0] < 100)).sum()
    red = ((np.abs(px[:, 0] - 200) < 40) & (px[:, 2] < 100)).sum()
    checks.append(("blue accent pixels present", blue > 100, int(blue)))
    checks.append(("green accent pixels present", green > 100, int(green)))
    checks.append(("red accent pixels present", red > 50, int(red)))
    failed = 0
    for name, ok, detail in checks:
        print(("  PASS " if ok else "  FAIL ") + name + " — " + str(detail))
        failed += 0 if ok else 1
    print("whiteboard_doodle self-test: %d/%d passed (board %s)" % (len(checks) - failed, len(checks), out))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(selftest())
