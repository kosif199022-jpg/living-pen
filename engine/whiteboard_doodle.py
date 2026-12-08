"""Whiteboard doodle renderer for the Living Pen (whiteboard-animation-prompt skill).

Draws whiteboard doodles as deterministic stroke polylines — the Pen's own
hand-drawn line language — and rasterizes them on a white board with PIL.

Design (from the skill's rules):
  - One drawable idea per scene: lightbulb, arrow, stick figure, bar chart,
    check mark, heart, scale, ladder — 8 kinds.
  - Drawing verbs only: every doodle is a list of strokes (move/draw polylines),
    never a pasted image.
  - Colour discipline: black for everything; accent only for emphasis —
    red = problems/warnings, blue = facts/data, green = solutions/positive;
    at most 2 accent colours per scene.
  - Hand-drawn wobble: a deterministic seeded wobble perpendicular to each
    stroke, so the same scene always renders byte-identical (Pen principle:
    same input -> same output), while the line stays imperfect like a marker.
  - Pressure ink taper (quickdraw model, MIT — model only, no code copied):
    a marker pressed lightly at the start/end of a stroke and firmly in the
    middle — width ramps w_min -> w_max over the first quarter of the
    stroke's length and back to w_min at the end, arc-length parameterized
    so a wobbled stroke still tapers at its true ends, with a small seeded
    jitter for hand feel. Per-scene `taper: True` in render_board; the
    default flat width is unchanged, so existing boards render byte-identical.
  - Whitespace rule: 30-40% of the board stays empty white; render_board
    reports the ink coverage so the caller can check it.

No network, no fonts, no engine imports: numpy + Pillow only.
Self-test: python3 whiteboard_doodle.py  (exit 0)
"""
from __future__ import annotations

import hashlib
import json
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


def _smoothstep(t):
    """0 -> 0, 1 -> 1, smooth S-curve in between (clamped)."""
    t = min(1.0, max(0.0, float(t)))
    return t * t * (3 - 2 * t)


def tapered_widths(points, w_min=2, w_max=7, taper_frac=0.25, seed=0, jitter=0.10):
    """Widths (one per vertex) along a polyline, arc-length parameterized.

    Pressure model: the marker starts at w_min, swells to w_max across the
    middle of the stroke, and tapers back to w_min at the end — the ramp
    covers the first/last taper_frac of the stroke's LENGTH (not vertex
    count), so a wobbled stroke with uneven vertices still tapers at its
    true ends. A small seeded jitter (proportional to the envelope, so the
    ends stay pinned at w_min) keeps the hand-drawn feel; jitter=0 gives
    the exact envelope. Deterministic for a given seed.

    Raises ValueError on w_min < 1, w_max < w_min, taper_frac outside
    (0, 0.5], or a polyline with fewer than 2 points.
    """
    if w_min < 1:
        raise ValueError(f"w_min must be >= 1, got {w_min}")
    if w_max < w_min:
        raise ValueError(f"w_max ({w_max}) must be >= w_min ({w_min})")
    if not 0 < taper_frac <= 0.5:
        raise ValueError(f"taper_frac must be in (0, 0.5], got {taper_frac}")
    pts = np.asarray(points, dtype=float)
    if len(pts) < 2:
        raise ValueError("tapered_widths needs at least 2 points")
    seg = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(cum[-1])
    if total <= 0:
        return [float(w_min)] * len(pts)
    t = cum / total
    up = np.array([_smoothstep(v / taper_frac) for v in t])
    down = np.array([_smoothstep((1 - v) / taper_frac) for v in t])
    env = np.minimum(up, down)
    if jitter:
        rng = np.random.default_rng(seed)
        env = np.clip(env + rng.normal(0, jitter, size=len(env)) * env, 0.0, 1.0)
    return (w_min + (w_max - w_min) * env).tolist()


def _resample(points, step=8.0):
    """Densify a polyline so no segment is longer than ~step px.

    The taper is sampled per vertex, so a 2-point stroke would otherwise
    carry only its two end widths; resampling makes the width profile
    follow the stroke's length for any input density."""
    pts = np.asarray(points, dtype=float)
    out = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        length = float(np.hypot(*d))
        if length < 1e-9:
            continue
        n = max(1, int(math.ceil(length / step)))
        for i in range(1, n + 1):
            out.append(tuple(a + d * (i / n)))
    return out


