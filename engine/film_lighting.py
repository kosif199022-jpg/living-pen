"""Living Pen — film_lighting: lighting overlays and colour grade.

Light is painted, not simulated: deterministic overlays and grades
applied to NumPy RGB frames.

- ``time_of_day`` — day / dusk / night: a warm or cool tint plus a
  brightness shift, the same idea as a gels-over-lights pass.
- ``vignette`` — darken the frame edges, strongest in the corners.
- ``glow`` — a bloom approximation: blur the bright parts of the
  frame and add them back (the sun and lamps bloom, the shadows do not).
- ``grade_dual_scheme`` — warm / cool dual-scheme grade built from
  ``colour.dual_scheme`` / ``hue_to_rgb``: shadows take one hue,
  highlights the other.
- ``apply_film_style`` — a film-style LUT-ish grade reusing the
  ``film_styles`` recipes (ink wash, watercolor, chalkboard, ukiyoe).
- ``fade`` — fade to / from black (or any colour) for title cards and
  shot edges.

All functions are pure: same frame + same params = same frame out.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from colour import dual_scheme, hue_to_rgb

__all__ = [
    "TIME_OF_DAY",
    "time_of_day",
    "vignette",
    "glow",
    "grade_dual_scheme",
    "apply_film_style",
    "fade",
    "sun_position",
    # Value layering + low-sun / night (huashu-art-motion study).
    "VALUE_LAYERS",
    "LOW_SUN",
    "NIGHT_LIGHT",
    "value_layering",
    "low_sun",
    "night_lighting",
]

# (tint RGB multiplier, brightness add) per time of day.
TIME_OF_DAY = {
    "day": ((1.00, 0.98, 0.92), 6.0),
    "dusk": ((1.08, 0.82, 0.58), -14.0),
    "night": ((0.62, 0.72, 1.05), -58.0),
    "dawn": ((1.10, 0.88, 0.70), -6.0),
}


def _as_float(frame):
    arr = np.asarray(frame, dtype=np.float64)
    if arr.ndim != 3 or arr.shape[2] not in (3, 4):
        raise ValueError("frame must be an HxWx3 or HxWx4 array")
    return arr


def _clip_uint8(arr):
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def time_of_day(frame, mode="day", strength=1.0):
    """Apply a day / dusk / night / dawn lighting overlay.

    *strength* in [0, 1] blends between the untouched frame (0) and
    the full overlay (1).
    """
    if mode not in TIME_OF_DAY:
        raise ValueError(f"unknown time of day: {mode!r}")
    s = max(0.0, min(1.0, float(strength)))
    tint, add = TIME_OF_DAY[mode]
    arr = _as_float(frame)
    graded = arr * np.asarray(tint, dtype=np.float64) + add
    out = arr * (1.0 - s) + graded * s
    return _clip_uint8(out)


def vignette(frame, strength=0.35):
    """Darken the frame edges; corners darken most."""
    s = max(0.0, min(1.0, float(strength)))
    arr = _as_float(frame)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2.0) / (w / 2.0)
    ny = (yy - h / 2.0) / (h / 2.0)
    r2 = (nx * nx + ny * ny) / 2.0
    mask = 1.0 - s * np.clip(r2, 0.0, 1.0)
    return _clip_uint8(arr * mask[..., None])


def glow(frame, threshold=200.0, strength=0.6, blur_radius=12):
    """Bloom approximation: blur the bright areas and add them back.

    Pixels above *threshold* are blurred (a soft halo) and mixed back
    in at *strength*; dark areas are untouched.
    """
    s = max(0.0, min(1.0, float(strength)))
    arr = _as_float(frame)
    bright = np.clip(arr - float(threshold), 0, 255)
    img = Image.fromarray(bright.astype(np.uint8))
    blurred = np.asarray(
        img.filter(ImageFilter.GaussianBlur(float(blur_radius))),
        dtype=np.float64)
    return _clip_uint8(arr + blurred * s)


def grade_dual_scheme(frame, hue_a=35.0, hue_b=210.0, strength=0.35):
    """Warm / cool grade from ``colour.dual_scheme``.

    Shadows are tinted toward hue A, highlights toward hue B; the
    mid-tones stay close to the original. ``strength`` in [0, 1].
    """
    s = max(0.0, min(1.0, float(strength)))
    scheme = dual_scheme(hue_a, hue_b)
    shadow_rgb = np.asarray(hue_to_rgb(scheme["base_a"], 0.45, 0.9),
                            dtype=np.float64)
    highlight_rgb = np.asarray(hue_to_rgb(scheme["base_b"], 0.45, 0.95),
                               dtype=np.float64)
    arr = _as_float(frame)
    # Luminance 0..1 decides the blend: dark -> shadow hue, bright ->
    # highlight hue.
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1]
           + 0.114 * arr[..., 2]) / 255.0
    tint = np.zeros_like(arr)
    tint[..., 0] = shadow_rgb[0] * (1.0 - lum) + highlight_rgb[0] * lum
    tint[..., 1] = shadow_rgb[1] * (1.0 - lum) + highlight_rgb[1] * lum
    tint[..., 2] = shadow_rgb[2] * (1.0 - lum) + highlight_rgb[2] * lum
    # Blend the frame toward a 50/50 mix of itself and the tint.
    mixed = 0.5 * arr + 0.5 * tint
    out = arr * (1.0 - s) + mixed * s
    return _clip_uint8(out)


def apply_film_style(frame, style):
    """A film-style grade reusing the ``film_styles`` recipes.

    *style* is one of ``ink_wash``, ``watercolor``, ``chalkboard``,
    ``ukiyoe``. The frame is passed through the style's Pillow recipe
    and returned as a NumPy array.
    """
    from film_styles import apply_style

    arr = np.asarray(frame)
    if arr.shape[2] == 4:
        rgb = Image.fromarray(arr[..., :3].astype(np.uint8), "RGB")
        out = apply_style(style, rgb)
        alpha = arr[..., 3:4]
        return np.concatenate([np.asarray(out), alpha], axis=2)
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    return np.asarray(apply_style(style, img))


def fade(frame, progress, to_colour=(0, 0, 0)):
    """Fade toward *to_colour*: progress 0 = original, 1 = solid colour."""
    p = max(0.0, min(1.0, float(progress)))
    arr = _as_float(frame)
    colour = np.asarray(to_colour, dtype=np.float64)
    return _clip_uint8(arr * (1.0 - p) + colour * p)


def sun_position(t, duration, frame_size):
    """Sun position for a sunrise: rises from the horizon over *duration*.

    Returns ``(x, y)`` in pixels; x stays near the right-hand third,
    y moves from just below the horizon to about a third up the frame.
    Deterministic and smooth (ease-out).
    """
    w, h = float(frame_size[0]), float(frame_size[1])
    phase = max(0.0, min(1.0, float(t) / float(duration)))
    eased = 1.0 - (1.0 - phase) ** 2  # ease-out: fast at first, settles
    x = w * 0.68
    horizon_y = h * 0.62
    y = horizon_y - eased * h * 0.30
    return x, y


# ---------------------------------------------------------------------------
# Value layering (huashu-art-motion study): a lit form is read in three
# value layers, not one flat light — a white-hot core, a saturated
# body, and a darker rim. Low sun and night are the two extreme
# lighting states of the same model.
# ---------------------------------------------------------------------------

# Value-layer thresholds (luminance 0..1) and strengths.
VALUE_LAYERS = {
    "core_threshold": 0.85,   # above this: white-hot core
    "rim_threshold": 0.35,    # below this: darker rim
    "core_lift": 0.10,        # how far the core is pushed toward white
    "body_saturation": 1.25,  # chroma boost of the saturated body
    "rim_darken": 0.75,       # rim multiplier (darker)
}
# Low sun: warm, low, long shadows. Night: cool moonlight from above.
LOW_SUN = {"tint": (1.14, 0.86, 0.58), "add": -8.0, "gradient": 0.18,
           "sun_elevation_deg": 8.0, "colour_temp_k": 3200}
NIGHT_LIGHT = {"tint": (0.58, 0.68, 1.02), "add": -70.0,
               "gradient": 0.22, "moon_elevation_deg": 45.0,
               "colour_temp_k": 7000}


def value_layering(frame, strength=1.0):
    """Paint a frame in three value layers.

    Luminance above ``core_threshold`` (0.85) is lifted toward white
    (the white-hot core); the middle band keeps its hue but gains
    chroma (the saturated body, x1.25); luminance below
    ``rim_threshold`` (0.35) is darkened (the darker rim, x0.75).
    *strength* in [0, 1] blends from the untouched frame. Returns a
    uint8 array, same shape as the input.
    """
    s = max(0.0, min(1.0, float(strength)))
    arr = _as_float(frame)
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1]
           + 0.114 * arr[..., 2]) / 255.0
    core = VALUE_LAYERS["core_threshold"]
    rim = VALUE_LAYERS["rim_threshold"]
    # White-hot core: lift toward 255 in proportion to how far above
    # the core threshold the pixel sits.
    core_w = np.clip((lum - core) / max(1.0 - core, 1e-6), 0.0, 1.0)
    core_lift = VALUE_LAYERS["core_lift"] * 255.0 * core_w
    # Saturated body: boost chroma (distance from luminance grey).
    grey = lum * 255.0
    sat = VALUE_LAYERS["body_saturation"]
    body = np.clip(arr + (arr - grey[..., None]) * (sat - 1.0), 0, 255)
    # Darker rim: scale down where luminance is below the rim line.
    rim_w = np.clip((rim - lum) / max(rim, 1e-6), 0.0, 1.0)
    rim_factor = 1.0 - (1.0 - VALUE_LAYERS["rim_darken"]) * rim_w
    out = body * rim_factor[..., None] + core_lift[..., None]
    out = np.clip(out, 0, 255)
    mixed = arr * (1.0 - s) + out * s
    return _clip_uint8(mixed)


def low_sun(frame, strength=1.0):
    """Low-sun lighting: warm amber light, stronger toward the bottom
    of the frame (the sun is low, the light rakes upward).

    Tint (1.14, 0.86, 0.58) + a vertical warm gradient of 0.18, sun at
    8 degrees, 3200 K. *strength* in [0, 1].
    """
    s = max(0.0, min(1.0, float(strength)))
    arr = _as_float(frame)
    h = arr.shape[0]
    yy = np.arange(h, dtype=np.float64) / max(h - 1, 1)
    # Warmth grows toward the bottom of the frame.
    grad = 1.0 + LOW_SUN["gradient"] * (yy - 0.5)
    tint = np.asarray(LOW_SUN["tint"], dtype=np.float64)
    graded = arr * tint + LOW_SUN["add"]
    graded = graded * grad[:, None, None]
    out = arr * (1.0 - s) + np.clip(graded, 0, 255) * s
    return _clip_uint8(out)


def night_lighting(frame, strength=1.0):
    """Night lighting: cool moonlight from above, dark and blue.

    Tint (0.58, 0.68, 1.02) + a vertical cool gradient of 0.22 that
    keeps the top of the frame (the sky / moon) lighter than the
    ground. *strength* in [0, 1].
    """
    s = max(0.0, min(1.0, float(strength)))
    arr = _as_float(frame)
    h = arr.shape[0]
    yy = np.arange(h, dtype=np.float64) / max(h - 1, 1)
    # Moonlight falls from the top: the top stays brighter.
    grad = 1.0 + NIGHT_LIGHT["gradient"] * (0.5 - yy)
    tint = np.asarray(NIGHT_LIGHT["tint"], dtype=np.float64)
    graded = arr * tint + NIGHT_LIGHT["add"]
    graded = graded * grad[:, None, None]
    out = arr * (1.0 - s) + np.clip(graded, 0, 255) * s
    return _clip_uint8(out)
