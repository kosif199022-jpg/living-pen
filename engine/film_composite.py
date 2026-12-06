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
    # Ink / composer / alpha-cutout (huashu-art-motion + open-3d studies).
    "INK_WIDTH_NEAR_PX",
    "INK_WIDTH_FAR_PX",
    "COMPOSER_ORDER",
    "GRAIN_ENABLED",
    "BLOOM_STRENGTH",
    "STACKED_ALPHA",
    "ink_width_px",
    "tonemap_neutral",
    "composer_pipeline",
    "under_layer_bloom",
    "measure_plate",
    "edge_unmix",
    "stacked_alpha_frame",
    "stacked_alpha_plan",
    "chunk_plan",
    "resolution_scale_plan",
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


# ---------------------------------------------------------------------------
# Ink by distance, composer order, alpha cutout.
#
# From the huashu-art-motion study (ink width by depth; composer order
# ink -> blur -> bloom -> NEUTRAL tonemap -> grade, grain OFF) and the
# open-3d-skills alpha-cutout study (per-frame plate measurement, edge
# unmixing, stacked-alpha MP4). All numbers are the studies' numbers;
# the implementation is the Pen's own.
# ---------------------------------------------------------------------------

# Ink width by distance: 5.1 px near, 3.3 px far (linear in depth 0..1).
INK_WIDTH_NEAR_PX = 5.1
INK_WIDTH_FAR_PX = 3.3
# Composer order: ink -> blur -> bloom -> NEUTRAL tonemap -> grade.
COMPOSER_ORDER = ("ink", "blur", "bloom", "tonemap-neutral", "grade")
# Grain is OFF in the composer (no film grain added).
GRAIN_ENABLED = False
# Under-layer bloom strength: 0.5.
BLOOM_STRENGTH = 0.5
# Stacked-alpha export is on: colour on top, alpha below, one MP4
# (plays in Safari).
STACKED_ALPHA = True


def ink_width_px(depth, near=INK_WIDTH_NEAR_PX, far=INK_WIDTH_FAR_PX):
    """Ink (outline) width in px for a depth in [0, 1].

    Near (depth 0) -> 5.1 px, far (depth 1) -> 3.3 px, linear between.
    Depth is clamped to [0, 1].
    """
    d = max(0.0, min(1.0, float(depth)))
    return float(near) + (float(far) - float(near)) * d


def tonemap_neutral(arr):
    """NEUTRAL tonemap: no curve, just clamp to [0, 255].

    The composer's tonemap step is deliberately a no-op curve — the
    grade step after it owns the look, so nothing is crushed or
    lifted here. Returns a float array.
    """
    return np.clip(np.asarray(arr, dtype=np.float64), 0, 255)


def _ink_pass(arr):
    """Ink pass: darken the picture's edges (the drawn line)."""
    img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8))
    edges = np.asarray(img.convert("L").filter(ImageFilter.FIND_EDGES),
                       dtype=np.float64) / 255.0
    edges = np.clip(edges * 2.0, 0, 1)
    return arr * (1.0 - edges[..., None] * 0.7)


def _bloom_pass(arr, threshold=200.0, strength=BLOOM_STRENGTH,
                blur_radius=12):
    """Bloom pass: blur the bright areas and add them back at 0.5."""
    bright = np.clip(arr - float(threshold), 0, 255)
    img = Image.fromarray(bright.astype(np.uint8))
    blurred = np.asarray(
        img.filter(ImageFilter.GaussianBlur(float(blur_radius))),
        dtype=np.float64)
    return arr + blurred * float(strength)


