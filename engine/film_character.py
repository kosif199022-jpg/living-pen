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
from motion_tracks import underdamped_spring as _underdamped_spring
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
    # Pose-grid spring player (open-3d-skills cursor-rig model).
    "BEAN_HEAD",
    "POSE_GRID",
    "bean_head_ellipse",
    "pose_spring_settle",
    "pose_at_time",
    "pose_grid_player",
    "live_blink_schedule",
    "blink_open_live",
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


# ---------------------------------------------------------------------------
# Pose-grid spring player.
#
# Modelled on the cursor-rig pose-grid + spring player from the
# open-3d-skills study: whole contact poses are drawn first and held in
# a grid; the player springs a pose into place after each cut, and
# poses switch by CUT — never crossfade (a crossfade between two
# contact poses reads as a melt, not a move). Blinks are live: a
# deterministic schedule, not a fixed timer.
# ---------------------------------------------------------------------------

# Bean-head proportions: the head is a bean — taller than wide, with
# the cheek bulge low. Width/height ratio 0.84; the head is 1 unit of
# a 7.5-unit figure (head 1, neck 0.25, torso 2.5, legs 3.75).
BEAN_HEAD = {"width_height_ratio": 0.84, "cheek_bulge": 0.18,
             "head_units": 1.0, "neck_units": 0.25,
             "torso_units": 2.5, "legs_units": 3.75,
             "figure_units": 7.5}


def bean_head_ellipse(head_height):
    """Bean-head ellipse radii (rx, ry) for a head of *head_height* px.

    ry is half the height; rx is 0.84 * ry (the bean is taller than
    wide); the cheek bulge (0.18 of the height) sits below centre.
    """
    h = float(head_height)
    if h <= 0:
        raise ValueError("head_height must be positive")
    ry = h / 2.0
    rx = BEAN_HEAD["width_height_ratio"] * ry
    return rx, ry


# Pose grid: whole contact poses as joint-angle dicts (degrees).
# Keys are the pose's joints; values are the pose's angles.
POSE_GRID = {
    "idle": {"leg_l": 0.0, "leg_r": 0.0, "arm_l": 0.0, "arm_r": 0.0,
             "lean": 0.0, "head": 0.0},
    "walk-a": {"leg_l": 28.0, "leg_r": -28.0, "arm_l": -20.0,
               "arm_r": 20.0, "lean": 4.0, "head": 0.0},
    "walk-b": {"leg_l": -28.0, "leg_r": 28.0, "arm_l": 20.0,
               "arm_r": -20.0, "lean": 4.0, "head": 0.0},
    "wave": {"leg_l": 0.0, "leg_r": 0.0, "arm_l": 0.0, "arm_r": -125.0,
             "lean": 0.0, "head": 8.0},
    "point": {"leg_l": 0.0, "leg_r": 0.0, "arm_l": 0.0, "arm_r": -90.0,
              "lean": 6.0, "head": 12.0},
    "reach": {"leg_l": 10.0, "leg_r": -10.0, "arm_l": -70.0,
              "arm_r": -70.0, "lean": 10.0, "head": -6.0},
    "crouch": {"leg_l": 55.0, "leg_r": 55.0, "arm_l": 25.0,
               "arm_r": 25.0, "lean": 18.0, "head": -10.0},
    "look-up": {"leg_l": 0.0, "leg_r": 0.0, "arm_l": 0.0, "arm_r": 0.0,
                "lean": -8.0, "head": -18.0},
}


def pose_spring_settle(t_since_cut, stiffness=200.0, damping=12.0,
                       mass=0.6, overshoot=0.08):
    """Settle factor of a pose after a cut, at *t_since_cut* seconds.

    An under-damped spring from 1 + *overshoot* (the pose lands
    slightly big) settling to exactly 1.0. At t = 0 the factor is
    1 + overshoot; it overshoots below 1 once (under-damped) and then
    converges. Multiply the pose's scale by this factor — the pose
    itself never blends toward another pose.
    """
    if float(t_since_cut) < 0:
        raise ValueError("t_since_cut must be non-negative")
    # Spring from x0 = 1 + overshoot toward target 1.0.
    return _underdamped_spring(float(t_since_cut), 1.0, stiffness,
                               damping, mass, x0=1.0 + float(overshoot),
                               v0=0.0)


def pose_at_time(grid, schedule, t):
    """The pose active at time *t*, by CUT — never crossfade.

    ``grid`` maps pose names to joint dicts; ``schedule`` is a list of
    ``(start_s, pose_name)`` sorted by start. Returns ``(pose_name,
    joints, t_since_cut)``: the joints are the pose's own values
    exactly (a cut jumps, it does not blend). Raises KeyError for an
    unknown pose name and ValueError when *t* precedes the schedule.
    """
    t = float(t)
    if not schedule:
        raise ValueError("schedule must not be empty")
    current = None
    cut_at = None
    for start, name in sorted(schedule, key=lambda s: float(s[0])):
        if float(start) <= t:
            current = name
            cut_at = float(start)
        else:
            break
    if current is None:
        raise ValueError("time %.2f precedes the first pose" % t)
    if current not in grid:
        raise KeyError("unknown pose %r" % (current,))
    return current, dict(grid[current]), t - cut_at


