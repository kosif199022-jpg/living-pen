"""Living Pen — film_camera: camera moves on still frames and layers.

A virtual camera that never moves a real camera: it crops, scales and
shifts frames and layered depth planes, deterministically. Given the
same (t, params) it always returns the same frame.

Moves
-----
- ``pan`` / ``tilt`` — shift the view window by a fraction of the frame.
- ``push_in`` / ``pull_out`` — zoom toward / away from a focus point.
- ``dolly_parallax`` — layered depth planes shift at different rates:
  near planes move more than far ones (factor ``1 / (1 + depth)``,
  the same rule as ``camera.camera_frame``).
- ``handheld_shake`` — small deterministic micro-shake from summed
  sines (no RNG, so it is repeatable frame to frame).

All moves can be driven by a ``motion_tracks`` keyframe track
(``sample``), so a move eases in and out instead of jumping. Frames
are NumPy ``uint8`` RGB or RGBA arrays; the transform is done with
Pillow (cv2 is not required here, so the camera works identically
with or without it).
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image

from motion_tracks import sample as _sample_track
from motion_tracks import settle as _settle
from motion_tracks import wander as _wander

__all__ = [
    "camera_transform",
    "pan",
    "tilt",
    "zoom",
    "dolly_parallax",
    "handheld_shake",
    "apply_move",
    # Directing numbers (video-editor-skills / video-talkcraft studies).
    "ZOOM_ALTERNATION",
    "PUNCH_IN_SCALE",
    "PUSH_IN_FRACTION",
    "PUSH_IN_MIN_S",
    "PUSH_IN_MAX_S",
    "PUNCH_OUT_SCALE",
    "PUNCH_IN_SCALE_CUT",
    "SLOW_PUSH_RANGE",
    "MAX_STATIC_HOLD_FRAMES",
    "DOF_TABLE",
    "zoom_alternation",
    "alternate_zoom",
    "punch_in_scale",
    "push_in_12pct",
    "punch_scale",
    "slow_push_scale",
    "ease_out_burst_scale",
    "creeping_hold_ok",
    "continuous_camera_ok",
    "dof_blur",
    "log_space_zoom",
    "om_space_focus",
    "om_space_camera",
    # Audit 2026-12-09: live public functions that were missing from
    # __all__ -- `from film_camera import *` silently dropped them.
    "camera_solve_plan",
    "control_bundle_plan",
]

# Jump cuts alternate 100% / 107.5%; a new scene always starts at 100%.
ZOOM_ALTERNATION = (1.00, 1.075)
# Punch-in 115% — for the punchline line only, nowhere else.
PUNCH_IN_SCALE = 1.15
# Push-in 12% over 16–20 s (far/close optimised Ken Burns numbers).
PUSH_IN_FRACTION = 0.12
PUSH_IN_MIN_S = 16.0
PUSH_IN_MAX_S = 20.0
# Cut punch: 1.28x out / 1.50x in.
PUNCH_OUT_SCALE = 1.28
PUNCH_IN_SCALE_CUT = 1.50
# One extremely slow push/pull per scene: 1.00 -> 1.04–1.06 (or reverse).
SLOW_PUSH_RANGE = (1.04, 1.06)
# Creeping holds: no static hold may last 4 frames or more — the frame
# must always be creeping, even if only by the slow push.
MAX_STATIC_HOLD_FRAMES = 4

# Depth-of-field table: (focus distance band) -> blur radius in px and
# the aperture that reads with it. Own numbers for the Pen's DOF model.
DOF_TABLE = {
    "near": {"focus_frac": 0.25, "blur_px": 10.0, "aperture": "f/1.8"},
    "mid": {"focus_frac": 0.50, "blur_px": 5.0, "aperture": "f/2.8"},
    "far": {"focus_frac": 0.75, "blur_px": 2.0, "aperture": "f/5.6"},
    "deep": {"focus_frac": 0.50, "blur_px": 0.0, "aperture": "f/11"},
}


def zoom_alternation(shot_index):
    """Jump-cut zoom for shot *shot_index*: 1.00, 1.075, 1.00, ...

    A new scene always starts at 100% (shot index 0 -> 1.00).
    """
    if int(shot_index) < 0:
        raise ValueError("shot_index must be non-negative")
    return ZOOM_ALTERNATION[int(shot_index) % 2]


def alternate_zoom(previous_scale):
    """The other zoom of the alternation: 1.00 <-> 1.075."""
    prev = float(previous_scale)
    if abs(prev - ZOOM_ALTERNATION[0]) < 1e-9:
        return ZOOM_ALTERNATION[1]
    if abs(prev - ZOOM_ALTERNATION[1]) < 1e-9:
        return ZOOM_ALTERNATION[0]
    raise ValueError("previous scale %.3f is not part of the "
                     "100%% / 107.5%% alternation" % prev)


def punch_in_scale(is_punchline):
    """115% punch-in — only when *is_punchline* is true, else 1.00.

    The punch-in belongs to the punchline line only; any other line
    stays at 100%.
    """
    return PUNCH_IN_SCALE if is_punchline else 1.0


def push_in_12pct(t, duration):
    """Ken Burns push-in: scale 1.00 -> 1.12 over *duration* seconds.

    *duration* must be in [16, 20] s (the far/close-optimised window);
    the move eases in and out (smoothstep), so the midpoint is 1.06.
    """
    duration = float(duration)
    if not (PUSH_IN_MIN_S <= duration <= PUSH_IN_MAX_S):
        raise ValueError("push-in duration must be in [%.0f, %.0f] s, "
                         "got %.1f" % (PUSH_IN_MIN_S, PUSH_IN_MAX_S,
                                       duration))
    phase = max(0.0, min(1.0, float(t) / duration))
    u = phase * phase * (3.0 - 2.0 * phase)
    return 1.0 + PUSH_IN_FRACTION * u


def punch_scale(direction):
    """Cut punch scale: ``"out"`` -> 1.28x, ``"in"`` -> 1.50x."""
    if direction == "out":
        return PUNCH_OUT_SCALE
    if direction == "in":
        return PUNCH_IN_SCALE_CUT
    raise ValueError("punch direction must be 'out' or 'in'")


def slow_push_scale(t, duration, target=1.05, direction="in"):
    """One extremely slow push/pull: 1.00 -> *target* over *duration*.

    *target* must be in [1.04, 1.06] for a push (``direction="in"``)
    or the same range reversed for a pull (``"out"``: 1.06 -> 1.00
    style, i.e. start at *target*, end at 1.00). Only ONE such move
    per scene; the move is linear in log space so it never lunges.
    """
    target = float(target)
    lo, hi = SLOW_PUSH_RANGE
    if not (lo <= target <= hi):
        raise ValueError("slow push target must be in [%.2f, %.2f], "
                         "got %.3f" % (lo, hi, target))
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    if direction == "in":
        return math.exp(phase * math.log(target))
    if direction == "out":
        return math.exp((1.0 - phase) * math.log(target))
    raise ValueError("direction must be 'in' or 'out'")


def ease_out_burst_scale(t, duration, peak=0.06):
    """Ease-out burst move: fast start, settle — scale 1 -> 1+peak.

    Cubic ease-out: most of the move happens in the first third, then
    it settles. At t = 0 the scale is 1.0, at t = duration it is
    exactly 1 + *peak*.
    """
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    u = 1.0 - (1.0 - phase) ** 3
    return 1.0 + float(peak) * u


def creeping_hold_ok(hold_frames):
    """True when a hold is shorter than 4 frames.

    A hold of 4 frames or more is a static hold: the frame has gone
    dead. Holds must creep (the slow push covers them).
    """
    return int(hold_frames) < MAX_STATIC_HOLD_FRAMES


def continuous_camera_ok(shots):
    """One continuous camera over one board: all shots share one rig.

    *shots* is a list of shot dicts (or Shot objects) whose ``camera``
    dicts carry a ``"rig"`` id. Returns ``{"ok": bool, "rigs": [...]}``;
    ok only when every shot names the same rig.
    """
    rigs = []
    for s in shots:
        cam = s.get("camera", {}) if isinstance(s, dict) else \
            getattr(s, "camera", {})
        rigs.append(cam.get("rig", "default"))
    return {"ok": len(set(rigs)) <= 1, "rigs": rigs}


def dof_blur(depth):
    """Depth-of-field blur radius (px) for a depth in [0, 1].

    Interpolates the DOF table: near (depth 0) blurs most, far
    (depth 1) least. Depth 0 -> 10 px, 0.5 -> 5 px, 1 -> 2 px
    (piecewise linear through the table's near/mid/far points).
    """
    d = max(0.0, min(1.0, float(depth)))
    near = DOF_TABLE["near"]["blur_px"]
    mid = DOF_TABLE["mid"]["blur_px"]
    far = DOF_TABLE["far"]["blur_px"]
    if d <= 0.5:
        return near + (mid - near) * (d / 0.5)
    return mid + (far - mid) * ((d - 0.5) / 0.5)


def log_space_zoom(t, duration, start=1.0, end=1.12):
    """Zoom in log space: scale = exp(lerp(log start, log end, phase)).

    Linear interpolation of the scale makes the camera translate and
    then lunge; interpolating the logarithm keeps the perceived speed
    constant. At t = 0 the scale is *start*, at t = duration it is
    *end*; the midpoint is sqrt(start * end).
    """
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    if float(start) <= 0 or float(end) <= 0:
        raise ValueError("zoom scales must be positive")
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    return math.exp((1.0 - phase) * math.log(float(start))
                    + phase * math.log(float(end)))


def om_space_focus(scale):
    """OM.space camera model: focus is proportional to 1 / scale.

    As the camera pushes in, the focus plane tightens in inverse
    proportion — the subject stays sharp while the background melts.
    """
    s = float(scale)
    if s <= 0:
        raise ValueError("scale must be positive")
    return 1.0 / s


def om_space_camera(t, duration, end_scale=1.05, drift_px=6.0,
                    frame_size=(1080, 1920)):
    """OM.space camera model at time *t*: one slow log-space push plus
    a tiny constant drift, so the frame never goes dead.

    Returns ``{"scale", "focus", "dx", "dy"}`` — scale from
    ``log_space_zoom`` (1.00 -> *end_scale*), focus = 1 / scale, and a
    drift offset in pixels (sine drift, *drift_px* amplitude, one
    full sway per shot).
    """
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    scale = log_space_zoom(t, duration, 1.0, end_scale)
    angle = 2.0 * math.pi * phase
    return {
        "scale": scale,
        "focus": om_space_focus(scale),
        "dx": float(drift_px) * math.sin(angle),
        "dy": float(drift_px) * 0.5 * math.sin(angle + 1.1),
        "frame_size": tuple(frame_size),
    }

# Keyframe-track easing names understood by motion_tracks.sample.
_EASES = ("linear", "smooth", "hold")


def _to_pil(frame):
    arr = np.asarray(frame)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError("frame must be an HxWx3 or HxWx4 uint8 array")
    return Image.fromarray(arr.astype(np.uint8))


def _affine(frame, scale=1.0, dx=0.0, dy=0.0, cx=None, cy=None):
    """Scale about (cx, cy) and translate by (dx, dy), same-size output.

    Pillow's affine maps output pixels back to input pixels, so the
    inverse transform is built here.
    """
    img = _to_pil(frame)
    w, h = img.size
    cx = w / 2.0 if cx is None else float(cx)
    cy = h / 2.0 if cy is None else float(cy)
    s = float(scale)
    if s <= 0:
        raise ValueError("scale must be positive")
    inv = 1.0 / s
    # out = (in - c) * s + c + d  =>  in = (out - c - d) / s + c
    a = inv
    coeffs = (a, 0.0, cx - a * (cx + float(dx)),
              0.0, a, cy - a * (cy + float(dy)))
    mode = "RGBA" if img.mode == "RGBA" else "RGB"
    out = img.transform((w, h), Image.AFFINE, coeffs,
                        resample=Image.BICUBIC)
    return np.asarray(out.convert(mode))


def pan(frame, dx_frac=0.0, dy_frac=0.0):
    """Shift the view by fractions of the frame width / height."""
    img = _to_pil(frame)
    w, h = img.size
    return _affine(frame, dx=float(dx_frac) * w, dy=float(dy_frac) * h)


def tilt(frame, dy_frac=0.0):
    """Tilt the view vertically (a pan in y only)."""
    return pan(frame, 0.0, dy_frac)


def zoom(frame, scale=1.0, cx=None, cy=None):
    """Push in (scale > 1) or pull out (scale < 1) about (cx, cy)."""
    return _affine(frame, scale=float(scale), cx=cx, cy=cy)


def handheld_shake(t, amplitude_px=3.0, freq_x=1.7, freq_y=2.3):
    """Deterministic micro-shake offset (dx, dy) in pixels at time *t*.

    Summed sines with irrational-ish frequency ratios: smooth, never
    repeating exactly within a shot, and identical on every run.
    """
    t = float(t)
    a = float(amplitude_px)
    dx = a * (0.6 * math.sin(2 * math.pi * freq_x * t)
              + 0.4 * math.sin(2 * math.pi * freq_x * 2.7 * t + 1.3))
    dy = a * (0.6 * math.sin(2 * math.pi * freq_y * t + 0.7)
              + 0.4 * math.sin(2 * math.pi * freq_y * 3.1 * t + 2.1))
    return dx, dy


def dolly_parallax(layers, t, duration, pan_frac=0.16, zoom_frac=0.08):
    """Shift / scale layered planes for a dolly-style parallax move.

    *layers* is a list of dicts ``{"image": RGBA array, "depth": float,
    "x": px, "y": px}`` (depth 0 = nearest). Returns a list of the
    same dicts with per-layer ``dx`` / ``dy`` / ``scale`` applied for
    time *t* in [0, duration]. Near planes move and grow more than
    far ones: factor ``1 / (1 + depth)``.
    """
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    out = []
    for layer in layers:
        depth = float(layer.get("depth", 0.0))
        if not (0.0 <= depth <= 10.0):
            raise ValueError("depth must be in [0, 10]")
        factor = 1.0 / (1.0 + depth)
        img = np.asarray(layer["image"])
        h, w = img.shape[:2]
        dx = (phase - 0.5) * float(pan_frac) * w * factor
        scale = 1.0 + float(zoom_frac) * phase * factor
        out.append({
            "image": img,
            "depth": depth,
            "x": float(layer.get("x", 0.0)) + dx,
            "y": float(layer.get("y", 0.0)),
            "scale": scale,
        })
    return out


def camera_transform(frame, t, duration, move):
    """Apply one camera move dict to *frame* at time *t*.

    ``move`` is ``{"kind": ..., ...}``:

    - ``{"kind": "pan", "dx": 0.2, "dy": 0.0}`` — total shift over
      the shot, eased by ``track`` if given (a motion_tracks track
      on phase 0..1, default smooth from 0 to 1).
    - ``{"kind": "tilt", "dy": 0.15}`` — vertical pan.
    - ``{"kind": "push-in", "zoom": 0.12, "cx": 540, "cy": 960}`` —
      zoom from 1.0 to ``1 + zoom`` over the shot.
    - ``{"kind": "pull-out", "zoom": 0.12}`` — zoom from ``1 + zoom``
      back to 1.0.
    - ``{"kind": "shake", "amplitude": 3.0}`` — handheld micro-shake
      added on top of the identity view.
    - ``{"kind": "wander", "amplitude": 6.0, "hz": 0.5, "key": "shot-1"}``
      — slow keyed drift from the riso motion kit (``motion_tracks.wander``):
      same key + same t always gives the same offset, different keys
      drift differently, and the drift is periodic in 1/hz so it loops.
    - ``{"kind": "settle-push", "zoom": 0.12, "bounces": 2, "damp": 0.65}``
      — push-in that lands with a damped overshoot
      (``motion_tracks.settle``) instead of a smooth stop: the scale
      passes 1 + zoom briefly, then settles on it.
    - ``{"kind": "punch-in", "punchline": True}`` — 115% punch-in,
      punchline line only (``punchline`` false -> identity).
    - ``{"kind": "slow-push", "target": 1.05}`` — one extremely slow
      log-space push 1.00 -> 1.04–1.06 over the shot.
    - ``{"kind": "log-push-in", "zoom": 0.12}`` — push-in in log
      space (constant perceived speed, no lunge).
    - ``{"kind": "burst", "peak": 0.06}`` — ease-out burst move.
    - ``{"kind": "static"}`` — no move.

    An optional ``"track"`` key (list of keyframes) replaces the
    default smooth 0→1 progress with the track's sampled value.
    """
    if float(duration) <= 0:
        raise ValueError("duration must be positive")
    kind = str(move.get("kind", "static"))
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    track = move.get("track")
    if track is not None:
        progress = _sample_track(track, phase, 0.0)
    else:
        progress = phase * phase * (3.0 - 2.0 * phase)  # smoothstep
    progress = max(0.0, min(1.0, float(progress)))

    if kind == "static":
        return np.asarray(frame)
    if kind == "pan":
        return pan(frame, float(move.get("dx", 0.0)) * progress,
                   float(move.get("dy", 0.0)) * progress)
    if kind == "tilt":
        return tilt(frame, float(move.get("dy", 0.15)) * progress)
    if kind == "push-in":
        scale = 1.0 + float(move.get("zoom", 0.1)) * progress
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "pull-out":
        scale = 1.0 + float(move.get("zoom", 0.1)) * (1.0 - progress)
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "shake":
        dx, dy = handheld_shake(t, float(move.get("amplitude", 3.0)))
        return pan(frame, dx / frame.shape[1], dy / frame.shape[0])
    if kind == "wander":
        key = str(move.get("key", "shot-1"))
        hz = float(move.get("hz", 0.5))
        amp = float(move.get("amplitude", 6.0))
        dx = amp * _wander(key + ":x", t, hz=hz)
        dy = 0.5 * amp * _wander(key + ":y", t, hz=hz)
        return pan(frame, dx / frame.shape[1], dy / frame.shape[0])
    if kind == "settle-push":
        scale = 1.0 + float(move.get("zoom", 0.12)) * _settle(
            phase, bounces=int(move.get("bounces", 2)),
            damp=float(move.get("damp", 0.65)))
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "punch-in":
        scale = punch_in_scale(bool(move.get("punchline", False)))
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "slow-push":
        scale = slow_push_scale(t, duration,
                                float(move.get("target", 1.05)),
                                move.get("direction", "in"))
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "log-push-in":
        scale = log_space_zoom(t, duration, 1.0,
                               1.0 + float(move.get("zoom", 0.12)))
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    if kind == "burst":
        scale = ease_out_burst_scale(t, duration,
                                     float(move.get("peak", 0.06)))
        return zoom(frame, scale, move.get("cx"), move.get("cy"))
    raise ValueError(f"unknown camera move kind: {kind!r}")


def apply_move(frame, move, t=0.0, duration=1.0):
    """Alias for :func:`camera_transform` (short name for pipelines)."""
    return camera_transform(frame, t, duration, move)


# --- Previs control-bundle model (2026-12-06, from-scratch) ---
# Model studied: wassermanproductions/motion-previs-studio (Apache-2.0):
# subject-masked background camera solve + control-layer bundle. The
# AI-video generation route is excluded; only the planning model is kept.

CONTROL_LAYERS = ("pose", "depth", "edges", "mask", "animatic",
                  "contact_sheet")


def camera_solve_plan(frames, min_inlier_ratio=0.5):
    """Plan a subject-masked camera solve from per-frame flow stats.

    Each frame is a dict with ``background_points`` (flow samples outside
    the subject mask), ``inliers`` (RANSAC similarity-fit inliers) and
    optional ``pan``/``tilt``/``zoom``/``roll`` recovered values. Frames
    with no background points or an inlier ratio below the gate are
    reported unsolved -- never invented.
    """
    if not 0.0 < float(min_inlier_ratio) <= 1.0:
        raise ValueError("min_inlier_ratio must be in (0, 1]")
    solved, unsolved = [], []
    for i, fr in enumerate(frames):
        pts = int(fr.get("background_points", 0))
        inl = int(fr.get("inliers", 0))
        if pts < 0 or inl < 0 or inl > pts:
            raise ValueError(f"frame {i}: inliers must be within points")
        ratio = (inl / pts) if pts else 0.0
        if pts and ratio >= float(min_inlier_ratio):
            solved.append({"frame": i, "inlier_ratio": round(ratio, 4),
                           "pan": float(fr.get("pan", 0.0)),
                           "tilt": float(fr.get("tilt", 0.0)),
                           "zoom": float(fr.get("zoom", 1.0)),
                           "roll": float(fr.get("roll", 0.0))})
        else:
            unsolved.append({"frame": i, "inlier_ratio": round(ratio, 4),
                             "reason": "no background points" if not pts
                             else "inlier ratio below gate"})
    return {"solved": solved, "unsolved": unsolved,
            "coverage": round(len(solved) / len(frames), 4) if frames else 0.0}


def control_bundle_plan(available, required=CONTROL_LAYERS):
    """Check a previs control bundle: required layers present or named."""
    have = [str(a) for a in available]
    if len(set(have)) != len(have):
        raise ValueError("duplicate layers in bundle")
    unknown = [a for a in have if a not in required]
    missing = [r for r in required if r not in have]
    return {"ready": not missing, "present": [r for r in required
            if r in have], "missing": missing, "unknown": unknown}