def composer_pipeline(frame, blur_radius=1.0, bloom_threshold=200.0,
                      grade_strength=0.15):
    """Run the composer in order: ink -> blur -> bloom -> NEUTRAL
    tonemap -> grade. Grain is OFF (no noise is added anywhere).

    *grade* is a mild S-curve at *grade_strength* (shadows down,
    highlights up). Returns a uint8 RGB array, same shape as input.
    Deterministic: same frame in, same frame out.
    """
    arr = np.asarray(frame, dtype=np.float64)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError("frame must be an HxWx3 or HxWx4 array")
    rgb = arr[..., :3]
    alpha = arr[..., 3:4] if arr.shape[2] == 4 else None
    for step in COMPOSER_ORDER:
        if step == "ink":
            rgb = _ink_pass(rgb)
        elif step == "blur":
            img = Image.fromarray(
                np.clip(np.round(rgb), 0, 255).astype(np.uint8))
            rgb = np.asarray(
                img.filter(ImageFilter.GaussianBlur(float(blur_radius))),
                dtype=np.float64)
        elif step == "bloom":
            rgb = _bloom_pass(rgb, threshold=bloom_threshold)
        elif step == "tonemap-neutral":
            rgb = tonemap_neutral(rgb)
        elif step == "grade":
            # Mild S-curve: shadows down, highlights up.
            norm = np.clip(rgb / 255.0, 0, 1)
            curved = norm * norm * (3 - 2 * norm)
            rgb = np.clip(
                rgb * (1 - grade_strength) + curved * 255.0 * grade_strength,
                0, 255)
    out = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    if alpha is not None:
        out = np.concatenate([out, np.clip(np.round(alpha), 0, 255)
                              .astype(np.uint8)], axis=2)
    return out


def under_layer_bloom(frame, under, bloom_threshold=200.0,
                      strength=BLOOM_STRENGTH):
    """Under-layer + bloom 0.5: solid volumes are drawn into the
    *under* layer (below the content, exempt from bloom), then the
    bright parts of the composited frame bloom at 0.5.

    *frame* is RGB(A), *under* is an RGB(A) layer placed beneath it.
    Returns the composited RGB frame.
    """
    base = np.asarray(under)
    if base.ndim != 3 or base.shape[2] not in (3, 4):
        raise ValueError("under layer must be an HxWx3 or HxWx4 array")
    comp = alpha_over(base, np.asarray(frame), 0, 0)
    arr = np.asarray(comp, dtype=np.float64)
    rgb = arr[..., :3]
    bloomed = _bloom_pass(rgb, threshold=bloom_threshold,
                          strength=strength)
    out = np.clip(np.round(bloomed), 0, 255).astype(np.uint8)
    return out


def measure_plate(frame, mask=None):
    """Measure the key plate: the median colour of the plate region.

    For alpha cutout, the plate is the background the subject was shot
    against. With no *mask*, the whole frame is the plate; with a
    boolean *mask* (same HxW), only masked pixels are measured.
    Returns the plate colour ``(r, g, b)`` as floats.
    """
    arr = np.asarray(frame, dtype=np.float64)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError("frame must be an HxWx3 or HxWx4 array")
    rgb = arr[..., :3]
    if mask is None:
        sel = rgb.reshape(-1, 3)
    else:
        m = np.asarray(mask, dtype=bool)
        if m.shape != rgb.shape[:2]:
            raise ValueError("mask must match the frame's HxW")
        sel = rgb[m]
        if sel.size == 0:
            raise ValueError("mask selects no pixels")
    return tuple(float(v) for v in np.median(sel, axis=0))


def edge_unmix(composited, key_colour, alpha):
    """Edge unmixing: recover the foreground F from the composite C.

    ``F = (C - (1 - a) * K) / a`` where C is the composited colour,
    K the measured plate (key) colour and a the alpha in [0, 1].
    Where a is 0 the pixel is pure plate, so F is returned as C (no
    foreground to recover). Returns a uint8 RGB array.
    """
    c = np.asarray(composited, dtype=np.float64)
    if c.ndim != 3 or c.shape[2] != 3:
        raise ValueError("composited must be an HxWx3 array")
    a = np.asarray(alpha, dtype=np.float64)
    if a.shape != c.shape[:2]:
        raise ValueError("alpha must match the frame's HxW")
    k = np.asarray(key_colour, dtype=np.float64)
    a3 = np.clip(a, 0.0, 1.0)[..., None]
    f = np.where(a3 > 1e-6, (c - (1.0 - a3) * k) / np.maximum(a3, 1e-6), c)
    return np.clip(np.round(f), 0, 255).astype(np.uint8)