def draw_tapered_stroke(draw, stroke, colour, w_min=2, w_max=7, taper_frac=0.25,
                        seed=0, jitter=0.10):
    """Draw one stroke polyline with pressure-tapered width on a PIL ImageDraw.

    The polyline is resampled first (see _resample), so the width profile
    follows the stroke's length even for a 2-point input. Each segment is
    drawn at its own width and a filled circle caps every vertex, so joints
    never gap and the line visibly starts thin, swells, and ends thin.
    Returns the widths used (one per resampled vertex).
    """
    stroke = _resample(stroke)
    widths = tapered_widths(stroke, w_min, w_max, taper_frac, seed, jitter)
    for a, b, w in zip(stroke[:-1], stroke[1:], widths[:-1]):
        draw.line([tuple(a), tuple(b)], fill=colour, width=max(1, int(round(w))))
    for p, w in zip(stroke, widths):
        r = max(1, int(round(w))) / 2.0
        draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=colour)
    return widths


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
    seed, taper (bool), w_min, w_max, taper_frac}. Draws the board, returns
    (ink_coverage, sha256). Tapered scenes draw with pressure ink taper;
    flat scenes (the default) render exactly as before."""
    img = Image.new("RGB", (width, height), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([8, 8, width - 8, height - 8], outline=BLACK, width=4)
    for sc in scenes:
        colour = ACCENTS.get(sc.get("accent") or "", BLACK)
        for j, stroke in enumerate(doodle_strokes(sc["kind"], sc["x"], sc["y"],
                                                  s=sc.get("s", 1.0), seed=sc.get("seed", 0))):
            if sc.get("taper"):
                draw_tapered_stroke(d, stroke, colour,
                                    w_min=sc.get("w_min", 2), w_max=sc.get("w_max", 7),
                                    taper_frac=sc.get("taper_frac", 0.25),
                                    seed=sc.get("seed", 0) + j)
            else:
                d.line(stroke, fill=colour, width=5, joint="curve")
    arr = np.asarray(img)
    ink = float((arr.mean(axis=2) < 200).mean())
    img.save(path)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return ink, digest


def selftest():
    """Render the example board twice; assert determinism, ink in every doodle
    region, and the whitespace rule (ink coverage < 70%, > 1%). Also renders
    the pressure-taper proof (whiteboard_doodle_out/taper_board.png +
    taper_proof.json): a long horizontal stroke measured from the raster —
    thin at both ends, thick in the middle — plus a tapered-scenes board."""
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
    # pressure taper proof: one long horizontal stroke, measured from the raster
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whiteboard_doodle_out")
    os.makedirs(out_dir, exist_ok=True)
    taper_img = Image.new("RGB", (1280, 720), WHITE)
    td = ImageDraw.Draw(taper_img)
    widths = draw_tapered_stroke(td, [(140.0, 360.0), (1140.0, 360.0)], BLACK,
                                  w_min=2, w_max=9, taper_frac=0.25, seed=7, jitter=0.0)
    taper_path = os.path.join(out_dir, "taper_board.png")
    taper_img.save(taper_path)
    tdigest = hashlib.sha256(open(taper_path, "rb").read()).hexdigest()
    tarr = np.asarray(taper_img).mean(axis=2)

    def _col_height(x):
        return int((tarr[:, x] < 200).sum())

    heights = {"x190_t0.05": _col_height(190), "x640_t0.50": _col_height(640),
               "x1090_t0.95": _col_height(1090)}
    checks.append(("taper: mid column height %d >= 8" % heights["x640_t0.50"],
                   heights["x640_t0.50"] >= 8, heights))
    checks.append(("taper: end columns <= 4",
                   heights["x190_t0.05"] <= 4 and heights["x1090_t0.95"] <= 4, heights))
    checks.append(("taper: mid wider than ends by >= 3",
                   heights["x640_t0.50"] - max(heights["x190_t0.05"], heights["x1090_t0.95"]) >= 3,
                   heights))
    checks.append(("taper: endpoint widths are w_min",
                   widths[0] == 2.0 and widths[-1] == 2.0, widths))
    # tapered scenes through render_board: determinism + sane ink
    taper_scenes = [
        {"kind": "arrow", "x": 640, "y": 200, "s": 5.0, "seed": 11, "taper": True},
        {"kind": "check", "x": 640, "y": 500, "s": 2.0, "seed": 12, "taper": True, "accent": "green"},
    ]
    taper_board = os.path.join(out_dir, "taper_scenes_board.png")
    tcov1, th1 = render_board(taper_scenes, taper_board)
    tcov2, th2 = render_board(taper_scenes, taper_board)
    checks.append(("tapered board deterministic", th1 == th2, th1[:12]))
    checks.append(("tapered board ink %.1f%% in (1%%, 70%%)" % (tcov1 * 100),
                   0.01 < tcov1 < 0.70, round(tcov1, 4)))
    proof = {"format": "living-pen-whiteboard-taper-proof/1",
             "stroke": {"from": [140, 360], "to": [1140, 360],
                        "w_min": 2, "w_max": 9, "taper_frac": 0.25, "seed": 7, "jitter": 0.0},
             "column_heights_px": heights,
             "endpoint_widths": widths,
             "taper_board_png": "taper_board.png", "taper_board_sha256": tdigest,
             "taper_scenes_board_png": "taper_scenes_board.png",
             "taper_scenes_board_sha256": th1,
             "taper_scenes_ink_coverage": round(tcov1, 4)}
    with open(os.path.join(out_dir, "taper_proof.json"), "w") as f:
        json.dump(proof, f, indent=2)
    failed = 0
    for name, ok, detail in checks:
        print(("  PASS " if ok else "  FAIL ") + name + " — " + str(detail))
        failed += 0 if ok else 1
    print("whiteboard_doodle self-test: %d/%d passed (board %s)" % (len(checks) - failed, len(checks), out))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(selftest())
