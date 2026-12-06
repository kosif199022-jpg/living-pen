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
    # Governance (video-talkcraft / video-shotcraft / stickman studies).
    "SHOTBOOK_FACES",
    "SAMPLE_SHOT_ID",
    "MAX_REVIEW_ROUNDS",
    "AUDIO_FIRST_IMAGE_S",
    "ACCEPTANCE_TESTS",
    "shotbook_entry",
    "make_shotbook",
    "sample_shot_gate",
    "directions_gate",
    "triple_acceptance",
    "segmented_master_plan",
    "frame_zero_poster",
    "run_three_tests",
    "versioned_revision",
    "keep_flag",
    "never_put_back",
    "silence_before_hit",
    "image_windows",
    "one_hero_per_line",
    "time_forward_ok",
    "layout_rhythm_check",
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
    # Frame 0 is the poster: when True this shot's first frame is the
    # film's cover frame (the loop-cover / frame-0-is-poster rule).
    poster: bool = False


@dataclass
class Storyboard:
    """A film's shot list plus its delivery format."""
    title: str
    fps: int = 24
    width: int = 1080
    height: int = 1920
    shots: list = field(default_factory=list)


def make_shot(shot_id, description, duration, transition="cut",
              camera=None, notes="", poster=False):
    """Build one validated Shot."""
    if not isinstance(shot_id, str) or not shot_id:
        raise ValueError("shot_id must be a non-empty string")
    if float(duration) <= 0:
        raise ValueError("shot duration must be positive")
    if transition not in TRANSITIONS:
        raise ValueError(f"unknown transition: {transition!r}")
    return Shot(shot_id=shot_id, description=str(description),
                duration=float(duration), transition=transition,
                camera=dict(camera or {}), notes=str(notes),
                poster=bool(poster))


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


# ---------------------------------------------------------------------------
# Governance: SHOTBOOK, gates, acceptance, revisions.
#
# Modelled on the video-talkcraft narration-film workflow (SHOTBOOK
# layer-matrix storyboard, sample-shot-first, triple acceptance with a
# fresh-context reviewer, segmented master rendering) and the
# video-shotcraft / stickman director rules. All numbers below are the
# studies' numbers, restated in the Pen's own implementation; nothing
# is copied from the studied repositories.
# ---------------------------------------------------------------------------

# The three faces of every shot in the SHOTBOOK layer matrix.
SHOTBOOK_FACES = ("background", "subject", "text")
# Default sample shot id (the first shot is the sample by convention).
SAMPLE_SHOT_ID = "s01"
# Review loop cap: at most 3 independent-review rounds in total.
MAX_REVIEW_ROUNDS = 3
# Audio-first storyboarding: ~8 s of audio per image; first frame at
# 0 s, last image covers the full audio.
AUDIO_FIRST_IMAGE_S = 8.0
# The three acceptance tests every film must pass.
ACCEPTANCE_TESTS = ("is-it-this-product", "energy-shape",
                    "is-any-stretch-a-slide")


def shotbook_entry(shot_id, background="", subject="", text="",
                   beats=None, material="", skinning="", unfinished=None):
    """One SHOTBOOK layer-matrix entry for a shot.

    The layer matrix has three faces (background / subject / text) plus
    a beats list (``{"t": s, "anchor": str, "what": str}``), a
    machine-readable material line (``material`` — a path, or ``"文"``
    for a pure-motion shot; empty means the material is missing and
    the shot FAILS preflight), a skinning line (``card -> what skin
    changed``) and an unfinished list (anything the film does not do
    yet, with its blocker).
    """
    return {
        "shot_id": str(shot_id),
        "faces": {"background": str(background),
                  "subject": str(subject),
                  "text": str(text)},
        "beats": [dict(b) for b in (beats or [])],
        "material": str(material),
        "skinning": str(skinning),
        "unfinished": [str(u) for u in (unfinished or [])],
    }