def pose_grid_player(grid, schedule, t, stiffness=200.0, damping=12.0,
                     mass=0.6):
    """Play the pose grid at time *t*: cut to the pose, spring-settle it.

    Returns ``{"pose", "joints", "settle", "t_since_cut"}`` — the
    joints are the cut pose's exact values and ``settle`` is the
    spring factor from :func:`pose_spring_settle` (1.0 once settled).
    """
    name, joints, since = pose_at_time(grid, schedule, t)
    settle = pose_spring_settle(since, stiffness, damping, mass)
    return {"pose": name, "joints": joints, "settle": settle,
            "t_since_cut": since}


def live_blink_schedule(duration_s, seed=7, min_gap=2.5, max_gap=5.5):
    """Deterministic live blink schedule for *duration_s* seconds.

    Blink starts are drawn from a seeded RNG (uniform gaps between
    *min_gap* and *max_gap* seconds) — live, irregular blinks, but
    the same seed always gives the same schedule. Returns a list of
    start times in seconds.
    """
    import random

    total = float(duration_s)
    if total <= 0:
        raise ValueError("duration must be positive")
    if not (0 < float(min_gap) <= float(max_gap)):
        raise ValueError("blink gaps must satisfy 0 < min <= max")
    rng = random.Random(seed)
    times = []
    t = rng.uniform(float(min_gap), float(max_gap))
    while t < total:
        times.append(round(t, 3))
        t += rng.uniform(float(min_gap), float(max_gap))
    return times


def blink_open_live(t, duration_s, seed=7, blink_duration=0.12):
    """True when the eyes are open at time *t*, on the live schedule."""
    return blink_open(t, live_blink_schedule(duration_s, seed=seed),
                      blink_duration=blink_duration)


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


def shot_cache_plan(shots, cache=None):
    """Decide which shots must re-render (content-hash cache model).

    *shots* is a list of dicts each with ``id`` and JSON-able ``inputs``
    (script line, character, camera, timing...).  *cache* maps shot id
    to the hash stored from the previous render.  A shot re-renders
    only when its input hash differs from the cached one, so editing
    one line re-renders one shot, not the film.  Returns per-shot
    ``{id, hash, action}`` plus render/reuse counts.
    """
    import hashlib
    import json

    cache = cache or {}
    plan, render, reuse = [], 0, 0
    for shot in shots:
        blob = json.dumps(shot.get("inputs", {}), sort_keys=True,
                          default=str).encode()
        digest = hashlib.sha256(blob).hexdigest()[:16]
        action = "reuse" if cache.get(shot["id"]) == digest else "render"
        render += action == "render"
        reuse += action == "reuse"
        plan.append({"id": shot["id"], "hash": digest, "action": action})
    return {"plan": plan, "render": render, "reuse": reuse}


def silhouette_iou(mask_a, mask_b, warn_above=0.85):
    """Intersection-over-union of two character silhouettes.

    Two characters on screen together should read as different shapes;
    a high IoU means their outlines are near-identical and viewers may
    confuse them.  Masks are nested 0/1 (or bool) rows of equal shape.
    Returns the IoU score and whether it warns.
    """
    rows_a = [list(r) for r in mask_a]
    rows_b = [list(r) for r in mask_b]
    if len(rows_a) != len(rows_b) or any(
            len(a) != len(b) for a, b in zip(rows_a, rows_b)):
        raise ValueError("silhouette masks must have equal shape")
    inter = union = 0
    for ra, rb in zip(rows_a, rows_b):
        for a, b in zip(ra, rb):
            inter += bool(a) and bool(b)
            union += bool(a) or bool(b)
    iou = inter / union if union else 1.0
    return {"iou": round(iou, 4), "warn": iou > warn_above,
            "distinct": iou <= warn_above}


# --- Layered avatar parts + scripted idle (from-scratch model) ---
# A 2D avatar is separated parts (hair/eyes/mouth/clothing...) each with
# a measured anchor, drawn back-to-front and deformed per frame; when
# no driver (pointer/tracking) is present a scripted idle loop keeps
# it alive and must return exactly to its start pose to loop cleanly.
AVATAR_PARTS = ("back_hair", "body", "clothing", "face", "eyes",
                "mouth", "front_hair", "accessory")


