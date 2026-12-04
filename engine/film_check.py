"""Living Pen — film_check: machine-checkable QA for a film before render.

Modelled on ``oxframe check`` (oxygenframe/oxframe, MIT/Apache-2.0):
a film is checked against a small named rule set *before* any frame is
rendered, and every finding names its rule, severity, time range, node
and a fix hint — plus a storyboard-grid style report.

Rules (all pure Python, no rendering needed)
--------------------------------------------
``out_of_frame``      an overlay layer (text / figure) lies partly or
                      wholly outside the frame rectangle.
``safe_area``         a text layer sits inside the 5% action-safe margin
                      of a frame edge (may be cropped on some screens).
``text_overflow``     estimated text width exceeds its box width.
``low_contrast``      WCAG contrast ratio between text and its
                      background is below 4.5:1.
``too_fast``          a shot is shorter than 0.5 s, or a text layer is
                      on screen for less than its reading time
                      (15 characters per second, minimum 0.5 s).
``dead_time``         a shot longer than 3 s with no camera move, no
                      text layer and no animation note — nothing
                      changes on screen.
``nondeterministic``  a shot's camera dict or notes reference unseeded
                      randomness or wall-clock time (``random``,
                      ``time.time``, ``datetime.now`` …). The Pen's
                      determinism contract: the same frame rendered
                      twice must be byte-identical.

The input is a :class:`film_pipeline.Storyboard` plus optional
:class:`Layer` overlays. ``check_storyboard`` returns findings sorted
by start time; ``check_report`` wraps them with pass/fail counts.
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "Finding",
    "Layer",
    "check_report",
    "check_storyboard",
    "contrast_ratio",
    "estimate_text_width",
    "RULES",
]

# Rule catalogue: rule name -> (severity, one-line description).
RULES = {
    "out_of_frame": ("error", "layer lies outside the frame rectangle"),
    "safe_area": ("warning", "text inside the 5% action-safe margin"),
    "text_overflow": ("error", "text wider than its box"),
    "low_contrast": ("error", "text/background contrast below 4.5:1"),
    "too_fast": ("error", "shot or text on screen too briefly to read"),
    "dead_time": ("warning", "long shot with nothing changing"),
    "nondeterministic": ("error", "unseeded randomness / wall-clock use"),
}

SAFE_MARGIN = 0.05          # 5% of frame width/height
MIN_SHOT_SECONDS = 0.5     # a shot shorter than this is too fast
DEAD_TIME_SECONDS = 3.0     # a static shot longer than this is dead time
MIN_CONTRAST = 4.5          # WCAG AA for normal text
READ_CHARS_PER_SECOND = 15.0
CHAR_WIDTH_FACTOR = 0.6     # average glyph width as a fraction of font size

# Anything that makes a frame depend on unseeded randomness or the clock.
NONDETERMINISTIC_MARKERS = (
    "random", "time.time", "datetime.now", "date.today",
    "math.random", "performance.now", "date.now", "uuid",
)


@dataclass
class Layer:
    """One overlay on one shot: a text box or a figure.

    Coordinates are frame pixels: ``(x, y)`` is the top-left corner,
    ``w``/``h`` the box size. ``fg``/``bg`` are ``#RRGGBB`` colours
    (text layers only; figures may leave them empty).
    """
    layer_id: str
    shot_id: str
    kind: str = "text"          # "text" or "figure"
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    font_size: float = 48.0
    text: str = ""
    fg: str = "#FFFFFF"
    bg: str = "#000000"


@dataclass
class Finding:
    """One rule violation, with everything needed to fix it."""
    rule: str
    severity: str               # "error" or "warning"
    start_s: float
    end_s: float
    node: str                   # shot_id or layer_id
    message: str
    hint: str

    def as_dict(self) -> dict:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "start_s": round(self.start_s, 3),
            "end_s": round(self.end_s, 3),
            "node": self.node,
            "message": self.message,
            "hint": self.hint,
        }


def estimate_text_width(text: str, font_size: float) -> float:
    """Rough text width in pixels (average glyph = 0.6 x font size)."""
    return len(text) * font_size * CHAR_WIDTH_FACTOR


def _parse_hex(colour: str) -> tuple:
    """Parse ``#RRGGBB`` (or ``#RGB``) into (r, g, b) 0..255 ints."""
    c = colour.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        raise ValueError(f"bad colour {colour!r}: expected #RRGGBB")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(rgb: tuple) -> float:
    """Relative luminance per WCAG 2.1."""
    def channel(v: int) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio between two ``#RRGGBB`` colours (1..21)."""
    l1 = _luminance(_parse_hex(fg))
    l2 = _luminance(_parse_hex(bg))
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _shot_times(board) -> dict:
    """shot_id -> (start_s, end_s) from the board's shot order."""
    times = {}
    t = 0.0
    for shot in board.shots:
        times[shot.shot_id] = (t, t + float(shot.duration))
        t += float(shot.duration)
    return times


def _has_camera_move(shot) -> bool:
    camera = getattr(shot, "camera", None) or {}
    kind = str(camera.get("kind", "")).lower()
    return bool(kind) and kind not in ("static", "none", "fixed")