def make_shotbook(board, entries, style_sheet=None, sample_shot_id=None):
    """Assemble a SHOTBOOK for a storyboard: G0 style sheet + entries.

    ``entries`` is a list of ``shotbook_entry`` dicts, one per shot;
    every shot in *board* must have an entry and every entry must name
    a real shot. ``style_sheet`` is the G0 style record (domain,
    background strategy, accent, font character, material, energy).
    The sample shot (default ``s01``) is recorded in G0.
    """
    shot_ids = [s.shot_id for s in board.shots]
    entry_ids = [e["shot_id"] for e in entries]
    errors = []
    for sid in shot_ids:
        if sid not in entry_ids:
            errors.append(f"shot {sid} has no SHOTBOOK entry")
    for eid in entry_ids:
        if eid not in shot_ids:
            errors.append(f"SHOTBOOK entry {eid} names no shot")
    sample = sample_shot_id or SAMPLE_SHOT_ID
    if sample not in shot_ids:
        errors.append(f"sample shot {sample} is not in the storyboard")
    return {
        "title": board.title,
        "g0_style_sheet": dict(style_sheet or {}),
        "sample_shot": sample,
        "entries": [dict(e) for e in entries],
        "valid": not errors,
        "errors": errors,
    }


def sample_shot_gate(shotbook, sample_approved, implemented_shots):
    """Sample-shot-first gate: only the sample shot is built fully,
    the rest stay placeholders until the sample is confirmed.

    ``sample_approved`` is the creator's yes/no after seeing the
    voiced single-shot preview; ``implemented_shots`` lists the shot
    ids that are fully implemented (not placeholders). Passes only
    when the sample shot is approved AND no other shot is implemented
    yet — building ahead of the sample is the failure the gate exists
    to catch.
    """
    sample = shotbook["sample_shot"]
    others = [s for s in implemented_shots if s != sample]
    reasons = []
    if not sample_approved:
        reasons.append("sample shot %s not approved yet" % sample)
    if sample not in implemented_shots:
        reasons.append("sample shot %s is not implemented" % sample)
    if others:
        reasons.append("shots built before sample approval: %s"
                       % ", ".join(sorted(others)))
    return {"passed": not reasons, "sample_shot": sample,
            "reasons": reasons}


def directions_gate(directions, treatment):
    """3-directions + treatment.md gate: three direction options and a
    written treatment must exist before production starts.

    ``directions`` is a list of direction dicts (each with at least a
    ``"name"``); ``treatment`` is the treatment text. Passes only when
    there are >= 3 directions and the treatment is non-empty.
    """
    reasons = []
    if len(directions or []) < 3:
        reasons.append("need 3 directions, got %d"
                       % len(directions or []))
    if not str(treatment or "").strip():
        reasons.append("treatment.md is empty")
    return {"passed": not reasons,
            "directions": len(directions or []),
            "treatment_chars": len(str(treatment or "")),
            "reasons": reasons}


def triple_acceptance(machine_gates, review_rounds):
    """Triple acceptance: machine gates + fresh-context review + rules.

    ``machine_gates`` is a list of ``{"name": str, "passed": bool}`` —
    all must pass. ``review_rounds`` is a list of review rounds, each
    ``{"reviewer": "independent" | "self", "p0_p1_fixed": bool}``:
    at least one round must come from an independent (fresh-context)
    reviewer — never self-review — P0/P1 findings must be fixed, and
    the total rounds must not exceed :data:`MAX_REVIEW_ROUNDS` (3).
    Returns ``{"accepted": bool, "reasons": [...]}``.
    """
    reasons = []
    failed_gates = [g["name"] for g in (machine_gates or [])
                    if not g.get("passed")]
    if failed_gates:
        reasons.append("machine gates failed: %s"
                       % ", ".join(failed_gates))
    if not review_rounds:
        reasons.append("no independent review round ran")
    else:
        if len(review_rounds) > MAX_REVIEW_ROUNDS:
            reasons.append("review rounds exceed cap %d (got %d)"
                           % (MAX_REVIEW_ROUNDS, len(review_rounds)))
        if not any(r.get("reviewer") == "independent"
                   for r in review_rounds):
            reasons.append("no independent (fresh-context) reviewer; "
                           "self-review is not acceptance")
        unfixed = [i + 1 for i, r in enumerate(review_rounds)
                   if not r.get("p0_p1_fixed")]
        if unfixed:
            reasons.append("P0/P1 not fixed in round(s): %s"
                           % ", ".join(map(str, unfixed)))
    return {"accepted": not reasons, "reasons": reasons,
            "rounds": len(review_rounds or [])}