def stacked_alpha_frame(rgb, alpha):
    """Stacked-alpha frame: colour on top, alpha below, one array.

    Returns an ``(2H, W, 3)`` uint8 array: the top half is the RGB
    picture, the bottom half is the alpha channel as greyscale. This
    is the stacked-alpha MP4 layout (plays in Safari).
    """
    rgb_arr = np.asarray(rgb)
    a_arr = np.asarray(alpha)
    if rgb_arr.ndim != 3 or rgb_arr.shape[2] != 3:
        raise ValueError("rgb must be an HxWx3 array")
    if a_arr.shape != rgb_arr.shape[:2]:
        raise ValueError("alpha must match rgb's HxW")
    grey = np.repeat(a_arr[..., None], 3, axis=2)
    return np.concatenate([rgb_arr.astype(np.uint8),
                           grey.astype(np.uint8)], axis=0)


def stacked_alpha_plan(width, height, fps=24):
    """Stacked-alpha export plan: layout + doubled height + flag.

    The exported video is *width* x *2*height* (colour above alpha);
    ``STACKED_ALPHA`` is True.
    """
    w, h = int(width), int(height)
    if w <= 0 or h <= 0:
        raise ValueError("width and height must be positive")
    return {"stacked_alpha": STACKED_ALPHA, "layout": "top-bottom",
            "width": w, "height": 2 * h, "content_height": h,
            "fps": int(fps), "plays_in": "Safari"}


def chunk_plan(total_frames, chunk_frames, overlap_frames=0):
    """Split a long job into bounded chunks (RotoAI model, from scratch).

    Heavy per-frame work (matting, compositing) must never hold a whole
    clip in memory: process *chunk_frames* at a time, optionally
    re-reading *overlap_frames* at each seam so temporal state (a mask
    tracker, a filter) can warm up. Returns chunks with half-open
    ``[start, end)`` output ranges that tile ``[0, total_frames)``
    exactly once, plus ``read_start`` (start minus overlap, clamped).
    """
    total, chunk, overlap = int(total_frames), int(chunk_frames), int(overlap_frames)
    if total <= 0 or chunk <= 0:
        raise ValueError("total_frames and chunk_frames must be positive")
    if overlap < 0 or overlap >= chunk:
        raise ValueError("overlap_frames must be in [0, chunk_frames)")
    chunks = []
    start = 0
    while start < total:
        end = min(start + chunk, total)
        chunks.append({"index": len(chunks), "start": start, "end": end,
                       "frames": end - start,
                       "read_start": max(0, start - overlap) if start else 0,
                       "warmup_frames": (start - max(0, start - overlap)) if start else 0})
        start = end
    return {"total_frames": total, "chunk_frames": chunk,
            "overlap_frames": overlap, "chunks": chunks,
            "chunk_count": len(chunks),
            "peak_frames_held": max(c["frames"] + c["warmup_frames"] for c in chunks)}