def avatar_part_plan(parts, canvas=(1080, 1920)):
    """Validate/order layered avatar parts by their measured anchors.

    *parts* maps part name -> {anchor:(x,y) in 0..1 canvas fractions,
    sway:0..1 how much it follows head motion}. Required parts are
    body/face/eyes/mouth; unknown names, missing required parts and
    out-of-canvas anchors are errors. Returns draw order (back to
    front) with per-part anchor pixels and sway.
    """
    if not isinstance(parts, dict) or not parts:
        raise ValueError("parts must be a non-empty dict")
    unknown = sorted(set(parts) - set(AVATAR_PARTS))
    if unknown:
        raise ValueError(f"unknown avatar parts: {unknown}")
    missing = [p for p in ("body", "face", "eyes", "mouth")
               if p not in parts]
    if missing:
        raise ValueError(f"missing required avatar parts: {missing}")
    w, h = canvas
    if w <= 0 or h <= 0:
        raise ValueError("canvas must be positive")
    plan = []
    for name in AVATAR_PARTS:
        if name not in parts:
            continue
        spec = parts[name] or {}
        ax, ay = spec.get("anchor", (0.5, 0.5))
        sway = spec.get("sway", 0.0)
        if not (0 <= ax <= 1 and 0 <= ay <= 1 and 0 <= sway <= 1):
            raise ValueError(f"part {name}: anchor/sway out of range")
        plan.append({"part": name, "anchor_px": (round(ax * w, 2),
                                                 round(ay * h, 2)),
                     "sway": sway})
    return {"draw_order": [p["part"] for p in plan], "parts": plan,
            "canvas": (w, h)}


def avatar_idle_pose(t, loop_s=14.0):
    """Deterministic scripted idle pose at time *t* (seconds).

    Head turn/gaze/breath are whole-cycle sines over *loop_s*, so
    pose(0) == pose(loop_s) exactly and the loop never jumps; gaze
    leads the head slightly. Values are -1..1 (breath 0..1).
    """
    if loop_s <= 0 or not math.isfinite(t) or t < 0:
        raise ValueError("need finite t >= 0 and loop_s > 0")
    phase = 2 * math.pi * (t % loop_s) / loop_s
    return {
        "head_turn": round(0.6 * math.sin(phase), 6),
        "gaze_x": round(0.8 * math.sin(phase + 0.5), 6),
        "gaze_y": round(0.3 * math.sin(2 * phase), 6),
        "breath": round(0.5 + 0.5 * math.sin(4 * phase), 6),
        "sway": round(0.4 * math.sin(phase - 0.8), 6),
    }


# --- Manual face points + timeline motion events (from-scratch model) ---
# When automatic face layering fails, three hand-placed points (left
# eye, right eye, mouth) are enough to continue — but only if their
# geometry is plausible. Timeline motions (blink / lean / sway) are
# placed events that depart from and return to the natural pose.
TIMELINE_MOTIONS = ("blink", "lean", "sway")


def face_anchor_check(left_eye, right_eye, mouth):
    """Validate hand-placed face points (0..1 canvas fractions).

    Eyes must be roughly level and separated, the mouth below the eye
    line and between the eyes horizontally. Returns measured ratios
    (eye separation, mouth drop in eye-separations) for rig scaling.
    """
    pts = {"left_eye": left_eye, "right_eye": right_eye, "mouth": mouth}
    for name, (x, y) in pts.items():
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f"{name} outside canvas")
    (lx, ly), (rx, ry), (mx, my) = left_eye, right_eye, mouth
    if lx >= rx:
        raise ValueError("left eye must be left of right eye")
    sep = rx - lx
    if sep < 0.05:
        raise ValueError("eyes too close together")
    if abs(ly - ry) > 0.35 * sep:
        raise ValueError("eyes not roughly level")
    eye_y = (ly + ry) / 2
    if my <= eye_y:
        raise ValueError("mouth must be below the eye line")
    if not lx - 0.25 * sep <= mx <= rx + 0.25 * sep:
        raise ValueError("mouth not between the eyes")
    return {"eye_separation": round(sep, 4),
            "mouth_drop_ratio": round((my - eye_y) / sep, 4),
            "centre_x": round((lx + rx) / 2, 4)}


def timeline_motion_value(events, t):
    """Pose offsets at time *t* from placed timeline motion events.

    *events* is a list of {kind, at, duration, amount}; each event is
    a smooth bump (0 before, peak mid-event, 0 after) so the pose is
    natural outside events. Same-kind overlaps are an error (two
    blinks at once is a placement mistake, not a stronger blink).
    """
    if not math.isfinite(t) or t < 0:
        raise ValueError("need finite t >= 0")
    out = {k: 0.0 for k in TIMELINE_MOTIONS}
    spans = {k: [] for k in TIMELINE_MOTIONS}
    for ev in events:
        kind, at = ev.get("kind"), ev.get("at", 0.0)
        dur, amount = ev.get("duration", 0.3), ev.get("amount", 1.0)
        if kind not in TIMELINE_MOTIONS:
            raise ValueError(f"unknown timeline motion: {kind}")
        if at < 0 or dur <= 0 or not 0 < amount <= 1:
            raise ValueError(f"bad {kind} event timing/amount")
        for s, e in spans[kind]:
            if at < e and s < at + dur:
                raise ValueError(f"overlapping {kind} events")
        spans[kind].append((at, at + dur))
        if at <= t < at + dur:
            u = (t - at) / dur
            out[kind] = round(amount * math.sin(math.pi * u) ** 2, 6)
    return out