def segmented_master_plan(board):
    """Segmented master rendering plan: one segment per shot, single
    process per segment, the whole audio track rendered once.

    Returns ``{"segments": [...], "total_frames": int, "audio": "whole"}``.
    Each segment carries its shot id, frame range and frame count; the
    sum of segment frames must equal the animatic total exactly (the
    frame-count assertion that fails the render otherwise).
    """
    plan = animatic_plan(board)
    segments = [{
        "shot_id": p["shot_id"],
        "start_frame": p["start_frame"],
        "end_frame": p["end_frame"],
        "frames": p["frames"],
        "process": "single",
    } for p in plan]
    total = sum(s["frames"] for s in segments)
    expected = int(round(total_duration(board) * board.fps))
    return {"segments": segments, "total_frames": total,
            "expected_frames": expected,
            "frame_count_ok": total == expected,
            "audio": "whole-track-once"}


def frame_zero_poster(board):
    """Frame-0-is-poster: the first shot's first frame is the cover.

    Passes when the first shot is flagged ``poster=True`` (or its
    notes name it the poster). Returns ``{"ok": bool, "shot_id": str}``.
    """
    first = board.shots[0]
    ok = bool(first.poster) or "poster" in first.notes.casefold()
    return {"ok": ok, "shot_id": first.shot_id,
            "poster": bool(first.poster)}


def run_three_tests(product_match, energy_shape_ok, stretch_is_slide):
    """The three acceptance tests, as booleans:

    - ``is-it-this-product``: the film shows this product, not a
      generic one (``product_match``);
    - ``energy-shape``: the energy arc matches the script
      (``energy_shape_ok``);
    - ``is-any-stretch-a-slide``: no stretched still is passed off as
      motion — fails when ``stretch_is_slide`` is true.
    """
    results = {
        "is-it-this-product": bool(product_match),
        "energy-shape": bool(energy_shape_ok),
        "is-any-stretch-a-slide": not bool(stretch_is_slide),
    }
    return {"tests": results, "passed": all(results.values()),
            "failed": [k for k, v in results.items() if not v]}


def versioned_revision(film_id, revision, previous_revision=None):
    """A versioned revision: never overwrite an old draft.

    Returns ``{"film_id", "revision", "previous_revision", "path"}``;
    revision *n* lives at ``<film_id>/rev<n:02d>`` and the previous
    revision number must be exactly *n* - 1 (or None for rev 1).
    """
    n = int(revision)
    if n < 1:
        raise ValueError("revision must be >= 1")
    expected_prev = None if n == 1 else n - 1
    if previous_revision is not None and int(previous_revision) != expected_prev:
        raise ValueError("revision %d must follow revision %s"
                         % (n, expected_prev))
    return {"film_id": str(film_id), "revision": n,
            "previous_revision": expected_prev,
            "path": "%s/rev%02d" % (film_id, n)}


def keep_flag(kept_items, flagged_items):
    """Keep+flag rule: items the creator kept stay kept, and items
    flagged for attention are listed — nothing kept is silently
    dropped and nothing flagged is silently resolved.

    Returns ``{"kept": [...], "flagged": [...]}`` (sorted, deduped).
    """
    return {"kept": sorted(set(map(str, kept_items or []))),
            "flagged": sorted(set(map(str, flagged_items or [])))}


def never_put_back(deleted_items, candidate):
    """Never put back what the creator deleted: True when *candidate*
    is in the deleted list (putting it back is forbidden), else False.
    """
    return str(candidate) in set(map(str, deleted_items or []))


def silence_before_hit(hit_time, silence_s=0.5):
    """Silence before the biggest hit: a quiet window ending at the
    hit, so the hit lands. Returns ``(silence_start, hit_time)``.

    The Pen's own default is 0.5 s of silence; pass an explicit
    *silence_s* to change it.
    """
    hit = float(hit_time)
    sil = float(silence_s)
    if sil < 0:
        raise ValueError("silence must be non-negative")
    return (max(0.0, hit - sil), hit)