def resolution_scale_plan(width, height, max_pixels, min_scale=0.25):
    """Scale a frame down to a pixel budget (RotoAI model, from scratch).

    When a frame is too big for the memory/compute budget, shrink it by
    the largest factor <= 1 that fits *max_pixels*, keeping aspect and
    even dimensions (codec-friendly); never below *min_scale* — if even
    that busts the budget, say so (``fits`` False) instead of silently
    destroying the picture. Upscaling is never invented.
    """
    import math
    w, h, budget = int(width), int(height), int(max_pixels)
    if w <= 0 or h <= 0 or budget <= 0:
        raise ValueError("width, height and max_pixels must be positive")
    if not (0 < float(min_scale) <= 1):
        raise ValueError("min_scale must be in (0, 1]")
    scale = min(1.0, math.sqrt(budget / (w * h)))
    clamped = scale < float(min_scale)
    if clamped:
        scale = float(min_scale)
    out_w = max(2, int(w * scale) // 2 * 2)
    out_h = max(2, int(h * scale) // 2 * 2)
    return {"width": out_w, "height": out_h, "scale": round(scale, 6),
            "pixels": out_w * out_h, "max_pixels": budget,
            "fits": out_w * out_h <= budget, "clamped_to_min_scale": clamped,
            "upscaled": False}


def lut_cube_plan(size, intensity=1.0):
    """Plan a .cube 3D LUT application (OpenRend model, from scratch).

    A cube LUT of *size* N holds N**3 RGB entries (red varying fastest);
    applying it at *intensity* blends graded and original colour:
    ``out = (1-intensity)*in + intensity*lut(in)``. The plan validates
    the table shape up front so a truncated LUT fails before rendering,
    not halfway through a film.
    """
    n, k = int(size), float(intensity)
    if not 2 <= n <= 64:
        raise ValueError("LUT size must be in [2, 64]")
    if not 0.0 <= k <= 1.0:
        raise ValueError("intensity must be in [0, 1]")
    return {"size": n, "entries": n ** 3, "data_lines": n ** 3,
            "order": "red-fastest", "domain_min": (0.0, 0.0, 0.0),
            "domain_max": (1.0, 1.0, 1.0), "intensity": k,
            "identity_at_zero_intensity": k == 0.0,
            "full_grade": k == 1.0}


def track_mix_plan(tracks):
    """Resolve track mute/solo/gain/pan/opacity (OpenRend model).

    Each track: name, gain (>=0), pan in [-1, 1], opacity in [0, 1],
    mute, solo. If any track is soloed, every non-solo track is
    silenced regardless of its mute flag. Pan uses constant-power law
    (L^2 + R^2 = gain^2), so centre is -3 dB per side, not -6.
    """
    import math
    seen, rows = set(), []
    any_solo = any(bool(t.get("solo")) for t in tracks)
    for t in tracks:
        name = t["name"]
        if name in seen:
            raise ValueError(f"duplicate track {name!r}")
        seen.add(name)
        gain, pan = float(t.get("gain", 1.0)), float(t.get("pan", 0.0))
        opacity = float(t.get("opacity", 1.0))
        if gain < 0 or not -1.0 <= pan <= 1.0 or not 0.0 <= opacity <= 1.0:
            raise ValueError(f"bad gain/pan/opacity on {name!r}")
        audible = not t.get("mute") and (bool(t.get("solo")) or not any_solo)
        eff = gain if audible else 0.0
        angle = (pan + 1.0) * math.pi / 4.0
        rows.append({"name": name, "audible": audible,
                     "effective_gain": eff, "opacity": opacity,
                     "left": round(eff * math.cos(angle), 6),
                     "right": round(eff * math.sin(angle), 6)})
    return {"tracks": rows, "any_solo": any_solo,
            "audible_count": sum(r["audible"] for r in rows)}


def proxy_plan(width, height, threshold=1920):
    """Plan a session-only editing proxy (videoh model, from scratch).

    Sources whose longest side exceeds *threshold* get a downscaled
    proxy for preview/scrubbing only; export always reads the original,
    so proxy softness can never leak into the master. Small sources
    need no proxy. Dimensions stay even (codec-friendly), aspect kept,
    never upscaled.
    """
    w, h, t = int(width), int(height), int(threshold)
    if w <= 0 or h <= 0 or t <= 0:
        raise ValueError("width, height and threshold must be positive")
    longest = max(w, h)
    if longest <= t:
        return {"needs_proxy": False, "width": w, "height": h,
                "scale": 1.0, "session_only": True,
                "export_source": "original"}
    scale = t / longest
    out_w = max(2, int(w * scale) // 2 * 2)
    out_h = max(2, int(h * scale) // 2 * 2)
    return {"needs_proxy": True, "width": out_w, "height": out_h,
            "scale": round(scale, 6), "session_only": True,
            "export_source": "original"}


def snap_plan(position, targets, threshold):
    """Snap a dragged edge to the nearest target (videoh model).

    *targets* maps names (playhead, clip edges, markers) to positions.
    The nearest target within *threshold* (inclusive) wins; ties break
    by target name for determinism. Outside the threshold the position
    is returned unchanged and ``snapped_to`` is None — snapping must
    never pull an edit further than the editor asked.
    """
    pos, thr = float(position), float(threshold)
    if thr < 0:
        raise ValueError("threshold must be >= 0")
    best = None
    for name in sorted(targets):
        dist = abs(float(targets[name]) - pos)
        if dist <= thr and (best is None or dist < best[1]):
            best = (name, dist, float(targets[name]))
    if best is None:
        return {"position": pos, "snapped_to": None, "distance": None}
    return {"position": best[2], "snapped_to": best[0],
            "distance": round(best[1], 6)}
