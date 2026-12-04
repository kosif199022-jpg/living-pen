"""Tests for film_character. Run: python3 -m pytest test_film_character.py
or: python3 test_film_character.py"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_character import (apply_squash_stretch, arm_wave_angle,
                            bird_on_c_curve, blink_open,
                            breathing_stretch, draw_bird, draw_walker,
                            head_turn_offset, walk_cycle_phase,
                            walk_position)


def test_walker_sprite_shape_and_alpha():
    s = draw_walker(phase=0.0)
    assert s.shape == (260, 200, 4) and s.dtype == np.uint8
    assert s[..., 3].max() == 255  # opaque pixels exist
    assert s[..., 3].min() == 0   # transparent background exists


def test_walker_phases_differ():
    a = draw_walker(phase=0.0)
    b = draw_walker(phase=0.25)
    assert not np.array_equal(a, b)


def test_walk_cycle_phase_wraps():
    assert walk_cycle_phase(0.0) == 0.0
    assert abs(walk_cycle_phase(0.5) - 0.5) < 1e-9  # half a cycle at 0.5 s
    assert abs(walk_cycle_phase(1.0) - 0.0) < 1e-9  # full cycle at 1 s


def test_walk_position_linear():
    assert walk_position(0.0, -100, 50) == -100.0
    assert walk_position(2.0, -100, 50) == 0.0


def test_breathing_stretch_oscillates_and_neutral_at_zero():
    assert abs(breathing_stretch(0.0) - 1.0) < 1e-9
    assert breathing_stretch(1.0, 0.25, 0.06) > 1.0  # in-breath at 1s
    assert breathing_stretch(3.0, 0.25, 0.06) < 1.0  # out-breath at 3s


def test_squash_stretch_keeps_area_and_feet():
    s = draw_walker(phase=0.0)
    out = apply_squash_stretch(s, 1.2)
    assert out.shape == s.shape
    # Feet stay planted: bottom rows still contain opaque pixels.
    assert out[-1, :, 3].max() > 0 or out[-5:, :, 3].max() > 0
    # Area (opaque pixel count) is roughly preserved.
    before = int((s[..., 3] > 0).sum())
    after = int((out[..., 3] > 0).sum())
    assert abs(after - before) / before < 0.15


def test_squash_stretch_rejects_nonpositive():
    try:
        apply_squash_stretch(draw_walker(), 0.0)
    except ValueError:
        return
    raise AssertionError("zero stretch accepted")


def test_blink_schedule():
    assert blink_open(0.5, [1.0, 3.0])
    assert not blink_open(1.05, [1.0, 3.0])
    assert blink_open(1.2, [1.0, 3.0])
    assert not blink_open(3.0, [1.0, 3.0])


def test_head_turn_offset_clamped():
    assert head_turn_offset(1.0) == 5.0
    assert head_turn_offset(-1.0) == -5.0
    assert head_turn_offset(99.0) == 5.0
    assert head_turn_offset(0.0) == 0.0


def test_arm_wave_angle_oscillates():
    assert abs(arm_wave_angle(0.0)) < 1e-9
    assert abs(arm_wave_angle(0.125) - 18.0) < 1e-9


def test_bird_sprite_and_c_curve():
    bird = draw_bird(wing_phase=0.25)
    assert bird.shape == (64, 64, 4)
    assert bird[..., 3].max() == 255
    x0, y0, _ = bird_on_c_curve(0.0, 3.0, (1080, 1920))
    x1, y1, _ = bird_on_c_curve(3.0, 3.0, (1080, 1920))
    assert x1 > x0  # flies left to right
    xm, ym, _ = bird_on_c_curve(1.5, 3.0, (1080, 1920))
    assert ym < y0 and ym < y1  # arcs up in the middle (C-curve)


def test_blink_changes_sprite():
    open_s = draw_walker(phase=0.0, blink=False)
    shut_s = draw_walker(phase=0.0, blink=True)
    assert not np.array_equal(open_s, shut_s)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