def image_windows(duration_s, seconds_per_image=AUDIO_FIRST_IMAGE_S):
    """Audio-first storyboarding: ~8 s of audio per image.

    Returns a list of ``(start_s, end_s)`` windows covering
    *duration_s*: the first image starts at 0 s and the last image
    covers the full audio (its end is exactly *duration_s*).
    """
    total = float(duration_s)
    if total <= 0:
        raise ValueError("duration must be positive")
    per = float(seconds_per_image)
    if per <= 0:
        raise ValueError("seconds_per_image must be positive")
    import math as _math
    n = max(1, _math.ceil(total / per))
    windows = []
    for i in range(n):
        start = i * per
        end = min(total, (i + 1) * per)
        windows.append((start, end))
    return windows


def one_hero_per_line(lines):
    """One hero per line + spotlight: each line may carry at most one
    hero element. ``lines`` is a list of ``{"line": str, "heroes":
    [...]}``. Returns ``{"ok": bool, "violations": [...]}`` naming
    any line with two or more heroes.
    """
    violations = []
    for entry in lines or []:
        heroes = entry.get("heroes") or []
        if len(heroes) > 1:
            violations.append("line %r has %d heroes: %s"
                              % (entry.get("line", ""), len(heroes),
                                 ", ".join(map(str, heroes))))
    return {"ok": not violations, "violations": violations}


def time_forward_ok(events):
    """Time-forward rule: story events must move forward in time.

    ``events`` is a list of ``{"t": seconds, ...}``. Returns
    ``{"ok": bool, "violations": [...]}`` — a violation names the
    first event that goes backwards.
    """
    violations = []
    prev = None
    for ev in events or []:
        t = float(ev["t"])
        if prev is not None and t < prev:
            violations.append("event at %.2fs goes back before %.2fs"
                              % (t, prev))
            break
        prev = t
    return {"ok": not violations, "violations": violations}


def layout_rhythm_check(shots):
    """Layout-rhythm table (video-talkcraft layout.md / G0 rules).

    ``shots`` is a list of dicts with ``"card"``, ``"host_form"``,
    ``"material_container"`` and ``"broll"`` keys. Checks:

    - the same presentation card is not used 3 shots in a row;
    - no card is used in more than 1/3 of the film (>= 6-shot films);
    - host form / material container change at least once in every
      3 consecutive shots;
    - the same B-roll never appears in adjacent shots.

    Returns ``{"ok": bool, "violations": [...]}``.
    """
    shots = list(shots or [])
    violations = []
    cards = [s.get("card") for s in shots]
    for i in range(len(cards) - 2):
        if cards[i] is not None and cards[i] == cards[i + 1] == cards[i + 2]:
            violations.append("card %r used 3 shots in a row "
                              "(shots %d-%d)" % (cards[i], i, i + 2))
    if len(shots) >= 6:
        from collections import Counter
        counts = Counter(c for c in cards if c is not None)
        limit = len(shots) / 3.0
        for card, n in sorted(counts.items()):
            if n > limit:
                violations.append("card %r in %d of %d shots (> 1/3)"
                                  % (card, n, len(shots)))
    for i in range(len(shots) - 2):
        window = shots[i:i + 3]
        hosts = {s.get("host_form") for s in window}
        mats = {s.get("material_container") for s in window}
        if len(hosts) == 1 and len(mats) == 1:
            violations.append("shots %d-%d: neither host form nor "
                              "material container changes"
                              % (i, i + 2))
    for a, b in zip(shots, shots[1:]):
        if a.get("broll") is not None and a.get("broll") == b.get("broll"):
            violations.append("same B-roll %r in adjacent shots"
                              % (a.get("broll"),))
    return {"ok": not violations, "violations": violations}


TAKE_CHAIN_STAGES = ("cinematographer", "renderer", "critic", "continuity")


