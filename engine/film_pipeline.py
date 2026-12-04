"""Living Pen — film_pipeline: storyboard, animatic and stage runner.

Local-film pipeline README (stage order)
=========================================

A film is built by running these stages in order; each stage reads the
output of the one before it and records a per-stage report:

1.  storyboard  — shot list: what happens, in what order, for how long
    (``make_storyboard`` / ``make_shot``). No pixels yet, only intent.
2.  animatic    — the storyboard timed out: frame counts per shot,
    transitions between shots (``animatic_plan``). The edit is decided
    here, before any drawing.
3.  character / scene animation — procedural figures move on the shots:
    walk cycles, breathing, birds on C-curves (``film_character``).
4.  lighting    — day / dusk / night overlays, vignette, glow
    (``film_lighting``).
5.  rendering   — frames are drawn (PIL / NumPy, deterministic).
6.  compositing — layers stacked in depth order, keys and wipes
    (``film_composite``).
7.  sound design — beat grid, procedural music bed, whoosh / impact SFX,
    mix plan (``film_audio``).
8.  colour grade — dual-scheme grade and film-style LUT-ish grade
    (``film_lighting`` again, reusing ``colour`` and ``film_styles``).
9.  export      — frames + audio to MP4 with ffmpeg, verified with
    ffprobe (``film_export``).

``run_pipeline`` executes a list of named stage callables in exactly
this order and returns a report: one entry per stage with status,
elapsed time and a detail dict. A failing stage stops the run and is
recorded as ``failed`` with the exception text — the report, not a
traceback, is the record of what happened.

Everything here is pure and deterministic: no network, no paid
services, no randomness (seeds are explicit where used).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

__all__ = [
    "Shot",
    "Storyboard",
    "make_shot",
    "make_storyboard",
    "validate_storyboard",
    "total_duration",
    "animatic_plan",
    "run_pipeline",
    "stage_report",
]

# Valid transitions between shots (see film_composite for the pixels).
TRANSITIONS = ("cut", "crossfade", "wipe-left", "wipe-right",
               "wipe-up", "wipe-down", "fade-black")


@dataclass
class Shot:
    """One shot: a single continuous camera setup.

    ``duration`` is in seconds; ``transition`` is how this shot *leaves*
    (the transition into the *next* shot). ``camera`` is a free-form
    dict understood by ``film_camera`` (e.g. ``{"kind": "push-in",
    "zoom": 0.12}``). ``notes`` is human-readable intent.
    """
    shot_id: str
    description: str
    duration: float
    transition: str = "cut"
    camera: dict = field(default_factory=dict)
    notes: str = ""


@dataclass
class Storyboard:
    """A film's shot list plus its delivery format."""
    title: str
    fps: int = 24
    width: int = 1080
    height: int = 1920
    shots: list = field(default_factory=list)


def make_shot(shot_id, description, duration, transition="cut",
              camera=None, notes=""):
    """Build one validated Shot."""
    if not isinstance(shot_id, str) or not shot_id:
        raise ValueError("shot_id must be a non-empty string")
    if float(duration) <= 0:
        raise ValueError("shot duration must be positive")
    if transition not in TRANSITIONS:
        raise ValueError(f"unknown transition: {transition!r}")
    return Shot(shot_id=shot_id, description=str(description),
                duration=float(duration), transition=transition,
                camera=dict(camera or {}), notes=str(notes))


def make_storyboard(title, shots, fps=24, width=1080, height=1920):
    """Build a Storyboard from a list of Shots (or shot dicts)."""
    built = []
    for s in shots:
        if isinstance(s, Shot):
            built.append(s)
        elif isinstance(s, dict):
            built.append(make_shot(**s))
        else:
            raise ValueError("shots must be Shot objects or dicts")
    if not built:
        raise ValueError("a storyboard needs at least one shot")
    if int(fps) <= 0 or int(width) <= 0 or int(height) <= 0:
        raise ValueError("fps, width and height must be positive")
    return Storyboard(title=str(title), fps=int(fps),
                      width=int(width), height=int(height), shots=built)


def validate_storyboard(board):
    """Check a storyboard: unique ids, positive durations, known transitions.

    Returns a dict ``{"valid": bool, "errors": [...]}``.
    """
    errors = []
    seen = set()
    for s in board.shots:
        if s.shot_id in seen:
            errors.append(f"duplicate shot id: {s.shot_id}")
        seen.add(s.shot_id)
        if s.duration <= 0:
            errors.append(f"shot {s.shot_id}: non-positive duration")
        if s.transition not in TRANSITIONS:
            errors.append(f"shot {s.shot_id}: bad transition "
                          f"{s.transition!r}")
    if board.fps <= 0:
        errors.append("fps must be positive")
    return {"valid": not errors, "errors": errors}


def total_duration(board):
    """Total film length in seconds (sum of shot durations)."""
    return float(sum(s.duration for s in board.shots))


def animatic_plan(board):
    """Time the storyboard out: frame counts and edit points per shot.

    Returns a list of dicts, one per shot, with ``start_s``, ``end_s``,
    ``start_frame``, ``end_frame`` (exclusive) and the shot's
    transition out. Frame counts are exact: the sum of all shot frame
    counts equals ``round(total_duration * fps)``.
    """
    total_frames = int(round(total_duration(board) * board.fps))
    plan = []
    frame = 0
    for s in board.shots:
        n = int(round(s.duration * board.fps))
        plan.append({
            "shot_id": s.shot_id,
            "description": s.description,
            "start_s": frame / board.fps,
            "end_s": (frame + n) / board.fps,
            "start_frame": frame,
            "end_frame": frame + n,
            "frames": n,
            "transition_out": s.transition,
            "camera": dict(s.camera),
        })
        frame += n
    # Fix any rounding drift on the last shot so the total is exact.
    drift = total_frames - frame
    if drift and plan:
        plan[-1]["frames"] += drift
        plan[-1]["end_frame"] += drift
        plan[-1]["end_s"] = plan[-1]["end_frame"] / board.fps
    return plan


def stage_report(name, status, detail=None, elapsed_s=0.0):
    """One stage's report entry."""
    return {"stage": name, "status": status,
            "elapsed_s": round(float(elapsed_s), 3),
            "detail": dict(detail or {})}


def run_pipeline(stages, context=None):
    """Run pipeline stages in order, recording a per-stage report.

    *stages* is a list of ``(name, callable)`` pairs; each callable
    takes the shared *context* dict and returns a detail dict (or None).
    The context dict is passed through so stages can hand results to
    later stages. Returns ``{"ok": bool, "stages": [...]}``; on the
    first failure the run stops and that stage is marked ``failed``
    with the exception message in its detail.
    """
    ctx = dict(context or {})
    reports = []
    ok = True
    for name, fn in stages:
        started = time.monotonic()
        try:
            detail = fn(ctx)
            reports.append(stage_report(
                name, "done", detail or {},
                time.monotonic() - started))
        except Exception as exc:  # noqa: BLE001 - recorded, not raised
            ok = False
            reports.append(stage_report(
                name, "failed", {"error": f"{type(exc).__name__}: {exc}"},
                time.monotonic() - started))
            break
    return {"ok": ok, "stages": reports}
