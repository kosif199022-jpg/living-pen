"""Living Pen — film_composite: layer compositing and transitions.

Stack RGBA layers over an RGB frame in depth order, key out a
green screen, and wipe between shots. The API is the same whether
OpenCV is installed or not: cv2 is used for resize / blur when it
imports, and a pure NumPy / Pillow fallback covers the same calls
otherwise. ``HAS_CV2`` reports which path is active.

Functions
---------
- ``alpha_over`` — composite one RGBA layer over an RGB(A) base at
  (x, y); the classic Porter-Duff "over" in straight alpha.
- ``composite_layers`` — sort layers by depth (far first) and stack
  them all.
- ``green_screen_key`` — turn a near-key-colour area transparent and
  despill the green fringe from the remaining edge pixels.
- ``wipe_transition`` / ``crossfade`` — travelling-matte wipe and
  dissolve between two frames at a progress in [0, 1].
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

try:
    import cv2  # noqa: F401  (optional: resize/blur accelerator only)
    HAS_CV2 = True
except Exception:  # pragma: no cover
    cv2 = None
    HAS_CV2 = False

__all__ = [
    "HAS_CV2",
    "alpha_over",
    "composite_layers",
    "green_screen_key",
    "despill",
    "wipe_transition",
    "crossfade",
    "resize_frame",
]


def _as_rgba(arr):
    a = np.asarray(arr)
    if a.ndim != 3 or a.shape[2] not in (3, 4):
        raise ValueError("layer must be an HxWx3 or HxWx4 array")
    if a.shape[2] == 3:
        alpha = np.full(a.shape[:2] + (1,), 255, dtype=np.uint8)
        a = np.concatenate([a, alpha], axis=2)
    # float32 is plenty for uint8 blending and halves the memory
    # (and time) of full-HD compositing vs float64.
    return a.astype(np.float32)


def alpha_over(base, overlay, x=0, y=0):
    """Composite RGBA *overlay* over RGB(A) *base* at pixel (x, y).

    Straight-alpha Porter-Duff "over". The overlay may stick out of
    the frame; the overhang is clipped. Returns an array in the base's
    channel count (3 or 4).
    """
    base_arr = np.asarray(base)
    if base_arr.ndim != 3 or base_arr.shape[2] not in (3, 4):
        raise ValueError("base must be an HxWx3 or HxWx4 array")
    out = _as_rgba(base_arr)
    ov = _as_rgba(overlay)
    bh, bw = out.shape[:2]
    oh, ow = ov.shape[:2]
    x0, y0 = int(x), int(y)
    x1, y1 = x0 + ow, y0 + oh
    ox0, oy0 = max(0, -x0), max(0, -y0)
    ox1, oy1 = ow - max(0, x1 - bw), oh - max(0, y1 - bh)
    if ox1 <= ox0 or oy1 <= oy0:
        return base_arr.copy()
    bx0, by0 = max(0, x0), max(0, y0)
    alpha = ov[oy0:oy1, ox0:ox1, 3:4] / 255.0
    region = out[by0:by0 + (oy1 - oy0), bx0:bx0 + (ox1 - ox0)]
    region[..., :3] = (ov[oy0:oy1, ox0:ox1, :3] * alpha
                       + region[..., :3] * (1.0 - alpha))
    region[..., 3] = np.maximum(region[..., 3],
                                ov[oy0:oy1, ox0:ox1, 3])
    if base_arr.shape[2] == 3:
        return np.clip(np.round(out[..., :3]), 0, 255).astype(np.uint8)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def composite_layers(base, layers):
    """Stack *layers* over *base* in depth order (far first).

    Each layer is a dict ``{"image": RGBA array, "x": px, "y": px,
    "depth": float}`` — larger depth is further away, so it is drawn
    first. Returns the composited frame.
    """
    frame = np.asarray(base).copy()
    for layer in sorted(layers, key=lambda l: float(l.get("depth", 0.0)),
                        reverse=True):
        frame = alpha_over(frame, layer["image"],
                           layer.get("x", 0), layer.get("y", 0))
    return frame


def despill(rgba, key=(0, 255, 0)):
    """Remove a green fringe from semi-transparent edge pixels.

    Where the key colour still dominates a pixel, pull its green
    channel down toward the larger of red / blue (the spill is green
    light bouncing onto the subject).
    """
    arr = np.asarray(rgba, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 4:
        raise ValueError("despill needs an RGBA array")
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    spill = np.clip(g - np.maximum(r, b), 0, None)
    arr[..., 1] = g - 0.5 * spill
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def green_screen_key(frame, key=(0, 200, 0), threshold=80.0,
                     softness=40.0, despill_amount=True):
    """Key out a near-*key* background, returning an RGBA array.

    Pixels within *threshold* (Euclidean RGB distance) of the key
    colour become fully transparent; pixels within
    ``threshold + softness`` fade out smoothly. Optionally despills
    the remaining edge.
    """
    arr = np.asarray(frame, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError("frame must be an HxWx3 or HxWx4 array")
    rgb = arr[..., :3]
    key_v = np.asarray(key, dtype=np.float32)
    dist = np.sqrt(((rgb - key_v) ** 2).sum(axis=2))
    alpha = np.clip((dist - float(threshold)) / max(float(softness), 1.0),
                    0.0, 1.0) * 255.0
    out = np.zeros(arr.shape[:2] + (4,), dtype=np.float32)
    out[..., :3] = rgb
    out[..., 3] = alpha
    result = np.clip(np.round(out), 0, 255).astype(np.uint8)
    if despill_amount:
        result = despill(result, key)
    return result


def wipe_transition(frame_a, frame_b, progress, direction="left"):
    """Travelling-matte wipe from *frame_a* to *frame_b*.

    *progress* in [0, 1]: 0 shows only A, 1 shows only B. The wipe
    edge travels across the frame; *direction* is where the new shot
    comes *from* (``left`` / ``right`` / ``up`` / ``down``). A 4-px
    soft edge is blended at the boundary.
    """
    a = np.asarray(frame_a, dtype=np.float32)
    b = np.asarray(frame_b, dtype=np.float32)
    if a.shape != b.shape:
        raise ValueError("wipe frames must have the same shape")
    p = max(0.0, min(1.0, float(progress)))
    if p <= 0.0:
        return np.asarray(frame_a).copy()
    if p >= 1.0:
        return np.asarray(frame_b).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    if direction == "left":
        pos = xx / w
    elif direction == "right":
        pos = 1.0 - xx / w
    elif direction == "up":
        pos = yy / h
    elif direction == "down":
        pos = 1.0 - yy / h
    else:
        raise ValueError(f"unknown wipe direction: {direction!r}")
    # Soft edge: 4 px wide in the travel direction.
    edge = 4.0 / (w if direction in ("left", "right") else h)
    mask = np.clip((pos - (1.0 - p)) / edge + 0.5, 0.0, 1.0)
    out = a * (1.0 - mask[..., None]) + b * mask[..., None]
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def crossfade(frame_a, frame_b, progress):
    """Dissolve from *frame_a* to *frame_b* at *progress* in [0, 1]."""
    a = np.asarray(frame_a, dtype=np.float32)
    b = np.asarray(frame_b, dtype=np.float32)
    if a.shape != b.shape:
        raise ValueError("crossfade frames must have the same shape")
    p = max(0.0, min(1.0, float(progress)))
    return np.clip(np.round(a * (1.0 - p) + b * p), 0, 255).astype(np.uint8)


def resize_frame(frame, width, height):
    """Resize a frame to (width, height); cv2 when available, PIL else."""
    arr = np.asarray(frame)
    if HAS_CV2:
        return cv2.resize(arr, (int(width), int(height)),
                          interpolation=cv2.INTER_AREA
                          if width < arr.shape[1] else cv2.INTER_LINEAR)
    img = Image.fromarray(arr.astype(np.uint8))
    return np.asarray(img.resize((int(width), int(height)),
                                 Image.LANCZOS))
