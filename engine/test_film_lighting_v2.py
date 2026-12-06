"""Tests for film_lighting value layering / low-sun / night (v2).

Run: python3 -m pytest test_film_lighting_v2.py
or: python3 test_film_lighting_v2.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_lighting import (  # noqa: E402
    LOW_SUN, NIGHT_LIGHT, VALUE_LAYERS, low_sun, night_lighting,
    value_layering,
)


def _frame():
    # Left: near-white core; middle: saturated red body;
    # right: dark rim. 30x90, three bands.
    f = np.zeros((30, 90, 3), dtype=np.uint8)
    f[:, :30] = (250, 245, 240)   # white-hot core
    f[:, 30:60] = (200, 40, 30)   # saturated red body
    f[:, 60:] = (20, 25, 30)      # dark rim
    return f


def test_value_layer_thresholds():
    assert VALUE_LAYERS["core_threshold"] == 0.85
    assert VALUE_LAYERS["rim_threshold"] == 0.35
    assert VALUE_LAYERS["body_saturation"] == 1.25
    assert VALUE_LAYERS["rim_darken"] == 0.75


def test_value_layering_core_stays_white():
    out = value_layering(_frame())
    assert out.shape == _frame().shape
    core = out[:, :30].astype(float).mean()
    assert core >= 248.0  # white-hot core is lifted toward white


def test_value_layering_body_gains_saturation():
    f = _frame()
    out = value_layering(f)
    # Saturated body: red channel grows relative to green/blue.
    before = f[:, 30:60].astype(float)
    after = out[:, 30:60].astype(float)
    before_spread = before[..., 0].mean() - before[..., 1].mean()
    after_spread = after[..., 0].mean() - after[..., 1].mean()
    assert after_spread > before_spread


def test_value_layering_rim_darkens():
    f = _frame()
    out = value_layering(f)
    assert out[:, 60:].astype(float).mean() < f[:, 60:].astype(float).mean()
    assert out[:, 60:].astype(float).mean() <= 30 * 0.75 + 1.0


def test_value_layering_strength_zero_is_identity():
    f = _frame()
    assert np.array_equal(value_layering(f, strength=0.0), f)


def test_low_sun_constants_and_warmth():
    assert LOW_SUN["tint"] == (1.14, 0.86, 0.58)
    assert LOW_SUN["sun_elevation_deg"] == 8.0
    assert LOW_SUN["colour_temp_k"] == 3200
    f = np.full((40, 40, 3), 150, dtype=np.uint8)
    out = low_sun(f)
    # Warm: red rises relative to blue.
    assert out[..., 0].astype(float).mean() > out[..., 2].astype(float).mean()
    # Warmth grows toward the bottom of the frame.
    assert out[-1, :, 0].astype(float).mean() > \
        out[0, :, 0].astype(float).mean()


def test_low_sun_strength_zero_is_identity():
    f = np.full((20, 20, 3), 150, dtype=np.uint8)
    assert np.array_equal(low_sun(f, strength=0.0), f)


def test_night_lighting_constants_and_cool_dark():
    assert NIGHT_LIGHT["tint"] == (0.58, 0.68, 1.02)
    assert NIGHT_LIGHT["colour_temp_k"] == 7000
    f = np.full((40, 40, 3), 150, dtype=np.uint8)
    out = night_lighting(f)
    # Cool and dark: blue is the strongest channel, mean well below 150.
    assert out[..., 2].astype(float).mean() > out[..., 0].astype(float).mean()
    assert out.astype(float).mean() < 110.0
    # Moonlight from above: the top stays brighter than the bottom.
    assert out[0, :, :].astype(float).mean() > \
        out[-1, :, :].astype(float).mean()


def test_night_lighting_strength_zero_is_identity():
    f = np.full((20, 20, 3), 150, dtype=np.uint8)
    assert np.array_equal(night_lighting(f, strength=0.0), f)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