def shot_take_plan(shots):
    """Plan one parallel take chain per shot (original).

    Each shot gets its own independent chain of stages in fixed order
    (cinematographer -> renderer -> critic -> continuity), so shots can
    be worked in parallel without blocking each other; a shot is only
    ready for the cut when every stage passed, and the first failed
    stage names where its retake must restart.  Stage results are given
    as ``{"shot": id, "stages": {stage: bool}}``; missing stages count
    as not yet run, unknown stages are an error.
    """
    entries, seen = [], set()
    for shot in shots or []:
        sid = shot.get("shot")
        if not sid or sid in seen:
            raise ValueError(f"duplicate or missing shot {sid!r}")
        seen.add(sid)
        stages = shot.get("stages") or {}
        unknown = set(stages) - set(TAKE_CHAIN_STAGES)
        if unknown:
            raise ValueError(f"unknown stages {sorted(unknown)} for {sid!r}")
        failed = [s for s in TAKE_CHAIN_STAGES if stages.get(s) is False]
        pending = [s for s in TAKE_CHAIN_STAGES if s not in stages]
        entries.append({"shot": sid,
                        "approved": not failed and not pending,
                        "retake_from": failed[0] if failed else None,
                        "pending": tuple(pending)})
    if not entries:
        raise ValueError("no shots")
    return {"ok": all(e["approved"] for e in entries), "entries": entries,
            "approved": tuple(e["shot"] for e in entries if e["approved"])}


def edit_decision_plan(takes):
    """Build the edit decision list from approved takes only (original).

    Takes are ``{"shot": id, "duration_s": n, "approved": bool}`` in
    board order.  Only approved takes enter the cut, laid end to end
    with exact start times; unapproved shots are reported as gaps so a
    missing approval can never silently shorten the film.
    """
    entries, gaps, seen, cursor = [], [], set(), 0.0
    for take in takes or []:
        sid = take.get("shot")
        if not sid or sid in seen:
            raise ValueError(f"duplicate or missing shot {sid!r}")
        seen.add(sid)
        dur = float(take.get("duration_s", 0))
        if dur <= 0:
            raise ValueError(f"bad duration for {sid!r}")
        if not take.get("approved"):
            gaps.append(sid)
            continue
        entries.append({"shot": sid, "start_s": round(cursor, 6),
                        "duration_s": dur,
                        "end_s": round(cursor + dur, 6)})
        cursor += dur
    if not seen:
        raise ValueError("no takes")
    return {"ok": not gaps, "entries": entries, "gaps": tuple(gaps),
            "total_s": round(cursor, 6)}

CANVAS_NODE_KINDS = ("reference", "shot", "previs", "note")
CAMERA_MODES = ("follow", "look_at", "free")


def storyboard_canvas_plan(nodes, links):
    """Validate a node-canvas storyboard and its provenance (original).

    Nodes are ``{"id":.., "kind": reference|shot|previs|note}`` and
    links ``{"from": id, "to": id}`` meaning the target was derived
    from the source, so provenance is never lost when a capture comes
    back onto the board.  Unknown kinds/endpoints, self-links,
    duplicate links and cycles are errors.  Returns a topological
    order, each node's source ancestors, and orphan nodes (no links).
    """
    kinds, order_in = {}, []
    for node in nodes or []:
        nid, kind = node.get("id"), node.get("kind")
        if not nid or nid in kinds:
            raise ValueError(f"duplicate or missing node {nid!r}")
        if kind not in CANVAS_NODE_KINDS:
            raise ValueError(f"unknown kind {kind!r} for {nid!r}")
        kinds[nid] = kind; order_in.append(nid)
    if not kinds:
        raise ValueError("no nodes")
    parents = {n: set() for n in kinds}
    children = {n: set() for n in kinds}
    seen_links = set()
    for link in links or []:
        a, b = link.get("from"), link.get("to")
        if a not in kinds or b not in kinds:
            raise ValueError(f"link to unknown node {a!r}->{b!r}")
        if a == b:
            raise ValueError(f"self link on {a!r}")
        if (a, b) in seen_links:
            raise ValueError(f"duplicate link {a!r}->{b!r}")
        seen_links.add((a, b)); parents[b].add(a); children[a].add(b)
    # Kahn topological sort, input order breaks ties deterministically.
    ready = [n for n in order_in if not parents[n]]
    topo, indeg = [], {n: len(parents[n]) for n in kinds}
    while ready:
        n = ready.pop(0); topo.append(n)
        for c in order_in:
            if c in children[n]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
    if len(topo) != len(kinds):
        raise ValueError("canvas links contain a cycle")
    ancestors = {}
    for n in topo:
        acc = set()
        for p in parents[n]:
            acc.add(p); acc |= set(ancestors[p])
        ancestors[n] = tuple(x for x in topo if x in acc)
    orphans = tuple(n for n in order_in
                    if not parents[n] and not children[n])
    return {"ok": True, "order": tuple(topo), "ancestors": ancestors,
            "orphans": orphans,
            "shots": tuple(n for n in topo if kinds[n] == "shot")}