# --- Mesh-avatar rigging model (studied 2026-12-06, from scratch) ---
# Before rigging an illustration, prove the placer reads coordinates
# accurately on known grid points; after rigging, review fixed poses
# on one contact sheet before trusting the avatar.
POSE_REVIEW_POSES = ("rest", "blink", "talk", "head_left", "head_right",
                     "head_tilt", "breath", "hair_sway")


def coordinate_accuracy_check(readings, max_error=0.01):
    """Gate rig placement on measured coordinate-reading accuracy.

    *readings* is a list of (known, read) (x, y) canvas-fraction pairs
    from a zoomed grid. Returns mean/max error and whether every read
    is within *max_error*; a placer that cannot read the grid must not
    place rig points.
    """
    if not readings:
        raise ValueError("need at least one reading")
    if not 0 < max_error <= 0.25:
        raise ValueError("max_error must be in (0, 0.25]")
    errs = []
    for known, read in readings:
        for pt in (known, read):
            if not (0 <= pt[0] <= 1 and 0 <= pt[1] <= 1):
                raise ValueError("point outside canvas")
        errs.append(math.hypot(known[0] - read[0], known[1] - read[1]))
    return {"count": len(errs),
            "mean_error": round(sum(errs) / len(errs), 6),
            "max_error_seen": round(max(errs), 6),
            "passed": max(errs) <= max_error}