def _check_shot(board, shot, start_s, end_s, layers) -> list:
    findings = []
    shot_layers = [ly for ly in layers if ly.shot_id == shot.shot_id]
    duration = float(shot.duration)

    # too_fast: the shot itself.
    if duration < MIN_SHOT_SECONDS:
        findings.append(Finding(
            "too_fast", "error", start_s, end_s, shot.shot_id,
            f"shot lasts {duration:.2f}s, under the {MIN_SHOT_SECONDS}s minimum",
            "Lengthen the shot or merge it into its neighbour.",
        ))

    # dead_time: long shot, nothing moves, nothing is said, nothing noted.
    if (duration > DEAD_TIME_SECONDS and not _has_camera_move(shot)
            and not shot_layers and not (getattr(shot, "notes", "") or "").strip()):
        findings.append(Finding(
            "dead_time", "warning", start_s, end_s, shot.shot_id,
            f"shot lasts {duration:.1f}s with no camera move, layer or note",
            "Add a camera move, a text layer, or cut the shot shorter.",
        ))

    # nondeterministic: unseeded randomness / wall-clock references.
    haystack = " ".join([
        str(getattr(shot, "camera", {}) or {}),
        getattr(shot, "notes", "") or "",
        getattr(shot, "description", "") or "",
    ]).lower()
    for marker in NONDETERMINISTIC_MARKERS:
        if marker in haystack:
            findings.append(Finding(
                "nondeterministic", "error", start_s, end_s, shot.shot_id,
                f"shot references {marker!r} — frames would differ per render",
                "Replace with a seeded value (explicit seed in the shot's "
                "camera dict) so the same frame renders identically.",
            ))
            break

    width, height = float(board.width), float(board.height)
    for layer in shot_layers:
        # out_of_frame
        if (layer.x < 0 or layer.y < 0
                or layer.x + layer.w > width or layer.y + layer.h > height):
            findings.append(Finding(
                "out_of_frame", "error", start_s, end_s, layer.layer_id,
                f"layer box ({layer.x:.0f},{layer.y:.0f} "
                f"{layer.w:.0f}x{layer.h:.0f}) exceeds frame {width:.0f}x{height:.0f}",
                "Move the layer inside the frame or shrink its box.",
            ))
        if layer.kind != "text":
            continue
        # safe_area (only meaningful when the layer is inside the frame)
        mx, my = width * SAFE_MARGIN, height * SAFE_MARGIN
        if (layer.x < mx or layer.y < my
                or layer.x + layer.w > width - mx
                or layer.y + layer.h > height - my):
            findings.append(Finding(
                "safe_area", "warning", start_s, end_s, layer.layer_id,
                "text sits inside the 5% action-safe margin of a frame edge",
                "Pull the text at least 5% of the frame size from every edge.",
            ))
        # text_overflow
        needed = estimate_text_width(layer.text, layer.font_size)
        if needed > layer.w and layer.w > 0:
            findings.append(Finding(
                "text_overflow", "error", start_s, end_s, layer.layer_id,
                f"text needs ~{needed:.0f}px but the box is {layer.w:.0f}px wide",
                "Widen the box, shrink the font, or split the line in two.",
            ))
        # low_contrast
        try:
            ratio = contrast_ratio(layer.fg, layer.bg)
        except ValueError:
            findings.append(Finding(
                "low_contrast", "error", start_s, end_s, layer.layer_id,
                f"unparsable colour fg={layer.fg!r} bg={layer.bg!r}",
                "Use #RRGGBB colours for text and background.",
            ))
            continue
        if ratio < MIN_CONTRAST:
            findings.append(Finding(
                "low_contrast", "error", start_s, end_s, layer.layer_id,
                f"contrast {ratio:.2f}:1 is below the {MIN_CONTRAST}:1 minimum",
                "Lighten the text or darken the background until the "
                "ratio reaches 4.5:1.",
            ))
        # too_fast: the text is not on screen long enough to read.
        read_time = max(MIN_SHOT_SECONDS,
                        len(layer.text) / READ_CHARS_PER_SECOND)
        if duration < read_time:
            findings.append(Finding(
                "too_fast", "error", start_s, end_s, layer.layer_id,
                f"text needs ~{read_time:.1f}s to read but the shot is "
                f"{duration:.1f}s",
                "Lengthen the shot or shorten the line.",
            ))
    return findings


def check_storyboard(board, layers=()) -> list:
    """Check a storyboard (+ optional layers); findings sorted by time.

    ``board`` is a :class:`film_pipeline.Storyboard`; ``layers`` is an
    iterable of :class:`Layer`. Returns a list of :class:`Finding`.
    """
    times = _shot_times(board)
    findings = []
    for shot in board.shots:
        start_s, end_s = times[shot.shot_id]
        findings.extend(_check_shot(board, shot, start_s, end_s, layers))
    findings.sort(key=lambda f: (f.start_s, f.rule, f.node))
    return findings


def check_report(board, layers=()) -> dict:
    """Full QA report: pass/fail, counts, and findings as plain dicts."""
    findings = check_storyboard(board, layers)
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    return {
        "title": getattr(board, "title", ""),
        "passed": errors == 0,
        "errors": errors,
        "warnings": warnings,
        "findings": [f.as_dict() for f in findings],
    }