def previs_capture_plan(captures, views_required=4):
    """Plan four-view previs captures back onto the board (original).

    Each capture is ``{"shot": id, "t": seconds, "views": [...],
    "camera_mode": follow|look_at|free, "source_node": id}``.  A
    capture is complete only with exactly ``views_required`` distinct
    views and its source node named, so a returned frame always keeps
    its provenance link; incomplete captures are named, not dropped.
    """
    if views_required <= 0:
        raise ValueError("views_required must be positive")
    entries, seen = [], set()
    for cap in captures or []:
        sid = cap.get("shot")
        if not sid or sid in seen:
            raise ValueError(f"duplicate or missing shot {sid!r}")
        seen.add(sid)
        t = float(cap.get("t", -1))
        if t < 0:
            raise ValueError(f"bad capture time for {sid!r}")
        mode = cap.get("camera_mode", "free")
        if mode not in CAMERA_MODES:
            raise ValueError(f"unknown camera_mode {mode!r} for {sid!r}")
        views = list(cap.get("views") or [])
        if len(views) != len(set(views)):
            raise ValueError(f"duplicate views for {sid!r}")
        complete = (len(views) == views_required
                    and bool(cap.get("source_node")))
        entries.append({"shot": sid, "t": t, "views": tuple(views),
                        "camera_mode": mode,
                        "source_node": cap.get("source_node"),
                        "complete": complete})
    if not entries:
        raise ValueError("no captures")
    entries.sort(key=lambda e: (e["t"], e["shot"]))
    incomplete = tuple(e["shot"] for e in entries if not e["complete"])
    return {"ok": not incomplete, "entries": entries,
            "incomplete": incomplete}


def runtime_override_plan(authored, overrides):
    """Apply playback overrides without mutating the authored project.

    Model only (source/playback separation): *authored* and *overrides*
    are JSON-like dicts.  Nested dicts merge key by key; any other value
    replaces.  Override keys must already exist in the authored project
    (a typo must not silently invent a setting), and the returned
    ``effective`` project is a deep copy -- mutating it, or applying the
    overrides, never touches *authored*.  ``changed`` lists the dotted
    paths whose effective value differs.
    """
    import copy as _copy
    if not isinstance(authored, dict) or not authored:
        raise ValueError("authored project must be a non-empty dict")
    if not isinstance(overrides, dict):
        raise ValueError("overrides must be a dict")
    effective = _copy.deepcopy(authored)
    changed = []

    def _apply(dst, src, prefix):
        for key, value in src.items():
            if key not in dst:
                raise ValueError(f"override for unknown key {prefix + key!r}")
            path = prefix + key
            if isinstance(value, dict) and isinstance(dst[key], dict):
                _apply(dst[key], value, path + ".")
            elif dst[key] != value:
                dst[key] = _copy.deepcopy(value)
                changed.append(path)

    _apply(effective, overrides, "")
    return {"effective": effective, "changed": tuple(sorted(changed)),
            "authored_unchanged": True}