def pose_review_plan(poses=POSE_REVIEW_POSES, cols=4):
    """Contact-sheet plan for reviewing a rig in fixed poses.

    Each pose gets one cell (row, col) in reading order; unknown or
    duplicate poses are errors, and rest must be present as the
    comparison baseline.
    """
    if cols < 1:
        raise ValueError("cols must be >= 1")
    if "rest" not in poses:
        raise ValueError("rest pose is the required baseline")
    seen = set()
    cells = []
    for i, pose in enumerate(poses):
        if pose not in POSE_REVIEW_POSES:
            raise ValueError(f"unknown pose: {pose}")
        if pose in seen:
            raise ValueError(f"duplicate pose: {pose}")
        seen.add(pose)
        cells.append({"pose": pose, "row": i // cols, "col": i % cols})
    return {"cells": cells, "rows": (len(cells) + cols - 1) // cols,
            "cols": cols}


# --- Illustration-to-avatar scene model (studied 2026-12-06, from scratch) ---
# A full-scene illustration is split before rigging: clean background
# plate, character, foreground effects -- each layer rigged with its
# own motion, then composited back in that order. Outputs are an idle
# loop, a talk render against a voice track, or a packed web avatar.
ILLUSTRATION_LAYERS = ("background", "character", "foreground")
LAYER_MOTIONS = ("static", "drift", "sway", "rig", "particles")


def illustration_layer_plan(layers):
    """Validate a scene split into background/character/foreground.

    *layers* is a list of dicts {name, motion, clean_plate?}. Background
    and character are required, foreground optional; order must be
    back-to-front; a moving/rigged character needs a clean background
    plate behind it or the hole it leaves will show.
    """
    if not layers:
        raise ValueError("need at least background and character layers")
    names = [layer.get("name") for layer in layers]
    for name in names:
        if name not in ILLUSTRATION_LAYERS:
            raise ValueError(f"unknown layer: {name}")
    if len(set(names)) != len(names):
        raise ValueError("duplicate layer")
    for required in ("background", "character"):
        if required not in names:
            raise ValueError(f"missing {required} layer")
    order = [ILLUSTRATION_LAYERS.index(name) for name in names]
    if order != sorted(order):
        raise ValueError("layers must be back-to-front")
    plan = []
    for layer in layers:
        motion = layer.get("motion", "static")
        if motion not in LAYER_MOTIONS:
            raise ValueError(f"unknown motion: {motion}")
        plan.append({"name": layer["name"], "motion": motion,
                     "clean_plate": bool(layer.get("clean_plate", False))})
    char = plan[names.index("character")]
    back = plan[names.index("background")]
    if char["motion"] != "static" and not back["clean_plate"]:
        raise ValueError("moving character needs a clean background plate")
    return {"layers": plan, "composite_order": list(names)}


def avatar_output_plan(kind, duration_s=None, voice_s=None, loop_s=None):
    """Validate one avatar render output and its timing contract.

    idle_loop needs a positive seamless loop length; talk needs a
    voice track and renders exactly its length; packed_web is a
    duration-free packed avatar. Unknown kinds are errors.
    """
    if kind == "idle_loop":
        if not loop_s or loop_s <= 0:
            raise ValueError("idle_loop needs loop_s > 0")
        return {"kind": kind, "duration_s": float(loop_s), "seamless": True}
    if kind == "talk":
        if not voice_s or voice_s <= 0:
            raise ValueError("talk needs voice_s > 0")
        if duration_s is not None and abs(duration_s - voice_s) > 1e-9:
            raise ValueError("talk duration must equal the voice track")
        return {"kind": kind, "duration_s": float(voice_s),
                "seamless": False}
    if kind == "packed_web":
        if duration_s is not None or voice_s is not None or loop_s is not None:
            raise ValueError("packed_web takes no timing")
        return {"kind": kind, "duration_s": None, "seamless": False}
    raise ValueError(f"unknown output kind: {kind}")


INPUT_KINDS = ("bool", "number", "string", "trigger")


def state_machine_plan(inputs, states, transitions, entry):
    """Validate an interactive animation state machine (model only).

    *inputs*: {name: kind} with kind in INPUT_KINDS. *states*: list of
    names (or dicts {name, blend_input?} for a 1D blend state driven by
    a number input). *transitions*: dicts {from, to, when?, exit_time?,
    crossfade_s?} where *from* may be "any", *when* is (input, op,
    value) with op in ==/!=/>/>=/</<= (triggers only == True), and
    exit_time in [0,1] is the fraction of the source state that must
    play first. Entry must be a real state; every state must be
    reachable from entry or via an any-state transition.
    """
    if not inputs:
        raise ValueError("need at least one input")
    for name, kind in inputs.items():
        if kind not in INPUT_KINDS:
            raise ValueError(f"unknown input kind: {name}={kind}")
    names = []
    blends = {}
    for state in states:
        name = state["name"] if isinstance(state, dict) else state
        if name in names:
            raise ValueError(f"duplicate state: {name}")
        names.append(name)
        if isinstance(state, dict) and state.get("blend_input"):
            driver = state["blend_input"]
            if inputs.get(driver) != "number":
                raise ValueError(f"blend state {name} needs a number input")
            blends[name] = driver
    if entry not in names:
        raise ValueError(f"entry is not a state: {entry}")
    plan = []
    reachable = {entry}
    for tr in transitions:
        src, dst = tr.get("from"), tr.get("to")
        if src != "any" and src not in names:
            raise ValueError(f"unknown from-state: {src}")
        if dst not in names:
            raise ValueError(f"unknown to-state: {dst}")
        when = tr.get("when")
        if when is not None:
            inp, op, _val = when
            if inp not in inputs:
                raise ValueError(f"condition on unknown input: {inp}")
            if op not in ("==", "!=", ">", ">=", "<", "<="):
                raise ValueError(f"unknown condition op: {op}")
            if inputs[inp] == "trigger" and not (op == "==" and _val is True):
                raise ValueError("trigger condition must be == True")
            if inputs[inp] in ("bool", "string") and op not in ("==", "!="):
                raise ValueError(f"{inputs[inp]} input only supports ==/!=")
        exit_time = tr.get("exit_time")
        if exit_time is not None and not 0.0 <= exit_time <= 1.0:
            raise ValueError("exit_time must be a fraction in [0,1]")
        crossfade = float(tr.get("crossfade_s", 0.0))
        if crossfade < 0:
            raise ValueError("crossfade_s cannot be negative")
        plan.append({"from": src, "to": dst, "when": when,
                     "exit_time": exit_time, "crossfade_s": crossfade})
        if src == "any":
            reachable.add(dst)
    changed = True
    while changed:
        changed = False
        for tr in plan:
            if tr["from"] in reachable and tr["to"] not in reachable:
                reachable.add(tr["to"]); changed = True
    unreachable = [n for n in names if n not in reachable]
    if unreachable:
        raise ValueError(f"unreachable states: {unreachable}")
    return {"inputs": dict(inputs), "states": names, "blends": blends,
            "entry": entry, "transitions": plan}


def blend1d_weights(thresholds, value):
    """Weights for a 1D blend state: piecewise-linear between sorted
    thresholds, clamped at the ends, always summing to 1."""
    if len(thresholds) < 2:
        raise ValueError("need at least two blend thresholds")
    if list(thresholds) != sorted(thresholds) or len(set(thresholds)) != len(thresholds):
        raise ValueError("thresholds must be strictly increasing")
    weights = [0.0] * len(thresholds)
    if value <= thresholds[0]:
        weights[0] = 1.0
    elif value >= thresholds[-1]:
        weights[-1] = 1.0
    else:
        for i in range(len(thresholds) - 1):
            lo, hi = thresholds[i], thresholds[i + 1]
            if lo <= value <= hi:
                frac = (value - lo) / (hi - lo)
                weights[i], weights[i + 1] = 1.0 - frac, frac
                break
    return weights


def duplicate_frame_plan(frames, source_id, new_id):
    """Duplicate one frame as a fully independent copy (model only).

    *frames*: list of dicts {id, layers:{name: payload}}. The copy is
    inserted right after the source with a deep-copied layer map, so
    editing the duplicate never edits the original. Unknown source,
    duplicate ids, or a taken new_id are errors.
    """
    import copy as _copy
    ids = [f.get("id") for f in frames]
    if len(set(ids)) != len(ids) or None in ids:
        raise ValueError("frame ids must be present and unique")
    if source_id not in ids:
        raise ValueError(f"unknown source frame: {source_id}")
    if new_id in ids:
        raise ValueError(f"new frame id already taken: {new_id}")
    out = []
    for frame in frames:
        out.append({"id": frame["id"],
                    "layers": _copy.deepcopy(frame.get("layers", {}))})
        if frame["id"] == source_id:
            out.append({"id": new_id,
                        "layers": _copy.deepcopy(frame.get("layers", {}))})
    return out


def history_stack_plan(actions, capacity=50):
    """Simulate a bounded undo/redo history (model only).

    *actions*: list of ("push", label) / ("undo",) / ("redo",). A push
    after undo truncates the redo branch; capacity drops the oldest
    entries. Undo/redo past the ends are no-ops, reported as such.
    Returns {entries, cursor, current, log}.
    """
    if capacity < 1:
        raise ValueError("history capacity must be >= 1")
    entries, cursor, log = [], -1, []
    for action in actions:
        kind = action[0]
        if kind == "push":
            if len(action) != 2 or not action[1]:
                raise ValueError("push needs a label")
            entries = entries[:cursor + 1] + [action[1]]
            if len(entries) > capacity:
                entries = entries[-capacity:]
            cursor = len(entries) - 1
            log.append(("push", action[1]))
        elif kind in ("undo", "redo"):
            step = -1 if kind == "undo" else 1
            nxt = cursor + step
            if 0 <= nxt < len(entries):
                cursor = nxt
                log.append((kind, entries[cursor]))
            else:
                log.append((kind, None))
        else:
            raise ValueError(f"unknown history action: {kind}")
    return {"entries": entries, "cursor": cursor,
            "current": entries[cursor] if cursor >= 0 else None,
            "log": log}


def layer_timeline_plan(layers, duration_s):
    """Validate a layer-based timeline composition (model only).

    *layers*: list of dicts {name, start_s, end_s, visible=True,
    opacity=1.0, transform={x,y,z,rx,ry,rz,scale}}. Names unique;
    each window inside [0, duration_s] with end>start; opacity in
    0..1; scale > 0. Returns layers back-to-front (list order) with
    defaults filled and transform zero-filled. Invisible layers are
    kept and flagged, never dropped.
    """
    if duration_s <= 0:
        raise ValueError("duration_s must be > 0")
    if not layers:
        raise ValueError("need at least one layer")
    names = [l.get("name") for l in layers]
    if None in names or len(set(names)) != len(names):
        raise ValueError("layer names must be present and unique")
    out = []
    for layer in layers:
        start, end = layer.get("start_s", 0.0), layer.get("end_s", duration_s)
        if not (0 <= start < end <= duration_s):
            raise ValueError(f"layer {layer['name']}: bad window {start}..{end}")
        opacity = layer.get("opacity", 1.0)
        if not 0 <= opacity <= 1:
            raise ValueError(f"layer {layer['name']}: opacity must be 0..1")
        tr = dict(layer.get("transform") or {})
        unknown = set(tr) - {"x", "y", "z", "rx", "ry", "rz", "scale"}
        if unknown:
            raise ValueError(f"layer {layer['name']}: unknown transform {sorted(unknown)}")
        transform = {k: float(tr.get(k, 1.0 if k == "scale" else 0.0))
                     for k in ("x", "y", "z", "rx", "ry", "rz", "scale")}
        if transform["scale"] <= 0:
            raise ValueError(f"layer {layer['name']}: scale must be > 0")
        out.append({"name": layer["name"], "start_s": float(start),
                    "end_s": float(end), "visible": bool(layer.get("visible", True)),
                    "opacity": float(opacity), "transform": transform})
    return {"duration_s": float(duration_s), "layers": out}


def layer_state_at(plan, t):
    """Active visible layers at time *t*, back-to-front (model only).

    A layer is active on the half-open window [start_s, end_s), except
    the final instant duration_s where layers ending there still show.
    Returns [{name, opacity, transform, local_t}] with local_t the
    seconds since the layer started.
    """
    duration = plan["duration_s"]
    if not 0 <= t <= duration:
        raise ValueError("t outside timeline duration")
    active = []
    for layer in plan["layers"]:
        if not layer["visible"]:
            continue
        inside = layer["start_s"] <= t < layer["end_s"]
        final = t == duration and layer["end_s"] == duration and t >= layer["start_s"]
        if inside or final:
            active.append({"name": layer["name"], "opacity": layer["opacity"],
                           "transform": dict(layer["transform"]),
                           "local_t": float(t - layer["start_s"])})
    return active


def solo_visibility_plan(nodes, solo_names=()):
    """Effective visibility with Solo parents (model only).

    *nodes*: [{name, parent=None, visible=True}]. With no solo, a node
    shows only if it and every ancestor are visible. With solo names,
    a solo node and ALL its descendants show (descendants must never
    go missing under a solo parent), ancestors of a solo node show as
    containers, everything else hides; an explicit visible=False on a
    node itself still hides that node unless it is solo/descendant.
    Cycles, unknown parents/solos and duplicate names are errors.
    """
    names = [n.get("name") for n in nodes]
    if not nodes or None in names or len(set(names)) != len(names):
        raise ValueError("node names must be present and unique")
    by_name = {n["name"]: n for n in nodes}
    for n in nodes:
        parent = n.get("parent")
        if parent is not None and parent not in by_name:
            raise ValueError(f"node {n['name']}: unknown parent {parent}")
    solo = set(solo_names or ())
    unknown = solo - set(names)
    if unknown:
        raise ValueError(f"unknown solo nodes {sorted(unknown)}")

    def ancestors(name):
        seen, out, cur = set(), [], by_name[name].get("parent")
        while cur is not None:
            if cur in seen:
                raise ValueError(f"cycle at {cur}")
            seen.add(cur); out.append(cur)
            cur = by_name[cur].get("parent")
        return out

    anc = {name: ancestors(name) for name in names}
    shown = []
    for n in nodes:
        name = n["name"]
        if not solo:
            ok = bool(n.get("visible", True)) and all(
                by_name[a].get("visible", True) for a in anc[name])
        else:
            in_solo = name in solo or any(a in solo for a in anc[name])
            container = any(name in anc[s] for s in solo)
            ok = in_solo or (container and bool(n.get("visible", True)))
        if ok:
            shown.append(name)
    return {"shown": shown, "hidden": [n for n in names if n not in shown],
            "solo": sorted(solo)}


def editable_scene_plan(scene):
    """Validate a portable editable scene (model only).

    *scene*: {duration_s, layers:[{name, parent=None,
    keyframes:[{t, property, value}]}]}. Layer names unique, parents
    known, keyframe times inside the duration, properties from a
    known set, no duplicate (t, property) on a layer, and the whole
    scene must be JSON-serialisable so it can be saved and reopened
    elsewhere. Returns normalised layers (keyframes sorted by t)
    with layer/keyframe counts.
    """
    import json as _json
    duration = scene.get("duration_s")
    if not duration or duration <= 0:
        raise ValueError("duration_s must be > 0")
    layers = scene.get("layers") or []
    names = [l.get("name") for l in layers]
    if not layers or None in names or len(set(names)) != len(names):
        raise ValueError("layer names must be present and unique")
    known = {"x", "y", "rotation", "scale", "opacity"}
    out, total = [], 0
    for layer in layers:
        parent = layer.get("parent")
        if parent is not None and parent not in names:
            raise ValueError(f"layer {layer['name']}: unknown parent {parent}")
        seen, keys = set(), []
        for kf in layer.get("keyframes") or []:
            t, prop = kf.get("t"), kf.get("property")
            if t is None or not 0 <= t <= duration:
                raise ValueError(f"layer {layer['name']}: keyframe t outside duration")
            if prop not in known:
                raise ValueError(f"layer {layer['name']}: unknown property {prop}")
            if (t, prop) in seen:
                raise ValueError(f"layer {layer['name']}: duplicate keyframe {t}/{prop}")
            seen.add((t, prop))
            keys.append({"t": float(t), "property": prop, "value": kf.get("value")})
        keys.sort(key=lambda k: (k["t"], k["property"]))
        total += len(keys)
        out.append({"name": layer["name"], "parent": parent, "keyframes": keys})
    plan = {"duration_s": float(duration), "layers": out,
            "layer_count": len(out), "keyframe_count": total}
    try:
        _json.dumps(plan)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"scene is not portable JSON: {exc}") from exc
    return plan


def inbetween_plan(key_frames, total_frames):
    """Frame-by-frame inbetween schedule from hand-drawn keys (model only).

    *key_frames*: sorted unique 0-based frame numbers that are drawn
    by hand. Every other frame inside the key span is an inbetween
    with its neighbouring keys and blend t in (0,1); frames before
    the first / after the last key hold that key (reported as hold,
    never invented motion).
    """
    keys = list(key_frames or [])
    if not keys or keys != sorted(set(keys)):
        raise ValueError("key_frames must be non-empty, sorted and unique")
    if not isinstance(total_frames, int) or total_frames <= 0:
        raise ValueError("total_frames must be a positive int")
    if any(not isinstance(k, int) or not 0 <= k < total_frames for k in keys):
        raise ValueError("key frame outside total_frames")
    frames = []
    for f in range(total_frames):
        if f in keys:
            frames.append({"frame": f, "kind": "key", "from": f, "to": f, "t": 0.0})
        elif f < keys[0]:
            frames.append({"frame": f, "kind": "hold", "from": keys[0], "to": keys[0], "t": 0.0})
        elif f > keys[-1]:
            frames.append({"frame": f, "kind": "hold", "from": keys[-1], "to": keys[-1], "t": 0.0})
        else:
            lo = max(k for k in keys if k < f); hi = min(k for k in keys if k > f)
            frames.append({"frame": f, "kind": "inbetween", "from": lo, "to": hi,
                           "t": (f - lo) / (hi - lo)})
    return {"frames": frames, "key_count": len(keys),
            "inbetween_count": sum(1 for x in frames if x["kind"] == "inbetween"),
            "hold_count": sum(1 for x in frames if x["kind"] == "hold")}


def shared_timeline_plan(tracks, duration_s, fps):
    """Keyframe + drawing tracks sharing one timeline (model only).

    *tracks*: [{name, kind: keyframe|drawing, frames:[...]}] where
    frame numbers are on the shared fps grid inside duration_s.
    Both kinds may coexist in one document; names unique, kinds
    known, frames sorted/unique/in-range. Returns counts per kind
    and the shared total frame count.
    """
    if not duration_s or duration_s <= 0 or not fps or fps <= 0:
        raise ValueError("duration_s and fps must be > 0")
    total = int(round(duration_s * fps))
    names = [t.get("name") for t in tracks or []]
    if not tracks or None in names or len(set(names)) != len(names):
        raise ValueError("track names must be present and unique")
    out, counts = [], {"keyframe": 0, "drawing": 0}
    for track in tracks:
        kind = track.get("kind")
        if kind not in counts:
            raise ValueError(f"track {track['name']}: unknown kind {kind}")
        frames = list(track.get("frames") or [])
        if frames != sorted(set(frames)) or any(
                not isinstance(f, int) or not 0 <= f < total for f in frames):
            raise ValueError(f"track {track['name']}: frames must be sorted unique ints in range")
        counts[kind] += 1
        out.append({"name": track["name"], "kind": kind, "frames": frames})
    return {"duration_s": float(duration_s), "fps": float(fps),
            "total_frames": total, "tracks": out, "counts": counts}


def symbol_swap_plan(library, instances, swaps=None):
    """Reusable library symbols + swap-symbol keeping transform (model only).

    *library*: {symbol: {w, h}}; *instances*: [{name, symbol, x, y,
    scale}] placed on stage; *swaps*: {instance_name: new_symbol}.
    A swap changes only the artwork: x/y/scale are preserved exactly,
    and the size ratio new/old is reported so a mismatched symbol is
    visible before render. Unknown symbols/instances and duplicate
    instance names are errors.
    """
    if not library:
        raise ValueError("library must be non-empty")
    for sym, size in library.items():
        if not size or size.get("w", 0) <= 0 or size.get("h", 0) <= 0:
            raise ValueError(f"symbol {sym}: w/h must be > 0")
    names = [i.get("name") for i in instances or []]
    if not instances or None in names or len(set(names)) != len(names):
        raise ValueError("instance names must be present and unique")
    swaps = dict(swaps or {})
    unknown = set(swaps) - set(names)
    if unknown:
        raise ValueError(f"swap for unknown instance {sorted(unknown)}")
    out = []
    for inst in instances:
        old = inst.get("symbol")
        if old not in library:
            raise ValueError(f"instance {inst['name']}: unknown symbol {old}")
        new = swaps.get(inst["name"], old)
        if new not in library:
            raise ValueError(f"instance {inst['name']}: unknown swap symbol {new}")
        scale = float(inst.get("scale", 1.0))
        if scale <= 0:
            raise ValueError(f"instance {inst['name']}: scale must be > 0")
        out.append({"name": inst["name"], "symbol": new, "swapped_from": old,
                    "x": float(inst.get("x", 0.0)), "y": float(inst.get("y", 0.0)),
                    "scale": scale,
                    "w": library[new]["w"] * scale, "h": library[new]["h"] * scale,
                    "size_ratio": (library[new]["w"] / library[old]["w"],
                                   library[new]["h"] / library[old]["h"])})
    return {"instances": out, "instance_count": len(out),
            "swap_count": sum(1 for o in out if o["symbol"] != o["swapped_from"])}


def nine_slice_plan(src, margins, dst):
    """9-slice scaling regions for a symbol (model only).

    *src*/*dst*: (w, h); *margins*: (left, top, right, bottom) guide
    insets in source pixels. Corners keep their size, edges stretch
    on one axis, centre on both. Margins must leave a positive centre
    in the source and fit inside the destination (a destination
    smaller than the margins would crush the corners -- an error,
    never a silent squash).
    """
    sw, sh = src; dw, dh = dst; left, top, right, bottom = margins
    if min(sw, sh, dw, dh) <= 0 or min(margins) < 0:
        raise ValueError("sizes must be > 0 and margins >= 0")
    if left + right >= sw or top + bottom >= sh:
        raise ValueError("margins must leave a positive source centre")
    if left + right > dw or top + bottom > dh:
        raise ValueError("destination smaller than margins would crush corners")
    xs_src = [(0, left), (left, sw - right), (sw - right, sw)]
    ys_src = [(0, top), (top, sh - bottom), (sh - bottom, sh)]
    xs_dst = [(0, left), (left, dw - right), (dw - right, dw)]
    ys_dst = [(0, top), (top, dh - bottom), (dh - bottom, dh)]
    kinds = [["corner", "edge", "corner"], ["edge", "centre", "edge"],
             ["corner", "edge", "corner"]]
    regions = []
    for row in range(3):
        for col in range(3):
            regions.append({"kind": kinds[row][col], "row": row, "col": col,
                            "src": (xs_src[col][0], ys_src[row][0],
                                    xs_src[col][1], ys_src[row][1]),
                            "dst": (xs_dst[col][0], ys_dst[row][0],
                                    xs_dst[col][1], ys_dst[row][1])})
    return {"regions": regions, "src": (sw, sh), "dst": (dw, dh),
            "centre_scale": ((dw - left - right) / (sw - left - right),
                             (dh - top - bottom) / (sh - top - bottom))}
