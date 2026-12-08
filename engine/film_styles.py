"""Film-style image recipes for the Living Pen engine.

Re-implements the *ideas* of four Lemo-Opuscar styles
(``teach/repos/lemo-opuscar.md`` — lemomo-ai/lemo-opuscar; code MIT,
docs CC BY-NC 4.0) as pure Pillow/NumPy image transforms, written from
scratch. No code or pixels are copied from the source repository; every
parameter below is our own choice.

Styles:
- ``ink_wash``    — Chinese Ink Wash: five ink tones on rice paper,
                    one vermilion seal.
- ``watercolor``  — Watercolor Brush: translucent washes, quantised
                    bands, paper as the white.
- ``chalkboard``  — Chalkboard: white chalk on deep green slate.
- ``ukiyoe``      — Ukiyo-e: flat pigment blocks, misregistration,
                    bokashi sky, paper as the white.
- ``riso-print``  — Risograph press: two inks, per-ink halftone
                    screens at their own angles, multiply overprint,
                    2 px misregistration, warm-cream paper — no pure
                    black anywhere (riso-windowseat measured spec).

Each function takes a PIL RGB image and returns a new PIL RGB image;
``apply_style(name, img)`` dispatches by name. Deterministic: pass a
``seed`` for the grain.

Run:  PYTHONPATH=engine python3 engine/film_styles.py
Output: engine/film_style_demo_*.png (one per style) + a report line.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

PAPER_WARM = (242, 236, 222)
VERMILION = (176, 46, 34)
INK_WARM = (19, 17, 16)
SLATE_GREEN = (28, 58, 46)

# Five ink tones (lesson rule 3): opacities over paper.
INK_TONES = (0.16, 0.34, 0.60, 0.82, 0.96)


def _paper_texture(size, base=PAPER_WARM, seed=7, strength=1.0):
    """Procedural paper: warm base + mottling + fibres + grain + vignette."""
    rng = np.random.default_rng(seed)
    w, h = size
    paper = np.zeros((h, w, 3), dtype=np.float64)
    paper[:] = base
    yy, xx = np.mgrid[0:h, 0:w]
    mott = np.zeros((h, w), dtype=np.float64)
    for _ in range(12):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(40, 140)
        mott += np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / r) ** 2)) \
            * rng.uniform(-0.05, 0.05)
    grain = rng.normal(0, 0.010, (h, w))
    paper += (mott + grain)[..., None] * 255.0 * strength
    vig = 1.0 - 0.08 * (((xx - w / 2) / (w / 2)) ** 2 +
                        ((yy - h / 2) / (h / 2)) ** 2) / 2
    paper *= vig[..., None]
    return np.clip(paper, 0, 255).astype(np.uint8)


def _quantize_to_tones(grey, tones=INK_TONES):
    """Map a 0..1 grey array onto the nearest of the five ink tones."""
    out = np.zeros_like(grey)
    edges = np.linspace(0, 1, len(tones) + 1)
    for i, t in enumerate(tones):
        out[(grey >= edges[i]) & (grey < edges[i + 1])] = t
    out[grey >= edges[-1]] = tones[-1]
    return out


def ink_wash(img, seed=7, seal=True):
    """Chinese Ink Wash: grey -> five ink tones, multiplied onto rice
    paper; one vermilion seal in the corner. Paper stays the white."""
    img = img.convert("RGB")
    grey = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    tones = _quantize_to_tones(grey)
    paper = _paper_texture(img.size, seed=seed).astype(np.float64)
    out = paper * (1 - tones[..., None]) + np.array(INK_WARM) * tones[..., None]
    out = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if seal:
        d = ImageDraw.Draw(out)
        s = max(8, img.size[0] // 24)
        x0, y0 = img.size[0] - s - 20, 20
        d.rectangle([x0, y0, x0 + s, y0 + s], fill=VERMILION)
        d.rectangle([x0 + s // 4, y0 + s // 4, x0 + 3 * s // 4, y0 + 3 * s // 4],
                    outline=PAPER_WARM, width=2)
    return out


def watercolor(img, seed=7, bands=5):
    """Watercolor Brush: translucent washes in quantised bands over warm
    paper; edges darken where passes disagree (small blur - large blur);
    paper is the white — nothing is painted pure white."""
    img = img.convert("RGB")
    arr = np.asarray(img, dtype=np.float64)
    # quantise each channel into `bands` levels: paint, not software ramp
    q = np.floor(arr / 255.0 * bands) / bands
    q = q * 255.0
    # pooled edge: where the blurred image differs from the sharp one,
    # darken slightly (the watercolour edge)
    pil = Image.fromarray(q.astype(np.uint8))
    small = np.asarray(pil.filter(ImageFilter.GaussianBlur(1)), dtype=np.float64)
    large = np.asarray(pil.filter(ImageFilter.GaussianBlur(6)), dtype=np.float64)
    edge = np.clip((small - large) * 0.8, 0, 60)
    q = np.clip(q - edge, 0, 255)
    # translucent: blend the wash back toward paper (paper shows through)
    paper = _paper_texture(img.size, seed=seed).astype(np.float64)
    out = paper * 0.25 + q * 0.75
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def chalkboard(img, seed=7):
    """Chalkboard: the picture becomes white chalk on deep green slate;
    dark areas stay slate, bright areas become chalk, with slate grain."""
    img = img.convert("RGB")
    grey = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    # chalk is the *light* of the picture, on slate, not a negative
    chalk = np.clip(grey ** 0.8, 0, 1)
    rng = np.random.default_rng(seed)
    w, h = img.size
    grain = rng.normal(0, 0.02, (h, w))
    slate = np.array(SLATE_GREEN, dtype=np.float64)
    white = np.array((245, 245, 238), dtype=np.float64)
    out = slate * (1 - chalk[..., None]) + white * chalk[..., None]
    out += grain[..., None] * 255.0
    # a faint wooden frame, like the classroom board
    pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    d.rectangle([0, 0, w - 1, h - 1], outline=(96, 62, 32), width=8)
    return pil


def ukiyoe(img, seed=7, hues=6, misregister=2):
    """Ukiyo-e: flat pigment blocks (posterised to a few hues), each block
    shifted 1.5–2.5 px out of register with the key line; a bokashi
    gradient in the sky; paper is the white."""
    img = img.convert("RGB")
    arr = np.asarray(img, dtype=np.float64)
    # flat blocks: posterise to `hues` levels per channel
    q = np.floor(arr / 255.0 * hues) / hues * 255.0
    q = np.clip(q, 0, 255).astype(np.uint8)
    # misregistration: shift the colour blocks slightly vs the key line
    shifted = Image.fromarray(q)
    shifted = shifted.transform(img.size, Image.AFFINE,
                                (1, 0, misregister, 0, 1, -misregister))
    out = np.asarray(shifted, dtype=np.float64)
    # bokashi: per-pixel vertical gradient in the top third, wandering edge
    rng = np.random.default_rng(seed)
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    wander = 20 * np.sin(xx / 90.0 + rng.uniform(0, 6)) + \
        12 * np.sin(xx / 31.0)
    top = np.clip((yy - (h * 0.05 + wander)) / (h * 0.28), 0, 1)
    indigo = np.array((38, 68, 110), dtype=np.float64)
    out[:h // 3] = out[:h // 3] * (1 - top[:h // 3, ..., None] * 0.55) + \
        indigo * (top[:h // 3, ..., None] * 0.55)
    # key line: dark edges over everything (FIND_EDGES, thin)
    edges = np.asarray(img.convert("L").filter(ImageFilter.FIND_EDGES),
                       dtype=np.float64) / 255.0
    edges = np.clip(edges * 2.2, 0, 1)
    out = out * (1 - edges[..., None] * 0.85) + \
        np.array((20, 18, 16)) * (edges[..., None] * 0.85)
    # paper showing through: lift the lightest areas toward paper
    light = np.mean(out, axis=2, keepdims=True) > 225
    out = np.where(light, np.array(PAPER_WARM), out)
    pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    # the print's double border
    d = ImageDraw.Draw(pil)
    d.rectangle([6, 6, w - 7, h - 7], outline=(20, 18, 16), width=3)
    d.rectangle([14, 14, w - 15, h - 15], outline=(20, 18, 16), width=1)
    return pil


# Risograph press (sevenevesai/riso-windowseat, MIT — model + measured
# numbers only, no code copied). Measured spec from the source's
# quality-bar (Kevin Ngo recreation, 1080x1080, 30 fps): halftone pitch
# ~4-5 px at 1080, each ink keeps its own screen angle, darks are
# overprints (no #000 anywhere), misregistration crescents ~2-3 px,
# starvation/mottling load-bearing (perfect solids look laser-printed),
# paper warm cream, texture static across the film — it varies in t,
# never in frame count.
RISO_HALFTONE_PX = 4.5        # at 1080 px wide; scales with image width
RISO_MISREGISTER_PX = 2       # crescents 2-3 px (matches DRAWN_STYLES)
RISO_INKS = {
    # Screen angles are the Pen's own standard riso choices (15/75/45/
    # 105 deg): the source states each ink keeps its own angle without
    # publishing degrees. "riso-black" is the real riso black ink
    # (35, 31, 32) — never pure #000, per the no-black rule.
    "fluorescent-pink": {"rgb": (255, 72, 176), "angle_deg": 15.0},
    "teal": {"rgb": (0, 120, 140), "angle_deg": 75.0},
    "blue": {"rgb": (0, 90, 170), "angle_deg": 45.0},
    "riso-black": {"rgb": (35, 31, 32), "angle_deg": 105.0},
}


def riso_plan(inks=("fluorescent-pink", "teal"), size=(1080, 1080),
              misregister_px=RISO_MISREGISTER_PX,
              halftone_px=RISO_HALFTONE_PX, t=0.0, seed=None):
    """A validated riso press plan. Raises KeyError for an unknown ink,
    ValueError for a bad size / misregistration / halftone pitch / t.

    The halftone pitch scales with width (4.5 px at 1080 wide); the
    paper seed derives from *t* when *seed* is None, so the same *t*
    always renders the same texture and the texture never depends on
    a frame counter."""
    for ink in inks:
        if ink not in RISO_INKS:
            raise KeyError("unknown riso ink %r; known: %s"
                           % (ink, ", ".join(sorted(RISO_INKS))))
    if len(inks) < 1 or len(inks) > 2:
        raise ValueError("riso needs 1-2 inks, got %d" % len(inks))
    if len(size) != 2 or min(size) <= 0:
        raise ValueError("bad riso size %r" % (size,))
    if not 0 <= misregister_px <= 4:
        raise ValueError("misregister_px %r outside 0..4" % (misregister_px,))
    if not 2.0 <= halftone_px <= 8.0:
        raise ValueError("halftone_px %r outside 2..8" % (halftone_px,))
    if t < 0:
        raise ValueError("t %r must be >= 0" % (t,))
    return {
        "inks": tuple(inks),
        "size": (int(size[0]), int(size[1])),
        "misregister_px": misregister_px,
        # pitch scales with width: 4.5 px at 1080 wide.
        "pitch_px": float(halftone_px) * size[0] / 1080.0,
        "angles_deg": tuple(RISO_INKS[i]["angle_deg"] for i in inks),
        "paper": PAPER_WARM,
        "seed": 7 + int(round(t * 1000)) if seed is None else int(seed),
        "t": float(t),
    }


def _riso_screen(w, h, pitch, angle_deg, dx=0.0, dy=0.0):
    """A rotated dot screen in [0, 1]: 0.5 + (cos u + cos v) / 4 over
    coordinates rotated by *angle_deg*, offset by (*dx*, *dy*) for
    misregistration. A dot prints where the ink density exceeds it."""
    theta = math.radians(angle_deg)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    u = (xx + dx) * math.cos(theta) + (yy + dy) * math.sin(theta)
    v = -(xx + dx) * math.sin(theta) + (yy + dy) * math.cos(theta)
    return 0.5 + 0.25 * (np.cos(2 * math.pi * u / pitch)
                         + np.cos(2 * math.pi * v / pitch))


def riso_render(img, plan=None, t=0.0):
    """Render *img* as a two-ink risograph print (PIL RGB, same size).

    Plate 1 (first ink) carries the shadows, plate 2 the midtones;
    highlights stay paper. Each plate is halftoned through its own
    rotated dot screen; plate 2 is printed *misregister_px* out of
    register; inks composite by multiply overprint, so the darkest
    colour is paper x ink1 x ink2 — never pure black. Deterministic
    in *t*: the same plan + t renders byte-identical pixels."""
    img = img.convert("RGB")
    plan = plan or riso_plan(size=img.size, t=t)
    if plan["size"] != img.size:
        raise ValueError("riso plan size %r != image size %r"
                         % (plan["size"], img.size))
    w, h = img.size
    lum = np.asarray(img.convert("L"), dtype=np.float64) / 255.0
    # tone split: shadows -> ink 1, midtones -> ink 2, highlights paper.
    densities = [np.clip((0.66 - lum) / 0.66, 0, 1),
                 np.clip(1 - np.abs(lum - 0.42) / 0.42, 0, 1)]
    paper = np.asarray(_paper_texture((w, h), seed=plan["seed"]),
                       dtype=np.float64)
    out = paper
    for i, ink in enumerate(plan["inks"]):
        rgb = np.array(RISO_INKS[ink]["rgb"], dtype=np.float64)
        dx = plan["misregister_px"] if i else 0.0
        dy = plan["misregister_px"] if i else 0.0
        screen = _riso_screen(w, h, plan["pitch_px"],
                              plan["angles_deg"][i], dx, dy)
        dots = screen < densities[i]
        # multiply overprint: ink only where a dot prints.
        out = np.where(dots[..., None], out * rgb / 255.0, out)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def riso_print(img, seed=7):
    """STYLES-compatible riso recipe: the default two-ink press
    (fluorescent pink + teal) with *seed* for the paper texture."""
    return riso_render(img, riso_plan(size=img.convert("RGB").size,
                                      seed=seed))


def riso_check(img):
    """Check a rendered riso print against the press rules. Returns
    ``{"black_pixels", "darkest", "paper_fraction", "ok"}`` — ok means
    no pure-black pixel and paper still shows through (highlights).
    ``darkest`` is the smallest per-pixel channel sum (0..765): a
    single ink channel may be 0 (teal has no red), but no printed
    pixel is ever (0, 0, 0)."""
    arr = np.asarray(img.convert("RGB"))
    black = int(np.all(arr == 0, axis=2).sum())
    darkest = int(arr.astype(int).sum(axis=2).min())
    near_paper = np.all(np.abs(arr.astype(int)
                               - np.array(PAPER_WARM)) <= 25, axis=2)
    paper_fraction = float(near_paper.mean())
    return {"black_pixels": black, "darkest": darkest,
            "paper_fraction": round(paper_fraction, 4),
            "ok": black == 0 and paper_fraction > 0.02}


STYLES = {
    "ink_wash": ink_wash,
    "watercolor": watercolor,
    "chalkboard": chalkboard,
    "ukiyoe": ukiyoe,
    "riso-print": riso_print,
}


# ---------------------------------------------------------------------------
# Taxonomy, backdrops, looks, theme frames, plugin registry.
#
# Modelled on the video-talkcraft study (108 motion-recipe cards with a
# two-filter taxonomy — input type first, then sentence semantics from
# a 26-word closed vocabulary; card fidelity >= 0.55; 12 frame-driven
# backdrops; eight theme frames for single-video shots) and the
# promo-film-looks study (glass + aurum looks). The Pen's own numbers
# and parameter sets below; no code or card is copied from the studied
# repositories. The 26-word vocabulary is shared with pen_director.py
# (same list, pinned equal by test_pen_director_v2.py).
# ---------------------------------------------------------------------------

# Input types of the 108-card taxonomy (first filter).
CARD_INPUT_TYPES = ("V", "图", "截图", "文", "界", "场")
# 26-word closed semantic vocabulary (second filter / annotation).
SEMANTIC_VOCABULARY = (
    "hook", "paradox", "self-intro", "call-to-action", "data", "proof",
    "number", "quote", "setting", "escalation", "snap", "explanation",
    "consequence", "callback", "twist", "question", "promise",
    "warning", "story", "mechanism", "payoff", "contrast", "reveal",
    "tension", "resolution", "invitation",
)
# The taxonomy holds 108 cards in total (the studied count).
TAXONOMY_CARD_COUNT = 108
# Card-fidelity floor: a used card must match its template by >= 0.55
# (0.55 leaves room for skinning; rewriting the motion drops below).
CARD_FIDELITY_MIN = 0.55


def taxonomy_index(cards=None):
    """The 108-card taxonomy index: input-type x semantics.

    ``cards`` is a list of ``{"slug", "input_type", "semantics",
    "energy"}`` dicts (the Pen's own registered cards). Returns the
    two-filter index ``{"input_types", "semantics", "capacity",
    "registered", "index"}`` where ``index[input_type][semantic]`` is
    the list of card slugs matching both filters. Capacity is always
    108; ``registered`` is how many cards the Pen actually holds.
    """
    index = {t: {s: [] for s in SEMANTIC_VOCABULARY}
             for t in CARD_INPUT_TYPES}
    registered = 0
    for card in (cards or []):
        itype = card.get("input_type")
        if itype not in CARD_INPUT_TYPES:
            raise ValueError("unknown card input type %r" % (itype,))
        for sem in card.get("semantics") or []:
            if sem not in SEMANTIC_VOCABULARY:
                raise ValueError("semantic %r is not in the 26-word "
                                 "closed vocabulary" % (sem,))
            index[itype][sem].append(str(card["slug"]))
        registered += 1
    return {"input_types": list(CARD_INPUT_TYPES),
            "semantics": list(SEMANTIC_VOCABULARY),
            "capacity": TAXONOMY_CARD_COUNT,
            "registered": registered,
            "index": index}


def taxonomy_lookup(index, input_type, semantic):
    """Card slugs for one (input type, semantic) pair of the index."""
    if input_type not in CARD_INPUT_TYPES:
        raise ValueError("unknown input type %r" % (input_type,))
    if semantic not in SEMANTIC_VOCABULARY:
        raise ValueError("semantic %r is not in the closed vocabulary"
                         % (semantic,))
    return list(index["index"][input_type][semantic])


def card_fidelity_ok(similarity):
    """Card-fidelity rule: similarity to the real card >= 0.55 passes."""
    return float(similarity) >= CARD_FIDELITY_MIN


# 12 frame-driven backdrops (6 light + 6 dark), zero random: every
# backdrop is a pure function of (name, t). Each entry: mode, base
# colour, accent colour, flow kind and flow speed (cycles per second).
BACKDROPS = {
    "pastel-mesh-flow": {"mode": "light", "base": (242, 236, 222),
                         "accent": (196, 148, 120), "flow": "mesh",
                         "speed": 0.05},
    "paper-grain": {"mode": "light", "base": (246, 244, 238),
                    "accent": (210, 200, 180), "flow": "grain",
                    "speed": 0.0},
    "dawn-wash": {"mode": "light", "base": (250, 228, 205),
                  "accent": (240, 160, 110), "flow": "gradient",
                  "speed": 0.03},
    "chalk-mist": {"mode": "light", "base": (232, 236, 230),
                   "accent": (170, 190, 175), "flow": "mesh",
                   "speed": 0.04},
    "linen-light": {"mode": "light", "base": (240, 238, 232),
                    "accent": (200, 195, 180), "flow": "grain",
                    "speed": 0.0},
    "sky-gradient": {"mode": "light", "base": (200, 220, 240),
                     "accent": (135, 180, 210), "flow": "gradient",
                     "speed": 0.02},
    "mesh-flow-dark": {"mode": "dark", "base": (18, 20, 28),
                       "accent": (90, 110, 160), "flow": "mesh",
                       "speed": 0.05},
    "night-slate": {"mode": "dark", "base": (28, 32, 40),
                    "accent": (70, 90, 110), "flow": "gradient",
                    "speed": 0.02},
    "charcoal-smoke": {"mode": "dark", "base": (24, 24, 26),
                       "accent": (90, 85, 80), "flow": "mesh",
                       "speed": 0.04},
    "deep-indigo": {"mode": "dark", "base": (20, 12, 63),
                    "accent": (60, 50, 120), "flow": "gradient",
                    "speed": 0.03},
    "ember-dark": {"mode": "dark", "base": (32, 18, 14),
                   "accent": (160, 70, 40), "flow": "mesh",
                   "speed": 0.05},
    "midnight-blue": {"mode": "dark", "base": (12, 16, 40),
                      "accent": (50, 80, 140), "flow": "gradient",
                      "speed": 0.02},
}


def backdrop_params(name):
    """A copy of one backdrop's parameter dict (KeyError if unknown)."""
    if name not in BACKDROPS:
        raise KeyError("unknown backdrop %r; known: %s"
                       % (name, ", ".join(sorted(BACKDROPS))))
    return dict(BACKDROPS[name])


def render_backdrop(name, t=0.0, size=(1080, 1920)):
    """Render a frame-driven backdrop as a PIL RGB image.

    Deterministic: the same (name, t) always gives the same pixels
    (no random); ``t`` drives the flow (mesh/gradient phase). Grain
    backdrops are static in time (speed 0).
    """
    params = backdrop_params(name)
    w, h = int(size[0]), int(size[1])
    base = np.array(params["base"], dtype=np.float64)
    accent = np.array(params["accent"], dtype=np.float64)
    yy, xx = np.mgrid[0:h, 0:w]
    nx = xx / max(w - 1, 1)
    ny = yy / max(h - 1, 1)
    flow = params["flow"]
    speed = params["speed"]
    if flow == "gradient":
        # Vertical gradient base -> accent, slowly breathing with t.
        mix = ny * (0.5 + 0.5 * math.sin(2 * math.pi * speed * t))
        field = mix[..., None]
    elif flow == "mesh":
        # Two drifting sine meshes blended into the accent.
        m1 = 0.5 + 0.5 * np.sin(2 * math.pi * (nx * 2 + speed * t)
                                + 3 * ny)
        m2 = 0.5 + 0.5 * np.sin(2 * math.pi * (ny * 3 - speed * t)
                                + 2 * nx)
        field = (0.5 * m1 + 0.5 * m2)[..., None] * 0.45
    else:  # grain: static mottling from a fixed seed
        rng = np.random.default_rng(7)
        field = rng.normal(0, 0.02, (h, w))[..., None]
    out = base * (1 - np.clip(field, 0, 1)) + accent * np.clip(field, 0, 1)
    if flow == "grain":
        out = base + field * 255.0 * 0.5
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# Day / golden-hour look presets, with numbers.
DAY_PRESET = {"sun_elevation_deg": 55.0, "colour_temp_k": 5600,
              "key_intensity": 1.0, "sky": (135, 180, 210),
              "shadow_lift": 0.12, "warmth": 0.0}
GOLDEN_PRESET = {"sun_elevation_deg": 8.0, "colour_temp_k": 3200,
                 "key_intensity": 0.85, "sky": (250, 190, 120),
                 "shadow_lift": 0.05, "warmth": 0.35}
LOOK_PRESETS = {"day": DAY_PRESET, "golden": GOLDEN_PRESET}


def look_preset(name):
    """A copy of a day/golden look preset (KeyError if unknown)."""
    if name not in LOOK_PRESETS:
        raise KeyError("unknown look preset %r; known: %s"
                       % (name, ", ".join(sorted(LOOK_PRESETS))))
    return dict(LOOK_PRESETS[name])


# C / B / gilt look specs (promo-film-looks family: glass + aurum).
# C = clean glass, B = bold contrast, gilt = gold/aurum.
LOOK_SPECS = {
    "C": {"name": "clean-glass", "contrast": 1.05, "saturation": 0.95,
          "warmth": 0.0, "vignette": 0.10, "grain": 0.0,
          "highlight": (255, 255, 255)},
    "B": {"name": "bold-contrast", "contrast": 1.25, "saturation": 1.10,
          "warmth": 0.05, "vignette": 0.25, "grain": 0.02,
          "highlight": (240, 240, 235)},
    "gilt": {"name": "aurum-gold", "contrast": 1.10, "saturation": 1.05,
             "warmth": 0.30, "vignette": 0.15, "grain": 0.01,
             "highlight": (255, 215, 130)},
}


def look_spec(name):
    """A copy of one C/B/gilt look spec (KeyError if unknown)."""
    if name not in LOOK_SPECS:
        raise KeyError("unknown look spec %r; known: %s"
                       % (name, ", ".join(sorted(LOOK_SPECS))))
    return dict(LOOK_SPECS[name])


# Eight theme frames for single-video shots (one style per film; no
# bare video, no fake player). Each: border, radius, matte colour,
# caption strip.
THEME_FRAMES = {
    "retro-browser": {"border_px": 10, "radius": 12,
                      "matte": (230, 230, 225), "caption": True,
                      "chrome": "browser-bar"},
    "magazine": {"border_px": 24, "radius": 0,
                 "matte": (250, 248, 242), "caption": True,
                 "chrome": "masthead-rule"},
    "35mm-film": {"border_px": 16, "radius": 4,
                  "matte": (20, 20, 22), "caption": False,
                  "chrome": "sprocket-holes"},
    "polaroid": {"border_px": 28, "radius": 2,
                 "matte": (250, 250, 246), "caption": True,
                 "chrome": "thick-bottom"},
    "blueprint": {"border_px": 8, "radius": 0,
                  "matte": (30, 70, 130), "caption": True,
                  "chrome": "grid-lines"},
    "notebook": {"border_px": 14, "radius": 6,
                 "matte": (245, 240, 220), "caption": False,
                 "chrome": "spiral-binding"},
    "postage": {"border_px": 18, "radius": 0,
                "matte": (240, 235, 220), "caption": False,
                "chrome": "perforation"},
    "double-hairline": {"border_px": 6, "radius": 0,
                        "matte": (250, 250, 250), "caption": False,
                        "chrome": "double-rule"},
}


def theme_frame(name):
    """A copy of one theme-frame spec (KeyError if unknown)."""
    if name not in THEME_FRAMES:
        raise KeyError("unknown theme frame %r; known: %s"
                       % (name, ", ".join(sorted(THEME_FRAMES))))
    return dict(THEME_FRAMES[name])


def frame_image(img, style_name):
    """Wrap *img* in a theme frame: matte border + caption strip.

    Returns a new PIL RGB image, larger than the input by twice the
    border (plus a caption strip for styles that have one). The
    picture itself is untouched — only the frame is added.
    """
    spec = theme_frame(style_name)
    img = img.convert("RGB")
    w, h = img.size
    b = spec["border_px"]
    caption_h = 64 if spec["caption"] else 0
    if spec["chrome"] == "thick-bottom":
        caption_h = 96
    out = Image.new("RGB", (w + 2 * b, h + 2 * b + caption_h),
                    spec["matte"])
    out.paste(img, (b, b))
    d = ImageDraw.Draw(out)
    if spec["chrome"] == "double-rule":
        d.rectangle([2, 2, w + 2 * b - 3, h + 2 * b + caption_h - 3],
                    outline=(30, 30, 30), width=1)
        d.rectangle([b - 3, b - 3, w + b + 2, h + b + 2],
                    outline=(30, 30, 30), width=1)
    return out


# Seven drawn styles as parameter sets (not image recipes): the
# mark-making numbers a renderer uses for each style.
DRAWN_STYLES = {
    "cut-paper": {"edge": "torn", "layers": 5, "shadow_px": 6,
                  "palette": "flat", "texture": "paper"},
    "crosshatch": {"line_spacing_px": 4, "angles_deg": (0, 45, 90, 135),
                   "ink": (25, 25, 30), "layers": 3},
    "riso": {"misregister_px": 2, "ink": "fluorescent",
             "grain": 0.08, "layers": 2, "palette": "two-colour",
             # measured riso-windowseat spec (see riso_plan): halftone
             # 4.5 px at 1080 wide, per-ink screen angles, warm-cream
             # paper, darks are overprints — never pure black.
             "halftone_px": 4.5, "screen_angles_deg": (15.0, 75.0),
             "paper": "warm-cream", "no_pure_black": True},
    "sketchbook": {"line_wobble_px": 1.5, "paper": "cream",
                   "pencil_grey": (90, 90, 95), "eraser_marks": True},
    "math": {"grid": True, "axis": True, "line": "precise",
             "ink": (20, 40, 90), "labels": "typeset"},
    "pixel": {"pixel_size": 8, "palette": "limited-16",
              "dither": True, "outline": "none"},
    "isometric": {"angle_deg": 30.0, "depth": True, "grid": "iso",
                  "palette": "flat", "shadow_px": 4},
}


def drawn_style_params(name):
    """A copy of one drawn style's parameter set (KeyError if unknown)."""
    if name not in DRAWN_STYLES:
        raise KeyError("unknown drawn style %r; known: %s"
                       % (name, ", ".join(sorted(DRAWN_STYLES))))
    return dict(DRAWN_STYLES[name])


# Style-as-plugin registry: name -> {"kind", "params", "apply"}.
# "image" styles carry a callable (the four recipes above); "parameter"
# and "backdrop" styles carry params only and are rendered by the
# caller's own code. Registering never overwrites an existing style.
STYLE_REGISTRY = {}


def register_style(name, kind, params=None, apply=None):
    """Register a style plugin. Raises ValueError on a duplicate name
    or an unknown kind (``image`` / ``parameter`` / ``backdrop``)."""
    if name in STYLE_REGISTRY:
        raise ValueError("style %r is already registered" % (name,))
    if kind not in ("image", "parameter", "backdrop"):
        raise ValueError("unknown style kind %r" % (kind,))
    STYLE_REGISTRY[name] = {"kind": kind, "params": dict(params or {}),
                            "apply": apply}
    return dict(STYLE_REGISTRY[name])


def get_registered_style(name):
    """A registered style entry (KeyError if unknown)."""
    if name not in STYLE_REGISTRY:
        raise KeyError("style %r is not registered; known: %s"
                       % (name, ", ".join(sorted(STYLE_REGISTRY))))
    return STYLE_REGISTRY[name]


def list_registered_styles(kind=None):
    """Registered style names, optionally filtered by kind."""
    names = [n for n, e in STYLE_REGISTRY.items()
             if kind is None or e["kind"] == kind]
    return sorted(names)


def apply_registered_style(name, img, **kw):
    """Apply a registered ``image`` style to *img*.

    Raises ValueError for a parameter/backdrop style (those have no
    pixel recipe — use their ``params`` instead).
    """
    entry = get_registered_style(name)
    if entry["kind"] != "image" or entry["apply"] is None:
        raise ValueError("style %r is a %s style with no pixel recipe"
                         % (name, entry["kind"]))
    return entry["apply"](img, **kw)


# Seed the registry with the Pen's own styles (image recipes, the
# seven drawn parameter styles, and the twelve backdrops).
for _name, _fn in STYLES.items():
    register_style(_name, "image", {}, _fn)
for _name, _params in DRAWN_STYLES.items():
    register_style(_name, "parameter", _params)
for _name, _params in BACKDROPS.items():
    register_style("backdrop:" + _name, "backdrop", _params)


def apply_style(name, img, **kw):
    """Apply a named film style. Raises ValueError for unknown names."""
    if name not in STYLES:
        raise ValueError("unknown style %r; known: %s"
                         % (name, ", ".join(sorted(STYLES))))
    return STYLES[name](img, **kw)


def _test_image(size=(480, 270)):
    """A synthetic test picture: sky gradient, sun, mountains, water."""
    w, h = size
    img = Image.new("RGB", size, (135, 180, 210))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)],
               fill=(int(135 + 100 * t), int(180 - 40 * t), int(210 - 90 * t)))
    d.ellipse([w - 130, 30, w - 70, 90], fill=(250, 220, 120))
    d.polygon([(0, h), (120, 90), (260, h)], fill=(60, 90, 70))
    d.polygon([(180, h), (330, 70), (480, h)], fill=(40, 70, 55))
    d.rectangle([0, int(h * 0.78), w, h], fill=(70, 110, 140))
    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = _test_image()
    for name in sorted(STYLES):
        out = apply_style(name, src)
        assert out.size == src.size and out.mode == "RGB"
        assert np.asarray(out).sum() != np.asarray(src).sum(), \
            "%s did not change the image" % name
        path = os.path.join(here, "film_style_demo_%s.png" % name)
        out.save(path)
        print("wrote", path, out.size)
    # unknown style must fail loudly
    try:
        apply_style("no-such-style", src)
    except ValueError as e:
        print("unknown style correctly rejected:", e)
    else:
        raise AssertionError("unknown style was not rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