def format_migration_plan(current, target, migrations):
    """Plan a versioned project-format migration chain (original).

    *migrations* is a list of ``{"from": v, "to": v, "name": str}``
    steps.  The plan walks from *current* to *target* one declared step
    at a time: downgrades, missing links, duplicate/conflicting steps
    and steps that do not move forward are errors, never guesses.
    Already at *target* is an empty, ok plan.
    """
    current, target = int(current), int(target)
    if current <= 0 or target <= 0:
        raise ValueError("versions must be positive")
    if target < current:
        raise ValueError("downgrade migrations are not planned")
    by_from = {}
    for step in migrations or []:
        frm, to, name = int(step["from"]), int(step["to"]), step.get("name")
        if to <= frm:
            raise ValueError(f"migration {name!r} does not move forward")
        if not name:
            raise ValueError("migration step needs a name")
        if frm in by_from:
            raise ValueError(f"conflicting migrations from version {frm}")
        by_from[frm] = {"from": frm, "to": to, "name": name}
    steps, version = [], current
    while version < target:
        step = by_from.get(version)
        if step is None or step["to"] > target:
            raise ValueError(f"no migration path from version {version} "
                             f"to {target}")
        steps.append(step)
        version = step["to"]
    return {"ok": True, "from": current, "to": target, "steps": steps,
            "step_count": len(steps)}


def shared_clock_plan(tracks, fps=24, duration_s=None):
    """Align animation/typography/music/sound events to one frame clock.

    Model only (code-authored film on a shared clock): every track event
    time is snapped to its nearest frame; the plan reports the exact
    drift per event so a cue that would land between frames is visible
    before rendering, never silently shifted.  Kinds are the four lanes
    of a code-authored film; unknown kinds, duplicate track names and
    events outside the film are errors.
    """
    fps = float(fps)
    if fps <= 0:
        raise ValueError("fps must be positive")
    if not tracks:
        raise ValueError("at least one track is required")
    kinds = ("animation", "typography", "music", "sound")
    seen, out, worst = set(), [], 0.0
    for track in tracks:
        name, kind = track.get("name"), track.get("kind")
        if not name or name in seen:
            raise ValueError(f"duplicate or empty track name {name!r}")
        if kind not in kinds:
            raise ValueError(f"unknown track kind {kind!r}")
        seen.add(name)
        events = []
        for t in track.get("events") or []:
            t = float(t)
            if t < 0 or (duration_s is not None and t > float(duration_s)):
                raise ValueError(f"event {t} outside the film")
            frame = int(round(t * fps))
            drift = frame / fps - t
            worst = max(worst, abs(drift))
            events.append({"t": t, "frame": frame, "drift_s": drift})
        events.sort(key=lambda e: e["frame"])
        out.append({"name": name, "kind": kind, "events": events,
                    "event_count": len(events)})
    return {"ok": True, "fps": fps, "tracks": out,
            "kinds_present": tuple(sorted({t["kind"] for t in out})),
            "max_abs_drift_s": worst,
            "within_half_frame": worst <= 0.5 / fps + 1e-9}


def master_output_plan(outputs, duration_s):
    """Plan the delivered masters (e.g. 1080p24 + vertical 1080x1920).

    Model only: each output must have even dimensions (H.264 yuv420p),
    a positive fps and a unique name.  The plan reports orientation,
    exact frame count and pixel-frame render cost per master, and
    whether both portrait and landscape masters are covered.
    """
    import math as _math
    duration_s = float(duration_s)
    if duration_s <= 0:
        raise ValueError("duration_s must be positive")
    if not outputs:
        raise ValueError("at least one output is required")
    seen, out = set(), []
    for o in outputs:
        name = o.get("name")
        w, h, fps = int(o["width"]), int(o["height"]), float(o["fps"])
        if not name or name in seen:
            raise ValueError(f"duplicate or empty output name {name!r}")
        if w <= 0 or h <= 0 or w % 2 or h % 2:
            raise ValueError(f"output {name!r} needs positive even dimensions")
        if fps <= 0:
            raise ValueError(f"output {name!r} needs a positive fps")
        seen.add(name)
        frames = int(_math.ceil(duration_s * fps))
        out.append({"name": name, "width": w, "height": h, "fps": fps,
                    "orientation": ("portrait" if h > w else
                                    "landscape" if w > h else "square"),
                    "frames": frames, "pixel_frames": w * h * frames})
    orientations = {o["orientation"] for o in out}
    return {"ok": True, "outputs": out,
            "has_portrait": "portrait" in orientations,
            "has_landscape": "landscape" in orientations,
            "total_pixel_frames": sum(o["pixel_frames"] for o in out)}
