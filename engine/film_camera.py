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

__all__ = [
    "camera_transform",
    "pan",
    "tilt",
    "zoom",
    "dolly_parallax",
    "handheld_shake",
    "apply_move",
]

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
    raise ValueError(f"unknown camera move kind: {kind!r}")


def apply_move(frame, move, t=0.0, duration=1.0):
    """Alias for :func:`camera_transform` (short name for pipelines)."""
    return camera_transform(frame, t, duration, move)
