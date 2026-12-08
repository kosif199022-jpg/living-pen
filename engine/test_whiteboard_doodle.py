"""Tests for whiteboard_doodle pressure ink taper.

Run: python3 -m pytest test_whiteboard_doodle.py
or: python3 test_whiteboard_doodle.py (via the shared runner below).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from whiteboard_doodle import (
    BLACK,
    _resample,
    doodle_strokes,
    draw_tapered_stroke,
    render_board,
    tapered_widths,
)


def _col_heights(img, y_band, xs):
    arr = np.asarray(img).mean(axis=2)
    return {x: int((arr[y_band[0]:y_band[1], x] < 200).sum()) for x in xs}


def test_tapered_widths_endpoints():
    # A 2-point stroke carries only its two end widths (both w_min);
    # the middle is sampled by draw_tapered_stroke's resample step.
    w = tapered_widths([(0.0, 0.0), (100.0, 0.0)], w_min=2, w_max=9,
                       taper_frac=0.25, seed=0, jitter=0.0)
    assert w == [2.0, 2.0]
    dense = tapered_widths([(float(x), 0.0) for x in range(0, 101, 5)],
                           w_min=2, w_max=9, taper_frac=0.25, seed=0, jitter=0.0)
    assert dense[0] == 2.0 and dense[-1] == 2.0
    assert max(dense) == 9.0


def test_tapered_widths_mid_is_max():
    pts = [(float(x), 0.0) for x in range(0, 101, 10)]
    w = tapered_widths(pts, w_min=2, w_max=9, taper_frac=0.25, seed=0, jitter=0.0)
    # plateau spans t in [0.25, 0.75]: vertices at t=0.3..0.7 are all w_max
    assert w[3] == w[5] == w[7] == 9.0
    assert w[2] < w[3]  # rising ramp (t=0.2 -> 0.3)
    assert w[8] < w[7]  # falling ramp (t=0.7 -> 0.8)
    assert w[9] < w[8]
    assert w[1] < w[2]


def test_tapered_widths_arc_length_not_vertex_count():
    # Dense cluster near the start (x=1..10) plus a vertex at x=50:
    # arc-length says the x=50 vertex sits at t=0.5 -> w_max; an
    # index-based taper would put it at t=11/12 -> near w_min.
    pts = [(0.0, 0.0)] + [(float(x), 0.0) for x in range(1, 11)] + [(50.0, 0.0), (100.0, 0.0)]
    w = tapered_widths(pts, w_min=2, w_max=9, taper_frac=0.25, seed=0, jitter=0.0)
    assert w[-1] == 2.0
    assert w[11] == 9.0  # the x=50 vertex, mid-stroke by length
    assert 2.0 < w[10] < 9.0  # the x=10 vertex is still on the rising ramp


def test_tapered_widths_jitter_bounded_and_deterministic():
    pts = [(float(x), 0.0) for x in range(0, 101, 5)]
    a = tapered_widths(pts, w_min=2, w_max=9, seed=3)
    b = tapered_widths(pts, w_min=2, w_max=9, seed=3)
    assert a == b
    assert all(2.0 <= v <= 9.0 for v in a)
    c = tapered_widths(pts, w_min=2, w_max=9, seed=4)
    assert a != c


def test_tapered_widths_validation():
    pts = [(0.0, 0.0), (10.0, 0.0)]
    for bad in (dict(w_min=0), dict(w_max=1, w_min=2), dict(taper_frac=0.0),
                dict(taper_frac=0.6)):
        try:
            tapered_widths(pts, **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"no ValueError for {bad}")
    try:
        tapered_widths([(0.0, 0.0)])
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for a 1-point stroke")


def test_resample_densifies_long_segments():
    pts = _resample([(0.0, 0.0), (100.0, 0.0)], step=8.0)
    assert len(pts) >= 13
    assert pts[0] == (0.0, 0.0) and pts[-1] == (100.0, 0.0)
    for a, b in zip(pts[:-1], pts[1:]):
        assert abs(b[0] - a[0]) <= 8.0 + 1e-9


def test_draw_tapered_stroke_measured():
    img = Image.new("RGB", (1280, 720), (255, 255, 255))
    d = ImageDraw.Draw(img)
    widths = draw_tapered_stroke(d, [(140.0, 360.0), (1140.0, 360.0)], BLACK,
                                 w_min=2, w_max=9, taper_frac=0.25, seed=7, jitter=0.0)
    assert widths[0] == 2.0 and widths[-1] == 2.0
    heights = _col_heights(img, (300, 420), (190, 640, 1090))
    assert heights[640] >= 8
    assert heights[190] <= 4 and heights[1090] <= 4
    assert heights[640] - max(heights[190], heights[1090]) >= 3


def test_render_board_taper_differs_and_deterministic(tmp_path="/tmp"):
    scenes = [{"kind": "arrow", "x": 640, "y": 200, "s": 3.0, "seed": 11}]
    flat = os.path.join(tmp_path, "wb_flat.png")
    tapered = os.path.join(tmp_path, "wb_taper.png")
    _, h_flat = render_board(scenes, flat)
    _, h_flat2 = render_board(scenes, flat)
    assert h_flat == h_flat2
    tapered_scenes = [dict(scenes[0], taper=True)]
    _, h_taper = render_board(tapered_scenes, tapered)
    _, h_taper2 = render_board(tapered_scenes, tapered)
    assert h_taper == h_taper2
    assert h_taper != h_flat  # taper visibly changes the render


def test_render_board_flat_default_unchanged_shape():
    scenes = [{"kind": "bulb", "x": 250, "y": 220, "s": 1.0, "seed": 1},
              {"kind": "check", "x": 250, "y": 560, "s": 1.0, "accent": "green", "seed": 5}]
    cov, _ = render_board(scenes, "/tmp/wb_shape.png")
    assert 0.01 < cov < 0.70


def test_doodle_kinds_still_raise():
    try:
        doodle_strokes("no-such-kind", 0, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown kind did not raise")


if __name__ == "__main__":
    import traceback
    names = [n for n in sorted(dir()) if n.startswith("test_")]
    failed = 0
    for name in names:
        try:
            globals()[name]()
            print(f"PASS {name}")
        except Exception:
            failed += 1
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"{len(names) - failed}/{len(names)} passed")
    raise SystemExit(1 if failed else 0)
