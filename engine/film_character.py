"""Living Pen — film_character: procedural character animation.

Simple original figures (a walker, a bird) animated as NumPy RGBA
sprites, built from the engine's own rules:

- walk cycle: legs and arms swing on a sine phase (two steps per cycle),
  the body bobs on the same phase — the action line of the walk is the
  S-curve from ``gesture.sigmoid_action_line``.
- idle breathing: squash & stretch with area preserved, using
  ``squash_stretch.deform_axes`` — the body stretches tall on the
  in-breath and settles on the out-breath.
- head turn: the head is squeezed horizontally and its features
  re-seated, so the turn reads without redrawing the figure.
- arm wave: one arm raised and swung on a sine.
- blink: the eyes close for a short window on a schedule.

All drawing is from scratch with Pillow on an RGBA canvas; figures are
deliberately simple geometric originals — no likeness of any real
person or of the user's two characters. Everything is deterministic:
the same (t, params) always gives the same sprite.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from gesture import sigmoid_action_line
from motion_tracks import sample as _sample_track
from squash_stretch import deform_axes

__all__ = [
    "WALKER_PALETTE",
    "draw_walker",
    "walk_cycle_phase",
    "walk_position",
    "breathing_stretch",
    "apply_squash_stretch",
    "head_turn_offset",
    "draw_bird",
    "bird_on_c_curve",
    "blink_open",
    "arm_wave_angle",
]

# A plain, original walker: teal tunic, ochre head, dark legs.
WALKER_PALETTE = {
    "skin": (232, 190, 150, 255),
    "tunic": (38, 120, 118, 255),
    "legs": (52, 52, 60, 255),
    "shoes": (120, 60, 40, 255),
    "outline": (28, 28, 32, 255),
}

# Sprite canvas is 200x260 (w x h); the walker's feet sit at y=250.
_SPRITE_W, _SPRITE_H = 200, 260
_GROUND_Y = 250
_HIP = (100, 150)
_SHOULDER = (100, 100)
_HEAD_C = (100, 62)
_HEAD_R = 26


def walk_cycle_phase(t, steps_per_second=2.0):
    """Walk phase in [0, 1): one full cycle is two steps."""
    return (float(t) * float(steps_per_second) / 2.0) % 1.0


def walk_position(t, start_x, speed_px_s):
    """Horizontal position of a walker moving at constant speed."""
    return float(start_x) + float(speed_px_s) * float(t)


def breathing_stretch(t, breaths_per_second=0.25, amount=0.06):
    """Squash-and-stretch factor for idle breathing at time *t*.

    1.0 is neutral; >1 is stretched tall (in-breath), <1 is settled.
    Uses the area-preserving rule: the companion width factor is
    ``1 / stretch`` (see ``squash_stretch.deform_axes``).
    """
    return 1.0 + float(amount) * math.sin(
        2.0 * math.pi * float(breaths_per_second) * float(t))


def _limb_points(origin, angle_deg, length):
    """End point of a limb of *length* swung *angle_deg* from vertical."""
    a = math.radians(float(angle_deg))
    return (origin[0] + length * math.sin(a),
            origin[1] + length * math.cos(a))


def draw_walker(phase=0.0, blink=False, wave=False, head_turn=0.0,
                palette=None):
    """Draw the walker sprite at walk *phase* in [0, 1).

    *blink* closes the eyes, *wave* raises the right arm in a wave,
    *head_turn* in [-1, 1] turns the head (features shift, head
    squeezes). Returns a ``uint8`` RGBA array, 260 rows x 200 cols.
    The walker's ground contact point is the bottom centre.
    """
    pal = dict(WALKER_PALETTE)
    if palette:
        pal.update(palette)
    img = Image.new("RGBA", (_SPRITE_W, _SPRITE_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    out = pal["outline"]
    # The S-curve action line of the walk: body lean follows it.
    _, s_line = sigmoid_action_line(11)
    lean = (float(s_line[5]) - 0.5) * 8.0  # small, signed lean in px
    hip = (_HIP[0] + lean, _HIP[1])
    shoulder = (_SHOULDER[0] + lean, _SHOULDER[1])

    swing = math.sin(2.0 * math.pi * float(phase))
    leg_swing_deg = 28.0
    arm_swing_deg = 20.0
    bob = 3.0 * abs(math.cos(2.0 * math.pi * float(phase)))

    # Legs (back leg first so the front leg draws over it).
    for sign, colour in ((-1, pal["legs"]), (1, pal["legs"])):
        knee = _limb_points(hip, sign * swing * leg_swing_deg, 52)
        foot = _limb_points(knee, sign * swing * leg_swing_deg * 0.5, 48)
        d.line([hip, knee, foot], fill=colour, width=11)
        d.ellipse([foot[0] - 9, foot[1] - 5, foot[0] + 11, foot[1] + 5],
                  fill=pal["shoes"], outline=out, width=2)
    # Body: tunic, slightly bobbing.
    top = (shoulder[0], shoulder[1] - bob)
    d.line([top, hip], fill=pal["tunic"], width=34)
    d.ellipse([top[0] - 20, top[1] - 6, top[0] + 20, top[1] + 26],
              fill=pal["tunic"], outline=out, width=2)
    # Arms.
    if wave:
        # Right arm raised, waving; left arm rests.
        ang = arm_wave_angle(phase)
        hand = _limb_points((shoulder[0] + 16, top[1] + 8), -55 + ang, 46)
        d.line([(shoulder[0] + 16, top[1] + 8), hand], fill=pal["tunic"],
               width=10)
        d.ellipse([hand[0] - 6, hand[1] - 6, hand[0] + 6, hand[1] + 6],
                  fill=pal["skin"], outline=out, width=2)
        d.line([(shoulder[0] - 16, top[1] + 8),
                (shoulder[0] - 24, top[1] + 44)], fill=pal["tunic"],
               width=10)
    else:
        for sign in (-1, 1):
            hand = _limb_points(
                (shoulder[0] + sign * 16, top[1] + 8),
                -sign * swing * arm_swing_deg, 46)
            d.line([(shoulder[0] + sign * 16, top[1] + 8), hand],
                   fill=pal["tunic"], width=10)
            d.ellipse([hand[0] - 6, hand[1] - 6, hand[0] + 6, hand[1] + 6],
                      fill=pal["skin"], outline=out, width=2)
    # Head, turned by head_turn in [-1, 1].
    turn = max(-1.0, min(1.0, float(head_turn)))
    hc = (_HEAD_C[0] + turn * 6.0, _HEAD_C[1] - bob)
    rx = _HEAD_R * (1.0 - 0.18 * abs(turn))
    d.ellipse([hc[0] - rx, hc[1] - _HEAD_R, hc[0] + rx, hc[1] + _HEAD_R],
              fill=pal["skin"], outline=out, width=2)
    # Eyes: dots, or a line when blinking.
    for ex in (-9, 9):
        exx = hc[0] + ex + turn * 5.0
        ey = hc[1] - 4
        if blink:
            d.line([(exx - 5, ey), (exx + 5, ey)], fill=out, width=2)
        else:
            d.ellipse([exx - 3, ey - 3, exx + 3, ey + 3], fill=out)
    # Mouth.
    d.arc([hc[0] - 8 + turn * 3, hc[1] + 6, hc[0] + 8 + turn * 3,
           hc[1] + 16], start=0, end=180, fill=out, width=2)
    return np.asarray(img)


def apply_squash_stretch(sprite, stretch):
    """Deform an RGBA sprite vertically by *stretch*, area preserved.

    Uses ``squash_stretch.deform_axes`` for the factors, then a Pillow
    affine scale about the sprite's ground point (bottom centre), so
    the feet stay planted. Returns a new RGBA array, same size.
    """
    s = float(stretch)
    if s <= 0:
        raise ValueError("stretch must be positive")
    a, b = deform_axes(1.0, 1.0, s)
    sx, sy = a, b  # width factor, height factor (area preserved)
    img = Image.fromarray(np.asarray(sprite))
    w, h = img.size
    # Scale about the ground point: new = ground + (old - ground) * f.
    # Pillow affine maps output -> input, so invert the factors.
    gx, gy = w / 2.0, h - 1.0
    a11, a22 = 1.0 / sx, 1.0 / sy
    coeffs = (a11, 0.0, gx - a11 * gx,
              0.0, a22, gy - a22 * gy)
    out = img.transform((w, h), Image.AFFINE, coeffs,
                        resample=Image.BICUBIC)
    return np.asarray(out)


def head_turn_offset(head_turn, base_x=0.0):
    """Feature x-offset (px) for a head turn in [-1, 1]."""
    turn = max(-1.0, min(1.0, float(head_turn)))
    return base_x + turn * 5.0


def blink_open(t, blink_times, blink_duration=0.12):
    """True when the eyes are open at time *t*.

    *blink_times* is a list of blink start times (seconds); the eyes
    are closed for *blink_duration* after each start.
    """
    t = float(t)
    for start in blink_times:
        if float(start) <= t < float(start) + float(blink_duration):
            return False
    return True


def arm_wave_angle(phase):
    """Wave angle (degrees) of the raised hand at walk *phase*."""
    return 18.0 * math.sin(2.0 * math.pi * float(phase) * 2.0)


def draw_bird(wing_phase=0.0, size=64, colour=(40, 40, 48, 255)):
    """A small procedural bird sprite (body + two flapping wings).

    *wing_phase* in [0, 1) drives the flap: wings up at 0.25, down at
    0.75. Returns a ``uint8`` RGBA array, *size* x *size*.
    """
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size / 2.0, size / 2.0
    flap = math.sin(2.0 * math.pi * float(wing_phase))
    # Wings first (behind the body).
    for sign in (-1, 1):
        tip_y = cy - 14 - sign * 0  # wings rise/fall together
        tip_y = cy - 10 - flap * 14
        d.polygon([(cx - 6 * sign, cy - 2),
                   (cx - 26 * sign, tip_y),
                   (cx - 4 * sign, cy + 6)],
                  fill=colour)
    # Body: a slim ellipse with a tail and a beak.
    d.ellipse([cx - 16, cy - 6, cx + 16, cy + 6], fill=colour)
    d.polygon([(cx - 16, cy - 2), (cx - 28, cy - 8), (cx - 28, cy + 4)],
              fill=colour)
    d.polygon([(cx + 16, cy - 2), (cx + 24, cy + 1), (cx + 16, cy + 3)],
              fill=(214, 148, 60, 255))
    d.ellipse([cx + 8, cy - 4, cx + 11, cy - 1], fill=(255, 255, 255, 255))
    return np.asarray(img)


def bird_on_c_curve(t, duration, frame_size, margin=0.08):
    """Bird position on a C-curve across the frame at time *t*.

    The flight path is the C-curve from ``gesture.c_curve_points``
    (one-signed curvature — a single smooth bend, like a bird rising
    then settling). Returns ``(x, y)`` in pixels and the path tangent
    angle in degrees. *frame_size* is ``(width, height)``.
    """
    from gesture import c_curve_points

    w, h = float(frame_size[0]), float(frame_size[1])
    frac = max(0.0, min(1.0, float(t) / float(duration)))
    xs, ys = c_curve_points(200, centre=(0.5, 0.42), radius=0.42,
                            start_deg=-160.0, end_deg=-20.0)
    # Map curve space to the frame: x sweeps left->right, y is sky band.
    x = margin * w + frac * (1.0 - 2.0 * margin) * w
    idx = min(199, max(0, int(frac * 199)))
    y = h * (0.08 + float(ys[idx]) * 0.5)
    # Tangent angle from neighbouring curve points.
    i0 = max(0, idx - 2)
    i1 = min(199, idx + 2)
    dx = xs[i1] - xs[i0]
    dy = ys[i1] - ys[i0]
    angle = math.degrees(math.atan2(-dy, dx)) if (dx or dy) else 0.0
    return x, y, angle
