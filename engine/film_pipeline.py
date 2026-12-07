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
    "cut_list_plan",
    "transition_justification_plan",
    "shot_take_plan",
    "edit_decision_plan",
    "storyboard_canvas_plan",
    "previs_capture_plan",
    "runtime_override_plan",
    "format_migration_plan",
    "shared_clock_plan",
    "master_output_plan",
    "tick_timebase_plan",
    "three_point_edit_plan",
    "svg_import_review_plan",
    "single_evaluator_plan",
    "local_only_route_plan",
    "spend_cap_plan",
    "page_film_plan",
    "point_edit_plan",
    "motion_md_plan",
    "revision_guard_plan",
    "stopmotion_capture_plan",
    "stopmotion_export_plan",
    "style_template_plan",
    "editable_project_plan",
    "canvas_workflow_plan",
    "canvas_summary_plan",
    "bench_shot_plan",
    "glow_bloom_plan",
    "board_beat_plan",
    "board_variant_plan",
    "newsreel_plan",
    "film_stock_plan",
    "paragraph_shot_plan",
    "static_frame_budget_plan",
    "word_cue_scene_plan",
    "agent_self_check_plan",
    "approval_gate_plan",
    "container_render_plan",
    "vector_scene_record_plan",
    "free_tts_voice_plan",
    "source_to_video_plan",
    "pluggable_render_engine_plan",
    "word_timeline_spine_plan",
    "check_word_alignment",
    "word_timeline_reel_plan",
    "draw_word_timeline_frame",
    "word_timeline_frame_hash",
    "render_word_timeline_reel",
    "quality_rubric_plan",
    "svg_frame_tree_plan",
    "frame_encode_handoff_plan",
    "perception_tool_plan",
    "technical_qa_gate_plan",
    "code_first_composition_plan",
    "typed_effect_signal_plan",
    "composition_registry_plan",
    "slide_deck_video_plan",
    "film_folder_plan",
    "engine_clock_plan",
    "wireframe_reveal_plan",
    "reveal_source_plan",
    "draw_wireframe_reveal_frame",
    "wireframe_reveal_frame_hash",
    "render_wireframe_reveal",
    "seek_scene_plan",
    "code_soundtrack_plan",
    "shared_world_plan",
    "determinism_source_scan_plan",
    "data_block_variant_plan",
    "finish_package_plan",
    "reel_script_lint_plan",
    "baked_physics_plan",
    "custom_renderer_plan",
    "clock_synced_audio_plan",
    "board_camera_plan",
    "licence_credit_plan",
    "measured_sentence_cue_plan",
    "preupload_qa_gate_plan",
    "motion_card_beat_plan",
    "thumbnail_ab_plan",
    "lyric_gap_coverage_plan",
    "lyric_text_safety_plan",
    "lyric_scene_anchor_plan",
    "chunked_render_stream_plan",
    "layered_text_crisp_plan",
    "vertical_relayout_plan",
    "style_catalog_lookup_plan",
    "render_at_export_plan",
    "shape_morph_transition_plan",
    "payoff_silence_plan",
    "directional_sprite_bake_plan",
    "framing_lock_plan",
    "storyboard_sheet_plan",
    "storyboard_zoom_plan",
    "zero_asset_film_plan",
    "reference_film_target_plan",
    "axis_camera_plan",
    "continuity_reference_plan",
    "shot_sheet_plan",
    "film_manifest_timeline_plan",
    "clip_candidate_plan",
    "vertical_clip_layout_plan",
    "retime_segment_plan",
    "pip_chroma_plan",
    "editable_code_artifact_plan",
    "rerender_variant_plan",
    "beat_map_still_plan",
    "sfx_peak_align_plan",
    "ffmpeg_tool_contract_plan",
    "edit_review_sheet_plan",
    "role_layer_edit_plan",
    "notes_driven_edit_plan",
    "tile_repeat_plan",
    "sprite_sheet_export_plan",
    "edit_lease_plan",
    "dry_run_edit_plan",
    "ik_pose_frame_plan",
    "legacy_project_import_plan",
    "whiteboard_drawon_plan",
    "project_recovery_plan",
    "subtitle_cue_qc_plan",
    "local_transcribe_model_plan",
    "repeated_take_cut_plan",
    "nle_handoff_plan",
    "highlight_score_plan",
    "conversational_edit_plan",
    "acoustic_filler_cut_plan",
    "camera_color_match_plan",
    "style_rules_plan",
    "inbox_drop_plan",
    "best_take_selection_plan",
    "face_safe_caption_plan",
    "boundary_snap_plan",
    "cursor_track_reframe_plan",
    "visual_recipe_registry_plan",
    "scene_asset_pair_plan",
    "ink_component_order_plan",
    "stroke_reveal_time_plan",
    "render_whiteboard_drawon",
    "validate_scene_json",
    "draw_scene_frame",
    "render_scene_json",
    "procedural_foley_plan",
    "eraser_correction_plan",
    "paper_collage_layer_plan",
    "checkpoint_resume_plan",
    "draw_paper_collage_frame",
    "render_paper_collage_scene",
    "diary_page_reveal_plan",
    "page_flip_plan",
    "draw_diary_reveal_frame",
    "render_diary_page_reveal",
    "thread_video_plan",
    "draw_thread_frame",
    "render_thread_video",
    "motion_ir_plan",
    "draw_motion_ir_frame",
    "render_motion_ir",
    "walkthrough_plan",
    "draw_walkthrough_frame",
    "render_walkthrough",
    "lens_shot_plan",
    "launch_film_structure_plan",
    "draw_lens_shot_frame",
    "render_launch_film",
    "vo_word_budget_plan",
    "upgrade_manifest_plan",
    "draw_animatic_frame",
    "render_animatic",
    "style_kit_plan",
    "story_grammar_plan",
    "draw_style_frame",
    "style_piece_frame_hash",
    "render_style_piece",
    # Scrub-driven pieces (oil-oil/oil-motion study, MIT -- model only).
    "SCRUB_DRIVERS",
    "SCRUB_TIME_CONTROLS",
    "concept_contract_plan",
    "scrub_timeline_plan",
    "draw_scrub_frame",
    "scrub_piece_frame_hash",
    "render_scrub_piece",
    # Count-up graph reels (artemnovitckii/claude-animation-skills
    # study, MIT -- model only).
    "GRAPH_THEMES",
    "GRAPH_SAFE_TOP_FRAC",
    "GRAPH_SAFE_BOTTOM_FRAC",
    "graph_countup_plan",
    "safe_area_contact_sheet_plan",
    "draw_graph_frame",
    "graph_frame_hash",
    "render_graph_countup",
    # Math explainer reels (iart-ai/manim-skills study, MIT -- model only).
    "MATH_FUNCTIONS",
    "math_explainer_plan",
    "draw_math_frame",
    "math_frame_hash",
    "render_math_explainer",
    # Taste dials (Leonxlnx/taste-skill-classics study, MIT -- model only).
    "TASTE_MODES",
    "TASTE_PALETTES",
    "taste_dials_plan",
    "draw_taste_frame",
    "taste_frame_hash",
    "render_taste_reel",
    # Render QC (venthewise/frame-motion study, MIT -- model only).
    "render_qc_plan",
    "qc_rendered_video",
    # Style batch (lumtekvn/lumreels study, MIT -- model only).
    "style_batch_plan",
    "text_preflight_plan",
    "draw_style_batch_frame",
    "style_batch_frame_hash",
    "render_style_batch",
    # Workprint loop (JamesDimachkie/make-the-film study,
    # Apache-2.0 -- model only).
    "causal_arc_plan",
    "doubt_proof_plan",
    "render_workprint",
    "verify_delivery",
    # Commercial launch packs (WoYun520/codefilm-studio study,
    # Apache-2.0 -- model only).
    "LAUNCH_PACKS",
    "launch_pack_plan",
    "dual_master_audio_plan",
    "qa_sheet_gate_plan",
    "draw_launch_pack_frame",
    "launch_pack_frame_hash",
    "render_launch_pack_piece",
    # UI continuity (WoYun520/continuity-craft study,
    # MIT -- model only).
    "flip_opacity",
    "flip_transition_plan",
    "continuity_compare_plan",
    "draw_flip_frame",
    "flip_frame_hash",
    "render_flip_reel",
    # Scene graph (dangminhtai/motionkit2d study, licence
    # unverified -- model only).
    "scene_graph_plan",
    "draw_scene_graph_frame",
    "scene_graph_frame_hash",
    "render_scene_graph",
    # Lower-third overlays (Ohswedd/pymotion study, PyMotion
    # Source Available License 1.0 -- model only).
    "lower_third_plan",
    "draw_lower_third_frame",
    "lower_third_frame_hash",
    "render_lower_third",
    # Pre-render determinism proof (smwbev/framewright
    # study, MIT -- model only).
    "determinism_proof_plan",
    "prove_frame_determinism",
    # Render budget (awesomeguy2323/keep-warm study, no licence
    # declared -- model only).
    "render_budget_plan",
    "render_budget_report",
    "render_with_budget",
    # Delivery presets (Ohswedd/pymotion study, PyMotion Source
    # Available License 1.0 -- model only).
    "list_delivery_presets",
    "delivery_preset_plan",
    "delivery_approval_plan",
    "render_delivery",
    # Reel manifest (mahmadmanzoor/reel-studio study, MIT --
    # model only; stage order also from the
    # projectalphatech/alpha-video-skill study, MIT).
    "reel_manifest_plan",
    "reel_manifest_fingerprint",
    "reel_manifest_mark_stage",
    "reel_manifest_resume",
    "save_reel_manifest",
    "load_reel_manifest",
    # Synthetic rig turntable (arabian-guy08/
    # 3d-model-to-animation-pipeline study, MIT -- model only).
    "rig_calibration_plan",
    "rig_forward_kinematics",
    "rig_action_angles",
    "verify_rig_deformation",
    "draw_turntable_frame",
    "turntable_frame_hash",
    "render_turntable",
    "reading_reel_plan",
    "draw_reading_frame",
    "reading_frame_hash",
    "render_reading_reel",
    # Word timings from raw text (mafateeh-al-tharwa study, no
    # licence declared -- model only; the estimate follows the
    # studied generate-audio-timings shape, the check enforces
    # the reader contract the reading reel already requires).
    "audiobook_timings_plan",
    "check_audiobook_timings",
    "reading_reel_plan_from_text",
    # Beat grid + rhythm sheet (alchaincyf/huashu-motion
    # study, MIT -- model only; beat-grid shape also from the
    # kuhnhomeuk-cell/procedural-film study, MIT).
    "beat_grid_plan",
    "rhythm_sheet_plan",
    "draw_rhythm_frame",
    "rhythm_frame_hash",
    "render_rhythm_reel",
    "carry_probe_plan",
    "beat_probe_plan",
    "draw_beat_probe_sheet",
    "beat_probe_sheet_hash",
    "render_beat_probe_sheet",
    # Early film plans (shot/plan helpers from the first film
    # slices; public and tested but never listed here -- added
    # in the 2026-12-07 audit).
    "typed_port_plan",
    "bound_clip_regen_plan",
    "line_shot_plan",
    "safe_area_grip_plan",
    "voice_first_scene_plan",
    "paper_scrap_caption_plan",
    "toon_shot_plan",
    "double_render_check_plan",
    "spec_shot_plan",
    "pixel_crisp_plan",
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


TICKS_PER_SECOND = 254_016_000_000


def tick_timebase_plan(rates, ticks_per_second=TICKS_PER_SECOND):
    """Check frame/sample rates land exactly on an integer tick grid.

    Model only (integer timebase): a rate given as (numerator,
    denominator) — e.g. (24000, 1001) for 23.976 fps or (48000, 1)
    for audio — is exact when ticks_per_second * denominator is
    divisible by numerator, so every frame/sample boundary is a whole
    tick and no rounding drift accumulates over a long film.
    """
    tps = int(ticks_per_second)
    if tps <= 0:
        raise ValueError("ticks_per_second must be positive")
    if not rates:
        raise ValueError("at least one rate is required")
    out = []
    for r in rates:
        num, den = int(r[0]), int(r[1])
        if num <= 0 or den <= 0:
            raise ValueError(f"rate {(num, den)} must be positive")
        total, rem = divmod(tps * den, num)
        out.append({"rate": (num, den), "ticks_per_unit": total,
                    "exact": rem == 0, "remainder": rem})
    return {"ok": all(o["exact"] for o in out),
            "ticks_per_second": tps, "rates": out,
            "all_exact": all(o["exact"] for o in out)}


def three_point_edit_plan(total_frames, at_frame, length_frames, operation):
    """Plan a three-point edit (insert/overwrite/lift/extract).

    Model only: insert pushes downstream material later and grows the
    timeline; overwrite replaces in place (growing only past the end);
    lift removes leaving a gap of the same length; extract removes and
    closes the gap.  Returns the new total, the affected range and the
    downstream shift so the edit is checked before it is applied.
    """
    total, at, length = int(total_frames), int(at_frame), int(length_frames)
    if total < 0 or at < 0 or at > total:
        raise ValueError("edit point outside the timeline")
    if length <= 0:
        raise ValueError("length_frames must be positive")
    if operation not in ("insert", "overwrite", "lift", "extract"):
        raise ValueError(f"unknown operation {operation!r}")
    if operation in ("lift", "extract") and at + length > total:
        raise ValueError("cannot remove past the end of the timeline")
    if operation == "insert":
        new_total, shift, gap = total + length, length, 0
    elif operation == "overwrite":
        new_total = max(total, at + length)
        shift, gap = 0, 0
    elif operation == "lift":
        new_total, shift, gap = total, 0, length
    else:  # extract
        new_total, shift, gap = total - length, -length, 0
    return {"ok": True, "operation": operation,
            "range": (at, at + length), "total_frames": total,
            "new_total_frames": new_total, "downstream_shift": shift,
            "gap_frames": gap}


def cut_list_plan(segments):
    """Plan an agent-proposed cut list for human approval (original).

    Model only: an assistant may propose source ranges, but only
    segments the human marked ``approved`` enter the render timeline;
    unapproved proposals stay listed as pending and are never rendered
    silently.  Approved ranges from the same source must not overlap
    (that would repeat footage), ids must be unique, and the output
    timeline is contiguous from zero in proposal order.
    """
    if not segments:
        raise ValueError("at least one segment is required")
    seen, render, pending, cursor = set(), [], [], 0.0
    approved_ranges = {}
    for seg in segments:
        sid = str(seg.get("id", ""))
        source = str(seg.get("source", ""))
        if not sid or sid in seen:
            raise ValueError(f"segment id {sid!r} empty or duplicated")
        seen.add(sid)
        if not source:
            raise ValueError(f"segment {sid} has no source")
        start, end = float(seg["start"]), float(seg["end"])
        if start < 0 or end <= start:
            raise ValueError(f"segment {sid} range must satisfy 0 <= start < end")
        if not seg.get("approved"):
            pending.append(sid)
            continue
        for other_start, other_end in approved_ranges.get(source, []):
            if start < other_end and other_start < end:
                raise ValueError(
                    f"approved segment {sid} overlaps another range of {source}")
        approved_ranges.setdefault(source, []).append((start, end))
        render.append({"id": sid, "source": source,
                       "source_start": start, "source_end": end,
                       "output_start": cursor,
                       "output_end": cursor + (end - start)})
        cursor += end - start
    return {"ok": bool(render) and not pending,
            "render": render, "pending": pending,
            "total_duration": cursor,
            "approved_count": len(render)}


def transition_justification_plan(boundaries):
    """Keep a fancy transition only where the story actually changes.

    Model only: a dissolve, dip or push is justified only at a change
    of time, place or chapter; anywhere else the honest edit is a hard
    cut, so an unjustified fancy transition is planned back to ``cut``
    and flagged rather than rendered as decoration.
    """
    if not boundaries:
        raise ValueError("at least one boundary is required")
    planned, unjustified = [], []
    for i, b in enumerate(boundaries):
        transition = str(b.get("transition", "cut"))
        if transition not in ("cut", "dissolve", "dip", "push"):
            raise ValueError(f"unknown transition {transition!r}")
        reasons = [name for name in ("time", "place", "chapter")
                   if b.get(f"{name}_change")]
        justified = transition == "cut" or bool(reasons)
        if not justified:
            unjustified.append(b.get("id", i))
        planned.append({"id": b.get("id", i), "requested": transition,
                        "planned": transition if justified else "cut",
                        "justified": justified, "reasons": reasons})
    return {"ok": not unjustified, "boundaries": planned,
            "unjustified": unjustified}


def svg_import_review_plan(elements, supported, approximated=None):
    """Review an SVG import before it becomes editable layers.

    Model only: every imported element is classified up front as
    ``kept`` (natively supported), ``approximated`` (converted with a
    named loss) or ``dropped`` (unsupported) so nothing vanishes
    silently during sanitising; the caller shows the review and only
    then commits the editable layers.
    """
    if not elements:
        raise ValueError("at least one element is required")
    supported = {str(k) for k in supported}
    approximated = {str(k): str(v) for k, v in (approximated or {}).items()}
    overlap = supported & set(approximated)
    if overlap:
        raise ValueError(f"kinds both supported and approximated: {sorted(overlap)}")
    seen, kept, approx, dropped = set(), [], [], []
    for el in elements:
        eid = str(el.get("id", ""))
        kind = str(el.get("kind", ""))
        if not eid or eid in seen:
            raise ValueError(f"element id {eid!r} empty or duplicated")
        seen.add(eid)
        if not kind:
            raise ValueError(f"element {eid} has no kind")
        if kind in supported:
            kept.append(eid)
        elif kind in approximated:
            approx.append({"id": eid, "kind": kind, "loss": approximated[kind]})
        else:
            dropped.append({"id": eid, "kind": kind})
    return {"ok": not dropped, "lossless": not approx and not dropped,
            "kept": kept, "approximated": approx, "dropped": dropped,
            "editable_count": len(kept) + len(approx)}


def single_evaluator_plan(consumers, evaluator):
    """Require canvas, preview and every exporter to share one evaluator.

    Model only: each consumer names the evaluator build it reads
    animation from; any consumer on a different evaluator can show a
    different picture from the export, so mismatches are listed and
    the plan is not ok until all agree on the canonical evaluator.
    """
    if not consumers:
        raise ValueError("at least one consumer is required")
    evaluator = str(evaluator)
    if not evaluator:
        raise ValueError("evaluator id must not be empty")
    seen, agreed, mismatched = set(), [], []
    for c in consumers:
        name = str(c.get("name", ""))
        if not name or name in seen:
            raise ValueError(f"consumer name {name!r} empty or duplicated")
        seen.add(name)
        used = str(c.get("evaluator", ""))
        if used == evaluator:
            agreed.append(name)
        else:
            mismatched.append({"name": name, "evaluator": used})
    return {"ok": not mismatched, "evaluator": evaluator,
            "agreed": agreed, "mismatched": mismatched}


def local_only_route_plan(tasks):
    """Route every film task locally; block cloud/paid generation routes.

    Model only: each task names where it would run (``local``,
    ``cloud`` or ``paid``) and its estimated cost.  The Pen's rule is
    local apps + code only and nothing paid, so any non-local route or
    any positive cost is blocked and listed, never silently rerouted;
    the caller must supply a local replacement.
    """
    if not tasks:
        raise ValueError("at least one task is required")
    seen, allowed, blocked = set(), [], []
    for t in tasks:
        tid = str(t.get("id", ""))
        route = str(t.get("route", ""))
        if not tid or tid in seen:
            raise ValueError(f"task id {tid!r} empty or duplicated")
        seen.add(tid)
        if route not in ("local", "cloud", "paid"):
            raise ValueError(f"task {tid} route must be local/cloud/paid")
        cost = float(t.get("cost", 0.0))
        if cost < 0:
            raise ValueError(f"task {tid} cost must not be negative")
        if route == "local" and cost == 0.0:
            allowed.append(tid)
        else:
            blocked.append({"id": tid, "route": route, "cost": cost,
                            "reason": "non-local route" if route != "local"
                            else "positive cost"})
    return {"ok": not blocked, "allowed": allowed, "blocked": blocked}


def spend_cap_plan(jobs, cap):
    """Admit jobs in order until a hard spend cap would be exceeded.

    Model only: estimates are taken as given; a job is admitted only
    while the running total stays within ``cap`` (inclusive).  The
    first job that would cross the cap and everything after it are
    deferred, so the cap is never crossed by rounding or reordering.
    With the Pen's nothing-paid rule the cap is 0 and only free local
    jobs are admitted.
    """
    if not jobs:
        raise ValueError("at least one job is required")
    cap = float(cap)
    if cap < 0:
        raise ValueError("cap must not be negative")
    seen, admitted, deferred, total = set(), [], [], 0.0
    for j in jobs:
        jid = str(j.get("id", ""))
        if not jid or jid in seen:
            raise ValueError(f"job id {jid!r} empty or duplicated")
        seen.add(jid)
        cost = float(j.get("cost", 0.0))
        if cost < 0:
            raise ValueError(f"job {jid} cost must not be negative")
        if not deferred and total + cost <= cap:
            admitted.append(jid); total += cost
        else:
            deferred.append(jid)
    return {"ok": not deferred, "cap": cap, "total": total,
            "remaining": cap - total, "admitted": admitted,
            "deferred": deferred}


def page_film_plan(pages, entry="film.html"):
    """Plan a film authored as one page per shot (original).

    Model only (code-as-source film folder): *pages* are shot pages in
    play order, each ``{"id":.., "file": "shot.html", "duration_s": n}``,
    under an *entry* manifest page that is not itself a shot.  The plan
    lays the pages on one contiguous timeline with exact start/end
    seconds, so a renderer and a hand editor read the same order and
    timing.  Duplicate ids/files, a shot reusing the entry file,
    non-HTML files and non-positive durations are rejected.
    """
    if not pages:
        raise ValueError("at least one shot page is required")
    entry = str(entry)
    if not entry.endswith(".html"):
        raise ValueError("entry must be an .html manifest page")
    seen_ids, seen_files, timeline, t = set(), set(), [], 0.0
    for pg in pages:
        pid, fname = str(pg.get("id", "")), str(pg.get("file", ""))
        if not pid or pid in seen_ids:
            raise ValueError(f"page id {pid!r} empty or duplicated")
        if not fname.endswith(".html") or fname in seen_files:
            raise ValueError(f"page file {fname!r} not .html or duplicated")
        if fname == entry:
            raise ValueError("a shot page cannot reuse the entry file")
        dur = float(pg.get("duration_s", 0.0))
        if dur <= 0:
            raise ValueError(f"page {pid} duration_s must be positive")
        seen_ids.add(pid); seen_files.add(fname)
        timeline.append({"id": pid, "file": fname, "start_s": t,
                         "end_s": t + dur, "duration_s": dur})
        t += dur
    return {"ok": True, "entry": entry, "pages": timeline,
            "total_s": t, "count": len(timeline)}


_POINT_EDITS = ("move", "scale", "rotate", "text", "trim")


def point_edit_plan(elements, edits):
    """Apply point-and-click edits without re-authoring (original).

    Model only (hand-editable code film): *elements* are
    ``{"id":.., "x":n, "y":n, "scale":n, "rotation":n, "text":str,
    "start_s":n, "end_s":n}`` and *edits* are ``{"id":.., "kind":
    move|scale|rotate|text|trim, ...}`` carrying the new value(s).
    Edits apply in order to a copy — the authored elements are never
    mutated — and only the named fields change, so fixing a title by
    hand never regenerates the shot.  Unknown elements/kinds, a
    non-positive scale and a trim with end <= start are rejected.
    """
    if not elements:
        raise ValueError("at least one element is required")
    by_id = {}
    for el in elements:
        eid = str(el.get("id", ""))
        if not eid or eid in by_id:
            raise ValueError(f"element id {eid!r} empty or duplicated")
        by_id[eid] = dict(el)
    changed = []
    for ed in edits:
        eid, kind = str(ed.get("id", "")), str(ed.get("kind", ""))
        if eid not in by_id:
            raise ValueError(f"edit targets unknown element {eid!r}")
        if kind not in _POINT_EDITS:
            raise ValueError(f"unknown point edit kind {kind!r}")
        el = by_id[eid]
        if kind == "move":
            el["x"], el["y"] = float(ed["x"]), float(ed["y"])
        elif kind == "scale":
            scale = float(ed["scale"])
            if scale <= 0:
                raise ValueError("scale must be positive")
            el["scale"] = scale
        elif kind == "rotate":
            el["rotation"] = float(ed["rotation"]) % 360.0
        elif kind == "text":
            el["text"] = str(ed["text"])
        else:  # trim
            start, end = float(ed["start_s"]), float(ed["end_s"])
            if end <= start:
                raise ValueError("trim end_s must exceed start_s")
            el["start_s"], el["end_s"] = start, end
        if eid not in changed:
            changed.append(eid)
    return {"ok": True, "elements": [by_id[str(e["id"])] for e in elements],
            "changed": changed}


_MOTION_TRANSITIONS = ("cut", "fade", "dissolve", "wipe", "match", "none")


def motion_md_plan(shots, brand_kit=None, aspect="9:16"):
    """Plan a Motion.md-style shot document (original).

    Model only (shot-order document): *shots* are in play order, each
    ``{"id":.., "duration_s": n, "transition": cut|fade|dissolve|wipe|
    match|none, "action": str}`` — the transition is how the shot
    *enters*.  The plan lays shots on one contiguous timeline and
    carries the *brand_kit* tokens (colours/fonts as plain strings)
    and *aspect* with it, so direction, timing and look travel in one
    document instead of scattered notes.  Duplicate ids, unknown
    transitions, non-positive durations, a first shot that fades in
    from nothing (transition must be cut/none) and empty brand tokens
    are rejected.
    """
    if not shots:
        raise ValueError("at least one shot is required")
    if aspect not in ("9:16", "16:9", "1:1"):
        raise ValueError(f"unknown aspect {aspect!r}")
    kit = {}
    for key, val in (brand_kit or {}).items():
        if not str(key) or not str(val):
            raise ValueError("brand kit tokens need key and value")
        kit[str(key)] = str(val)
    seen, timeline, t = set(), [], 0.0
    for i, sh in enumerate(shots):
        sid = str(sh.get("id", ""))
        if not sid or sid in seen:
            raise ValueError(f"shot id {sid!r} empty or duplicated")
        trans = str(sh.get("transition", "cut"))
        if trans not in _MOTION_TRANSITIONS:
            raise ValueError(f"unknown transition {trans!r}")
        if i == 0 and trans not in ("cut", "none"):
            raise ValueError("first shot cannot transition in from nothing")
        dur = float(sh.get("duration_s", 0.0))
        if dur <= 0:
            raise ValueError(f"shot {sid} duration_s must be positive")
        seen.add(sid)
        timeline.append({"id": sid, "start_s": t, "end_s": t + dur,
                         "duration_s": dur, "transition": trans,
                         "action": str(sh.get("action", ""))})
        t += dur
    return {"ok": True, "aspect": aspect, "brand_kit": kit,
            "shots": timeline, "total_s": t, "count": len(timeline)}


def revision_guard_plan(current_revision, edits):
    """Guard edits against overwriting newer work (original).

    Model only (revision-checked editing): *edits* are
    ``{"id":.., "base_revision": n}`` requests made against the
    revision the editor saw.  An edit is admitted only when its base
    is exactly *current_revision*; anything older is stale (a newer
    save landed since) and is deferred for rebase, never applied over
    the newer work.  A base from the future is impossible and is
    rejected, as are duplicate edit ids.
    """
    current = int(current_revision)
    if current < 0:
        raise ValueError("current_revision cannot be negative")
    if not edits:
        raise ValueError("at least one edit is required")
    seen, admitted, stale = set(), [], []
    for ed in edits:
        eid = str(ed.get("id", ""))
        if not eid or eid in seen:
            raise ValueError(f"edit id {eid!r} empty or duplicated")
        seen.add(eid)
        base = int(ed.get("base_revision", -1))
        if base < 0 or base > current:
            raise ValueError(f"edit {eid} base_revision {base} impossible")
        (admitted if base == current else stale).append(eid)
    return {"ok": not stale, "current_revision": current,
            "admitted": admitted, "stale": stale,
            "next_revision": current + (1 if admitted else 0)}


def stopmotion_capture_plan(events, fps=10, min_frames=5):
    """Plan a frame-by-frame capture session (original).

    Model only (stop-motion studio): *events* are "capture", "undo"
    (delete most recent frame) and "export" (create the film, only
    once at least *min_frames* frames exist). The onion-skin overlay
    guides positioning in preview only and is never written into a
    saved frame, so saved frames stay clean. After export the session
    is closed; a capture then starts a new session without losing
    the exported film (counted in *films*).
    """
    fps = float(fps); min_frames = int(min_frames)
    if fps <= 0 or min_frames < 1:
        raise ValueError("fps and min_frames must be positive")
    if not events:
        raise ValueError("at least one event is required")
    frames = films = undos = 0
    exported = []
    for ev in events:
        ev = str(ev)
        if ev == "capture":
            frames += 1
        elif ev == "undo":
            if frames == 0:
                raise ValueError("undo with no captured frame")
            frames -= 1; undos += 1
        elif ev == "export":
            if frames < min_frames:
                raise ValueError(
                    f"export needs >= {min_frames} frames, have {frames}")
            exported.append({"frames": frames,
                             "duration_s": frames / fps})
            films += 1; frames = 0
        else:
            raise ValueError(f"unknown event {ev!r}")
    return {"ok": True, "fps": fps, "min_frames": min_frames,
            "films": films, "exported": exported,
            "pending_frames": frames, "undos": undos,
            "onion_skin": "preview-only", "saved_frames_clean": True}


def stopmotion_export_plan(frame_count, fps=10, width=1280, height=720,
                           gif_scale=0.5, min_frames=5):
    """Plan MP4+GIF outputs for captured frames (original).

    Model only: the film exports as H.264 MP4 at the capture size
    and a smaller lanczos-palette GIF; both dimensions must be even
    (H.264), the GIF is never upscaled, and fewer than *min_frames*
    frames cannot become a film. Raw frames carry no watermark or
    overlay; any mark belongs to the exported outputs only.
    """
    n = int(frame_count); fps = float(fps)
    w = int(width); h = int(height); s = float(gif_scale)
    if n < int(min_frames):
        raise ValueError(f"need >= {min_frames} frames, have {n}")
    if fps <= 0 or w <= 0 or h <= 0 or w % 2 or h % 2:
        raise ValueError("fps positive and dimensions positive even")
    if not 0 < s <= 1:
        raise ValueError("gif_scale must be in (0, 1]")
    gw = max(2, int(w * s) // 2 * 2); gh = max(2, int(h * s) // 2 * 2)
    return {"ok": True, "frames": n, "fps": fps,
            "duration_s": n / fps,
            "mp4": {"width": w, "height": h, "codec": "h264"},
            "gif": {"width": gw, "height": gh, "palette": "lanczos"},
            "raw_frames_clean": True}


def style_template_plan(style, scenes, inputs):
    """Fill a named style template with the owner's own material.

    Model only (adu-motion-video study): a style is a fixed scene
    skeleton -- order, durations, animation/caption/sound slots --
    and the author supplies voiceover, script and footage to fill
    the slots each scene declares. Every declared slot must be
    filled with a non-empty value and nothing undeclared may be
    smuggled in, so a template can never silently drop or invent
    material. Scenes land on one contiguous timeline.
    """
    style = str(style).strip()
    if not style:
        raise ValueError("style name is required")
    if not scenes:
        raise ValueError("at least one scene is required")
    if not isinstance(inputs, dict):
        raise ValueError("inputs must be a mapping of slot to value")
    seen, required, out, t = set(), set(), [], 0.0
    for sc in scenes:
        sid = str(sc.get("id", "")).strip()
        dur = float(sc.get("duration_s", 0))
        slots = [str(s).strip() for s in sc.get("slots", [])]
        if not sid or sid in seen:
            raise ValueError(f"duplicate or empty scene id {sid!r}")
        if dur <= 0:
            raise ValueError(f"scene {sid} duration must be positive")
        if any(not s for s in slots) or len(set(slots)) != len(slots):
            raise ValueError(f"scene {sid} has bad slots")
        seen.add(sid)
        required.update(slots)
        out.append({"id": sid, "start_s": t, "end_s": t + dur,
                    "slots": slots})
        t += dur
    missing = sorted(s for s in required
                     if not str(inputs.get(s, "")).strip())
    extra = sorted(set(inputs) - required)
    if missing:
        raise ValueError(f"unfilled template slots: {missing}")
    if extra:
        raise ValueError(f"inputs not declared by template: {extra}")
    return {"ok": True, "style": style, "scenes": out,
            "total_s": t, "slots_filled": sorted(required)}


def editable_project_plan(render_path, project_path, assets,
                          referenced=()):
    """Plan delivery as render + editable project, never render alone.

    Model only (adu-motion-video study): the finished MP4 ships
    beside the editable project that produced it, so the author can
    keep editing instead of re-rendering from scratch. The project
    file must be distinct from the render, every asset the project
    references must be in the bundle, and no path may appear twice.
    """
    render_path = str(render_path).strip()
    project_path = str(project_path).strip()
    if not render_path.lower().endswith(".mp4"):
        raise ValueError("render must be an .mp4 path")
    if not project_path or project_path == render_path:
        raise ValueError("editable project path must differ from render")
    bundle = [str(a).strip() for a in assets]
    if any(not a for a in bundle) or len(set(bundle)) != len(bundle):
        raise ValueError("assets must be non-empty and unique")
    if render_path in bundle or project_path in bundle:
        raise ValueError("render/project must not repeat as assets")
    refs = [str(r).strip() for r in referenced]
    missing = sorted(set(refs) - set(bundle))
    if missing:
        raise ValueError(f"referenced assets missing from bundle: {missing}")
    return {"ok": True, "render": render_path,
            "project": project_path, "assets": bundle,
            "referenced": sorted(set(refs)),
            "bundle": [render_path, project_path] + bundle,
            "editable": True}


FILM_CANVAS_NODE_KINDS = ("script", "character", "scene", "storyboard",
                     "asset", "task")


def canvas_workflow_plan(nodes, edges):
    """Plan a film canvas of typed nodes wired by dependencies.

    Model only (open-ai-canvas study): script, character, scene,
    storyboard, asset and task nodes live in one project and are
    wired explicitly, so work runs in dependency order instead of
    by memory. Generation routes are not a node kind here: a task
    node is local work the Pen itself can do. Duplicate ids,
    unknown kinds/endpoints, self-edges and cycles are rejected;
    the returned order is deterministic (ready nodes in input
    order, layer by layer).
    """
    ids, kinds = [], {}
    for node in nodes:
        nid = str(node.get("id", "")).strip()
        kind = str(node.get("kind", "")).strip()
        if not nid or nid in kinds:
            raise ValueError("canvas node ids must be non-empty and unique")
        if kind not in FILM_CANVAS_NODE_KINDS:
            raise ValueError(f"unknown canvas node kind: {kind!r}")
        ids.append(nid); kinds[nid] = kind
    if not ids:
        raise ValueError("canvas needs at least one node")
    deps = {nid: set() for nid in ids}
    seen = set()
    for edge in edges:
        src, dst = str(edge[0]).strip(), str(edge[1]).strip()
        if src not in kinds or dst not in kinds:
            raise ValueError("canvas edge endpoint is not a node")
        if src == dst or (src, dst) in seen:
            raise ValueError("canvas edges must not repeat or self-loop")
        seen.add((src, dst)); deps[dst].add(src)
    order, done = [], set()
    while len(order) < len(ids):
        ready = [n for n in ids if n not in done and deps[n] <= done]
        if not ready:
            raise ValueError("canvas dependencies contain a cycle")
        order.extend(ready); done.update(ready)
    counts = {k: list(kinds.values()).count(k)
              for k in FILM_CANVAS_NODE_KINDS if k in kinds.values()}
    return {"ok": True, "order": order, "kinds": kinds,
            "counts": counts, "edges": sorted(seen),
            "local_only": True}


def canvas_summary_plan(nodes, edges, done=()):
    """Summarise a canvas read-only: what is done, ready, blocked.

    Model only (open-ai-canvas study): a read-only summary never
    mutates the project; it reports finished nodes, nodes whose
    dependencies are all finished (ready to work on next), and
    blocked nodes with the unfinished dependencies holding each.
    Unknown done ids are rejected rather than silently ignored.
    """
    plan = canvas_workflow_plan(nodes, edges)
    finished = [str(d).strip() for d in done]
    if len(set(finished)) != len(finished):
        raise ValueError("done ids must be unique")
    unknown = sorted(set(finished) - set(plan["order"]))
    if unknown:
        raise ValueError(f"done ids are not canvas nodes: {unknown}")
    done_set = set(finished)
    deps = {n: set() for n in plan["order"]}
    for src, dst in plan["edges"]:
        deps[dst].add(src)
    ready, blocked = [], {}
    for nid in plan["order"]:
        if nid in done_set:
            continue
        missing = sorted(deps[nid] - done_set)
        if missing:
            blocked[nid] = missing
        else:
            ready.append(nid)
    return {"ok": True, "read_only": True,
            "done": [n for n in plan["order"] if n in done_set],
            "ready": ready, "blocked": blocked,
            "counts": plan["counts"],
            "complete": len(done_set) == len(plan["order"])}


FILM_PORT_TYPES = ("image", "audio", "text", "video", "number", "mask")


def typed_port_plan(nodes, wires):
    """Validate a node graph by typed ports before anything runs.

    Model only (NodeTool study, AGPL lesson-only): nodes declare
    typed input/output ports and wires must match type exactly, so
    a broken graph is caught at wiring time, not mid-render. An
    input type ending in "?" is optional; every other input must
    be wired exactly once. Returns deterministic run order and the
    live intermediate outputs each node exposes for inspection.
    """
    ids, ins, outs = [], {}, {}
    for node in nodes:
        nid = str(node.get("id", "")).strip()
        if not nid or nid in ins:
            raise ValueError("node ids must be non-empty and unique")
        for label, ports in (("inputs", node.get("inputs", {})),
                             ("outputs", node.get("outputs", {}))):
            for port, ptype in ports.items():
                base = str(ptype).rstrip("?")
                if base not in FILM_PORT_TYPES:
                    raise ValueError(f"unknown port type: {ptype!r}")
                if label == "outputs" and str(ptype).endswith("?"):
                    raise ValueError("outputs cannot be optional")
        ids.append(nid)
        ins[nid] = dict(node.get("inputs", {}))
        outs[nid] = dict(node.get("outputs", {}))
    if not ids:
        raise ValueError("graph needs at least one node")
    deps = {n: set() for n in ids}
    wired = set()
    for wire in wires:
        src, sport, dst, dport = (str(w).strip() for w in wire)
        if src not in ins or dst not in ins or src == dst:
            raise ValueError("wire endpoints must be distinct nodes")
        if sport not in outs[src] or dport not in ins[dst]:
            raise ValueError("wire port is not declared")
        if outs[src][sport] != str(ins[dst][dport]).rstrip("?"):
            raise ValueError("wire port types do not match")
        if (dst, dport) in wired:
            raise ValueError("input port wired more than once")
        wired.add((dst, dport)); deps[dst].add(src)
    missing = sorted(f"{n}.{p}" for n in ids for p, t in ins[n].items()
                     if not str(t).endswith("?")
                     and (n, p) not in wired)
    if missing:
        raise ValueError(f"required inputs unwired: {missing}")
    order, done = [], set()
    while len(order) < len(ids):
        ready = [n for n in ids if n not in done and deps[n] <= done]
        if not ready:
            raise ValueError("node graph contains a cycle")
        order.extend(ready); done.update(ready)
    return {"ok": True, "order": order,
            "optional_unwired": sorted(
                f"{n}.{p}" for n in ids for p, t in ins[n].items()
                if str(t).endswith("?") and (n, p) not in wired),
            "live_outputs": {n: sorted(outs[n]) for n in order},
            "local_only": True}


def bound_clip_regen_plan(clips, changed):
    """Plan which timeline clips regenerate after a parameter change.

    Model only (NodeTool study): a clip stays bound to the local
    workflow and parameters that made it, so changing a parameter
    regenerates only the clips bound to that workflow+parameter;
    every other clip is kept byte-for-byte. ``changed`` maps
    workflow id -> changed parameter names; naming a workflow no
    clip is bound to is rejected rather than silently ignored.
    """
    seen, rows = set(), []
    for clip in clips:
        cid = str(clip.get("id", "")).strip()
        wf = str(clip.get("workflow", "")).strip()
        params = [str(p).strip() for p in clip.get("params", ())]
        if not cid or cid in seen or not wf:
            raise ValueError("clip ids unique, workflow required")
        if any(not p for p in params) or len(set(params)) != len(params):
            raise ValueError("clip params must be non-empty and unique")
        seen.add(cid); rows.append((cid, wf, params))
    if not rows:
        raise ValueError("need at least one clip")
    changed = {str(w).strip(): [str(p).strip() for p in ps]
               for w, ps in dict(changed).items()}
    unknown = sorted(set(changed) - {wf for _, wf, _ in rows})
    if unknown:
        raise ValueError(f"changed workflows bind no clip: {unknown}")
    regen, kept = [], []
    for cid, wf, params in rows:
        hit = sorted(set(params) & set(changed.get(wf, ())))
        (regen if hit else kept).append(
            {"id": cid, "workflow": wf, "changed_params": hit}
            if hit else cid)
    return {"ok": True, "regenerate": regen, "keep": kept,
            "regenerate_count": len(regen), "keep_count": len(kept)}


def line_shot_plan(lines):
    """Plan shots per spoken line for a code-drawn story film.

    Model only (toon-pov study): a short film is built from spoken
    lines, each line carried by one or more shots (their example:
    24 shots from 13 lines), captions landing word by word. Every
    line must own at least one shot, shot ids are unique across the
    film, and durations are positive; totals are reported so pacing
    is checked before rendering, never after.
    """
    seen_lines, seen_shots, rows = set(), set(), []
    for line in lines:
        lid = str(line.get("id", "")).strip()
        words = line.get("words", 0)
        shots = line.get("shots", ())
        if not lid or lid in seen_lines:
            raise ValueError("line ids must be non-empty and unique")
        if not isinstance(words, int) or words <= 0:
            raise ValueError("each line needs a positive word count")
        if not shots:
            raise ValueError("each spoken line needs at least one shot")
        total = 0.0
        for shot in shots:
            sid = str(shot.get("id", "")).strip()
            secs = shot.get("seconds", 0)
            if not sid or sid in seen_shots:
                raise ValueError("shot ids must be non-empty and unique")
            if not isinstance(secs, (int, float)) or secs <= 0:
                raise ValueError("shot seconds must be positive")
            seen_shots.add(sid); total += float(secs)
        seen_lines.add(lid)
        rows.append({"id": lid, "words": words, "shots": len(shots),
                     "seconds": round(total, 3),
                     "words_per_second": round(words / total, 3)})
    if not rows:
        raise ValueError("need at least one spoken line")
    return {"ok": True, "lines": rows, "line_count": len(rows),
            "shot_count": len(seen_shots),
            "total_seconds": round(sum(r["seconds"] for r in rows), 3),
            "local_only": True}


def safe_area_grip_plan(elements, grips, width, height, margin=0.05):
    """Check heads/hands/props stay in frame and hands grip props.

    Model only (toon-pov study): after their engine update, hands
    grip what they hold and heads, hands and props stay inside the
    safe area in both formats. Coordinates are fractions of the
    frame; anything outside the margin, or a grip pair farther
    apart than its limit, is rejected with the offending id named.
    """
    if width <= 0 or height <= 0 or not 0 <= margin < 0.5:
        raise ValueError("frame size positive, margin in [0, 0.5)")
    kinds = {"head", "hand", "prop", "caption"}
    pos = {}
    for el in elements:
        eid = str(el.get("id", "")).strip()
        kind = str(el.get("kind", "")).strip()
        x, y = el.get("x"), el.get("y")
        if not eid or eid in pos or kind not in kinds:
            raise ValueError("element ids unique, kind known")
        if not all(isinstance(v, (int, float)) for v in (x, y)):
            raise ValueError("element coordinates must be numbers")
        if not (margin <= x <= 1 - margin and margin <= y <= 1 - margin):
            raise ValueError(f"element outside safe area: {eid}")
        pos[eid] = (kind, float(x), float(y))
    if not pos:
        raise ValueError("need at least one element")
    checked = []
    for hand, prop, max_dist in grips:
        if hand not in pos or prop not in pos or hand == prop:
            raise ValueError("grip endpoints must be distinct elements")
        if pos[hand][0] != "hand" or pos[prop][0] != "prop":
            raise ValueError("grip must join a hand to a prop")
        if not isinstance(max_dist, (int, float)) or max_dist <= 0:
            raise ValueError("grip max distance must be positive")
        dx = (pos[hand][1] - pos[prop][1]) * width
        dy = (pos[hand][2] - pos[prop][2]) * height
        dist = round((dx * dx + dy * dy) ** 0.5, 2)
        if dist > max_dist:
            raise ValueError(f"grip too far: {hand}->{prop} {dist}px")
        checked.append({"hand": hand, "prop": prop, "distance_px": dist})
    return {"ok": True, "elements": len(pos), "grips": checked,
            "margin": margin, "local_only": True}


def voice_first_scene_plan(lines, min_seconds=18.0, max_seconds=25.0):
    """Voice-first scene plan for a short code-drawn explainer reel.

    Model only (paper-reel study): the script is approved and voiced
    before anything is drawn, each spoken line becomes exactly one
    scene, and scenes hard-cut on line boundaries with no gaps or
    overlaps, so picture timing is derived from the voice, never
    guessed. Total length must land inside the reel window.
    """
    if not 0 < min_seconds <= max_seconds:
        raise ValueError("reel window must be positive and ordered")
    seen, scenes, cursor = set(), [], 0.0
    for line in lines:
        lid = str(line.get("id", "")).strip()
        secs = line.get("seconds", 0)
        if not lid or lid in seen:
            raise ValueError("line ids must be non-empty and unique")
        if not line.get("approved") or not line.get("voiced"):
            raise ValueError(f"line not approved and voiced first: {lid}")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError("line seconds must be positive")
        seen.add(lid)
        scenes.append({"id": lid, "start": round(cursor, 3),
                       "end": round(cursor + float(secs), 3),
                       "cut": "hard"})
        cursor += float(secs)
    if not scenes:
        raise ValueError("need at least one spoken line")
    if not min_seconds <= cursor <= max_seconds:
        raise ValueError(f"reel length {cursor:.3f}s outside window")
    return {"ok": True, "scenes": scenes, "scene_count": len(scenes),
            "total_seconds": round(cursor, 3), "voice_first": True,
            "local_only": True}


def paper_scrap_caption_plan(words, max_visible=6):
    """One caption scrap per spoken word, timed to the voice.

    Model only (paper-reel study): captions land one paper scrap
    per word at its spoken timestamp; scraps are strictly ordered,
    never share a timestamp, and at most ``max_visible`` stay on
    screen, the oldest leaving as a new one lands.
    """
    if not isinstance(max_visible, int) or max_visible <= 0:
        raise ValueError("max_visible must be a positive integer")
    scraps, last = [], None
    for word in words:
        text = str(word.get("text", "")).strip()
        at = word.get("at", None)
        if not text:
            raise ValueError("caption word text must be non-empty")
        if not isinstance(at, (int, float)) or at < 0:
            raise ValueError("caption timestamps must be >= 0")
        if last is not None and at <= last:
            raise ValueError("caption timestamps must strictly increase")
        last = float(at)
        scraps.append({"text": text, "at": round(float(at), 3),
                       "visible": [s["text"] for s in scraps[-(max_visible - 1):]] + [text]
                       if max_visible > 1 else [text]})
    if not scraps:
        raise ValueError("need at least one caption word")
    return {"ok": True, "scraps": scraps, "scrap_count": len(scraps),
            "max_visible": max_visible, "local_only": True}


def toon_shot_plan(shots):
    """Plan code-built toon shots that work in both formats (original).

    Model only (cel-story study): every shot needs a world, a subject
    that acts, a camera that moves, a callout when a number or name is
    spoken, and a layout fitting both vertical and wide; surfaces use
    exactly three tone bands (shadow/mid/lit) with an ink outline.
    Signature characters/logos/fonts are never cloned.
    """
    seen, planned, cursor = set(), [], 0.0
    for shot in shots:
        sid = str(shot.get("id", "")).strip()
        secs = shot.get("seconds", 0)
        if not sid or sid in seen:
            raise ValueError("shot ids must be non-empty and unique")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError("shot seconds must be positive")
        for field in ("world", "subject_action", "camera_move"):
            if not str(shot.get(field, "")).strip():
                raise ValueError(f"shot {sid} missing {field}")
        if str(shot["camera_move"]).strip().lower() in ("static", "locked", "none"):
            raise ValueError(f"shot {sid} camera must move")
        layouts = shot.get("layouts") or []
        if set(layouts) != {"vertical", "wide"}:
            raise ValueError(f"shot {sid} needs vertical and wide layouts")
        if shot.get("spoken_number_or_name") and not str(shot.get("callout", "")).strip():
            raise ValueError(f"shot {sid} spoken number/name needs a callout")
        if list(shot.get("tone_bands") or []) != ["shadow", "mid", "lit"]:
            raise ValueError(f"shot {sid} tone bands must be shadow/mid/lit")
        if not shot.get("ink_outline"):
            raise ValueError(f"shot {sid} needs an ink outline")
        seen.add(sid)
        planned.append({"id": sid, "start": round(cursor, 3),
                        "end": round(cursor + float(secs), 3),
                        "middle_at": round(cursor + float(secs) / 2, 3)})
        cursor += float(secs)
    if not planned:
        raise ValueError("need at least one shot")
    return {"ok": True, "shots": planned, "shot_count": len(planned),
            "total_seconds": round(cursor, 3),
            "still_sheet": [s["middle_at"] for s in planned],
            "local_only": True}


def double_render_check_plan(first, second):
    """Compare two fresh renders frame by frame (original).

    Model only (cel-story study): the check renders frames twice, each
    time in a fresh page, and compares them; any hash difference is a
    nondeterminism bug named by frame id, never averaged away.
    """
    def index(frames, label):
        out = {}
        for frame in frames:
            fid = str(frame.get("id", "")).strip()
            digest = str(frame.get("hash", "")).strip()
            if not fid or fid in out or not digest:
                raise ValueError(f"{label} frame ids/hashes must be unique and non-empty")
            out[fid] = digest
        if not out:
            raise ValueError(f"{label} render has no frames")
        return out
    a, b = index(first, "first"), index(second, "second")
    if set(a) != set(b):
        raise ValueError("both renders must cover the same frame ids")
    mismatched = sorted(fid for fid in a if a[fid] != b[fid])
    return {"ok": not mismatched, "frame_count": len(a),
            "mismatched": mismatched, "deterministic": not mismatched,
            "local_only": True}

def spec_shot_plan(shots, claims=()):
    """Plan one-hero spec explainer shots, one per spoken line (original).

    Model only (pixel-spec study): each shot needs a background, studio
    key/rim/fill light, a hero that moves, a camera that never locks, UI
    landing on a spoken word (or an explicit time), a key word for the
    caption box, and layouts for both formats. Factual claims each need
    two distinct sources. Signature designs/logos/fonts never cloned.
    """
    seen_ids, seen_lines, planned, cursor = set(), set(), [], 0.0
    for shot in shots:
        sid = str(shot.get("id", "")).strip()
        line = str(shot.get("line", "")).strip()
        secs = shot.get("seconds", 0)
        if not sid or sid in seen_ids or not line or line in seen_lines:
            raise ValueError("shot ids and lines must be non-empty and unique (one shot per line)")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError("shot seconds must be positive")
        if not str(shot.get("background", "")).strip() or not str(shot.get("hero", "")).strip():
            raise ValueError(f"shot {sid} needs background and hero")
        if not {"key", "rim", "fill"} <= set(shot.get("lights") or []):
            raise ValueError(f"shot {sid} needs key/rim/fill studio light")
        for field in ("hero_move", "camera_move"):
            move = str(shot.get(field, "")).strip().lower()
            if not move or move in ("static", "locked", "none"):
                raise ValueError(f"shot {sid} {field} must move")
        if set(shot.get("layouts") or []) != {"vertical", "wide"}:
            raise ValueError(f"shot {sid} needs vertical and wide layouts")
        if not [w for w in (shot.get("key_words") or []) if str(w).strip()]:
            raise ValueError(f"shot {sid} needs a caption key word")
        ui = shot.get("ui") or []
        if not ui:
            raise ValueError(f"shot {sid} needs UI landing on the voice")
        for el in ui:
            at_word = str(el.get("at_word", "")).strip()
            at = el.get("at")
            if at_word:
                if at_word.lower() not in line.lower():
                    raise ValueError(f"shot {sid} UI word {at_word!r} not in its line")
            elif not isinstance(at, (int, float)) or not 0 <= at < secs:
                raise ValueError(f"shot {sid} UI needs at_word in line or at in shot")
        seen_ids.add(sid); seen_lines.add(line)
        planned.append({"id": sid, "start": round(cursor, 3),
                        "end": round(cursor + float(secs), 3), "ui_count": len(ui)})
        cursor += float(secs)
    if not planned:
        raise ValueError("need at least one shot")
    for claim in claims:
        sources = [str(x).strip() for x in (claim.get("sources") or []) if str(x).strip()]
        if not str(claim.get("text", "")).strip() or len(set(sources)) < 2:
            raise ValueError("each claim needs text and two distinct sources")
    return {"ok": True, "shots": planned, "shot_count": len(planned),
            "total_seconds": round(cursor, 3), "claim_count": len(list(claims)),
            "local_only": True}


def pixel_crisp_plan(elements, width=1080, height=1920, font_grid=8):
    """Check pixel-crisp UI geometry for one frame (original).

    Model only (pixel-spec study): pixel backgrounds are drawn small and
    scaled by a whole factor with no smoothing, pixel fonts sit at whole
    multiples of their grid, UI sizes share one unit (1% of the short
    side) across formats, window text stays short enough to fit, and UI
    overlaps are named unless the pair shares a group (e.g. VS cards).
    """
    if width <= 0 or height <= 0 or font_grid <= 0:
        raise ValueError("frame and font grid must be positive")
    unit = min(width, height) / 100.0
    seen, rects = set(), []
    for el in elements:
        eid = str(el.get("id", "")).strip()
        x, y, w, h = (el.get(k, 0) for k in ("x", "y", "w", "h"))
        if not eid or eid in seen:
            raise ValueError("element ids must be non-empty and unique")
        if not all(isinstance(v, (int, float)) for v in (x, y, w, h)) or w <= 0 or h <= 0 \
                or x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError(f"element {eid} must fit inside the frame")
        if el.get("pixel_background"):
            sw, sh = el.get("source_w", 0), el.get("source_h", 0)
            if el.get("smoothing") or not sw or not sh or w % sw or h % sh or w // sw != h // sh:
                raise ValueError(f"element {eid} pixel background needs whole-factor scale, no smoothing")
        size = el.get("font_size")
        if size is not None and (not isinstance(size, (int, float)) or size <= 0 or size % font_grid):
            raise ValueError(f"element {eid} font size must be a whole multiple of the grid")
        text = str(el.get("text", ""))
        if text and size and len(text) * size * 0.6 > w:
            raise ValueError(f"element {eid} text too long for its window")
        seen.add(eid)
        rects.append((eid, x, y, w, h, str(el.get("group", "")).strip()))
    if not rects:
        raise ValueError("need at least one element")
    overlaps = []
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a[5] and a[5] == b[5]:
                continue
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                overlaps.append([a[0], b[0]])
    return {"ok": not overlaps, "element_count": len(rects),
            "unit_px": unit, "overlaps": overlaps, "local_only": True}


def bench_shot_plan(lines, splits=()):
    """Plan workbench explainer shots: one per line, split on a word (original).

    Model only (maker-bench study): every shot needs a set, a subject,
    something that glows starting on a spoken word, a moving camera, a
    label when a number/name is spoken, and tall+wide values. A line may
    be cut again on a word, starting a new shot at that word. Signature
    sets/props/fonts/music never cloned.
    """
    seen_lines, planned, cursor = set(), [], 0.0
    by_id = {}
    for ln in lines:
        lid = str(ln.get("id", "")).strip()
        text = str(ln.get("text", "")).strip()
        secs = ln.get("seconds", 0)
        if not lid or lid in seen_lines or not text:
            raise ValueError("line ids and text must be non-empty and unique")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError("line seconds must be positive")
        if not str(ln.get("set", "")).strip() or not str(ln.get("subject", "")).strip():
            raise ValueError(f"line {lid} needs a set and a subject")
        glow_word = str(ln.get("glow_at_word", "")).strip()
        if not glow_word or glow_word.lower() not in text.lower():
            raise ValueError(f"line {lid} glow must start on a spoken word in its line")
        cam = str(ln.get("camera_move", "")).strip().lower()
        if not cam or cam in ("static", "locked", "none"):
            raise ValueError(f"line {lid} camera must move")
        if ln.get("spoken_number_or_name") and not str(ln.get("label", "")).strip():
            raise ValueError(f"line {lid} needs a label for the spoken number/name")
        if set(ln.get("layouts") or []) != {"vertical", "wide"}:
            raise ValueError(f"line {lid} needs vertical and wide layouts")
        seen_lines.add(lid)
        shot = {"id": lid, "line_id": lid, "start": round(cursor, 3),
                "end": round(cursor + float(secs), 3)}
        planned.append(shot); by_id[lid] = (ln, shot)
        cursor += float(secs)
    if not planned:
        raise ValueError("need at least one line")
    seen_shots = {s["id"] for s in planned}
    for sp in splits:
        lid = str(sp.get("line_id", "")).strip()
        word = str(sp.get("at_word", "")).strip()
        sid = str(sp.get("id", "")).strip()
        at = sp.get("at")
        if lid not in by_id or not sid or sid in seen_shots:
            raise ValueError("split needs a known line and a unique new shot id")
        ln, base = by_id[lid]
        if not word or word.lower() not in str(ln.get("text", "")).lower():
            raise ValueError(f"split {sid} word must occur in line {lid}")
        if not isinstance(at, (int, float)) or not base["start"] < at < base["end"]:
            raise ValueError(f"split {sid} time must fall inside line {lid}")
        planned.append({"id": sid, "line_id": lid, "start": round(float(at), 3),
                        "end": base["end"]})
        base["end"] = round(float(at), 3)
        seen_shots.add(sid)
    planned.sort(key=lambda s: s["start"])
    return {"ok": True, "shots": planned, "shot_count": len(planned),
            "line_count": len(seen_lines), "total_seconds": round(cursor, 3),
            "local_only": True}


def glow_bloom_plan(elements, width=1080, height=1920):
    """Check bloom discipline and tall-frame depth for one shot (original).

    Model only (maker-bench study): only material brighter than white
    (>1.0) may glow, so a plain white prop never blooms the whole set;
    materials are fresh per shot (frame independent of render order);
    camera-following backdrop/stars update last, after the camera; in a
    tall frame subjects spread near/far, not only side by side; tags
    keep clear of the right edge and the bottom fifth.
    """
    if width <= 0 or height <= 0:
        raise ValueError("frame must be positive")
    seen, glowing, depths = set(), [], []
    for el in elements:
        eid = str(el.get("id", "")).strip()
        if not eid or eid in seen:
            raise ValueError("element ids must be non-empty and unique")
        seen.add(eid)
        brightness = el.get("brightness", 1.0)
        if not isinstance(brightness, (int, float)) or brightness < 0:
            raise ValueError(f"element {eid} brightness must be non-negative")
        if el.get("glow"):
            if brightness <= 1.0:
                raise ValueError(f"element {eid} glow needs brightness above white (>1.0)")
            glowing.append(eid)
        elif brightness > 1.0:
            raise ValueError(f"element {eid} brighter than white but not marked glow")
        if el.get("shared_material"):
            raise ValueError(f"element {eid} needs fresh material per shot")
        if el.get("follows_camera") and el.get("update") != "late":
            raise ValueError(f"element {eid} follows camera, must update late")
        if el.get("depth") is not None:
            if not isinstance(el["depth"], (int, float)):
                raise ValueError(f"element {eid} depth must be numeric")
            depths.append(float(el["depth"]))
        if el.get("tag"):
            x, y = el.get("x"), el.get("y")
            if not all(isinstance(v, (int, float)) for v in (x, y)) \
                    or not 0 <= x < width * 0.9 or not 0 <= y < height * 0.8:
                raise ValueError(f"tag {eid} must avoid right edge and bottom fifth")
    if not seen:
        raise ValueError("need at least one element")
    if height > width and len(depths) >= 2 and max(depths) - min(depths) <= 0:
        raise ValueError("tall frame needs near/far depth spread, not side-by-side only")
    return {"ok": True, "element_count": len(seen), "glowing": glowing,
            "depth_spread": round(max(depths) - min(depths), 3) if len(depths) >= 2 else 0.0,
            "local_only": True}


def board_beat_plan(beats, target_seconds=None):
    """Plan board-explainer beats where measured voice drives the clock.

    Model only (khan-explainer study, MIT; original code): a beat is one
    spoken clause plus the drawing done while it is said. The voice is
    measured first, so every beat must carry measured_seconds (never a
    guessed duration); drawing segments are fractions of the beat
    (0..1) that tile it without overlap. Modes: lesson, ui (draw over
    screenshots), clip (real audio). A beat may flip theme between
    blackboard and whiteboard. Length is planned by words, not by
    speeding the voice: estimate = words/3 + beats*0.15 + 1.3.
    Signature look/fonts/voice never cloned; local voice only.
    """
    seen, planned, cursor, words = set(), [], 0.0, 0
    for bt in beats:
        bid = str(bt.get("id", "")).strip()
        say = str(bt.get("say", "")).strip()
        secs = bt.get("measured_seconds")
        if not bid or bid in seen or not say:
            raise ValueError("beat ids and spoken text must be non-empty and unique")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError(f"beat {bid} needs measured_seconds from the spoken voice")
        mode = str(bt.get("mode", "lesson")).strip().lower()
        if mode not in ("lesson", "ui", "clip"):
            raise ValueError(f"beat {bid} mode must be lesson, ui or clip")
        theme = str(bt.get("theme", "blackboard")).strip().lower()
        if theme not in ("blackboard", "whiteboard"):
            raise ValueError(f"beat {bid} theme must be blackboard or whiteboard")
        segs = bt.get("draw") or []
        if not segs:
            raise ValueError(f"beat {bid} needs at least one draw segment")
        seg_ids, spans = set(), []
        for sg in segs:
            sid = str(sg.get("id", "")).strip()
            a, b = sg.get("from"), sg.get("to")
            if not sid or sid in seg_ids:
                raise ValueError(f"beat {bid} draw segment ids must be unique")
            if not all(isinstance(v, (int, float)) for v in (a, b)) or not 0 <= a < b <= 1:
                raise ValueError(f"beat {bid} segment {sid} fractions must satisfy 0<=from<to<=1")
            seg_ids.add(sid); spans.append((float(a), float(b), sid))
        spans.sort()
        if spans[0][0] != 0 or spans[-1][1] != 1 or any(
                spans[i][1] != spans[i + 1][0] for i in range(len(spans) - 1)):
            raise ValueError(f"beat {bid} draw segments must tile the beat 0..1 without gaps")
        seen.add(bid); words += len(say.split())
        planned.append({
            "id": bid, "mode": mode, "theme": theme,
            "start": round(cursor, 3), "end": round(cursor + float(secs), 3),
            "segments": [{"id": sid,
                          "start": round(cursor + a * float(secs), 3),
                          "end": round(cursor + b * float(secs), 3)}
                         for a, b, sid in spans]})
        cursor += float(secs)
    if not planned:
        raise ValueError("need at least one beat")
    estimate = round(words / 3 + len(planned) * 0.15 + 1.3, 3)
    out = {"ok": True, "beats": planned, "beat_count": len(planned),
           "word_count": words, "total_seconds": round(cursor, 3),
           "estimated_seconds": estimate,
           "contact_sheet": [{"id": b["id"], "at": b["end"]} for b in planned],
           "local_only": True}
    if target_seconds is not None:
        if not isinstance(target_seconds, (int, float)) or target_seconds <= 0:
            raise ValueError("target_seconds must be positive")
        out["target_seconds"] = float(target_seconds)
        out["within_target"] = abs(estimate - target_seconds) <= 0.05 * target_seconds
    return out


def board_variant_plan(script, variants, voice="local"):
    """Cut theme/aspect variants from one theme-neutral script (original).

    Model only (khan-explainer study): write the script once without
    naming the board or a side, then dark/light and vertical/landscape
    cuts share a single voice take, cached by a hash of the script, so
    re-rendering the same words costs no new take. Paid voices are
    rejected: the Pen renders locally with nothing paid.
    """
    lines = [str(s).strip() for s in script]
    if not lines or any(not s for s in lines):
        raise ValueError("script needs non-empty lines")
    if str(voice).strip().lower() != "local":
        raise ValueError("voice must be local; paid voice routes are excluded")
    banned = ("blackboard", "whiteboard", "chalkboard", " on the left", " on the right")
    for s in lines:
        low = " " + s.lower() + " "
        for w in banned:
            if w in low:
                raise ValueError(f"script must stay theme-neutral, found {w.strip()!r}")
    seen, cuts = set(), []
    for v in variants:
        theme = str(v.get("theme", "")).strip().lower()
        aspect = str(v.get("aspect", "")).strip().lower()
        if theme not in ("dark", "light", "blackboard", "whiteboard"):
            raise ValueError("variant theme must be dark/light or blackboard/whiteboard")
        if aspect not in ("vertical", "landscape", "wide"):
            raise ValueError("variant aspect must be vertical or landscape")
        key = (theme, aspect)
        if key in seen:
            raise ValueError("duplicate variant cut")
        seen.add(key); cuts.append({"theme": theme, "aspect": aspect})
    if not cuts:
        raise ValueError("need at least one variant")
    import hashlib as _hashlib
    cache_key = _hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]
    return {"ok": True, "variants": cuts, "variant_count": len(cuts),
            "voice_takes": 1, "voice_cache_key": cache_key,
            "local_only": True}


def newsreel_plan(lines, splits=None, music_db_below_voice=19.0, fps=24):
    """Plan an old-newsreel piece: one shot per spoken line (original).

    Model only (silver-reel study, MIT; original code): each spoken
    line gets a shot cut just before the voice starts it, and a line
    may split again on a spoken word. Shot kinds: set, title,
    newspaper, map, globe, countdown. Subtitles keep digits while the
    voice needs a spoken form, so a line containing a digit must carry
    spoken_text with no digits. Claims need two distinct sources.
    The band sits at least 19 dB under the voice (a word was lost at
    16 dB in the study), the announcer is band-limited to roughly
    150 Hz-7 kHz, and the projector flutter matches the frame rate.
    Every cut starts on one bright splice frame; the piece opens and
    closes on an iris. No archive footage, logos or copied mastheads.
    """
    if fps not in (24, 25, 30):
        raise ValueError("fps must be 24, 25 or 30")
    if not isinstance(music_db_below_voice, (int, float)) or music_db_below_voice < 19:
        raise ValueError("music must sit at least 19 dB below the voice")
    seen, shots, cursor = set(), [], 0.0
    for ln in lines:
        lid = str(ln.get("id", "")).strip()
        text = str(ln.get("text", "")).strip()
        secs = ln.get("seconds")
        if not lid or lid in seen or not text:
            raise ValueError("line ids and text must be non-empty and unique")
        if not isinstance(secs, (int, float)) or secs <= 0:
            raise ValueError(f"line {lid} needs measured seconds from the voice")
        kind = str(ln.get("kind", "set")).strip().lower()
        if kind not in ("set", "title", "newspaper", "map", "globe", "countdown"):
            raise ValueError(f"line {lid} kind must be a newsreel piece")
        layouts = [str(x).strip().lower() for x in (ln.get("layouts") or [])]
        if "vertical" not in layouts or not ({"wide", "landscape"} & set(layouts)):
            raise ValueError(f"line {lid} needs both vertical and wide layouts")
        if any(ch.isdigit() for ch in text):
            spoken = str(ln.get("spoken_text", "")).strip()
            if not spoken or any(ch.isdigit() for ch in spoken):
                raise ValueError(f"line {lid} digits need a digit-free spoken_text")
        if ln.get("claim"):
            src = [str(s).strip() for s in (ln.get("sources") or []) if str(s).strip()]
            if len(set(src)) < 2:
                raise ValueError(f"line {lid} claim needs two distinct sources")
        if ln.get("archive_footage") or ln.get("copied_masthead"):
            raise ValueError(f"line {lid} must be built in code, not copied")
        seen.add(lid)
        shots.append({"id": lid, "kind": kind, "start": round(cursor, 3),
                      "end": round(cursor + float(secs), 3), "splice_frame": True})
        cursor += float(secs)
    if not shots:
        raise ValueError("need at least one line")
    by_id = {s["id"]: s for s in shots}
    texts = {str(l.get("id", "")).strip(): str(l.get("text", "")) for l in lines}
    split_ids = set()
    for sp in splits or []:
        lid = str(sp.get("line_id", "")).strip()
        word = str(sp.get("at_word", "")).strip()
        sid = str(sp.get("id", "")).strip()
        at = sp.get("at")
        if lid not in by_id or not sid or sid in split_ids or sid in seen:
            raise ValueError("split needs a known line and a unique new id")
        if word not in texts[lid].split():
            raise ValueError(f"split word {word!r} is not spoken in line {lid}")
        if not isinstance(at, (int, float)) or not by_id[lid]["start"] < at < by_id[lid]["end"]:
            raise ValueError(f"split {sid} time must fall inside line {lid}")
        split_ids.add(sid)
        shots.append({"id": sid, "kind": by_id[lid]["kind"], "split_of": lid,
                      "at_word": word, "start": round(float(at), 3),
                      "end": by_id[lid]["end"], "splice_frame": True})
    shots.sort(key=lambda s: s["start"])
    return {"ok": True, "shots": shots, "line_count": len(seen),
            "shot_count": len(shots), "total_seconds": round(cursor, 3),
            "fps": fps, "iris_open": True, "iris_close": True,
            "announcer_band_hz": [150, 7000],
            "music_db_below_voice": float(music_db_below_voice),
            "projector_flutter_hz": fps, "local_only": True}


def film_stock_plan(stock="silver", overrides=None, seeded_by_frame=True,
                    subtitles_after_shader=True, max_sounds_per_point=2):
    """Plan an old-print film stock pass over clean frames (original).

    Model only (silver-reel study): one full-screen pass turns clean
    frames into a projected print -- grain fresh every frame and
    mostly in the mid tones, dust, scratches lasting a few frames,
    lamp flicker, gate weave, glow, vignette, rounded corners. Four
    stocks: silver (default, warm highlights), sepia (older stories),
    nitrate (more flicker/weave/damage), clean (damage down for long
    pieces). Settings may be overridden per shot within 0..1. Grain
    must be seeded by frame number or renders stop matching, and
    subtitles are drawn after the pass so words stay sharp. No point
    in the audio graph mixes more than two sounds, or summation order
    makes the mix differ between renders. Fresh grain defeats video
    compression, so the plan carries a lower-quality encode note.
    """
    stocks = {
        "silver":  {"grain": 0.55, "dust": 0.35, "scratches": 0.30,
                    "flicker": 0.30, "weave": 0.25, "vignette": 0.45},
        "sepia":   {"grain": 0.60, "dust": 0.40, "scratches": 0.35,
                    "flicker": 0.35, "weave": 0.30, "vignette": 0.55},
        "nitrate": {"grain": 0.75, "dust": 0.60, "scratches": 0.55,
                    "flicker": 0.60, "weave": 0.50, "vignette": 0.50},
        "clean":   {"grain": 0.25, "dust": 0.12, "scratches": 0.08,
                    "flicker": 0.12, "weave": 0.10, "vignette": 0.30},
    }
    name = str(stock).strip().lower()
    if name not in stocks:
        raise ValueError("stock must be silver, sepia, nitrate or clean")
    if not seeded_by_frame:
        raise ValueError("grain must be seeded by frame number for determinism")
    if not subtitles_after_shader:
        raise ValueError("subtitles must be drawn after the film pass, sharp")
    if not isinstance(max_sounds_per_point, int) or not 1 <= max_sounds_per_point <= 2:
        raise ValueError("no audio point may mix more than two sounds")
    params = dict(stocks[name])
    shot_overrides = {}
    for shot_id, ov in (overrides or {}).items():
        sid = str(shot_id).strip()
        if not sid or not isinstance(ov, dict) or not ov:
            raise ValueError("overrides need a shot id and settings")
        clean_ov = {}
        for key, val in ov.items():
            if key not in params:
                raise ValueError(f"unknown film setting {key!r}")
            if not isinstance(val, (int, float)) or not 0 <= val <= 1:
                raise ValueError(f"setting {key} must be within 0..1")
            clean_ov[key] = float(val)
        shot_overrides[sid] = clean_ov
    return {"ok": True, "stock": name, "params": params,
            "shot_overrides": shot_overrides, "grain_mid_tones": True,
            "seeded_by_frame": True, "subtitles_after_shader": True,
            "rounded_corners": True, "encode_note": "lower quality: fresh grain defeats compression",
            "local_only": True}


def paragraph_shot_plan(paragraphs, fps=30, sentence_gap_frames=20,
                        paragraph_gap_frames=30, hold_frames=36,
                        min_shot_frames=120, narration_locked=True):
    """Plan explainer shots where one narration paragraph is one shot.

    Model only (anything2explainer study, PolyForm Noncommercial --
    restrictive licence, nothing copied; original code): narration is
    the source of time and must be locked before shots are built,
    because changing one word re-times the whole film. Sentences
    inside a paragraph sit a fixed gap apart, a longer gap lands
    where the picture changes, and each shot holds after its last
    element lands. A shot under the minimum length is flagged to
    become a beat inside a neighbouring shot, never silently padded.
    Every number shown on screen must trace to a source URL.
    """
    if fps not in (24, 25, 30):
        raise ValueError("fps must be 24, 25 or 30")
    if not narration_locked:
        raise ValueError("lock the narration before building shots")
    for name, val in (("sentence_gap_frames", sentence_gap_frames),
                      ("paragraph_gap_frames", paragraph_gap_frames),
                      ("min_shot_frames", min_shot_frames)):
        if not isinstance(val, int) or val < 0:
            raise ValueError(f"{name} must be a non-negative int")
    if not isinstance(hold_frames, int) or not 30 <= hold_frames <= 45:
        raise ValueError("hold_frames must be 30..45 (last beat holds)")
    seen, shots, cursor, speech_total = set(), [], 0, 0
    for para in paragraphs:
        pid = str(para.get("id", "")).strip()
        sentences = para.get("sentences") or []
        if not pid or pid in seen or not sentences:
            raise ValueError("paragraph ids must be unique, with sentences")
        seen.add(pid)
        starts, offset = [], 0
        for sent in sentences:
            text = str(sent.get("text", "")).strip()
            frames = sent.get("speech_frames")
            if not text or not isinstance(frames, int) or frames <= 0:
                raise ValueError(f"paragraph {pid} sentences need text and measured speech_frames")
            for num in sent.get("numbers") or []:
                url = str(num.get("source_url", "")).strip()
                if not url.startswith(("http://", "https://")):
                    raise ValueError(f"paragraph {pid} on-screen numbers need a source URL")
            starts.append(cursor + offset)
            offset += frames + sentence_gap_frames
            speech_total += frames
        speech = offset - sentence_gap_frames
        duration = speech + hold_frames
        shots.append({"id": pid, "start_frame": cursor,
                      "sentence_start_frames": starts,
                      "speech_frames": speech, "duration_frames": duration,
                      "hold_frames": hold_frames,
                      "needs_merge": duration < min_shot_frames})
        cursor += duration + paragraph_gap_frames
    if not shots:
        raise ValueError("need at least one paragraph")
    total = cursor - paragraph_gap_frames
    return {"ok": True, "shots": shots, "shot_count": len(shots),
            "total_frames": total, "speech_frames": speech_total,
            "film_to_speech_ratio": round(total / speech_total, 4),
            "needs_merge": [s["id"] for s in shots if s["needs_merge"]],
            "fps": fps, "narration_locked": True, "local_only": True}


def static_frame_budget_plan(shots, max_static_ratio=0.4,
                             change_threshold=0.35):
    """Budget static frames per shot, judged on the finished cut.

    Model only (anything2explainer study, PolyForm Noncommercial --
    restrictive licence, nothing copied; original code): a frame is
    static when its greyscale change falls under the threshold, and
    at most a fixed share of a shot may be static. The per-group
    reading is not the verdict -- a film can pass every shot at
    group level and still fail in the finished cut -- so both
    readings are reported and only the final cut decides. Small-area
    motion is counted apart from true stillness.
    """
    if not isinstance(max_static_ratio, (int, float)) or not 0 < max_static_ratio < 1:
        raise ValueError("max_static_ratio must be within (0, 1)")
    if not isinstance(change_threshold, (int, float)) or change_threshold <= 0:
        raise ValueError("change_threshold must be positive")
    seen, rows = set(), []
    for shot in shots:
        sid = str(shot.get("id", "")).strip()
        frames = shot.get("frames")
        if not sid or sid in seen or not isinstance(frames, int) or frames <= 0:
            raise ValueError("shot ids must be unique with positive frames")
        seen.add(sid)
        counts = {}
        for key in ("group_static_frames", "final_static_frames",
                    "small_area_motion_frames"):
            val = shot.get(key, 0)
            if not isinstance(val, int) or not 0 <= val <= frames:
                raise ValueError(f"shot {sid} {key} must be within 0..frames")
            counts[key] = val
        rows.append({
            "id": sid, "frames": frames,
            "group_static_ratio": round(counts["group_static_frames"] / frames, 4),
            "final_static_ratio": round(counts["final_static_frames"] / frames, 4),
            "small_area_motion_frames": counts["small_area_motion_frames"],
            "group_over": counts["group_static_frames"] / frames > max_static_ratio,
            "final_over": counts["final_static_frames"] / frames > max_static_ratio})
    if not rows:
        raise ValueError("need at least one shot")
    final_over = [r["id"] for r in rows if r["final_over"]]
    return {"ok": not final_over, "shots": rows,
            "group_over": [r["id"] for r in rows if r["group_over"]],
            "final_over": final_over,
            "group_pass_is_not_verdict": True,
            "max_static_ratio": float(max_static_ratio),
            "change_threshold": float(change_threshold),
            "local_only": True}


def word_cue_scene_plan(words, elements, look="paper",
                        camera_push=0.12, pull_back=True):
    """Plan drawings that appear on the spoken word that names them.

    Model only (explainroo study, MIT -- nothing copied; original
    code): the narration is timed word by word locally, each drawing
    element is keyed to one specific word occurrence, and the camera
    pushes in on what the voice is talking about and pulls back at
    the end. A cue whose word does not match the timed word at that
    index is rejected, so a re-voiced script cannot silently drift.
    Paid voice/illustration routes are not part of this plan.
    """
    looks = ("paper", "clean", "chalk", "blueprint", "midnight",
             "editorial")
    if look not in looks:
        raise ValueError(f"look must be one of {looks}")
    if not isinstance(camera_push, (int, float)) or not 0 < camera_push <= 0.5:
        raise ValueError("camera_push must be within (0, 0.5]")
    timed, last_end = [], 0.0
    for w in words:
        text = str(w.get("text", "")).strip()
        start, end = w.get("start"), w.get("end")
        if (not text or not isinstance(start, (int, float))
                or not isinstance(end, (int, float))
                or start < last_end or end <= start):
            raise ValueError("words need text and increasing start<end times")
        timed.append({"text": text, "start": float(start),
                      "end": float(end)})
        last_end = float(end)
    if not timed:
        raise ValueError("need at least one timed word")
    seen, cues = set(), []
    for el in elements:
        eid = str(el.get("id", "")).strip()
        kind = str(el.get("kind", "")).strip()
        idx = el.get("word_index")
        if not eid or eid in seen or not kind:
            raise ValueError("element ids must be unique with a kind")
        if not isinstance(idx, int) or not 0 <= idx < len(timed):
            raise ValueError(f"element {eid} word_index out of range")
        cue_word = str(el.get("cue_word", "")).strip()
        if cue_word.lower() != timed[idx]["text"].lower():
            raise ValueError(
                f"element {eid} cue {cue_word!r} != timed word "
                f"{timed[idx]['text']!r} at index {idx}")
        seen.add(eid)
        cues.append({"id": eid, "kind": kind, "word_index": idx,
                     "cue_word": timed[idx]["text"],
                     "appear_at": timed[idx]["start"],
                     "camera": "push-in", "push": float(camera_push)})
    if not cues:
        raise ValueError("need at least one cued element")
    cues.sort(key=lambda c: (c["appear_at"], c["id"]))
    return {"ok": True, "look": look, "cues": cues,
            "cue_count": len(cues), "word_count": len(timed),
            "narration_seconds": timed[-1]["end"],
            "camera_pull_back_at_end": bool(pull_back),
            "local_only": True, "paid_routes": False}


def agent_self_check_plan(scene_ids, stills, layout_issues,
                          speech_flags, contact_sheet_scenes):
    """Gate a render on the checks an agent can run without watching.

    Model only (explainroo study, MIT -- nothing copied; original
    code): because the maker cannot watch the video, delivery needs
    a still per scene, a contact sheet covering every scene, a layout
    check with no unresolved clipped/overlapping text, and a speech
    check with no unresolved mispronounced words. The verdict is
    pass only when every gate is clean; unresolved items are named.
    """
    scenes = [str(s).strip() for s in scene_ids]
    if not scenes or any(not s for s in scenes) \
            or len(set(scenes)) != len(scenes):
        raise ValueError("scene_ids must be unique and non-empty")
    still_set = {str(s).strip() for s in stills}
    sheet_set = {str(s).strip() for s in contact_sheet_scenes}
    unknown = (still_set | sheet_set) - set(scenes)
    if unknown:
        raise ValueError(f"checks name unknown scenes: {sorted(unknown)}")
    unresolved_layout = []
    for issue in layout_issues:
        kind = str(issue.get("kind", "")).strip()
        if kind not in ("clipped", "overlap"):
            raise ValueError("layout issue kind must be clipped/overlap")
        if str(issue.get("scene_id", "")).strip() not in scenes:
            raise ValueError("layout issue names an unknown scene")
        if not issue.get("resolved"):
            unresolved_layout.append(
                {"scene_id": str(issue["scene_id"]).strip(),
                 "kind": kind,
                 "element": str(issue.get("element", "")).strip()})
    unresolved_speech = []
    for flag in speech_flags:
        word = str(flag.get("word", "")).strip()
        if not word:
            raise ValueError("speech flags need a word")
        if not flag.get("resolved"):
            unresolved_speech.append(word)
    missing_stills = [s for s in scenes if s not in still_set]
    missing_sheet = [s for s in scenes if s not in sheet_set]
    ok = not (missing_stills or missing_sheet
              or unresolved_layout or unresolved_speech)
    return {"ok": ok, "verdict": "pass" if ok else "fix-first",
            "scene_count": len(scenes),
            "missing_stills": missing_stills,
            "missing_from_contact_sheet": missing_sheet,
            "unresolved_layout": unresolved_layout,
            "unresolved_speech": unresolved_speech,
            "watched_by_maker": False, "local_only": True}


def approval_gate_plan(gates, artifact_hash):
    """Plan the two human approval checks before a render may start.

    Model only (agasyan/ai-explainer-videos study, MIT -- nothing
    copied; original code): exactly two ordered human gates guard the
    render. A rejection stops the line, a pending gate waits, and an
    approval recorded against an older artifact hash is stale -- the
    changed artifact must be approved again, never rendered on the
    strength of an approval of different content.
    """
    artifact = str(artifact_hash).strip()
    if not artifact:
        raise ValueError("artifact_hash is required")
    if len(gates) != 2:
        raise ValueError("exactly two human approval gates are required")
    seen, rows = set(), []
    for gate in gates:
        name = str(gate.get("name", "")).strip()
        decision = str(gate.get("decision", "")).strip()
        if not name or name in seen:
            raise ValueError("gate names must be unique and non-empty")
        if decision not in ("approved", "rejected", "pending"):
            raise ValueError("gate decision must be approved/rejected/pending")
        approver = str(gate.get("approver", "")).strip()
        if decision == "approved" and not approver:
            raise ValueError(f"gate {name} approval needs a human approver")
        seen.add(name)
        rows.append({"name": name, "decision": decision,
                     "approver": approver or None,
                     "fresh": decision == "approved" and
                     str(gate.get("approved_hash", "")).strip() == artifact})
    rejected = [r["name"] for r in rows if r["decision"] == "rejected"]
    pending = [r["name"] for r in rows if r["decision"] == "pending"]
    stale = [r["name"] for r in rows
             if r["decision"] == "approved" and not r["fresh"]]
    render_allowed = not (rejected or pending or stale)
    verdict = ("render" if render_allowed else
               "stop" if rejected else "wait")
    return {"ok": render_allowed, "verdict": verdict, "gates": rows,
            "rejected": rejected, "pending": pending, "stale": stale,
            "render_allowed": render_allowed, "local_only": True}


def container_render_plan(image, image_digest, image_size_gb,
                          input_mount, output_mount, width=1080,
                          height=1920, network="none", cpus=2,
                          memory_gb=4, max_image_gb=3.0):
    """Plan a pinned, offline container render of a vertical film.

    Model only (agasyan/ai-explainer-videos study, MIT -- nothing
    copied; original code): the render image is pinned by digest (a
    floating tag can change under the film), runs with no network,
    reads its inputs from a read-only mount, writes only to a
    separate output mount, and stays inside declared image-size and
    resource budgets. This returns the plan; it runs nothing.
    """
    import re
    name = str(image).strip()
    digest = str(image_digest).strip()
    if not name or "@" in name or ":" in name.rsplit("/", 1)[-1]:
        raise ValueError("image must be a bare name; pin it by digest")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("image_digest must be sha256:<64 hex>")
    if network != "none":
        raise ValueError("container render must run with network=none")
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("frame dimensions must be positive and even")
    if not (0 < float(image_size_gb) <= float(max_image_gb)):
        raise ValueError("image size exceeds the declared budget")
    if float(cpus) <= 0 or float(memory_gb) <= 0:
        raise ValueError("cpu/memory budgets must be positive")
    mounts = []
    for label, mount in (("input", input_mount), ("output", output_mount)):
        path = str(mount).strip()
        if not path.startswith("/") or ":" in path:
            raise ValueError(f"{label}_mount must be an absolute path")
        mounts.append(path)
    if mounts[0] == mounts[1]:
        raise ValueError("input and output mounts must differ")
    pinned = f"{name}@{digest}"
    return {"ok": True, "image": pinned, "width": int(width),
            "height": int(height), "network": "none",
            "image_size_gb": float(image_size_gb),
            "command": ["docker", "run", "--rm", "--network", "none",
                        "--cpus", str(cpus), "--memory",
                        f"{memory_gb}g", "-v", f"{mounts[0]}:/in:ro",
                        "-v", f"{mounts[1]}:/out", pinned],
            "input_read_only": True, "local_only": True,
            "paid_routes": False}


def vector_scene_record_plan(scenes, fps=30, width=1080, height=1920):
    """Plan recording a vector-animated page scene by scene.

    Model only (Mng-dev-ai/explainer-video study, MIT -- nothing
    copied; original code): the explainer page is animated vector
    shapes on one timeline, recorded frame by frame and muxed with
    the voiceover. Scenes tile the timeline with no gaps, every
    element is vector (raster art would blur at record size), and
    frame counts come from the declared fps -- never wall-clock.
    """
    if int(fps) <= 0 or int(width) <= 0 or int(height) <= 0:
        raise ValueError("fps and frame dimensions must be positive")
    if width % 2 or height % 2:
        raise ValueError("frame dimensions must be even for H.264")
    if not scenes:
        raise ValueError("at least one scene is required")
    seen, rows, cursor = set(), [], 0.0
    for scene in scenes:
        sid = str(scene.get("id", "")).strip()
        if not sid or sid in seen:
            raise ValueError("scene ids must be unique and non-empty")
        seen.add(sid)
        seconds = float(scene.get("seconds", 0))
        if seconds <= 0:
            raise ValueError(f"scene {sid} needs positive seconds")
        elements = scene.get("elements") or []
        if not elements:
            raise ValueError(f"scene {sid} needs vector elements")
        for el in elements:
            if str(el.get("kind", "")).strip() not in (
                    "path", "shape", "text", "chart"):
                raise ValueError(
                    f"scene {sid} element kind must be vector "
                    "(path/shape/text/chart), not raster")
        frames = int(round(seconds * int(fps)))
        rows.append({"id": sid, "start_s": round(cursor, 3),
                     "seconds": seconds, "frames": frames,
                     "elements": len(elements)})
        cursor += seconds
    return {"ok": True, "scenes": rows, "fps": int(fps),
            "width": int(width), "height": int(height),
            "total_seconds": round(cursor, 3),
            "total_frames": sum(r["frames"] for r in rows),
            "vector_only": True, "local_only": True,
            "paid_routes": False}


def free_tts_voice_plan(lines, voice, provider="edge-neural",
                        words_per_second=2.5):
    """Plan a free, account-free neural-TTS voiceover track.

    Model only (Mng-dev-ai/explainer-video study, MIT -- nothing
    copied; original code): narration comes from a free neural TTS
    with no account and no key, one clip per script line, timed by
    word count so scenes can be laid out before synthesis. Paid or
    account-gated providers are rejected outright -- the Pen's film
    route stays local and unpaid.
    """
    if str(provider).strip() not in ("edge-neural", "kokoro-local",
                                     "piper-local"):
        raise ValueError("provider must be a free account-free TTS "
                         "(edge-neural/kokoro-local/piper-local)")
    name = str(voice).strip()
    if not name:
        raise ValueError("voice name is required")
    if float(words_per_second) <= 0:
        raise ValueError("words_per_second must be positive")
    if not lines:
        raise ValueError("at least one narration line is required")
    rows, cursor = [], 0.0
    for i, line in enumerate(lines):
        text = str(line).strip()
        if not text:
            raise ValueError(f"narration line {i} is empty")
        words = len(text.split())
        seconds = round(words / float(words_per_second), 3)
        rows.append({"index": i, "text": text, "words": words,
                     "start_s": round(cursor, 3), "seconds": seconds,
                     "clip": f"voice-{i:03d}.mp3"})
        cursor += seconds
    return {"ok": True, "provider": str(provider).strip(),
            "voice": name, "lines": rows,
            "total_seconds": round(cursor, 3),
            "account_required": False, "api_key_required": False,
            "local_only": True, "paid_routes": False}


def source_to_video_plan(source_kind, source_ref, frames,
                         template_id="plain"):
    """Plan a multi-frame video built from a prompt/article/repo.

    Model only (nexu-io/html-video study, Apache-2.0 -- nothing
    copied; original code): the input is a described prompt, an
    article URL, or a GitHub repo reference, and the output is a
    sequence of animated frames laid end to end. Provenance is kept
    explicit: URL/repo sources must carry their reference, every
    frame names the source material it draws on, and a named
    template frames the whole piece. Returns a plan; fetches
    nothing.
    """
    kind = str(source_kind).strip()
    if kind not in ("prompt", "article_url", "github_repo"):
        raise ValueError("source_kind must be prompt/article_url/"
                         "github_repo")
    ref = str(source_ref).strip()
    if not ref:
        raise ValueError("source_ref is required (prompt text, URL, "
                         "or owner/repo)")
    if kind == "article_url" and not ref.startswith(
            ("http://", "https://")):
        raise ValueError("article_url source_ref must be a URL")
    if kind == "github_repo" and ("/" not in ref
                                  or ref.startswith("http")):
        raise ValueError("github_repo source_ref must be owner/repo")
    template = str(template_id).strip()
    if not template:
        raise ValueError("template_id is required")
    if not frames:
        raise ValueError("at least one frame is required")
    rows, cursor, seen = [], 0.0, set()
    for frame in frames:
        fid = str(frame.get("id", "")).strip()
        if not fid or fid in seen:
            raise ValueError("frame ids must be unique and non-empty")
        seen.add(fid)
        seconds = float(frame.get("seconds", 0))
        if seconds <= 0:
            raise ValueError(f"frame {fid} seconds must be positive")
        basis = str(frame.get("basis", "")).strip()
        if not basis:
            raise ValueError(
                f"frame {fid} must name its source basis")
        rows.append({"id": fid, "start_s": round(cursor, 3),
                     "seconds": seconds, "basis": basis,
                     "template_id": template})
        cursor += seconds
    return {"ok": True, "source_kind": kind, "source_ref": ref,
            "template_id": template, "frames": rows,
            "total_seconds": round(cursor, 3),
            "provenance_kept": True, "local_only": True,
            "paid_routes": False}


def pluggable_render_engine_plan(engine, width=1080, height=1920,
                                 fps=30, soundtrack="none"):
    """Plan a local HTML-to-MP4 render on a pluggable engine.

    Model only (nexu-io/html-video study, Apache-2.0 -- nothing
    copied; original code): the render engine is swappable, but
    every admitted engine runs on this machine with no per-render
    fee, and the soundtrack is either absent, a local file, or a
    locally generated track -- never a paid service. Returns a
    plan; renders nothing.
    """
    name = str(engine).strip()
    if name not in ("chromium-record", "hyperframes-local",
                    "ffmpeg-frames"):
        raise ValueError("engine must be a local no-fee renderer "
                         "(chromium-record/hyperframes-local/"
                         "ffmpeg-frames)")
    if int(width) <= 0 or int(height) <= 0 or int(width) % 2 \
            or int(height) % 2:
        raise ValueError("width/height must be positive and even")
    if int(fps) not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    track = str(soundtrack).strip()
    if track not in ("none", "local-file", "local-generated"):
        raise ValueError("soundtrack must be none/local-file/"
                         "local-generated (no paid service)")
    return {"ok": True, "engine": name, "width": int(width),
            "height": int(height), "fps": int(fps),
            "soundtrack": track, "output": "mp4",
            "per_render_fee": 0, "local_only": True,
            "paid_routes": False}


def word_timeline_spine_plan(scenes):
    """Plan one word-level timeline as the spine of an explainer.

    Model only (bobobo2026/explainer-video study, MIT -- nothing
    copied; original code): a single timeline record per scene
    (scene, say, start, end, words, mouth) drives captions,
    animation cues, sound effects and mouth shapes, so swapping
    the voice track re-aligns everything from this one record.
    Words must sit inside their scene in spoken order and spell
    the scene line. Returns a plan; renders nothing.
    """
    if not scenes:
        raise ValueError("at least one scene is required")
    rows, seen, cursor = [], set(), 0.0
    for scene in scenes:
        sid = str(scene.get("scene", "")).strip()
        if not sid or sid in seen:
            raise ValueError("scene ids must be unique and non-empty")
        seen.add(sid)
        say = str(scene.get("say", "")).strip()
        if not say:
            raise ValueError(f"scene {sid} say line is required")
        start, end = float(scene.get("start", -1)), float(scene.get("end", -1))
        if start < 0 or end <= start:
            raise ValueError(f"scene {sid} needs 0 <= start < end")
        if abs(start - cursor) > 0.001:
            raise ValueError(f"scene {sid} must start where the "
                             "previous scene ended (one spine)")
        words = scene.get("words") or []
        if not words:
            raise ValueError(f"scene {sid} needs word timings")
        wrows, wcursor = [], start
        for word in words:
            text = str(word.get("w", "")).strip()
            ws, we = float(word.get("start", -1)), float(word.get("end", -1))
            if not text or ws < wcursor - 0.001 or we <= ws or we > end + 0.001:
                raise ValueError(f"scene {sid} words must be ordered "
                                 "inside the scene")
            wrows.append({"w": text, "start": round(ws, 3),
                          "end": round(we, 3)})
            wcursor = we
        if " ".join(w["w"] for w in wrows) != say:
            raise ValueError(f"scene {sid} words must spell the say line")
        mouth = str(scene.get("mouth", "")).strip()
        if not mouth:
            raise ValueError(f"scene {sid} mouth shape is required")
        rows.append({"scene": sid, "say": say, "start": round(start, 3),
                     "end": round(end, 3), "words": wrows,
                     "mouth": mouth})
        cursor = end
    return {"ok": True, "scenes": rows,
            "total_seconds": round(cursor, 3),
            "drives": ["captions", "animation_cues", "sfx",
                       "mouth_shapes"],
            "voice_swap_realigns": True, "local_only": True,
            "paid_routes": False}


def quality_rubric_plan(scores, loudness_lufs=-14.0):
    """Plan a pre-delivery quality rubric for an explainer cut.

    Model only (bobobo2026/explainer-video study, MIT -- nothing
    copied; original code): fact-checked script, word-synced
    captions, visuals, mix and platform copy are each scored
    before delivery, and the master loudness must sit at the
    -14 LUFS target; a weak criterion blocks delivery even when
    the average looks fine. Returns a plan; renders nothing.
    """
    required = ("fact_checked", "captions_synced", "visuals",
                "mix", "platform_copy")
    rows = {}
    for name in required:
        if name not in scores:
            raise ValueError(f"rubric score {name} is required")
        value = float(scores[name])
        if value < 0 or value > 5:
            raise ValueError(f"rubric score {name} must be 0..5")
        rows[name] = value
    extra = set(scores) - set(required)
    if extra:
        raise ValueError(f"unknown rubric criteria: {sorted(extra)}")
    lufs = float(loudness_lufs)
    loudness_ok = abs(lufs - (-14.0)) <= 1.0
    weakest = min(rows, key=rows.get)
    average = round(sum(rows.values()) / len(rows), 3)
    passed = loudness_ok and rows[weakest] >= 3 and average >= 4
    return {"ok": True, "scores": rows, "average": average,
            "weakest": weakest, "loudness_lufs": lufs,
            "loudness_ok": loudness_ok,
            "verdict": "deliver" if passed else "fix-first",
            "local_only": True, "paid_routes": False}


def check_word_alignment(spine_plan, measured, tolerance=0.04):
    """Score measured word timings against a word-timeline spine.

    Modelled on the explainer-video measured bar
    (bobobo2026/explainer-video study, MIT -- nothing copied;
    original code): faster-whisper word alignment is reported as
    ~95% of words matched with a median error of ~0.04 s.
    ``measured`` is a list of ``{"w", "start", "end"}`` rows in
    spoken order -- the shape a word-level aligner returns. The
    planned and measured word sequences must match word for word,
    or the first divergence is named. Returns the match rate, the
    median absolute start error, the worst word and a verdict
    against the bar (match rate >= 0.95 and median error <= 0.04 s).
    """
    import statistics

    if not isinstance(spine_plan, dict) or not spine_plan.get("ok") \
            or "scenes" not in spine_plan:
        raise ValueError(
            "spine_plan must be a word_timeline_spine_plan")
    planned = []
    for scene in spine_plan["scenes"]:
        for wi, word in enumerate(scene["words"]):
            planned.append({"scene": scene["scene"], "index": wi,
                            "w": word["w"], "start": word["start"],
                            "end": word["end"]})
    if not isinstance(measured, list) or not measured:
        raise ValueError("measured must be a non-empty list of words")
    if len(measured) != len(planned):
        raise ValueError(
            "measured has " + str(len(measured)) + " words, the spine "
            "has " + str(len(planned)))
    rows = []
    for i, (want, got) in enumerate(zip(planned, measured)):
        text = str(got.get("w", "")).strip()
        if text != want["w"]:
            raise ValueError(
                "word " + str(i) + " differs: measured "
                + repr(text) + ", spine " + repr(want["w"])
                + " (scene " + want["scene"] + ")")
        try:
            mstart = float(got["start"])
            mend = float(got["end"])
        except (TypeError, ValueError):
            raise ValueError(
                "word " + str(i) + " needs numeric start/end")
        start_err = abs(mstart - want["start"])
        end_err = abs(mend - want["end"])
        rows.append({"scene": want["scene"], "index": want["index"],
                     "w": want["w"],
                     "start_error_s": round(start_err, 4),
                     "end_error_s": round(end_err, 4),
                     "matched": bool(start_err <= tolerance)})
    matched = sum(1 for row in rows if row["matched"])
    total = len(rows)
    median = statistics.median(
        row["start_error_s"] for row in rows)
    worst = max(rows, key=lambda row: row["start_error_s"])
    rate = round(matched / total, 4)
    verdict = "matches-bar" if rate >= 0.95 and median <= 0.04 \
        else "below-bar"
    return {"ok": True, "total": total, "matched": matched,
            "match_rate": rate,
            "median_abs_start_error_s": round(median, 4),
            "worst": worst, "tolerance_s": tolerance,
            "bar": {"match_rate": 0.95, "median_error_s": 0.04},
            "verdict": verdict, "per_word": rows,
            "local_only": True, "paid_routes": False}


def _word_timeline_wrap(draw, words, font, max_width):
    """Greedy word wrap: a list of word-lists, each fitting max_width.

    Widths are measured with the real font, direction-aware, so
    the plan preflight and the frame draw agree on every line.
    """
    rtl = _reading_is_arabic(" ".join(words))
    direction = "rtl" if rtl else "ltr"
    language = "ar" if rtl else None
    widths = [draw.textlength(word, font=font, direction=direction,
                              language=language) for word in words]
    space_w = draw.textlength(" ", font=font)
    lines, current, current_w = [], [], 0.0
    for word, w in zip(words, widths):
        extra = w if not current else space_w + w
        if current and current_w + extra > max_width:
            lines.append(current)
            current, current_w = [word], w
        else:
            current.append(word)
            current_w += extra
    if current:
        lines.append(current)
    return lines


def word_timeline_reel_plan(spine, cues=None, fps=24, width=540,
                            height=960):
    """Turn a word-timeline spine into a renderable 9:16 reel plan.

    The spine from :func:`word_timeline_spine_plan` is recomputed
    from its own scenes and must reproduce itself -- a tampered
    spine is refused here, not in the finished MP4. ``cues``
    anchors sound/animation cues to words the way the studied
    skill anchors SFX to "word *k* of scene *i*": each cue names
    a scene, a word index inside it and a short label. Every
    scene's say line must wrap to at most three lines at the real
    font size, and every character must be in the reading font's
    cmap. Returns ``{"ok": True, "fingerprint": ...}`` with the
    resolved spec, or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    from PIL import Image, ImageDraw

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(spine, dict) or not spine.get("ok") \
            or "scenes" not in spine:
        errors.append("spine must be a word_timeline_spine_plan")
        return plan
    try:
        fresh = word_timeline_spine_plan(spine["scenes"])
    except (ValueError, TypeError, KeyError) as exc:
        errors.append("spine is not a valid word timeline: " + str(exc))
        return plan
    if fresh["scenes"] != spine["scenes"] \
            or fresh["total_seconds"] != spine.get("total_seconds"):
        errors.append("spine scenes do not match a fresh plan")
        return plan
    scenes = spine["scenes"]
    duration = float(spine["total_seconds"])
    if not 0.5 <= duration <= 600.0:
        errors.append("spine duration must be 0.5..600.0 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 12 <= fps <= 60:
        errors.append("fps must be an integer 12..60")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 270 <= width <= 1080:
        errors.append("width must be an integer 270..1080")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 480 <= height <= 1920:
        errors.append("height must be an integer 480..1920")
        return plan
    scene_by_id = {}
    for scene in scenes:
        scene_by_id[scene["scene"]] = scene
        if len(scene["mouth"]) > 24:
            errors.append(
                "scene " + scene["scene"] + " mouth shape must be at "
                "most 24 characters")
            return plan
    clean_cues = []
    seen_cues = set()
    for ci, cue in enumerate(cues or []):
        if not isinstance(cue, dict):
            errors.append("cue " + str(ci) + " must be a dict")
            return plan
        sid = str(cue.get("scene", "")).strip()
        if sid not in scene_by_id:
            errors.append(
                "cue " + str(ci) + " names unknown scene "
                + repr(sid))
            return plan
        wi = cue.get("word_index")
        if not isinstance(wi, int) or isinstance(wi, bool) \
                or not 0 <= wi < len(scene_by_id[sid]["words"]):
            errors.append(
                "cue " + str(ci) + " word_index must be 0.."
                + str(len(scene_by_id[sid]["words"]) - 1)
                + " in scene " + sid)
            return plan
        label = str(cue.get("label", "")).strip()
        if not label or len(label) > 40:
            errors.append(
                "cue " + str(ci) + " label must be a non-empty string "
                "of at most 40 characters")
            return plan
        if (sid, wi) in seen_cues:
            errors.append(
                "cue " + str(ci) + " repeats the cue on scene "
                + sid + " word " + str(wi))
            return plan
        seen_cues.add((sid, wi))
        clean_cues.append({"scene": sid, "word_index": wi,
                           "label": label})
    # Typography preflight with the real fonts, shared with the
    # frame draw: a say line wider than three lines, a single
    # word wider than the safe width, or a character missing
    # from the reading font's cmap is refused here.
    margin = max(18, round(width * 0.067))
    safe_width = width - 2 * margin
    line_px = max(28, round(width * 0.07))
    scratch = Image.new("RGB", (width, height), (0, 0, 0))
    scratch_draw = ImageDraw.Draw(scratch)
    glyph_check = "ok"
    for scene in scenes:
        words = [word["w"] for word in scene["words"]]
        font = _reading_font_for(scene["say"], line_px)
        lines = _word_timeline_wrap(scratch_draw, words, font,
                                    safe_width)
        if len(lines) > 3:
            errors.append(
                "scene " + scene["scene"] + " say line wraps to "
                + str(len(lines)) + " lines, at most 3")
            return plan
        rtl = _reading_is_arabic(scene["say"])
        direction = "rtl" if rtl else "ltr"
        language = "ar" if rtl else None
        for word in words:
            if scratch_draw.textlength(
                    word, font=font, direction=direction,
                    language=language) > safe_width:
                errors.append(
                    "word " + repr(word) + " in scene "
                    + scene["scene"]
                    + " is wider than the safe width")
                return plan
        cmap = _reading_cmap(
            _reading_font_path_for(scene["say"], False))
        if cmap is None:
            glyph_check = "skipped (fontTools unavailable)"
        else:
            for word in words:
                for ch in word:
                    if ord(ch) not in cmap and ord(ch) != 0x20:
                        errors.append(
                            "character " + repr(ch) + " in scene "
                            + scene["scene"]
                            + " is missing from the reading font cmap")
                        return plan
    flat = []
    for scene in scenes:
        for wi, word in enumerate(scene["words"]):
            flat.append({"scene": scene["scene"],
                         "scene_index": wi,
                         "global_index": len(flat),
                         "w": word["w"], "start": word["start"],
                         "end": word["end"]})
    fingerprint = hashlib.sha256(json.dumps(
        {"scenes": scenes, "cues": clean_cues, "fps": fps,
         "width": width, "height": height},
        sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "errors": [],
                 "fingerprint": fingerprint,
                 "scenes": scenes, "words": flat,
                 "cues": clean_cues, "duration": duration,
                 "fps": fps, "width": width, "height": height,
                 "ambience": "desert-night",
                 "word_count": len(flat),
                 "scene_count": len(scenes),
                 "glyph_check": glyph_check})
    return plan


def draw_word_timeline_frame(plan, t):
    """One word-timeline frame: scene chip + say line + cue flash.

    The current scene's say line is drawn word by word over the
    desert-night ambience: spoken words in white, the sounding
    word in gold with an underline, words still to come dimmed.
    A cue anchored to the sounding word flashes its label in a
    gold chip. A pure function of ``(plan, t)`` -- the same ``t``
    always draws the same frame.
    """
    from PIL import Image, ImageDraw

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        raise ValueError("word timeline reel plan must be an ok plan")
    if not _scene_json_number(t) or not 0.0 <= float(t) \
            <= plan["duration"]:
        raise ValueError("t must be within the reel duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    frame = _reading_backdrop(plan, t)
    draw = ImageDraw.Draw(frame, "RGBA")
    margin = max(18, round(width * 0.067))
    safe_width = width - 2 * margin
    line_px = max(28, round(width * 0.07))
    chip_px = max(16, round(width * 0.035))
    gold = (255, 176, 92)
    white = (235, 235, 225)
    dim = (120, 120, 130)
    scene = plan["scenes"][-1]
    for candidate in plan["scenes"]:
        if candidate["start"] <= t:
            scene = candidate
    active = None
    spoken = 0
    for word in plan["words"]:
        if word["scene"] != scene["scene"]:
            continue
        if word["start"] <= t < word["end"]:
            active = word
    spoken = sum(1 for word in plan["words"] if word["end"] <= t)
    chip_font = _reading_font_for("SCENE", chip_px, bold=True)
    scene_label = "SCENE " + scene["scene"]
    mouth_label = "mouth: " + scene["mouth"]
    chip_y = margin
    chip_h = chip_px + 14
    left_w = draw.textlength(scene_label, font=chip_font) + 24
    draw.rounded_rectangle(
        [margin, chip_y, margin + left_w, chip_y + chip_h],
        radius=8, fill=(0, 0, 0, 140), outline=gold, width=2)
    draw.text((margin + 12, chip_y + 7), scene_label,
              font=chip_font, fill=white)
    right_w = draw.textlength(mouth_label, font=chip_font) + 24
    draw.rounded_rectangle(
        [width - margin - right_w, chip_y,
         width - margin, chip_y + chip_h],
        radius=8, fill=(0, 0, 0, 140), outline=gold, width=2)
    draw.text((width - margin - right_w + 12, chip_y + 7),
              mouth_label, font=chip_font, fill=white)
    cue = None
    if active is not None:
        cue = next((c for c in plan["cues"]
                    if c["scene"] == scene["scene"]
                    and c["word_index"] == active["scene_index"]),
                   None)
    if cue is not None:
        cue_font = _reading_font_for(cue["label"], chip_px + 4,
                                     bold=True)
        cue_label = cue["label"]
        cue_w = draw.textlength(cue_label, font=cue_font) + 28
        cue_y = chip_y + chip_h + 16
        draw.rounded_rectangle(
            [(width - cue_w) / 2, cue_y,
             (width + cue_w) / 2, cue_y + chip_h + 6],
            radius=8, fill=gold + (255,))
        draw.text(((width - cue_w) / 2 + 14, cue_y + 8),
                  cue_label, font=cue_font, fill=(20, 20, 30))
    words = [word["w"] for word in scene["words"]]
    font = _reading_font_for(scene["say"], line_px)
    lines = _word_timeline_wrap(draw, words, font, safe_width)
    line_h = round(line_px * 1.5)
    block_h = line_h * len(lines)
    top = round(height * 0.45) - block_h // 2
    global_base = next(word["global_index"]
                       for word in plan["words"]
                       if word["scene"] == scene["scene"])
    for li, line_words in enumerate(lines):
        slots, _rtl, _total = _reading_line_layout(
            draw, line_words, font, width / 2)
        y = top + li * line_h
        for slot_i, (word, x_left, w) in enumerate(slots):
            gi = global_base + sum(len(lines[j])
                                   for j in range(li)) + slot_i
            if active is not None and gi == active["global_index"]:
                colour = gold
            elif plan["words"][gi]["end"] <= t:
                colour = white
            else:
                colour = dim
            draw.text((x_left, y), word, font=font, fill=colour)
            if active is not None \
                    and gi == active["global_index"]:
                draw.line([(x_left, y + line_px + 6),
                           (x_left + w, y + line_px + 6)],
                          fill=gold, width=3)
    bar_y = height - 90
    draw.rectangle([margin, bar_y, width - margin, bar_y + 8],
                   fill=(255, 255, 255, 60))
    fill_w = (width - 2 * margin) * (t / plan["duration"])
    if fill_w > 0:
        draw.rectangle([margin, bar_y,
                        margin + fill_w, bar_y + 8], fill=gold)
    count = spoken + (1 if active is not None else 0)
    counter = "word " + str(count) + "/" + str(plan["word_count"])
    counter_font = _reading_font_for(counter, chip_px)
    draw.text((margin, bar_y - chip_px - 12), counter,
              font=counter_font, fill=white)
    return frame.convert("RGB")


def word_timeline_frame_hash(plan, t):
    """SHA-256 of one word-timeline frame's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_word_timeline_frame(plan, t).tobytes()).hexdigest()


def render_word_timeline_reel(plan, out_dir,
                              filename="word_timeline.mp4",
                              overwrite=False):
    """Render a word-timeline reel to MP4.

    The render is refused unless the plan is ``ok`` and a fresh
    recomputation from its inputs reproduces its fingerprint.
    Before encoding, the mid-time frame hash is computed twice
    and compared, proving the render path is deterministic.
    Frames stream to a local ffmpeg (libx264, yuv420p, 4 Mbps,
    faststart, no audio). Returns a JSON-serialisable report.
    Refuses to overwrite an existing MP4 unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["word timeline reel plan must be a dict"]
        raise ValueError("word timeline reel plan not ok: "
                         + "; ".join(errors))
    expect = word_timeline_reel_plan(
        spine=word_timeline_spine_plan(plan["scenes"]),
        cues=plan["cues"], fps=plan["fps"], width=plan["width"],
        height=plan["height"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "word timeline reel plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if expect["words"] != plan["words"]:
        raise ValueError(
            "word timeline reel plan words mismatch: "
            "the embedded word list does not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(str(out_mp4) + " exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_word_timeline_frame(plan, t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_word_timeline_frame must return a uint8 "
                "array of shape (" + str(height) + ", " + str(width)
                + ", 3), got shape " + str(arr.shape)
                + " dtype " + str(arr.dtype))
        return arr

    mid = duration / 2
    # The hash helper is the determinism proof, as in every other
    # renderer in this module: the same frame drawn twice must hash
    # the same, so a drifting draw is caught here instead of in the
    # encoded bytes.
    deterministic = (word_timeline_frame_hash(plan, mid)
                     == word_timeline_frame_hash(plan, mid))
    # One encoder thread: libx264's threaded lookahead /
    # rate-control decisions vary with thread scheduling on a
    # shared-CPU machine, so a multi-threaded encode of the
    # same frames can land on different bytes run to run.
    # The Pen promises same input = same bytes, so every
    # render in this module encodes single-threaded.
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", str(width) + "x" + str(height),
           "-r", str(fps), "-i", "-", "-an",
           "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", "4000k", "-maxrate", "8000k",
           "-bufsize", "8000k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                "ffmpeg failed: " + stderr.strip()[-500:])
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "word_count": plan["word_count"],
            "scene_count": plan["scene_count"],
            "cues": len(plan["cues"]),
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def svg_frame_tree_plan(frames, backend="cpu", preview=True):
    """Plan per-frame SVG-tree rendering (fframes study, MIT).

    Model only, original code: each frame is a pure function
    returning an SVG tree of shape/text/path nodes; a GPU backend
    may draw it fast, the CPU fallback draws the same tree slower
    with no preview window. Returns a plan; renders nothing.
    """
    if backend not in ("cpu", "gpu"):
        raise ValueError("backend must be cpu or gpu")
    if not frames:
        raise ValueError("at least one frame is required")
    rows = []
    for i, frame in enumerate(frames):
        if int(frame.get("index", -1)) != i:
            raise ValueError("frame indexes must run 0..n-1 in order")
        nodes = frame.get("nodes") or []
        if not nodes:
            raise ValueError(f"frame {i} needs SVG nodes")
        kinds = []
        for node in nodes:
            kind = str(node.get("kind", "")).strip()
            if kind not in ("shape", "text", "path", "group", "shader"):
                raise ValueError(f"frame {i} unknown node kind {kind!r}")
            if kind == "shader" and backend != "gpu":
                raise ValueError("shader nodes need the gpu backend")
            kinds.append(kind)
        rows.append({"index": i, "nodes": kinds,
                     "node_count": len(kinds)})
    return {"ok": True, "frames": rows, "frame_count": len(rows),
            "backend": backend,
            "preview_scrub": bool(preview and backend == "gpu"),
            "pure_function_of_frame": True,
            "local_only": True, "paid_routes": False}


def frame_encode_handoff_plan(frame_count, fps=24, width=1080,
                              height=1920, encoder="ffmpeg-libav"):
    """Plan handing rendered frames to a local encoder in order.

    Model only (fframes study, MIT): frames go to the encoder
    sequentially with no gaps or repeats, even dimensions for
    H.264, duration derived from count/fps. Plan only.
    """
    count = int(frame_count)
    if count <= 0:
        raise ValueError("frame_count must be positive")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24, 25, 30 or 60")
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("width/height must be positive and even")
    if encoder != "ffmpeg-libav":
        raise ValueError("only the local ffmpeg-libav encoder")
    return {"ok": True, "frame_count": count, "fps": fps,
            "width": width, "height": height,
            "duration_seconds": round(count / fps, 3),
            "handoff": "sequential-no-gaps", "encoder": encoder,
            "local_only": True, "paid_routes": False}



def perception_tool_plan(tools, creative_gates=()):
    """Plan eyes/ears/hands perception tools (omniframe study).

    Model only (licence not verified from the article -- nothing
    copied, original code): tools perceive media and return frames,
    word transcripts and sound events inline so the director can
    actually see/hear the cut; they never score or gate story,
    style or originality. Long jobs detach with a status poll.
    Returns a plan; runs nothing.
    """
    if creative_gates:
        raise ValueError("creative gates are not allowed; "
                         "only objective technical checks")
    if not tools:
        raise ValueError("at least one perception tool is required")
    kinds = {"eyes", "ears", "hands", "qa"}
    rows = []
    for tool in tools:
        name = str(tool.get("name", "")).strip()
        kind = str(tool.get("kind", "")).strip()
        if not name or kind not in kinds:
            raise ValueError("each tool needs a name and kind "
                             "eyes/ears/hands/qa")
        seconds = float(tool.get("est_seconds", 0))
        if seconds < 0:
            raise ValueError("est_seconds must be >= 0")
        rows.append({"name": name, "kind": kind,
                     "returns_inline": kind in ("eyes", "ears"),
                     "detach": seconds > 20,
                     "poll_status": seconds > 20})
    if not {"eyes", "ears"} <= {r["kind"] for r in rows}:
        raise ValueError("eyes and ears tools are both required")
    return {"ok": True, "tools": rows,
            "creative_decisions": "director-only",
            "technical_checks_only": True,
            "local_only": True, "paid_routes": False}


def technical_qa_gate_plan(width, height, fps, loudness_lufs,
                           true_peak_dbtp, black_gaps=0,
                           frozen_frames=0, audio_seconds=None,
                           video_seconds=None):
    """Plan objective technical QA before export (omniframe study).

    Model only, original code: resolution, fps, integrated
    loudness, true peak, black gaps, frozen frames and audio/video
    length are hard faults that block export; taste is never
    scored. Loudness alone is not enough -- a limiter ceiling
    after loudness normalisation guards inter-sample peaks.
    Returns a plan; measures nothing.
    """
    faults = []
    if (width, height) not in ((1080, 1920), (1920, 1080)):
        faults.append("resolution")
    if fps not in (24, 25, 30, 60):
        faults.append("fps")
    if abs(float(loudness_lufs) - (-14.0)) > 1.0:
        faults.append("loudness")
    if float(true_peak_dbtp) > -1.0:
        faults.append("true_peak")
    if int(black_gaps) > 0:
        faults.append("black_gaps")
    if int(frozen_frames) > 0:
        faults.append("frozen_frames")
    if audio_seconds is not None and video_seconds is not None:
        if abs(float(audio_seconds) - float(video_seconds)) > 0.1:
            faults.append("audio_length")
    return {"ok": True, "faults": faults,
            "verdict": "export" if not faults else "blocked",
            "limiter_ceiling_dbfs": -2.0,
            "limiter_after_loudnorm": True,
            "attach_frames_for": ["black_gaps", "frozen_frames"],
            "local_only": True, "paid_routes": False}


def code_first_composition_plan(layers, width=1080, height=1920,
                                fps=30, renderer="local-cpu",
                                ai_gateway=False, cloud_render=False):
    """Plan a code-first layer-tree composition (framefields study).

    Model only (Apache-2.0 source studied, nothing copied, original
    code): one composition carries compositing, motion/typography
    and 3D layers with keyframed animation, rendered locally and
    deterministically; a paid AI gateway or cloud render is
    rejected for the Pen. Returns a plan; renders nothing.
    """
    if ai_gateway or cloud_render:
        raise ValueError("paid AI gateway / cloud render excluded")
    if renderer not in ("local-cpu", "local-webgpu"):
        raise ValueError("renderer must be local-cpu or local-webgpu")
    if width % 2 or height % 2 or width <= 0 or height <= 0:
        raise ValueError("width/height must be positive and even")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if not layers:
        raise ValueError("at least one layer is required")
    domains = {"composite", "motion", "type", "scene3d", "audio"}
    rows, seen = [], set()
    for layer in layers:
        name = str(layer.get("name", "")).strip()
        domain = str(layer.get("domain", "")).strip()
        if not name or name in seen or domain not in domains:
            raise ValueError("each layer needs a unique name and a "
                             "composite/motion/type/scene3d/audio domain")
        seen.add(name)
        keys = layer.get("keyframes", [])
        times = [float(k) for k in keys]
        if times != sorted(times) or any(t < 0 for t in times):
            raise ValueError("keyframes must be sorted and >= 0")
        if domain != "audio" and not times:
            raise ValueError("visual layers need keyframes")
        rows.append({"name": name, "domain": domain,
                     "keyframes": times, "keyframe_count": len(times)})
    return {"ok": True, "layers": rows, "width": width,
            "height": height, "fps": fps, "renderer": renderer,
            "deterministic": True, "browser_required": False,
            "local_only": True, "paid_routes": False}


def typed_effect_signal_plan(effects):
    """Plan typed effects driven by signals (framefields study).

    Model only, original code: each effect uniform is driven by a
    static value, keyframes, a reactive signal or audio extraction,
    and every static/keyframe value must stay inside its declared
    bounds -- the catalogue is checked before any render.
    Returns a plan; applies nothing.
    """
    if not effects:
        raise ValueError("at least one effect is required")
    drivers = {"static", "keyframe", "signal", "audio"}
    rows = []
    for effect in effects:
        name = str(effect.get("name", "")).strip()
        uniforms = effect.get("uniforms", [])
        if not name or not uniforms:
            raise ValueError("each effect needs a name and uniforms")
        urows = []
        for u in uniforms:
            uname = str(u.get("name", "")).strip()
            driver = str(u.get("driver", "")).strip()
            if not uname or driver not in drivers:
                raise ValueError("uniform needs name and "
                                 "static/keyframe/signal/audio driver")
            lo, hi = float(u["min"]), float(u["max"])
            if lo > hi:
                raise ValueError("uniform min must be <= max")
            values = []
            if driver == "static":
                values = [float(u["value"])]
            elif driver == "keyframe":
                values = [float(v) for v in u.get("values", [])]
                if not values:
                    raise ValueError("keyframe uniform needs values")
            if any(v < lo or v > hi for v in values):
                raise ValueError("uniform value outside declared bounds")
            urows.append({"name": uname, "driver": driver,
                          "min": lo, "max": hi, "values": values})
        rows.append({"name": name, "uniforms": urows})
    return {"ok": True, "effects": rows,
            "bounds_checked_before_render": True,
            "local_only": True, "paid_routes": False}


def composition_registry_plan(compositions):
    """Plan a registry of named compositions (automatic-video study).

    Model only (MIT source studied, nothing copied, original code):
    each composition is registered once with an id, a component,
    a frame duration, fps and even dimensions, and its sequences
    tile the duration with no gaps or overlaps, so a preset render
    is one named lookup. Returns a plan; renders nothing.
    """
    if not compositions:
        raise ValueError("at least one composition is required")
    rows, seen = [], set()
    for comp in compositions:
        cid = str(comp.get("id", "")).strip()
        component = str(comp.get("component", "")).strip()
        if not cid or cid in seen or not component:
            raise ValueError("each composition needs a unique id "
                             "and a component")
        seen.add(cid)
        duration = int(comp.get("duration_frames", 0))
        fps = comp.get("fps", 30)
        width, height = int(comp.get("width", 0)), int(comp.get("height", 0))
        if duration <= 0 or fps not in (24, 25, 30, 60):
            raise ValueError("duration_frames positive, fps 24/25/30/60")
        if width <= 0 or height <= 0 or width % 2 or height % 2:
            raise ValueError("width/height must be positive and even")
        seqs = comp.get("sequences") or []
        if not seqs:
            raise ValueError(f"composition {cid} needs sequences")
        cursor, srows = 0, []
        for seq in seqs:
            name = str(seq.get("name", "")).strip()
            start = int(seq.get("from_frame", -1))
            length = int(seq.get("duration_frames", 0))
            if not name or start != cursor or length <= 0:
                raise ValueError("sequences must tile from frame 0 "
                                 "with no gaps or overlaps")
            cursor += length
            srows.append({"name": name, "from_frame": start,
                          "duration_frames": length})
        if cursor != duration:
            raise ValueError("sequences must end at duration_frames")
        rows.append({"id": cid, "component": component,
                     "duration_frames": duration, "fps": fps,
                     "width": width, "height": height,
                     "duration_seconds": round(duration / fps, 3),
                     "sequences": srows})
    return {"ok": True, "compositions": rows,
            "preset_render": "one named lookup per composition",
            "local_only": True, "paid_routes": False}


def slide_deck_video_plan(slides, voice="kokoro-local",
                          aligner="whisperx-local"):
    """Plan turning a slide deck into a narrated video.

    Model only, original code: every slide carries speaker notes
    that become its narration, voiced only by a free local route
    and word-aligned locally before scenes are timed; cloud TTS
    and scraped B-roll are excluded for the Pen. Slide timing is
    estimated from the notes at 2.5 words/second. Plan only.
    """
    if voice not in ("kokoro-local", "edge-neural", "piper-local"):
        raise ValueError("voice must be a free local route")
    if aligner != "whisperx-local":
        raise ValueError("only the local whisperx aligner")
    if not slides:
        raise ValueError("at least one slide is required")
    rows, cursor = [], 0.0
    for i, slide in enumerate(slides):
        title = str(slide.get("title", "")).strip()
        notes = str(slide.get("speaker_notes", "")).strip()
        if not title or not notes:
            raise ValueError(f"slide {i} needs a title and speaker notes")
        words = len(notes.split())
        seconds = round(words / 2.5, 3)
        rows.append({"index": i, "title": title, "words": words,
                     "start": round(cursor, 3), "seconds": seconds,
                     "word_aligned": True})
        cursor += seconds
    return {"ok": True, "scenes": rows, "voice": voice,
            "aligner": aligner,
            "total_seconds": round(cursor, 3),
            "broll_scraping": False,
            "local_only": True, "paid_routes": False}


def film_folder_plan(tracks, scenes, assets=()):
    """Plan a film as a folder of plain files.

    Model only, original code: one running-order record places
    motion/video/audio clips on tracks, each scene is a code file
    whose frame is a pure function of time, and every referenced
    asset is a local file in the folder. Clips on a track must not
    overlap; scene/asset references must resolve. Plan only.
    """
    if not tracks:
        raise ValueError("at least one track is required")
    scene_ids = set()
    for s in scenes or []:
        sid = str(s.get("id", "")).strip()
        if not sid or sid in scene_ids:
            raise ValueError("scene ids must be unique and non-empty")
        if not s.get("pure_function_of_time"):
            raise ValueError(f"scene {sid} must be a pure function of time")
        scene_ids.add(sid)
    asset_ids = set()
    for a in assets or []:
        aid = str(a.get("id", "")).strip()
        if not aid or aid in asset_ids:
            raise ValueError("asset ids must be unique and non-empty")
        if a.get("remote") or str(a.get("path", "")).startswith(("http://", "https://")):
            raise ValueError("assets must be local files in the folder")
        asset_ids.add(aid)
    rows, total = [], 0.0
    for track in tracks:
        kind = str(track.get("kind", "")).strip()
        if kind not in ("motion", "video", "audio"):
            raise ValueError("track kind must be motion/video/audio")
        clips = track.get("clips") or []
        if not clips:
            raise ValueError(f"{kind} track needs clips")
        cursor, crows = 0.0, []
        for clip in clips:
            start = float(clip.get("start", -1)); dur = float(clip.get("duration", 0))
            ref = str(clip.get("ref", "")).strip()
            if start < cursor or dur <= 0:
                raise ValueError("clips on a track must not overlap")
            pool = scene_ids if kind == "motion" else asset_ids
            if ref not in pool:
                raise ValueError(f"clip ref {ref!r} does not resolve")
            cursor = start + dur
            crows.append({"ref": ref, "start": start, "duration": dur})
        total = max(total, cursor)
        rows.append({"kind": kind, "clips": crows, "end": round(cursor, 3)})
    return {"ok": True, "tracks": rows, "scenes": sorted(scene_ids),
            "assets": sorted(asset_ids),
            "total_seconds": round(total, 3),
            "reviewable_as_diff": True, "local_only": True,
            "paid_routes": False}


def engine_clock_plan(scenes, fps=30, preview_read_only=True):
    """Plan one engine-owned clock for preview and render.

    Model only, original code: scenes never run their own timers;
    the engine supplies time, so the preview frame is exactly the
    frame the render writes. The preview is read-only -- the source
    files are the single place a film changes. Plan only.
    """
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if not preview_read_only:
        raise ValueError("preview must be read-only; source is the edit")
    if not scenes:
        raise ValueError("at least one scene is required")
    rows, seen = [], set()
    for s in scenes:
        sid = str(s.get("id", "")).strip()
        if not sid or sid in seen:
            raise ValueError("scene ids must be unique and non-empty")
        seen.add(sid)
        if s.get("own_timer"):
            raise ValueError(f"scene {sid} must not run its own timer")
        if not s.get("pure_function_of_time"):
            raise ValueError(f"scene {sid} must be a pure function of time")
        rows.append({"id": sid, "clock": "engine", "own_timer": False})
    return {"ok": True, "scenes": rows, "fps": fps,
            "preview_equals_render": True, "preview_read_only": True,
            "single_source_of_edit": "source files",
            "local_only": True, "paid_routes": False}

def wireframe_reveal_plan(elements, fps=60, width=1920, height=1080,
                          draw_seconds=3.0, land_seconds=2.0,
                          hold_seconds=3.0):
    """Plan a deterministic wireframe-draws-itself interface reveal.

    Model only, original code: each element outline draws on in a
    declared order, its glass piece lands only after that outline
    completes, and the finished interface holds at the end so the
    viewer can read it. Frame counts are exact at the declared fps.
    Elements carry their geometry plus an optional label, a dense
    glass fill in the element's own colour, and a kind: "panel"
    holds still, "button" takes a light sweep across it in the
    hold, and "progress" fills left to right in the hold. The plan
    keeps the full element list and a fingerprint over it, so a
    renderer can recompute the plan from its inputs and refuse a
    tampered one. Plan only; nothing is rendered here.
    """
    import hashlib
    import json

    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("width/height must be positive even numbers")
    if draw_seconds <= 0 or land_seconds <= 0:
        raise ValueError("draw/land seconds must be positive")
    if hold_seconds < 1.0:
        raise ValueError("finished interface must hold at least 1s")
    if not elements:
        raise ValueError("at least one element is required")
    default_fills = [(232, 236, 244), (255, 176, 92),
                     (120, 180, 220), (150, 220, 170),
                     (230, 150, 190)]
    rows, seen = [], set()
    n = len(elements)
    for i, e in enumerate(elements):
        if not isinstance(e, dict):
            raise ValueError("elements must be dicts")
        eid = str(e.get("id", "")).strip()
        if not eid or eid in seen:
            raise ValueError("element ids must be unique and non-empty")
        seen.add(eid)
        x, y = float(e.get("x", -1)), float(e.get("y", -1))
        w, h = float(e.get("w", 0)), float(e.get("h", 0))
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
            raise ValueError(f"element {eid} must lie inside the frame")
        label = str(e.get("label", "") or "")
        kind = str(e.get("kind", "panel") or "panel")
        if kind not in ("panel", "button", "progress"):
            raise ValueError(
                f"element {eid} kind must be panel/button/progress")
        fill = e.get("fill", default_fills[i % len(default_fills)])
        try:
            fill = tuple(int(c) for c in fill)
        except (TypeError, ValueError):
            raise ValueError(f"element {eid} fill must be three ints")
        if len(fill) != 3 or any(not 0 <= c <= 255 for c in fill):
            raise ValueError(
                f"element {eid} fill must be three ints 0..255")
        draw_start = draw_seconds * i / n
        draw_end = draw_seconds * (i + 1) / n
        land_start = draw_seconds + land_seconds * i / n
        land_end = draw_seconds + land_seconds * (i + 1) / n
        rows.append({"id": eid, "x": x, "y": y, "w": w, "h": h,
                     "label": label, "kind": kind,
                     "fill": list(fill),
                     "draw_start": round(draw_start, 3),
                     "draw_end": round(draw_end, 3),
                     "land_start": round(land_start, 3),
                     "land_end": round(land_end, 3)})
    total = draw_seconds + land_seconds + hold_seconds
    fingerprint = hashlib.sha256(json.dumps(
        {"elements": rows, "fps": fps, "width": width,
         "height": height, "draw_seconds": draw_seconds,
         "land_seconds": land_seconds, "hold_seconds": hold_seconds},
        sort_keys=True).encode("utf-8")).hexdigest()
    return {"ok": True, "elements": rows, "fps": fps,
            "width": width, "height": height,
            "draw_seconds": draw_seconds,
            "land_seconds": land_seconds,
            "hold_seconds": hold_seconds,
            "hold_start": round(draw_seconds + land_seconds, 3),
            "total_seconds": round(total, 3),
            "total_frames": int(round(total * fps)),
            "fingerprint": fingerprint,
            "deterministic": True, "local_only": True,
            "paid_routes": False}


def reveal_source_plan(source_kind, local_path, rebuilt_as_html=False):
    """Plan the source intake for a wireframe reveal.

    Model only, original code: a design frame or a screenshot is a
    local file; a screenshot is first rebuilt as editable HTML so
    the reveal draws real elements, never a flat picture. Remote
    sources are rejected. Plan only.
    """
    if source_kind not in ("design_frame", "screenshot", "html_spec"):
        raise ValueError("source_kind must be design_frame/screenshot/html_spec")
    path = str(local_path or "").strip()
    if not path or path.startswith(("http://", "https://")):
        raise ValueError("source must be a local file")
    if source_kind == "screenshot" and not rebuilt_as_html:
        raise ValueError("screenshot must be rebuilt as HTML first")
    return {"ok": True, "source_kind": source_kind, "local_path": path,
            "rebuilt_as_html": bool(rebuilt_as_html or source_kind == "html_spec"),
            "editable_elements": True, "local_only": True,
            "paid_routes": False}

def draw_wireframe_reveal_frame(plan, t):
    """One frame of a wireframe-draws-itself interface reveal at time ``t``.

    willphan ui-wireframe-reveal model (MIT, studied 2026-12-07),
    Pen-original local PIL render -- no Chrome, no Figma, no
    network. The ground is darker than the UI in its own colours
    and the finished UI lies on it in a thin metal frame with a
    soft, close, faint shadow. Each element draws in declared
    order: its outline reveals along the perimeter, its label
    shows as dashes until the glass lands, then the dense glass
    piece -- in the element's own fill colour -- rises from a
    hover offset with an ease-out and melts into the finished UI.
    In the hold the finished UI stays alive: a "progress" element
    fills left to right, a "button" takes one light sweep across
    it, and a gold progress line rides the bottom of the frame.
    A pure function of ``(plan, t)`` -- the same ``t`` always
    draws the same frame.
    """
    from PIL import Image, ImageDraw, ImageFilter

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        raise ValueError("wireframe reveal plan must be an ok plan")
    if not _scene_json_number(t) or not 0.0 <= float(t) \
            <= plan["total_seconds"]:
        raise ValueError("t must be within the reveal duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    total = plan["total_seconds"]
    hold_start = plan["hold_start"]
    ground = (14, 18, 26)
    wire = (200, 210, 225)
    dim = (120, 128, 145)
    gold = (255, 176, 92)
    frame = Image.new("RGBA", (width, height), ground + (255,))
    # The finished UI lies on the ground in a thin metal frame
    # with a soft, close, faint shadow (willphan rule).
    xs = [e["x"] for e in plan["elements"]]
    ys = [e["y"] for e in plan["elements"]]
    xe = [e["x"] + e["w"] for e in plan["elements"]]
    ye = [e["y"] + e["h"] for e in plan["elements"]]
    pad = max(10, round(min(width, height) * 0.02))
    box = [min(xs) - pad, min(ys) - pad, max(xe) + pad, max(ye) + pad]
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    # Outline only: a filled plate would darken the ground
    # inside the frame, under every element. The shadow is a
    # soft halo hugging the frame's edge, close and faint.
    ImageDraw.Draw(shadow).rounded_rectangle(
        [box[0] + 6, box[1] + 8, box[2] + 6, box[3] + 8],
        radius=18, outline=(0, 0, 0, 90), width=14)
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    frame = Image.alpha_composite(frame, shadow)
    draw = ImageDraw.Draw(frame, "RGBA")
    draw.rounded_rectangle(box, radius=18,
                           outline=(150, 158, 175), width=2)

    def _clamp01(v):
        return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v

    def _ease_out_cubic(p):
        return 1.0 - (1.0 - p) ** 3

    def _outline_segments(x, y, w, h, p):
        # Perimeter path, clockwise from the top-left corner.
        per = 2.0 * (w + h)
        target = p * per
        pts = [(x, y), (x + w, y), (x + w, y + h),
               (x, y + h), (x, y)]
        segs, remaining = [], target
        for a, b in zip(pts, pts[1:]):
            if remaining <= 0:
                break
            seg_len = abs(b[0] - a[0]) + abs(b[1] - a[1])
            take = min(seg_len, remaining)
            f = take / seg_len
            end = (a[0] + (b[0] - a[0]) * f,
                   a[1] + (b[1] - a[1]) * f)
            segs.append((a, end))
            remaining -= take
        return segs

    def _contrast(fill):
        lum = 0.299 * fill[0] + 0.587 * fill[1] + 0.114 * fill[2]
        return (20, 24, 32) if lum > 140 else (245, 245, 240)

    for e in plan["elements"]:
        x, y, w, h = e["x"], e["y"], e["w"], e["h"]
        fill = tuple(e["fill"])
        radius = max(6, round(min(w, h) * 0.08))
        lw = max(2, round(min(w, h) * 0.02))
        p_draw = _clamp01((t - e["draw_start"])
                          / (e["draw_end"] - e["draw_start"]))
        if p_draw > 0:
            for a, b in _outline_segments(x, y, w, h, p_draw):
                draw.line([a, b], fill=wire, width=lw)
        p_land = _clamp01((t - e["land_start"])
                          / (e["land_end"] - e["land_start"]))
        label = e["label"]
        if label and p_draw >= 1.0 and p_land <= 0.0:
            # The words as dashes, until the glass lands.
            n_dash = len(label)
            dash_w = max(3, min(8, int((w - 16) / max(1, n_dash)) - 4))
            step = dash_w + 4
            dx = x + 8
            dy = y + h / 2
            for _ in range(n_dash):
                draw.line([(dx, dy), (dx + dash_w, dy)],
                          fill=dim, width=3)
                dx += step
        if p_land > 0:
            # Dense glass in the piece's own colour, rising
            # from a hover offset with an ease-out and melting
            # into the page. PIL's ImageDraw does not
            # alpha-blend on an RGBA image, so the landing
            # glass goes on its own layer and is composited in.
            ease = _ease_out_cubic(p_land)
            hover = max(10, round(h * 0.22)) * (1.0 - ease)
            layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            ImageDraw.Draw(layer).rounded_rectangle(
                [x, y - hover, x + w, y + h - hover],
                radius=radius, fill=fill + (round(255 * ease),))
            frame = Image.alpha_composite(frame, layer)
            draw = ImageDraw.Draw(frame, "RGBA")
        if p_land >= 1.0 and label:
            size = max(12, round(h * 0.30))
            font = _reading_font_for(label, size, bold=True)
            while size > 10 and draw.textlength(label, font=font) \
                    > w - 16:
                size -= 2
                font = _reading_font_for(label, size, bold=True)
            draw.text((x + w / 2, y + h / 2), label, font=font,
                      fill=_contrast(fill), anchor="mm")
        if t >= hold_start:
            if e["kind"] == "progress":
                frac = _clamp01((t - hold_start)
                                / plan["hold_seconds"])
                if frac > 0:
                    inset = max(4, round(min(w, h) * 0.12))
                    draw.rounded_rectangle(
                        [x + inset, y + inset,
                         x + inset + frac * (w - 2 * inset),
                         y + h - inset],
                        radius=max(3, inset // 2), fill=gold)
            elif e["kind"] == "button":
                sweep = _clamp01((t - hold_start)
                                 / plan["hold_seconds"])
                bx = x - 30 + sweep * (w + 60)
                layer = Image.new("RGBA", (width, height),
                                  (0, 0, 0, 0))
                ImageDraw.Draw(layer).rectangle(
                    [bx, y, bx + 24, y + h],
                    fill=(255, 255, 255, 110))
                mask = Image.new("L", (width, height), 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    [x, y, x + w, y + h], radius=radius, fill=255)
                r, g, b, a = layer.split()
                a = Image.composite(
                    a, Image.new("L", (width, height), 0), mask)
                layer.putalpha(a)
                frame = Image.alpha_composite(frame, layer)
                draw = ImageDraw.Draw(frame, "RGBA")
    # Clip progress line along the bottom of the frame.
    margin = max(18, round(width * 0.04))
    bar_y = height - max(14, round(height * 0.02))
    draw.rectangle([margin, bar_y, width - margin, bar_y + 6],
                   fill=(90, 95, 110))
    fill_w = (width - 2 * margin) * (t / total)
    if fill_w > 0:
        draw.rectangle([margin, bar_y, margin + fill_w, bar_y + 6],
                       fill=gold)
    caption_font = _reading_font_for("UI REVEAL", max(12, round(width * 0.022)),
                                     bold=True)
    draw.text((margin, bar_y - max(20, round(width * 0.03))),
              "UI REVEAL", font=caption_font, fill=dim)
    return frame.convert("RGB")


def wireframe_reveal_frame_hash(plan, t):
    """SHA-256 of one wireframe-reveal frame's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_wireframe_reveal_frame(plan, t).tobytes()).hexdigest()


def render_wireframe_reveal(plan, out_dir,
                            filename="wireframe_reveal.mp4",
                            overwrite=False):
    """Render a wireframe-draws-itself interface reveal to MP4.

    The render is refused unless the plan is ``ok`` and a fresh
    recomputation from its inputs reproduces its fingerprint.
    Before encoding, the mid-time frame hash is computed twice
    and compared, proving the render path is deterministic.
    Frames stream to a local ffmpeg (libx264, yuv420p, 4 Mbps,
    faststart, no audio). Returns a JSON-serialisable report.
    Refuses to overwrite an existing MP4 unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["wireframe reveal plan must be a dict"]
        raise ValueError("wireframe reveal plan not ok: "
                         + "; ".join(errors))
    expect = wireframe_reveal_plan(
        plan["elements"], fps=plan["fps"], width=plan["width"],
        height=plan["height"], draw_seconds=plan["draw_seconds"],
        land_seconds=plan["land_seconds"],
        hold_seconds=plan["hold_seconds"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "wireframe reveal plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if expect["elements"] != plan["elements"]:
        raise ValueError(
            "wireframe reveal plan elements mismatch: "
            "the embedded element list does not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["total_seconds"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(str(out_mp4) + " exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_wireframe_reveal_frame(plan, t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_wireframe_reveal_frame must return a uint8 "
                "array of shape (" + str(height) + ", " + str(width)
                + ", 3), got shape " + str(arr.shape)
                + " dtype " + str(arr.dtype))
        return arr

    mid = duration / 2
    # The hash helper is the determinism proof, as in every other
    # renderer in this module: the same frame drawn twice must hash
    # the same, so a drifting draw is caught here instead of in the
    # encoded bytes.
    deterministic = (wireframe_reveal_frame_hash(plan, mid)
                     == wireframe_reveal_frame_hash(plan, mid))
    # One encoder thread: libx264's threaded lookahead /
    # rate-control decisions vary with thread scheduling on a
    # shared-CPU machine, so a multi-threaded encode of the
    # same frames can land on different bytes run to run.
    # The Pen promises same input = same bytes, so every
    # render in this module encodes single-threaded.
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", str(width) + "x" + str(height),
           "-r", str(fps), "-i", "-", "-an",
           "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", "4000k", "-maxrate", "8000k",
           "-bufsize", "8000k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame_i in range(total_frames):
            t = frame_i / fps
            proc.stdin.write(_draw(t).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read()
        if proc.wait() != 0:
            raise RuntimeError(
                "ffmpeg failed: " + stderr.decode(
                    "utf-8", "replace").strip()[-500:])
    except BaseException:
        if proc.poll() is None:
            proc.kill()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "element_count": len(plan["elements"]),
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}

def seek_scene_plan(scenes, fps=30, width=1080, height=1920,
                    motion_blur_samples=1):
    """Plan frame-perfect rendering of code-drawn HTML scenes.

    Model only, original code: each scene is a local HTML page whose
    state is a pure seek(t) function (never played in real time), so
    any frame can be rendered in any order offline. Assets must be
    local files or data URIs; remote assets break offline rendering
    and are rejected. Optional motion blur averages a bounded number
    of sub-frame seeks. Plan only; renders nothing.
    """
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("frame dims must be positive and even")
    if not isinstance(motion_blur_samples, int) or not 1 <= motion_blur_samples <= 16:
        raise ValueError("motion_blur_samples must be an int in 1..16")
    if not scenes:
        raise ValueError("at least one scene is required")
    seen, rows, start = set(), [], 0.0
    for scene in scenes:
        sid = str(scene.get("id") or "").strip()
        page = str(scene.get("page") or "").strip()
        duration = float(scene.get("duration") or 0)
        if not sid or sid in seen:
            raise ValueError("scene ids must be unique and non-empty")
        seen.add(sid)
        if not page.endswith(".html") or page.startswith(("http://", "https://")):
            raise ValueError(f"scene {sid} page must be a local .html file")
        if not scene.get("seekable"):
            raise ValueError(f"scene {sid} must expose a pure seek(t)")
        if duration <= 0:
            raise ValueError(f"scene {sid} duration must be positive")
        for asset in scene.get("assets") or []:
            asset = str(asset)
            if asset.startswith(("http://", "https://", "//")):
                raise ValueError(f"scene {sid} asset must be local or data URI")
        frames = int(round(duration * fps))
        if frames < 1:
            raise ValueError(f"scene {sid} is shorter than one frame")
        rows.append({"id": sid, "page": page, "start": round(start, 3),
                     "duration": round(duration, 3), "frames": frames,
                     "seeks": frames * motion_blur_samples})
        start += duration
    return {"ok": True, "scenes": rows, "fps": fps, "width": width,
            "height": height, "motion_blur_samples": motion_blur_samples,
            "total_seconds": round(start, 3),
            "total_frames": sum(r["frames"] for r in rows),
            "total_seeks": sum(r["seeks"] for r in rows),
            "offline": True, "deterministic": True,
            "local_only": True, "paid_routes": False}


def code_soundtrack_plan(cues, total_seconds, sample_rate=48000):
    """Plan a soundtrack generated entirely by code, cue by cue.

    Model only, original code: every cue is synthesised locally
    (tone/chord/noise with a declared frequency and gain), placed at
    an exact time inside the film, and muxed with local ffmpeg.
    External samples and remote audio are rejected. Plan only.
    """
    total = float(total_seconds or 0)
    if total <= 0:
        raise ValueError("total_seconds must be positive")
    if sample_rate not in (44100, 48000):
        raise ValueError("sample_rate must be 44100 or 48000")
    if not cues:
        raise ValueError("at least one cue is required")
    rows = []
    for cue in cues:
        kind = str(cue.get("kind") or "")
        if kind not in ("tone", "chord", "noise"):
            raise ValueError("cue kind must be tone/chord/noise (code-generated)")
        if cue.get("sample") or cue.get("url"):
            raise ValueError("external samples are not code-generated")
        at = float(cue.get("at") or 0)
        duration = float(cue.get("duration") or 0)
        gain_db = float(cue.get("gain_db", -12))
        if at < 0 or duration <= 0 or at + duration > total + 1e-9:
            raise ValueError("cue must lie inside the film")
        if not -60 <= gain_db <= 0:
            raise ValueError("gain_db must be in -60..0")
        freq = cue.get("freq_hz")
        if kind in ("tone", "chord"):
            freq = float(freq or 0)
            if not 20 <= freq <= 20000:
                raise ValueError("freq_hz must be in 20..20000")
        rows.append({"kind": kind, "at": round(at, 3),
                     "duration": round(duration, 3),
                     "freq_hz": freq, "gain_db": gain_db,
                     "start_sample": int(round(at * sample_rate))})
    rows.sort(key=lambda r: r["at"])
    return {"ok": True, "cues": rows, "total_seconds": round(total, 3),
            "sample_rate": sample_rate,
            "total_samples": int(round(total * sample_rate)),
            "mux": "local-ffmpeg", "code_generated": True,
            "local_only": True, "paid_routes": False}


def shared_world_plan(segments, mode="shared_world", seed=1, fps=30,
                      width=1080, beat_seconds=None):
    """Plan a procedural film as frames of (frame, seed, width).

    Model only, original code: either one continuous shared world
    (segments are views into the same world, no cuts) or separate
    scenes whose cuts land on a declared beat grid. Every frame is a
    pure function of its frame number, the seed and the width, so a
    vertical or seeded variant re-renders deterministically. Plan
    only; renders nothing.
    """
    if mode not in ("shared_world", "separate_scenes"):
        raise ValueError("mode must be shared_world/separate_scenes")
    if not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative int")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if width <= 0 or width % 2:
        raise ValueError("width must be positive and even")
    if not segments:
        raise ValueError("at least one segment is required")
    if mode == "separate_scenes":
        beat = float(beat_seconds or 0)
        if beat <= 0:
            raise ValueError("separate_scenes needs beat_seconds > 0")
    seen, rows, start = set(), [], 0.0
    for seg in segments:
        sid = str(seg.get("id") or "").strip()
        duration = float(seg.get("duration") or 0)
        if not sid or sid in seen:
            raise ValueError("segment ids must be unique and non-empty")
        seen.add(sid)
        if duration <= 0:
            raise ValueError(f"segment {sid} duration must be positive")
        if mode == "separate_scenes":
            beats = duration / beat
            if abs(beats - round(beats)) > 1e-6 or round(beats) < 1:
                raise ValueError(f"segment {sid} cut must land on the beat")
        frames = int(round(duration * fps))
        if frames < 1:
            raise ValueError(f"segment {sid} is shorter than one frame")
        rows.append({"id": sid, "start": round(start, 3),
                     "duration": round(duration, 3), "frames": frames,
                     "first_frame": int(round(start * fps)),
                     "cut_before": mode == "separate_scenes" and bool(rows)})
        start += duration
    return {"ok": True, "mode": mode, "seed": seed, "fps": fps,
            "width": width, "segments": rows,
            "total_seconds": round(start, 3),
            "total_frames": sum(r["frames"] for r in rows),
            "frame_function": "frame(frame_number, seed, width)",
            "cuts": sum(1 for r in rows if r["cut_before"]),
            "deterministic": True, "local_only": True,
            "paid_routes": False}


def determinism_source_scan_plan(source_lines):
    """Scan scene source lines for nondeterminism before rendering.

    Model only, original code: clocks, unseeded randomness, timers,
    animation-frame callbacks and external loads make a frame depend
    on when or where it renders, so they are reported by line; a
    seeded rng is the allowed replacement. Returns a verdict, never
    edits the source. Plan only.
    """
    if not source_lines:
        raise ValueError("at least one source line is required")
    forbidden = ("Math.random", "Date.now", "performance.now",
                 "setTimeout", "setInterval", "requestAnimationFrame",
                 "http://", "https://", "fetch(")
    violations = []
    for number, line in enumerate(source_lines, 1):
        text = str(line)
        for token in forbidden:
            if token in text:
                violations.append({"line": number, "token": token})
    return {"ok": not violations, "lines_scanned": len(source_lines),
            "violations": violations,
            "seeded_rng_allowed": True,
            "external_loads_allowed": False,
            "deterministic": not violations, "local_only": True,
            "paid_routes": False}

def data_block_variant_plan(data_block, variants, min_text_px=28):
    """Plan many aspect/brand cuts from one editable data block.

    Model only, original code: words, numbers and brand live once in a
    data block at the top of the source; each variant (aspect, brand
    override) renders from that same block, so a counter or caption
    can never disagree between cuts. Text stays at or above a minimum
    size at the variant's height and inside the platform safe area.
    Plan only; renders nothing.
    """
    if not isinstance(data_block, dict) or not data_block:
        raise ValueError("data_block must be a non-empty dict")
    for key, value in data_block.items():
        if not str(key).strip() or value in (None, ""):
            raise ValueError("data_block keys/values must be non-empty")
    if not variants:
        raise ValueError("at least one variant is required")
    if int(min_text_px) < 12:
        raise ValueError("min_text_px must be >= 12")
    aspects = {"9:16": (1080, 1920), "4:5": (1080, 1350),
               "1:1": (1080, 1080), "16:9": (1920, 1080)}
    seen, rows = set(), []
    for var in variants:
        vid = str(var.get("id") or "").strip()
        aspect = str(var.get("aspect") or "")
        if not vid or vid in seen:
            raise ValueError("variant ids must be unique and non-empty")
        seen.add(vid)
        if aspect not in aspects:
            raise ValueError(f"variant {vid} aspect must be one of "
                             f"{sorted(aspects)}")
        width, height = aspects[aspect]
        scale = height / 1920.0
        text_px = round(int(min_text_px) * max(scale, 0.5625))
        rows.append({"id": vid, "aspect": aspect, "width": width,
                     "height": height,
                     "brand": str(var.get("brand") or
                                  data_block.get("brand") or ""),
                     "min_text_px": text_px,
                     "safe_margin_px": round(0.06 * width),
                     "source": "single-data-block"})
    return {"ok": True, "data_keys": sorted(data_block),
            "variants": rows, "variant_count": len(rows),
            "counters_follow_data": True, "editable_source": True,
            "local_only": True, "paid_routes": False}


def finish_package_plan(duration_seconds, fps=60, score_source="local-file",
                        poster_at=0.0):
    """Plan the finish step: picture + score -> film/preview/poster.

    Model only, original code: the rendered picture (endpoint-
    inclusive frame capture, so duration*fps+1 frames captured and
    the delivery trimmed back to duration) is mixed with a local
    human/code score -- never a paid or generated-music API -- and
    packaged as the soundtracked film, a silent preview and a poster
    still. Plan only; renders and mixes nothing.
    """
    duration = float(duration_seconds or 0)
    if duration <= 0:
        raise ValueError("duration_seconds must be positive")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if score_source not in ("local-file", "code-generated", "none"):
        raise ValueError("score must be local-file/code-generated/none "
                         "(no paid or generated-music APIs)")
    poster = float(poster_at or 0)
    if not 0 <= poster < duration:
        raise ValueError("poster_at must lie inside the film")
    captured = int(round(duration * fps)) + 1
    delivered = int(round(duration * fps))
    return {"ok": True, "duration_seconds": round(duration, 3),
            "fps": fps, "captured_frames": captured,
            "delivered_frames": delivered,
            "endpoint_inclusive_capture": True,
            "score_source": score_source,
            "outputs": {"film": "film.mp4", "preview": "preview.mp4",
                        "poster": "poster.jpg"},
            "preview_silent": True,
            "poster_frame": int(round(poster * fps)),
            "mux": "local-ffmpeg", "local_only": True,
            "paid_routes": False}


def reel_script_lint_plan(lines, formats=("16:9", "9:16"), catalog=()):
    """Lint a short declarative reel script before any render.

    Model only, original code: the script is the source of truth, so
    it is linted first with machine-readable diagnostics and a fix
    hint per problem, measured in every requested format, and only a
    clean lint may proceed to frame/contact-sheet preview and then
    render. Unknown effects (not in the declared catalog) are errors,
    never silently dropped. Plan only; renders nothing.
    """
    if not lines:
        raise ValueError("at least one script line is required")
    allowed_formats = {"16:9", "9:16", "1:1", "4:5"}
    fmts = tuple(formats or ())
    if not fmts or any(f not in allowed_formats for f in fmts):
        raise ValueError("formats must be a non-empty subset of "
                         f"{sorted(allowed_formats)}")
    if len(set(fmts)) != len(fmts):
        raise ValueError("formats must be unique")
    known = {str(c).strip() for c in catalog if str(c).strip()}
    diagnostics, seen_ids = [], set()
    for idx, line in enumerate(lines, 1):
        lid = str(line.get("id") or "").strip()
        if not lid or lid in seen_ids:
            diagnostics.append({"line": idx, "id": lid or None,
                                "code": "duplicate_or_missing_id",
                                "fix": "give each line a unique id"})
        seen_ids.add(lid)
        start, end = line.get("start"), line.get("end")
        if start is None or end is None or float(end) <= float(start) \
                or float(start) < 0:
            diagnostics.append({"line": idx, "id": lid or None,
                                "code": "bad_timing",
                                "fix": "set 0 <= start < end in seconds"})
        effect = str(line.get("effect") or "").strip()
        if effect and known and effect not in known:
            diagnostics.append({"line": idx, "id": lid or None,
                                "code": "unknown_effect",
                                "fix": f"use a catalog effect, not {effect!r}"})
        text = str(line.get("text") or "")
        if text and len(text) > 90:
            diagnostics.append({"line": idx, "id": lid or None,
                                "code": "text_too_long",
                                "fix": "keep on-screen text <= 90 chars"})
    ok = not diagnostics
    return {"ok": ok, "line_count": len(lines),
            "formats_checked": list(fmts),
            "diagnostics": diagnostics,
            "diagnostics_format": "json",
            "next_step": "preview_frames" if ok else "fix_and_relint",
            "script_is_source_of_truth": True,
            "local_only": True, "paid_routes": False}


def baked_physics_plan(bodies, fps=30, gravity=9.8, floor_y=0.0):
    """Plan compile-time physics baked into deterministic keyframes.

    Model only, original code: rigid-body motion (drop/pile/push/
    swing) is solved once at compile time and baked into keyframes,
    so every render replays identical frames with no runtime solver
    and no randomness. Each body needs a unique id, a start position
    above the floor and a duration; the bake records the analytic
    landing time under gravity. Plan only; simulates nothing live.
    """
    if not bodies:
        raise ValueError("at least one body is required")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    g = float(gravity or 0)
    if g <= 0:
        raise ValueError("gravity must be positive")
    floor = float(floor_y)
    seen, rows = set(), []
    for body in bodies:
        bid = str(body.get("id") or "").strip()
        if not bid or bid in seen:
            raise ValueError("body ids must be unique and non-empty")
        seen.add(bid)
        mode = str(body.get("mode") or "drop")
        if mode not in ("drop", "pile", "push", "swing"):
            raise ValueError(f"body {bid} mode must be drop/pile/push/swing")
        y0 = float(body.get("y", floor))
        duration = float(body.get("duration") or 0)
        if y0 < floor:
            raise ValueError(f"body {bid} starts below the floor")
        if duration <= 0:
            raise ValueError(f"body {bid} duration must be positive")
        height = y0 - floor
        land = (2.0 * height / g) ** 0.5 if height > 0 else 0.0
        rows.append({"id": bid, "mode": mode,
                     "start_y": y0, "floor_y": floor,
                     "landing_seconds": round(land, 4),
                     "landing_frame": int(round(land * fps)),
                     "keyframes": int(round(duration * fps)) + 1,
                     "settles": land <= duration})
    return {"ok": True, "fps": fps, "gravity": g,
            "bodies": rows, "body_count": len(rows),
            "solved_at": "compile_time", "baked_keyframes": True,
            "runtime_solver": False, "deterministic": True,
            "local_only": True, "paid_routes": False}


def custom_renderer_plan(scenes, fps=30, width=1080, height=1920):
    """Plan a film built with a small custom renderer per scene.

    Model only, original code: instead of a heavy framework, each
    scene declares its own tiny local renderer (plain Python, NumPy
    array painting, or a GLSL shader) as a pure function of frame
    number; scenes tile one timeline, frame counts are exact, and
    the only external tools are local ffmpeg/ffprobe. A GPU is
    recommended for heavy shaders but never required -- a GLSL
    scene must declare a CPU fallback. Plan only; renders nothing.
    """
    if not scenes:
        raise ValueError("at least one scene is required")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if int(width) % 2 or int(height) % 2 or int(width) <= 0 \
            or int(height) <= 0:
        raise ValueError("width/height must be positive and even")
    seen, rows, cursor = set(), [], 0
    for scene in scenes:
        sid = str(scene.get("id") or "").strip()
        if not sid or sid in seen:
            raise ValueError("scene ids must be unique and non-empty")
        seen.add(sid)
        renderer = str(scene.get("renderer") or "").strip()
        if renderer not in ("python", "numpy", "glsl"):
            raise ValueError(f"scene {sid} renderer must be "
                             "python/numpy/glsl")
        if renderer == "glsl" and not scene.get("cpu_fallback"):
            raise ValueError(f"scene {sid} glsl needs a cpu_fallback")
        if scene.get("pure_function_of_frame") is not True:
            raise ValueError(f"scene {sid} must be a pure function "
                             "of frame number")
        duration = float(scene.get("duration") or 0)
        if duration <= 0:
            raise ValueError(f"scene {sid} duration must be positive")
        frames = int(round(duration * fps))
        if frames < 1:
            raise ValueError(f"scene {sid} is shorter than one frame")
        rows.append({"id": sid, "renderer": renderer,
                     "start_frame": cursor,
                     "end_frame": cursor + frames,
                     "frames": frames,
                     "duration_seconds": round(duration, 3)})
        cursor += frames
    return {"ok": True, "fps": fps, "width": int(width),
            "height": int(height), "scenes": rows,
            "scene_count": len(rows), "total_frames": cursor,
            "duration_seconds": round(cursor / fps, 3),
            "tools": ["ffmpeg", "ffprobe"],
            "gpu_required": False, "local_only": True,
            "paid_routes": False}


def clock_synced_audio_plan(cues, duration, fps=30,
                            sample_rate=48000, channels=2):
    """Plan synthesized audio locked to the film clock.

    Model only, original code: every cue is synthesized locally
    (tone/chord/noise, no external samples) and placed by the same
    clock that drives the frames, so its start sample and start
    frame are both exact integers derived from one time. Cues must
    end inside the film. Plan only; synthesizes nothing.
    """
    if not cues:
        raise ValueError("at least one audio cue is required")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    if sample_rate not in (44100, 48000):
        raise ValueError("sample_rate must be 44100/48000")
    if channels not in (1, 2):
        raise ValueError("channels must be 1/2")
    total = float(duration or 0)
    if total <= 0:
        raise ValueError("duration must be positive")
    seen, rows = set(), []
    for cue in cues:
        cid = str(cue.get("id") or "").strip()
        if not cid or cid in seen:
            raise ValueError("cue ids must be unique and non-empty")
        seen.add(cid)
        kind = str(cue.get("kind") or "").strip()
        if kind not in ("tone", "chord", "noise"):
            raise ValueError(f"cue {cid} kind must be tone/chord/noise "
                             "(synthesized only, no samples)")
        at = float(cue.get("at", -1))
        length = float(cue.get("duration") or 0)
        if at < 0 or length <= 0 or at + length > total:
            raise ValueError(f"cue {cid} must lie inside the film")
        if kind in ("tone", "chord"):
            freq = float(cue.get("freq") or 0)
            if not 20 <= freq <= 20000:
                raise ValueError(f"cue {cid} freq must be 20..20000 Hz")
        else:
            freq = None
        rows.append({"id": cid, "kind": kind, "freq": freq,
                     "at_seconds": round(at, 3),
                     "start_sample": int(round(at * sample_rate)),
                     "start_frame": int(round(at * fps)),
                     "samples": int(round(length * sample_rate))})
    rows.sort(key=lambda r: r["start_sample"])
    return {"ok": True, "duration_seconds": round(total, 3),
            "fps": fps, "sample_rate": sample_rate,
            "channels": channels, "cues": rows,
            "cue_count": len(rows),
            "total_samples": int(round(total * sample_rate)),
            "same_clock_as_frames": True, "synthesized_only": True,
            "local_only": True, "paid_routes": False}


def board_camera_plan(items, hits, duration, fps=30, look="board"):
    """Plan one continuous camera travelling over a single board.

    Model only, original code: the whole film is one designed board
    (photos/documents/cards/maps/counters) and one unbroken camera
    move — no cuts. Each hit (stamp/highlight/number) is keyed to a
    spoken word time, so swapping the voice re-times the hits
    without re-laying the board. Items must sit inside the board,
    hits must reference a real item and lie inside the film, and
    hit times must be strictly increasing. Plan only; draws nothing.
    """
    if look not in ("board", "cork", "blueprint", "paper", "dark"):
        raise ValueError("look must be board/cork/blueprint/paper/dark")
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24/25/30/60")
    total = float(duration or 0)
    if total <= 0:
        raise ValueError("duration must be positive")
    if not items or not hits:
        raise ValueError("at least one board item and one hit required")
    kinds = ("photo", "document", "card", "map", "counter", "drawing")
    seen, board = set(), []
    for it in items:
        iid = str(it.get("id") or "").strip()
        if not iid or iid in seen:
            raise ValueError("item ids must be unique and non-empty")
        seen.add(iid)
        if it.get("kind") not in kinds:
            raise ValueError(f"item {iid} kind must be one of {kinds}")
        x, y = float(it.get("x", -1)), float(it.get("y", -1))
        w, h = float(it.get("w") or 0), float(it.get("h") or 0)
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > 1 or y + h > 1:
            raise ValueError(f"item {iid} must lie inside the board")
        board.append({"id": iid, "kind": it["kind"],
                      "cx": round(x + w / 2, 4), "cy": round(y + h / 2, 4)})
    rows, last = [], -1.0
    for hit in hits:
        iid = str(hit.get("item") or "").strip()
        if iid not in seen:
            raise ValueError(f"hit references unknown item {iid!r}")
        word = str(hit.get("word") or "").strip()
        if not word:
            raise ValueError("every hit needs its spoken word")
        at = float(hit.get("at", -1))
        if at < 0 or at >= total or at <= last:
            raise ValueError("hit times must increase inside the film")
        last = at
        rows.append({"item": iid, "word": word,
                     "at_seconds": round(at, 3),
                     "at_frame": int(round(at * fps))})
    return {"ok": True, "look": look, "fps": fps, "items": board,
            "hits": rows, "item_count": len(board),
            "hit_count": len(rows), "cuts": 0,
            "total_frames": int(round(total * fps)),
            "duration_seconds": round(total, 3),
            "retimes_with_voice": True, "local_only": True,
            "paid_routes": False}


def licence_credit_plan(assets, allow_override=False):
    """Plan licence-checked sourcing with a credits manifest.

    Model only, original code: only public-domain / CC0 / CC BY /
    CC BY-SA assets are admitted; anything else is refused unless
    an explicit override is declared, and overridden assets are
    named in the result, never silently passed. Every admitted
    asset needs a credit line and a source, so a credits file can
    be written from the plan alone. Plan only; fetches nothing.
    """
    if not assets:
        raise ValueError("at least one asset is required")
    allowed = ("public-domain", "cc0", "cc-by", "cc-by-sa")
    seen, rows, overridden = set(), [], []
    for a in assets:
        aid = str(a.get("id") or "").strip()
        if not aid or aid in seen:
            raise ValueError("asset ids must be unique and non-empty")
        seen.add(aid)
        licence = str(a.get("licence") or "").strip().lower()
        if not licence:
            raise ValueError(f"asset {aid} needs a licence")
        credit = str(a.get("credit") or "").strip()
        source = str(a.get("source") or "").strip()
        if not credit or not source:
            raise ValueError(f"asset {aid} needs credit and source")
        if licence not in allowed:
            if not allow_override:
                raise ValueError(
                    f"asset {aid} licence {licence!r} not admitted")
            overridden.append(aid)
        rows.append({"id": aid, "licence": licence,
                     "credit": credit, "source": source,
                     "share_alike": licence == "cc-by-sa"})
    return {"ok": True, "assets": rows, "asset_count": len(rows),
            "allowed_licences": list(allowed),
            "overridden": overridden,
            "credits_file": "credits.md", "local_only": True,
            "paid_routes": False}


def measured_sentence_cue_plan(sentences, sample_rate=24000, pause_seconds=0.18):
    """Plan subtitle cues measured from synthesized sentence audio.

    Model only, original code: each sentence is synthesized on its
    own, so its exact duration is samples/sample_rate; cues are laid
    back to back with a fixed breath pause and therefore cannot
    drift from the voice track built from the same samples. This is
    sentence-level timing by design — word highlighting would need
    a separate forced-alignment pass. Plan only; synthesizes nothing.
    """
    if sample_rate not in (16000, 22050, 24000, 44100, 48000):
        raise ValueError("sample_rate must be a standard audio rate")
    pause = float(pause_seconds)
    if pause < 0 or pause > 2:
        raise ValueError("pause_seconds must be 0..2")
    if not sentences:
        raise ValueError("at least one sentence is required")
    rows, cursor = [], 0.0
    for i, sent in enumerate(sentences):
        text = str(sent.get("text") or "").strip()
        samples = sent.get("samples")
        if not text:
            raise ValueError(f"sentence {i} needs text")
        if not isinstance(samples, int) or samples <= 0:
            raise ValueError(f"sentence {i} needs positive sample count")
        dur = samples / sample_rate
        rows.append({"index": i, "text": text,
                     "start_seconds": round(cursor, 3),
                     "end_seconds": round(cursor + dur, 3),
                     "duration_seconds": round(dur, 3),
                     "samples": samples})
        cursor += dur + pause
    total = rows[-1]["end_seconds"]
    return {"ok": True, "cues": rows, "cue_count": len(rows),
            "sample_rate": sample_rate, "pause_seconds": pause,
            "duration_seconds": total, "granularity": "sentence",
            "drift_seconds": 0.0, "local_only": True,
            "paid_routes": False}


def preupload_qa_gate_plan(report, max_silence=0.45, max_freeze=1.2,
                           max_black=0.5):
    """Plan a pre-upload QA gate over detector measurements.

    Model only, original code: a finished local render is checked
    with objective detectors (longest silence / freeze / black run
    in seconds) plus caption safe-zone placement; any breach fails
    the gate with the named reason, so a broken render is caught
    before upload instead of after. Plan only; runs no detector.
    """
    limits = {"silence": float(max_silence), "freeze": float(max_freeze),
              "black": float(max_black)}
    if any(v <= 0 for v in limits.values()):
        raise ValueError("detector limits must be positive")
    failures = []
    for name, limit in limits.items():
        value = report.get(f"longest_{name}_seconds")
        if value is None or float(value) < 0:
            raise ValueError(f"report needs longest_{name}_seconds >= 0")
        if float(value) > limit:
            failures.append({"check": name, "value": round(float(value), 3),
                             "limit": limit})
    if "captions_in_safe_zone" not in report:
        raise ValueError("report needs captions_in_safe_zone")
    if not report["captions_in_safe_zone"]:
        failures.append({"check": "caption_safe_zone", "value": False,
                         "limit": True})
    return {"ok": not failures, "verdict": "pass" if not failures else "fix-first",
            "failures": failures, "limits": limits,
            "local_only": True, "paid_routes": False}


def motion_card_beat_plan(beats, fps=30, transition_seconds=0.3,
                          loudness_lufs=-16.0, pad_duck_db=-12.0):
    """Plan studio motion cards when no footage is used.

    Model only, original code: each spoken beat becomes one locally
    drawn gradient card carrying a short headline and a pill badge,
    a story progress bar fills across the whole piece, cards join
    with a bounded crossfade, and an ambient chord pad sits ducked
    under the voice at a declared loudness target. No stock fetch,
    no generation route. Plan only; draws and mixes nothing.
    """
    if fps not in (24, 25, 30, 60):
        raise ValueError("fps must be 24, 25, 30 or 60")
    trans = float(transition_seconds)
    if trans < 0 or trans > 1:
        raise ValueError("transition_seconds must be 0..1")
    if not -24 <= float(loudness_lufs) <= -9:
        raise ValueError("loudness_lufs must be -24..-9")
    if not -30 <= float(pad_duck_db) <= -3:
        raise ValueError("pad_duck_db must be -30..-3")
    if not beats:
        raise ValueError("at least one beat is required")
    rows, cursor = [], 0.0
    for i, beat in enumerate(beats):
        headline = str(beat.get("headline") or "").strip()
        badge = str(beat.get("badge") or "").strip()
        dur = float(beat.get("duration_seconds") or 0)
        if not headline or len(headline) > 60:
            raise ValueError(f"beat {i} headline must be 1..60 chars")
        if not badge or len(badge) > 24:
            raise ValueError(f"beat {i} badge must be 1..24 chars")
        if dur <= trans:
            raise ValueError(f"beat {i} must outlast the transition")
        rows.append({"index": i, "headline": headline, "badge": badge,
                     "start_seconds": round(cursor, 3),
                     "end_seconds": round(cursor + dur, 3),
                     "frames": int(round(dur * fps))})
        cursor += dur
    total = rows[-1]["end_seconds"]
    for row in rows:
        row["progress_end"] = round(row["end_seconds"] / total, 4)
    return {"ok": True, "cards": rows, "card_count": len(rows),
            "duration_seconds": total, "fps": fps,
            "transition": "xfade" if trans else "cut",
            "transition_seconds": trans, "progress_bar": True,
            "loudness_lufs": float(loudness_lufs),
            "pad_duck_db": float(pad_duck_db),
            "stock_fetch": False, "local_only": True,
            "paid_routes": False}


def thumbnail_ab_plan(variants, max_bytes=2_000_000):
    """Plan an A/B thumbnail set with a hard file-size ceiling.

    Model only, original code: two to four locally drawn variants,
    each with distinct short text and a declared byte size under
    the ceiling, so the set can be tested without any variant
    being rejected by the platform for size. Plan only; renders
    and uploads nothing.
    """
    if not 2 <= len(variants or []) <= 4:
        raise ValueError("thumbnail set needs 2..4 variants")
    if int(max_bytes) <= 0:
        raise ValueError("max_bytes must be positive")
    seen, rows = set(), []
    for i, var in enumerate(variants):
        text = str(var.get("text") or "").strip()
        size = var.get("bytes")
        if not text or len(text) > 40:
            raise ValueError(f"variant {i} text must be 1..40 chars")
        if text.lower() in seen:
            raise ValueError("variant texts must be distinct")
        seen.add(text.lower())
        if not isinstance(size, int) or size <= 0:
            raise ValueError(f"variant {i} needs positive byte size")
        if size > int(max_bytes):
            raise ValueError(f"variant {i} exceeds the size ceiling")
        rows.append({"index": i, "text": text, "bytes": size,
                     "headroom_bytes": int(max_bytes) - size})
    return {"ok": True, "variants": rows, "variant_count": len(rows),
            "max_bytes": int(max_bytes), "local_only": True,
            "paid_routes": False}


def lyric_gap_coverage_plan(lines, duration_seconds):
    """Account for every second of a song: lyric lines plus gaps.

    Model only, original code: rough per-line timings are normalised
    (sorted, inside the song, non-overlapping, text kept exact) and
    every instrumental gap -- intro, between lines, outro -- is
    named with its span so it gets a deliberate visual treatment
    instead of dead air. Lyric time plus gap time must tile the
    untouched master song exactly. Plan only; renders nothing.
    """
    dur = float(duration_seconds)
    if dur <= 0:
        raise ValueError("duration_seconds must be positive")
    if not lines:
        raise ValueError("at least one lyric line is required")
    rows = []
    for i, line in enumerate(lines):
        text = str(line.get("text") or "")
        start = float(line.get("start_seconds", -1))
        end = float(line.get("end_seconds", -1))
        if not text.strip():
            raise ValueError(f"line {i} text is required")
        if not 0 <= start < end <= dur:
            raise ValueError(f"line {i} timing must fit the song")
        rows.append({"index": i, "text": text,
                     "start_seconds": round(start, 3),
                     "end_seconds": round(end, 3)})
    rows.sort(key=lambda r: r["start_seconds"])
    gaps, cursor = [], 0.0
    for pos, row in enumerate(rows):
        if row["start_seconds"] < cursor:
            raise ValueError("lyric lines must not overlap")
        if row["start_seconds"] > cursor:
            kind = "intro" if pos == 0 else "interlude"
            gaps.append({"kind": kind, "start_seconds": round(cursor, 3),
                         "end_seconds": row["start_seconds"],
                         "treatment_required": True})
        cursor = row["end_seconds"]
    if cursor < dur:
        gaps.append({"kind": "outro", "start_seconds": round(cursor, 3),
                     "end_seconds": round(dur, 3),
                     "treatment_required": True})
    lyric_time = sum(r["end_seconds"] - r["start_seconds"] for r in rows)
    gap_time = sum(g["end_seconds"] - g["start_seconds"] for g in gaps)
    return {"ok": True, "lines": rows, "line_count": len(rows),
            "gaps": gaps, "gap_count": len(gaps),
            "duration_seconds": round(dur, 3),
            "lyric_seconds": round(lyric_time, 3),
            "gap_seconds": round(gap_time, 3),
            "coverage": round((lyric_time + gap_time) / dur, 4),
            "master_song_untouched": True, "local_only": True,
            "paid_routes": False}


def lyric_text_safety_plan(source_lines, rendered_lines):
    """Verify rendered lyric text is the source text, exactly.

    Model only, original code: every rendered line must match its
    source line character for character (no paraphrase, no dropped
    or invented words, no reordering), so typography flourishes can
    never corrupt the lyric. Mismatches are named by index with the
    first differing position. Plan only; draws nothing.
    """
    if not source_lines:
        raise ValueError("at least one source line is required")
    if len(rendered_lines or []) != len(source_lines):
        raise ValueError("rendered line count must match source")
    mismatches = []
    for i, (src, got) in enumerate(zip(source_lines, rendered_lines)):
        src, got = str(src), str(got)
        if src != got:
            pos = next((j for j in range(min(len(src), len(got)))
                        if src[j] != got[j]), min(len(src), len(got)))
            mismatches.append({"index": i, "first_diff_at": pos,
                               "source": src, "rendered": got})
    return {"ok": not mismatches,
            "verdict": "exact" if not mismatches else "fix-text",
            "line_count": len(source_lines),
            "mismatches": mismatches, "paraphrase_allowed": False,
            "local_only": True, "paid_routes": False}


def lyric_scene_anchor_plan(words, anchors, bpm, offset_seconds=0.0,
                            tolerance_seconds=0.02):
    """Anchor scenes to a sung word, snapped down to the beat.

    Model only, original code: each scene names a lyric word and
    which occurrence of it (0-based) starts the scene; the cut is
    that word's start snapped down to the beat grid (a small
    tolerance lets a word a hair after the beat still cut on it),
    so scenes change on the music, never mid-word. Cuts must be
    strictly increasing. Plan only; renders nothing.
    """
    bpm = float(bpm)
    if bpm <= 0:
        raise ValueError("bpm must be positive")
    if not words or not anchors:
        raise ValueError("words and anchors are required")
    beat = 60.0 / bpm
    cuts, seen_scenes = [], set()
    for i, anchor in enumerate(anchors):
        scene = str(anchor.get("scene") or "").strip()
        word = str(anchor.get("word") or "")
        occ = anchor.get("occurrence", 0)
        if not scene or scene in seen_scenes:
            raise ValueError(f"anchor {i} scene must be unique/non-empty")
        if not word or not isinstance(occ, int) or occ < 0:
            raise ValueError(f"anchor {i} needs word + occurrence >= 0")
        seen_scenes.add(scene)
        hits = [w for w in words if str(w.get("text") or "") == word]
        if occ >= len(hits):
            raise ValueError(f"anchor {i} occurrence not found: {word!r}")
        start = float(hits[occ].get("start_seconds", -1))
        if start < 0:
            raise ValueError(f"anchor {i} word needs start_seconds")
        steps = int((start - float(offset_seconds)
                     + float(tolerance_seconds)) // beat)
        cut = float(offset_seconds) + steps * beat
        if cut < 0 or (cuts and cut <= cuts[-1]["cut_seconds"]):
            raise ValueError("scene cuts must be strictly increasing")
        cuts.append({"scene": scene, "word": word, "occurrence": occ,
                     "word_start_seconds": round(start, 3),
                     "cut_seconds": round(cut, 3),
                     "beat_index": steps})
    return {"ok": True, "scenes": cuts, "scene_count": len(cuts),
            "bpm": bpm, "beat_seconds": round(beat, 6),
            "local_only": True, "paid_routes": False}


def chunked_render_stream_plan(total_frames, workers=2, chunk_frames=8,
                               frame_bytes=0, ram_budget_bytes=0,
                               spill_budget_bytes=0):
    """Plan parallel chunk rendering streamed in order to an encoder.

    Model only, original code: workers alternate fixed-size frame
    chunks (last chunk may be short), chunks tile the film with no
    gap or overlap and are delivered to the encoder strictly in
    order; the worst-case buffered frames (one chunk per worker)
    must fit the declared RAM + spill budgets, split RAM first.
    Plan only; renders and encodes nothing.
    """
    total, workers, chunk = int(total_frames), int(workers), int(chunk_frames)
    if total <= 0 or not 1 <= workers <= 16 or chunk <= 0:
        raise ValueError("need frames>0, workers 1..16, chunk>0")
    if min(int(frame_bytes), int(ram_budget_bytes),
           int(spill_budget_bytes)) < 0:
        raise ValueError("byte budgets must be >= 0")
    chunks, start = [], 0
    while start < total:
        end = min(start + chunk, total)
        chunks.append({"index": len(chunks),
                       "worker": len(chunks) % workers,
                       "start_frame": start, "end_frame": end,
                       "frame_count": end - start})
        start = end
    buffered = min(total, workers * chunk)
    buffered_bytes = buffered * int(frame_bytes)
    if buffered_bytes > int(ram_budget_bytes) + int(spill_budget_bytes):
        raise ValueError("buffered frames exceed RAM + spill budgets")
    ram_bytes = min(buffered_bytes, int(ram_budget_bytes))
    return {"ok": True, "chunks": chunks, "chunk_count": len(chunks),
            "total_frames": total, "workers": workers,
            "chunk_frames": chunk, "delivery_order": "strict",
            "max_buffered_frames": buffered,
            "buffered_bytes": buffered_bytes, "ram_bytes": ram_bytes,
            "spill_bytes": buffered_bytes - ram_bytes,
            "local_only": True, "paid_routes": False}


def layered_text_crisp_plan(layers, effects):
    """Plan scene/text/foreground/post layers keeping text crisp.

    Model only, original code: a frame composites in the fixed
    order scene -> text -> foreground -> post, so the foreground
    character can pass in front of the lyrics; scene-only effects
    (grain, palette maps, line boil) must never target the text
    layer, so lettering stays crisp. Plan only; draws nothing.
    """
    order = ["scene", "text", "foreground", "post"]
    kinds = [str(x.get("kind") or "") for x in (layers or [])]
    names = [str(x.get("name") or "").strip() for x in (layers or [])]
    if kinds != order or any(not n for n in names) \
            or len(set(names)) != len(names):
        raise ValueError("layers must be scene,text,foreground,post "
                         "with unique names")
    checked, seen = [], set()
    for i, fx in enumerate(effects or []):
        name = str(fx.get("name") or "").strip()
        targets = [str(x) for x in (fx.get("targets") or [])]
        if not name or name in seen or not targets \
                or any(x not in order for x in targets):
            raise ValueError(f"effect {i} needs unique name + targets")
        seen.add(name)
        if fx.get("scene_only") and "text" in targets:
            raise ValueError(f"scene-only effect {name} touches text")
        checked.append({"name": name, "targets": targets,
                        "scene_only": bool(fx.get("scene_only"))})
    return {"ok": True, "layer_order": order, "layers": names,
            "effects": checked, "effect_count": len(checked),
            "text_crisp": True, "text_behind_foreground": True,
            "local_only": True, "paid_routes": False}


def vertical_relayout_plan(lines, master_width=1920, master_height=1080,
                           vertical_width=1080, vertical_height=1920,
                           min_font_px=28, method="relayout"):
    """Plan a vertical cut re-typeset natively, never cropped.

    Model only, original code: the 9:16 version re-lays every
    lyric line for the tall frame (declared width and font size
    per line, inside the frame, at or above the minimum size)
    while sharing the master's exact timings; a centre crop of
    the master is rejected. Plan only; renders nothing.
    """
    if method != "relayout":
        raise ValueError("vertical version must re-layout, not crop")
    if not (vertical_height > vertical_width > 0
            and master_width > master_height > 0 and min_font_px > 0):
        raise ValueError("need landscape master + portrait vertical")
    if not lines:
        raise ValueError("at least one lyric line is required")
    laid, prev_end = [], 0.0
    for i, line in enumerate(lines):
        text = str(line.get("text") or "").strip()
        start = float(line.get("start_seconds", -1))
        end = float(line.get("end_seconds", -1))
        width = float(line.get("vertical_width_px", 0))
        font = float(line.get("vertical_font_px", 0))
        if not text or start < prev_end or end <= start:
            raise ValueError(f"line {i} timing must increase")
        if not 0 < width <= vertical_width or font < min_font_px:
            raise ValueError(f"line {i} must fit vertical frame "
                             f"at >= {min_font_px}px")
        prev_end = end
        laid.append({"text": text, "start_seconds": start,
                     "end_seconds": end, "vertical_width_px": width,
                     "vertical_font_px": font})
    return {"ok": True, "method": "relayout", "crop": False,
            "master": [int(master_width), int(master_height)],
            "vertical": [int(vertical_width), int(vertical_height)],
            "lines": laid, "line_count": len(laid),
            "shared_timing": True, "local_only": True,
            "paid_routes": False}


def style_catalog_lookup_plan(catalog, query_terms, selected_id,
                              max_results=5):
    """Plan a lightweight style-catalog lookup before loading a body.

    Model only, original code: a large style library is searched
    through a small index (id, series, tags, still/text-only) so
    prompt bodies are never all loaded; the query returns at most
    max_results ranked ids and only the selected style's body is
    loaded. Plan only; reads nothing.
    """
    if not catalog or not query_terms or not 1 <= int(max_results) <= 20:
        raise ValueError("need catalog, query terms, max_results 1..20")
    terms = [str(t).strip().lower() for t in query_terms]
    if any(not t for t in terms):
        raise ValueError("query terms must be non-empty")
    seen, scored = set(), []
    for i, entry in enumerate(catalog):
        sid = str(entry.get("id") or "").strip()
        series = str(entry.get("series") or "").strip()
        tags = [str(t).strip().lower() for t in (entry.get("tags") or [])]
        if not sid or sid in seen or not series or not tags:
            raise ValueError(f"catalog {i} needs unique id/series/tags")
        if entry.get("body_loaded"):
            raise ValueError("index lookup must not load prompt bodies")
        seen.add(sid)
        score = sum(1 for t in terms if t in tags or t in sid.lower())
        if score:
            scored.append((-score, sid, series,
                           bool(entry.get("has_still"))))
    if selected_id not in seen:
        raise ValueError("selected style id not in catalog")
    scored.sort()
    results = [{"id": sid, "series": series, "has_still": still,
                "score": -neg}
               for neg, sid, series, still in scored[:int(max_results)]]
    if selected_id not in [r["id"] for r in results]:
        raise ValueError("selected style must be in lookup results")
    return {"ok": True, "results": results,
            "result_count": len(results),
            "catalog_size": len(catalog), "selected_id": selected_id,
            "bodies_loaded": [selected_id],
            "index_only_search": True, "local_only": True,
            "paid_routes": False}


def render_at_export_plan(duration_seconds, fps=30, width=1920,
                          height=1080, export_mode=True,
                          live_timers=False, server_host="127.0.0.1",
                          crf=18, audio="none"):
    """Plan a deterministic renderAt(t) frame export.

    Model only, original code: a scene exposes one time function
    renderAt(t); export mode disables live timer loops, frames are
    stepped at t = frame/fps exactly through a loopback-only local
    server, and encoded locally (H.264 yuv420p, declared CRF,
    optional local AAC). Plan only; renders nothing.
    """
    duration, fps = float(duration_seconds), int(fps)
    if duration <= 0 or fps not in (24, 25, 30, 50, 60):
        raise ValueError("need duration>0 and a standard fps")
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValueError("frame size must be positive and even")
    if not export_mode or live_timers:
        raise ValueError("export needs export_mode with timers off")
    if server_host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("export server must be loopback only")
    if not 0 <= int(crf) <= 51 or audio not in ("none", "local-aac"):
        raise ValueError("crf 0..51, audio none/local-aac")
    frames = int(round(duration * fps))
    if frames <= 0:
        raise ValueError("duration yields no frames")
    return {"ok": True, "interface": "renderAt(t)",
            "export_mode": True, "live_timers": False,
            "frame_count": frames, "fps": fps,
            "first_frame_seconds": 0.0,
            "last_frame_seconds": round((frames - 1) / fps, 6),
            "frame_step_seconds": round(1 / fps, 6),
            "width": int(width), "height": int(height),
            "server_host": server_host, "codec": "libx264",
            "pix_fmt": "yuv420p", "crf": int(crf), "audio": audio,
            "local_only": True, "paid_routes": False}


def shape_morph_transition_plan(transitions, fps=30):
    """Plan shape-morph transitions between worlds.

    Model only, original code: the old world closes in on one object,
    it morphs into the next world's counterpart, and the new world
    opens out of it. Each transition declares both worlds and both
    objects; phases split close-in / morph / open-out in frame-exact
    thirds, transitions never overlap. Plan only; renders nothing.
    """
    fps = int(fps)
    if fps not in (24, 25, 30, 50, 60) or not transitions:
        raise ValueError("need transitions and a standard fps")
    planned, prev_end = [], -1.0
    for i, tr in enumerate(transitions):
        try:
            fw, tw = str(tr["from_world"]), str(tr["to_world"])
            fo, to = str(tr["object_from"]), str(tr["object_to"])
            start = float(tr["start_seconds"])
            dur = float(tr["duration_seconds"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"transition {i} malformed")
        if not fw or not tw or fw == tw or not fo or not to:
            raise ValueError(f"transition {i} needs two worlds/objects")
        if start < prev_end or dur < 0.3:
            raise ValueError("transitions ordered, non-overlapping, >=0.3s")
        frames = int(round(dur * fps))
        third = frames // 3
        phases = [{"phase": "close_in", "frames": third},
                  {"phase": "morph", "frames": third},
                  {"phase": "open_out", "frames": frames - 2 * third}]
        planned.append({"from_world": fw, "to_world": tw,
                        "object_from": fo, "object_to": to,
                        "start_frame": int(round(start * fps)),
                        "frame_count": frames, "phases": phases})
        prev_end = start + dur
    return {"ok": True, "transitions": planned,
            "transition_count": len(planned), "fps": fps,
            "local_only": True, "paid_routes": False}


def payoff_silence_plan(duration_seconds, payoff_seconds, sections,
                        silence_before_seconds=0.4):
    """Plan silence-before-payoff loudness arc.

    Model only, original code: a declared silence window ends exactly
    at the payoff, the payoff section is the loudest section, and no
    section overlaps the silence. Sections tile the piece in order.
    Plan only; mixes nothing.
    """
    duration, payoff = float(duration_seconds), float(payoff_seconds)
    silence = float(silence_before_seconds)
    if duration <= 0 or not 0 < payoff < duration or silence <= 0:
        raise ValueError("need 0<payoff<duration and silence>0")
    if payoff - silence < 0 or not sections:
        raise ValueError("silence must fit before payoff, need sections")
    planned, prev_end, loudest, has_silence = [], 0.0, None, False
    for i, sec in enumerate(sections):
        try:
            name = str(sec["name"]); start = float(sec["start_seconds"])
            end = float(sec["end_seconds"]); lufs = float(sec["lufs"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"section {i} malformed")
        if not name or end <= start or abs(start - prev_end) > 1e-6:
            raise ValueError("sections must tile in order without gaps")
        is_silence = (abs(start - (payoff - silence)) < 1e-6
                      and abs(end - payoff) < 1e-6)
        if start < payoff and end > payoff - silence and not is_silence:
            if not (end <= payoff - silence or start >= payoff):
                raise ValueError("only the silence section overlaps silence")
        has_silence = has_silence or is_silence
        planned.append({"name": name, "start_seconds": start,
                        "end_seconds": end, "lufs": lufs})
        if loudest is None or lufs > loudest["lufs"]:
            loudest = planned[-1]
        prev_end = end
    if not has_silence:
        raise ValueError("declare the silence as its own section")
    if abs(prev_end - duration) > 1e-6:
        raise ValueError("sections must end at duration")
    if not (loudest["start_seconds"] <= payoff < loudest["end_seconds"]):
        raise ValueError("loudest section must contain the payoff")
    return {"ok": True, "payoff_seconds": payoff,
            "silence_start_seconds": round(payoff - silence, 6),
            "silence_end_seconds": payoff,
            "loudest_section": loudest["name"],
            "loudest_lufs": loudest["lufs"], "sections": planned,
            "local_only": True, "paid_routes": False}


def directional_sprite_bake_plan(directions=8, frames_per_direction=8,
                                 cell_px=128, clip_seconds=1.0,
                                 projection="orthographic",
                                 keep_position_tracks=False,
                                 max_cells=192):
    """Plan baking a rigged model into a multi-direction sprite sheet.

    Model only, original code: rows are directions, columns are frames;
    frames sample the clip evenly skipping the end point so the last
    frame loops into the first; only rotation is kept (in-place), so
    position tracks are dropped and movement belongs to the caller.
    Plan only; renders nothing, paid generation routes excluded.
    """
    directions, frames = int(directions), int(frames_per_direction)
    cell, clip = int(cell_px), float(clip_seconds)
    if directions not in (1, 4, 8, 16, 32):
        raise ValueError("directions must be 1/4/8/16/32")
    if frames not in (4, 6, 8, 12, 16, 24, 32):
        raise ValueError("frames_per_direction not a standard count")
    if cell not in (64, 128, 256, 512) or clip <= 0:
        raise ValueError("cell_px 64/128/256/512 and clip>0")
    if projection not in ("orthographic", "long_lens_15deg"):
        raise ValueError("projection orthographic or long_lens_15deg")
    if keep_position_tracks:
        raise ValueError("bake is in-place: position tracks dropped")
    cells = directions * frames
    if cells > int(max_cells):
        raise ValueError(f"{cells} cells over max_cells {max_cells}")
    names8 = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
    rows = [{"row": r, "direction_degrees": round(r * 360 / directions, 3),
             "name": names8[r] if directions == 8 else f"dir{r}"}
            for r in range(directions)]
    sample_times = [round(clip * i / frames, 6) for i in range(frames)]
    return {"ok": True, "rows_are_directions": True,
            "columns_are_frames": True, "directions": rows,
            "frames_per_direction": frames, "cell_px": cell,
            "sheet_width_px": frames * cell,
            "sheet_height_px": directions * cell,
            "cell_count": cells, "sample_times_seconds": sample_times,
            "endpoint_skipped_for_loop": True, "in_place": True,
            "projection": projection, "transparent_background": True,
            "local_only": True, "paid_routes": False}


def framing_lock_plan(bboxes, cell_px=128, pivot=(0.5, 1.0),
                      lighting_lock="camera", preview_first=True):
    """Plan one framing lock for a directional sprite bake.

    Model only, original code: evaluate the subject bounding box at
    every frame of every direction, take the union, derive ONE ortho
    scale and camera target from it (never refit per frame, which
    makes size/drift/lighting flicker), pin the pivot (feet) to a
    fixed pixel, and lock lighting world- or camera-side. A small
    preview of every direction precedes the full render.
    """
    cell = int(cell_px)
    if cell not in (64, 128, 256, 512) or not bboxes:
        raise ValueError("need bboxes and cell_px 64/128/256/512")
    if lighting_lock not in ("world", "camera"):
        raise ValueError("lighting_lock world or camera")
    if not preview_first:
        raise ValueError("preview every direction before full render")
    try:
        px, py = float(pivot[0]), float(pivot[1])
    except (TypeError, ValueError, IndexError):
        raise ValueError("pivot must be (x, y) fractions")
    if not (0 <= px <= 1 and 0 <= py <= 1):
        raise ValueError("pivot fractions within 0..1")
    union = None
    for i, b in enumerate(bboxes):
        try:
            x0, y0, x1, y1 = (float(b[0]), float(b[1]),
                              float(b[2]), float(b[3]))
        except (TypeError, ValueError, IndexError):
            raise ValueError(f"bbox {i} malformed")
        if x1 <= x0 or y1 <= y0:
            raise ValueError(f"bbox {i} empty")
        union = [x0, y0, x1, y1] if union is None else [
            min(union[0], x0), min(union[1], y0),
            max(union[2], x1), max(union[3], y1)]
    w, h = union[2] - union[0], union[3] - union[1]
    scale = cell / max(w, h)
    return {"ok": True, "union_bbox": [round(v, 6) for v in union],
            "bbox_count": len(bboxes), "cell_px": cell,
            "ortho_scale_px_per_unit": round(scale, 6),
            "fitted_width_px": round(w * scale, 3),
            "fitted_height_px": round(h * scale, 3),
            "pivot_pixel": [round(px * cell, 3), round(py * cell, 3)],
            "one_scale_for_all_frames": True,
            "lighting_lock": lighting_lock, "preview_first": True,
            "local_only": True, "paid_routes": False}


def storyboard_sheet_plan(duration_seconds, scenes, columns=4,
                          cell_width_px=320, max_cells=24):
    """Plan one scene-aware storyboard sheet image.

    Model only, original code: numbered cells in reading order, each
    cell is one detected scene carrying its start/end timestamps, the
    transcript text spoken inside it and an audio cue, so a reviewer
    who cannot play the video still reads picture, words and sound
    together from a single image. Plan only; extracts nothing.
    """
    duration = float(duration_seconds)
    cols, cell_w, cap = int(columns), int(cell_width_px), int(max_cells)
    if duration <= 0 or not scenes:
        raise ValueError("need duration>0 and scenes")
    if not 2 <= cols <= 6 or cell_w < 160 or cap < 1:
        raise ValueError("columns 2..6, cell>=160px, max_cells>=1")
    if len(scenes) > cap:
        raise ValueError(f"{len(scenes)} scenes over max_cells {cap}")
    cues = ("speech", "music", "silence", "sfx", "mixed")
    cells, prev_end = [], 0.0
    for i, sc in enumerate(scenes):
        try:
            start = float(sc["start_seconds"])
            end = float(sc["end_seconds"])
            text = str(sc.get("transcript", ""))
            cue = str(sc["audio_cue"])
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"scene {i} malformed")
        if end <= start or start < prev_end - 1e-6 or end > duration + 1e-6:
            raise ValueError("scenes ordered, inside duration")
        if cue not in cues:
            raise ValueError(f"audio_cue must be one of {cues}")
        if cue == "speech" and not text.strip():
            raise ValueError("speech cell needs its transcript text")
        cells.append({"cell": i + 1, "row": i // cols, "col": i % cols,
                      "start_seconds": start, "end_seconds": end,
                      "mid_seconds": round((start + end) / 2, 6),
                      "transcript": text, "audio_cue": cue,
                      "label": f"#{i + 1} {start:.1f}-{end:.1f}s"})
        prev_end = end
    rows = (len(cells) + cols - 1) // cols
    return {"ok": True, "cells": cells, "cell_count": len(cells),
            "columns": cols, "rows": rows, "cell_width_px": cell_w,
            "sheet_width_px": cols * cell_w,
            "duration_seconds": duration, "one_image": True,
            "numbered": True, "local_only": True, "paid_routes": False}


def storyboard_zoom_plan(duration_seconds, window_start_seconds,
                         window_end_seconds, frame_times_seconds,
                         transcript="", audio_cue="speech",
                         max_frames=12):
    """Plan a zoom pass into one storyboard window.

    Model only, original code: after the whole-video sheet, a second
    denser sheet samples frames inside one chosen time window only,
    timestamps strictly increasing and inside the window, carrying
    the window transcript and audio cue. Plan only; extracts nothing.
    """
    duration = float(duration_seconds)
    w0, w1 = float(window_start_seconds), float(window_end_seconds)
    if duration <= 0 or not 0 <= w0 < w1 <= duration:
        raise ValueError("window must lie inside duration")
    times = [float(t) for t in (frame_times_seconds or [])]
    if not times or len(times) > int(max_frames):
        raise ValueError("need 1..max_frames frame times")
    if any(t < w0 or t > w1 for t in times):
        raise ValueError("frame times must lie inside the window")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("frame times strictly increasing")
    if audio_cue not in ("speech", "music", "silence", "sfx", "mixed"):
        raise ValueError("unknown audio_cue")
    if audio_cue == "speech" and not str(transcript).strip():
        raise ValueError("speech zoom needs its transcript text")
    frames = [{"frame": i + 1, "at_seconds": t,
               "offset_seconds": round(t - w0, 6)}
              for i, t in enumerate(times)]
    return {"ok": True, "window_start_seconds": w0,
            "window_end_seconds": w1,
            "window_seconds": round(w1 - w0, 6), "frames": frames,
            "frame_count": len(frames), "transcript": str(transcript),
            "audio_cue": audio_cue, "local_only": True,
            "paid_routes": False}


def zero_asset_film_plan(topic, shots, mode="drawn", bpm=120, fps=24,
                         width=1080, height=1920,
                         planning_docs=("brief", "shots", "scene",
                                        "music"),
                         media_assets=(), outputs=("html", "mp4")):
    """Plan a short film drawn and scored entirely by code.

    Model only, original code: a topic becomes a ~30 s vertical film in
    one of three modes (drawn, photo_doodle, retro); four planning
    documents gate the scene work; every shot is timed in beats on the
    bpm grid so cuts land on frames; drawn/retro carry zero media
    assets (every pixel and sound computed), photo_doodle declares its
    local photos; delivery is one self-contained HTML player plus MP4.
    Plan only; draws and synthesises nothing.
    """
    if not str(topic).strip() or not shots:
        raise ValueError("need topic and shots")
    if mode not in ("drawn", "photo_doodle", "retro"):
        raise ValueError("mode drawn/photo_doodle/retro")
    want_fps = 60 if mode == "retro" else 24
    if int(fps) != want_fps:
        raise ValueError(f"{mode} films run at {want_fps} fps")
    bpm_f = float(bpm)
    if not 40 <= bpm_f <= 240 or int(width) <= 0 or int(height) <= 0:
        raise ValueError("bpm 40..240 and positive size")
    if height <= width:
        raise ValueError("vertical film: height must exceed width")
    docs = [str(d).strip() for d in (planning_docs or ())]
    if len(docs) < 4 or len(set(docs)) != len(docs) or not all(docs):
        raise ValueError("four distinct planning documents gate scenes")
    assets = [str(a) for a in (media_assets or ())]
    if mode in ("drawn", "retro") and assets:
        raise ValueError("drawn/retro films carry zero media assets")
    if mode == "photo_doodle":
        if not assets or any(a.startswith(("http://", "https://"))
                             for a in assets):
            raise ValueError("photo_doodle declares local photos only")
    outs = [str(o).lower() for o in (outputs or ())]
    if "html" not in outs or "mp4" not in outs:
        raise ValueError("deliver self-contained HTML player plus MP4")
    rows, beat_at, frame_at = [], 0.0, 0
    for i, sh in enumerate(shots):
        try:
            name = str(sh["name"]).strip()
            beats = float(sh["beats"])
            kind = str(sh["shot_type"]).strip()
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"shot {i} malformed")
        if not name or not kind or beats <= 0:
            raise ValueError(f"shot {i} needs name, shot_type, beats>0")
        if abs(beats * 2 - round(beats * 2)) > 1e-9:
            raise ValueError("shot lengths sit on half-beat grid")
        seconds = beats * 60.0 / bpm_f
        frames = round(seconds * int(fps))
        if frames < 1 or abs(frames / int(fps) - seconds) > 1e-6:
            raise ValueError("shot must land exactly on frames")
        rows.append({"shot": i + 1, "name": name, "shot_type": kind,
                     "beats": beats, "start_beat": beat_at,
                     "start_frame": frame_at, "frames": frames,
                     "seconds": round(seconds, 6)})
        beat_at += beats
        frame_at += frames
    total_s = frame_at / int(fps)
    if not 10 <= total_s <= 90:
        raise ValueError("short film: total 10..90 seconds")
    return {"ok": True, "topic": str(topic), "mode": mode,
            "bpm": bpm_f, "fps": int(fps), "width": int(width),
            "height": int(height), "shots": rows,
            "shot_count": len(rows), "total_beats": beat_at,
            "total_frames": frame_at,
            "total_seconds": round(total_s, 6),
            "planning_docs": docs, "media_asset_count": len(assets),
            "zero_media_assets": not assets, "outputs": outs,
            "local_only": True, "paid_routes": False}


def reference_film_target_plan(planned, reference,
                               shot_tolerance=0.25,
                               duration_tolerance=0.2,
                               bpm_tolerance=0.1):
    """Check a planned film's shape against a reference film target.

    Model only, original code: the worked reference sets the shape
    only (shot count, duration, bpm within tolerance; fps and frame
    size exact) — its content is never copied. Returns every diff and
    names the mismatches instead of silently passing. Plan only.
    """
    keys = ("shots", "duration_seconds", "bpm", "fps",
            "width", "height")
    vals = {}
    for label, src in (("planned", planned), ("reference", reference)):
        try:
            vals[label] = {k: float(src[k]) for k in keys}
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"{label} needs {keys}")
        if any(v <= 0 for v in vals[label].values()):
            raise ValueError(f"{label} values must be positive")
    for tol in (shot_tolerance, duration_tolerance, bpm_tolerance):
        if not 0 <= float(tol) < 1:
            raise ValueError("tolerances are fractions in [0, 1)")
    p, r = vals["planned"], vals["reference"]
    checks = []
    for key, tol in (("shots", shot_tolerance),
                     ("duration_seconds", duration_tolerance),
                     ("bpm", bpm_tolerance)):
        diff = abs(p[key] - r[key]) / r[key]
        checks.append({"field": key, "planned": p[key],
                       "reference": r[key],
                       "diff_fraction": round(diff, 6),
                       "tolerance": float(tol),
                       "within": diff <= float(tol) + 1e-12})
    for key in ("fps", "width", "height"):
        checks.append({"field": key, "planned": p[key],
                       "reference": r[key],
                       "diff_fraction": 0.0 if p[key] == r[key] else 1.0,
                       "tolerance": 0.0, "within": p[key] == r[key]})
    mismatches = [c["field"] for c in checks if not c["within"]]
    return {"ok": True, "checks": checks, "mismatches": mismatches,
            "within_target": not mismatches,
            "shape_only_never_copy_content": True,
            "local_only": True, "paid_routes": False}


def axis_camera_plan(subject_a, subject_b, cameras, fov_degrees=50):
    """Check camera placement against the 180-degree axis of action.

    Model only, original code: two subjects define the axis; every
    camera must stay on the side the first camera establishes, unless
    a crossing is declared intentional (and then it is recorded, not
    silent). Each camera reports its side, distance to the subject
    midpoint, compass bearing toward that midpoint and the declared
    field of view. A camera on the axis itself is rejected: its
    screen direction would be ambiguous. Plan only; renders nothing.
    """
    import math
    try:
        ax, ay = (float(v) for v in subject_a)
        bx, by = (float(v) for v in subject_b)
    except (TypeError, ValueError):
        raise ValueError("subjects are (x, y) positions")
    if (ax, ay) == (bx, by):
        raise ValueError("subjects must not coincide")
    if not cameras:
        raise ValueError("need at least one camera")
    fov = float(fov_degrees)
    if not 10 <= fov <= 170:
        raise ValueError("fov_degrees 10..170")
    vx, vy = bx - ax, by - ay
    mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
    compass = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    rows, seen, first_side = [], set(), None
    crossings, allowed = [], []
    for i, cam in enumerate(cameras):
        try:
            name = str(cam["name"]).strip()
            cx, cy = (float(v) for v in cam["position"])
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"camera {i} malformed")
        if not name or name in seen:
            raise ValueError("camera names unique and non-empty")
        seen.add(name)
        cross = vx * (cy - ay) - vy * (cx - ax)
        if abs(cross) < 1e-9:
            raise ValueError(f"camera {name} sits on the axis")
        side = "left" if cross > 0 else "right"
        if first_side is None:
            first_side = side
        intentional = bool(cam.get("intentional_crossing"))
        if side != first_side:
            (allowed if intentional else crossings).append(name)
        dx, dy = mx - cx, my - cy
        dist = math.hypot(dx, dy)
        if dist < 1e-9:
            raise ValueError(f"camera {name} at subject midpoint")
        bearing = math.degrees(math.atan2(dx, dy)) % 360.0
        rows.append({"camera": name, "side": side,
                     "distance_to_midpoint": round(dist, 6),
                     "bearing_degrees": round(bearing, 6),
                     "compass": compass[int((bearing + 22.5) // 45) % 8],
                     "fov_degrees": fov,
                     "intentional_crossing": intentional})
    return {"ok": True, "axis_side": first_side, "cameras": rows,
            "camera_count": len(rows),
            "axis_crossings": crossings,
            "allowed_crossings": allowed,
            "stays_on_axis_side": not crossings,
            "local_only": True, "paid_routes": False}


def continuity_reference_plan(shots, references):
    """Keep character/location references consistent across shots.

    Model only, original code: every entity a shot shows must carry
    the one canonical local reference declared for it, so the same
    character or place looks the same in every frame. A shot may
    override a reference only by declaring the change intentional;
    silent swaps and missing references are named, never passed.
    Remote references are rejected. Plan only; generates nothing.
    """
    if not shots or not references:
        raise ValueError("need shots and references")
    canon = {}
    for entity, ref in references.items():
        entity, ref = str(entity).strip(), str(ref).strip()
        if not entity or not ref:
            raise ValueError("reference entity/ref non-empty")
        if ref.startswith(("http://", "https://")):
            raise ValueError("references are local only")
        canon[entity] = ref
    rows, seen, missing, mismatches, changes = [], set(), [], [], []
    for i, shot in enumerate(shots):
        try:
            name = str(shot["name"]).strip()
            entities = [str(e).strip() for e in shot["entities"]]
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"shot {i} malformed")
        if not name or name in seen or not entities:
            raise ValueError("shot names unique, entities non-empty")
        if len(set(entities)) != len(entities) or not all(entities):
            raise ValueError(f"shot {name} entities unique non-empty")
        seen.add(name)
        overrides = {str(k).strip(): str(v).strip() for k, v in
                     (shot.get("reference_overrides") or {}).items()}
        intentional = {str(e).strip() for e in
                       (shot.get("intentional_change") or ())}
        if not set(overrides) <= set(entities):
            raise ValueError(f"shot {name} overrides an absent entity")
        used = {}
        for entity in entities:
            ref = overrides.get(entity, canon.get(entity, ""))
            if ref.startswith(("http://", "https://")):
                raise ValueError("references are local only")
            if not ref:
                missing.append({"shot": name, "entity": entity})
                continue
            used[entity] = ref
            if entity in canon and ref != canon[entity]:
                entry = {"shot": name, "entity": entity,
                         "canonical": canon[entity], "used": ref}
                (changes if entity in intentional
                 else mismatches).append(entry)
        rows.append({"shot": name, "references": used})
    return {"ok": True, "shots": rows, "shot_count": len(rows),
            "entity_count": len(canon), "missing": missing,
            "mismatches": mismatches,
            "intentional_changes": changes,
            "consistent": not missing and not mismatches,
            "local_only": True, "paid_routes": False}


def shot_sheet_plan(logline, shots, palette, dialogue="",
                    allowed_totals=(8, 12, 20), aspect="16:9"):
    """Compile a closed shot sheet: fixed total, one expensive shot.

    Model only (html-anime study): shot times sum to an allowed total,
    exactly one sakuga shot may exceed three drawings, acting runs on
    twos while declared fast elements run on ones, only palette hexes
    may be used, and dialogue is verbatim or absent.
    """
    logline = str(logline).strip()
    if not logline:
        raise ValueError("logline required")
    if aspect not in ("16:9", "9:16"):
        raise ValueError("aspect 16:9 or 9:16")
    totals = tuple(allowed_totals)
    if not totals or any(float(t) <= 0 for t in totals):
        raise ValueError("allowed_totals positive")
    hexes = []
    for h in palette or ():
        h = str(h).strip().lower()
        if len(h) != 7 or not h.startswith("#") or any(
                c not in "0123456789abcdef" for c in h[1:]):
            raise ValueError(f"bad hex {h}")
        if h in hexes:
            raise ValueError("palette hexes unique")
        hexes.append(h)
    if not hexes:
        raise ValueError("closed palette required")
    if not shots:
        raise ValueError("shots required")
    rows, seen, sakuga, clock = [], set(), [], 0.0
    for shot in shots:
        name = str(shot.get("name", "")).strip()
        if not name or name in seen:
            raise ValueError("shot names unique non-empty")
        seen.add(name)
        seconds = float(shot.get("seconds", 0))
        if seconds <= 0:
            raise ValueError(f"shot {name} seconds positive")
        drawings = int(shot.get("drawings", 3))
        if drawings < 1:
            raise ValueError(f"shot {name} drawings >= 1")
        is_sakuga = bool(shot.get("sakuga"))
        if is_sakuga:
            sakuga.append(name)
        elif drawings > 3:
            raise ValueError(f"non-sakuga shot {name} max 3 drawings")
        acting = str(shot.get("acting", "twos")).strip().lower()
        if acting != "twos":
            raise ValueError(f"shot {name} acting on twos")
        fast = [str(e).strip() for e in shot.get("fast_elements") or ()]
        if any(not e for e in fast) or len(set(fast)) != len(fast):
            raise ValueError(f"shot {name} fast elements unique")
        used = [str(h).strip().lower() for h in shot.get("hexes") or ()]
        if not used or not set(used) <= set(hexes):
            raise ValueError(f"shot {name} uses only sheet hexes")
        line = shot.get("dialogue", "")
        if line and str(line) != str(dialogue):
            raise ValueError("dialogue verbatim or none")
        rows.append({"name": name, "start": round(clock, 6),
                     "seconds": seconds, "drawings": drawings,
                     "sakuga": is_sakuga, "acting": "twos",
                     "fast_on_ones": fast, "hexes": used})
        clock += seconds
    if len(sakuga) != 1:
        raise ValueError("exactly one sakuga shot")
    if not any(abs(clock - float(t)) < 1e-9 for t in totals):
        raise ValueError(f"shot times sum to one of {totals}")
    return {"ok": True, "logline": logline, "aspect": aspect,
            "total_seconds": clock, "shots": rows,
            "sakuga_shot": sakuga[0], "palette": hexes,
            "dialogue": str(dialogue), "closed_palette": True,
            "video_model": False, "local_only": True,
            "paid_routes": False}


def film_manifest_timeline_plan(scenes, fps=24, width=1920, height=1080):
    """Compile a multi-scene manifest into one contiguous timeline.

    Model only (html-anime study): demo compiles sheets + timeline,
    preview writes deterministic scene files, render captures frames,
    assemble validates then concatenates; output is silent until an
    audio stage exists, and only trusted local scenes render.
    """
    fps, width, height = int(fps), int(width), int(height)
    if fps <= 0 or width <= 0 or height <= 0:
        raise ValueError("fps/width/height positive")
    if not scenes:
        raise ValueError("scenes required")
    rows, seen, clock, frames = [], set(), 0.0, 0
    for scene in scenes:
        name = str(scene.get("name", "")).strip()
        if not name or name in seen:
            raise ValueError("scene names unique non-empty")
        seen.add(name)
        seconds = float(scene.get("seconds", 0))
        if seconds <= 0:
            raise ValueError(f"scene {name} seconds positive")
        source = str(scene.get("source", "")).strip()
        if not source or source.startswith(("http://", "https://")):
            raise ValueError("trusted local scene source only")
        count = int(round(seconds * fps))
        if count < 1 or abs(count / fps - seconds) > 1e-9:
            raise ValueError(f"scene {name} lands on whole frames")
        rows.append({"name": name, "source": source,
                     "start": round(clock, 6), "seconds": seconds,
                     "start_frame": frames, "frames": count})
        clock += seconds
        frames += count
    return {"ok": True, "scenes": rows, "scene_count": len(rows),
            "total_seconds": round(clock, 6), "total_frames": frames,
            "fps": fps, "width": width, "height": height,
            "stages": ["demo", "preview", "render", "assemble"],
            "silent_output": True, "audio_mixing": False,
            "trusted_local_only": True, "video_model": False,
            "local_only": True, "paid_routes": False}


def clip_candidate_plan(sentences, min_seconds=20, max_seconds=75,
                        top_n=5):
    """Rank standalone clips made only of whole sentences.

    Model only (amagi-clipper study): a long recording is split into
    sentences (end punctuation or a long pause upstream), every run of
    whole sentences lasting min..max seconds is scored on how well it
    stands alone, and the top non-overlapping picks are cut vertical.
    Scoring here is a transparent heuristic, never a model judgement:
    caller-supplied per-sentence scores plus a first-line hook bonus.
    """
    lo, hi, top_n = float(min_seconds), float(max_seconds), int(top_n)
    if lo <= 0 or hi < lo:
        raise ValueError("0 < min_seconds <= max_seconds")
    if top_n < 1:
        raise ValueError("top_n >= 1")
    rows, prev_end = [], None
    for s in sentences or ():
        start, end = float(s.get("start", -1)), float(s.get("end", -1))
        text = str(s.get("text", "")).strip()
        if start < 0 or end <= start or not text:
            raise ValueError("sentences need start < end and text")
        if prev_end is not None and start < prev_end:
            raise ValueError("sentences sorted non-overlapping")
        prev_end = end
        rows.append({"start": start, "end": end, "text": text,
                     "score": float(s.get("score", 0)),
                     "hook": bool(s.get("hook"))})
    if not rows:
        raise ValueError("sentences required")
    cands = []
    for i in range(len(rows)):
        total = 0.0
        for j in range(i, len(rows)):
            total += rows[j]["score"]
            dur = rows[j]["end"] - rows[i]["start"]
            if dur > hi:
                break
            if dur >= lo:
                score = total + (1.0 if rows[i]["hook"] else 0.0)
                cands.append({"first": i, "last": j,
                              "start": rows[i]["start"],
                              "end": rows[j]["end"],
                              "seconds": round(dur, 6),
                              "score": round(score, 6),
                              "hook_first": rows[i]["hook"],
                              "text": " ".join(
                                  r["text"] for r in rows[i:j + 1])})
    if not cands:
        raise ValueError("no whole-sentence run in duration window")
    cands.sort(key=lambda c: (-c["score"], c["start"], c["seconds"]))
    picks, used = [], []
    for c in cands:
        if any(c["start"] < u[1] and u[0] < c["end"] for u in used):
            continue
        picks.append(c)
        used.append((c["start"], c["end"]))
        if len(picks) == top_n:
            break
    picks.sort(key=lambda c: c["start"])
    for n, c in enumerate(picks, 1):
        c["file"] = f"clip_{n:02d}.mp4"
    return {"ok": True, "clips": picks, "clip_count": len(picks),
            "candidates": len(cands), "min_seconds": lo,
            "max_seconds": hi, "whole_sentences_only": True,
            "scoring": "heuristic", "dry_run_report": "clips.md",
            "local_only": True, "paid_routes": False}


def vertical_clip_layout_plan(layout="auto", source_width=1920,
                              source_height=1080, face_center_x=None,
                              caption_words=3):
    """Plan one 1080x1920 vertical layout with burned-in captions.

    Model only (amagi-clipper study): layouts auto/crop/face/blur/
    audiogram; captions show at most three words at a time with the
    spoken word highlighted. Auto picks crop for landscape sources
    and blur when cropping would keep under 30% of the width.
    """
    layout = str(layout).strip().lower()
    if layout not in ("auto", "crop", "face", "blur", "audiogram"):
        raise ValueError("layout auto/crop/face/blur/audiogram")
    w, h = int(source_width), int(source_height)
    if w <= 0 or h <= 0:
        raise ValueError("source size positive")
    words = int(caption_words)
    if not 1 <= words <= 3:
        raise ValueError("caption_words 1..3")
    crop_w = min(w, int(h * 9 / 16))
    chosen = layout
    if layout == "auto":
        chosen = "crop" if crop_w >= 0.3 * w else "blur"
    if chosen == "face" and face_center_x is None:
        raise ValueError("face layout needs face_center_x")
    plan = {"ok": True, "layout": chosen, "requested": layout,
            "width": 1080, "height": 1920, "aspect": "9:16",
            "caption_words_max": words, "highlight_spoken": True,
            "burned_in_captions": True, "local_only": True,
            "paid_routes": False}
    if chosen in ("crop", "face"):
        if chosen == "face":
            cx = float(face_center_x)
            if not 0 <= cx <= w:
                raise ValueError("face_center_x inside source")
            x = int(min(max(cx - crop_w / 2, 0), w - crop_w))
        else:
            x = (w - crop_w) // 2
        plan["crop"] = {"x": x, "y": 0, "width": crop_w, "height": h}
        plan["kept_width_fraction"] = round(crop_w / w, 6)
    elif chosen == "blur":
        plan["background"] = "blurred_source_fill"
        plan["foreground"] = "full_source_width"
    else:
        plan["background"] = "audiogram"
        plan["waveform"] = True
    return plan


def retime_segment_plan(segments, fps=30):
    """Plan trim/speed-ramp/reverse/freeze retiming of one clip.

    Model only (editify study): a local timeline editor retimes
    segments with constant speed, a linear speed ramp, reverse
    playback, or a freeze frame. Output time is computed here, never
    guessed: constant/reverse divide by speed, a ramp divides by the
    mean of its end speeds (declared model), freeze adds its hold.
    Segments tile the output contiguously in declared order.
    """
    fps = int(fps)
    if fps <= 0:
        raise ValueError("fps positive")
    rows, out_t = [], 0.0
    for seg in segments or ():
        mode = str(seg.get("mode", "normal")).strip().lower()
        if mode not in ("normal", "ramp", "reverse", "freeze"):
            raise ValueError("mode normal/ramp/reverse/freeze")
        start = float(seg.get("source_start", -1))
        if start < 0:
            raise ValueError("source_start >= 0")
        if mode == "freeze":
            hold = float(seg.get("freeze_seconds", 0))
            if hold <= 0:
                raise ValueError("freeze needs freeze_seconds > 0")
            src_len, out_len, speeds = 0.0, hold, (0.0, 0.0)
        else:
            end = float(seg.get("source_end", -1))
            if end <= start:
                raise ValueError("source_end > source_start")
            src_len = end - start
            if mode == "ramp":
                a = float(seg.get("speed_start", 0))
                b = float(seg.get("speed_end", 0))
                if not (0.1 <= a <= 8 and 0.1 <= b <= 8) or a == b:
                    raise ValueError("ramp speeds 0.1..8 and different")
                speeds = (a, b)
                out_len = src_len / ((a + b) / 2)
            else:
                v = float(seg.get("speed", 1.0))
                if not 0.1 <= v <= 8:
                    raise ValueError("speed 0.1..8")
                speeds = (v, v)
                out_len = src_len / v
        rows.append({"mode": mode, "source_start": start,
                     "source_seconds": round(src_len, 6),
                     "speed_start": speeds[0], "speed_end": speeds[1],
                     "output_start": round(out_t, 6),
                     "output_seconds": round(out_len, 6),
                     "output_frames": int(round(out_len * fps)),
                     "reverse": mode == "reverse"})
        out_t += out_len
    if not rows:
        raise ValueError("segments required")
    return {"ok": True, "segments": rows,
            "output_seconds": round(out_t, 6),
            "output_frames": sum(r["output_frames"] for r in rows),
            "fps": fps, "ramp_model": "mean_speed",
            "local_only": True, "paid_routes": False}


def pip_chroma_plan(overlays, canvas_width=1080, canvas_height=1920):
    """Plan picture-in-picture / chroma-key overlays on a canvas.

    Model only (editify study): local timeline overlays are PiP
    rectangles or green-screen (chroma) layers with keyframes
    upstream. Here every overlay rect must sit inside the canvas,
    z-order is unique, and a chroma layer declares its key colour
    plus bounded similarity/blend so the key is reproducible.
    """
    cw, ch = int(canvas_width), int(canvas_height)
    if cw <= 0 or ch <= 0 or cw % 2 or ch % 2:
        raise ValueError("canvas positive even dims")
    rows, seen_z = [], set()
    for ov in overlays or ():
        kind = str(ov.get("kind", "pip")).strip().lower()
        if kind not in ("pip", "chroma"):
            raise ValueError("kind pip/chroma")
        name = str(ov.get("name", "")).strip()
        x, y = int(ov.get("x", -1)), int(ov.get("y", -1))
        w, h = int(ov.get("width", 0)), int(ov.get("height", 0))
        z = int(ov.get("z", 0))
        if not name or w <= 0 or h <= 0:
            raise ValueError("overlay name and size required")
        if x < 0 or y < 0 or x + w > cw or y + h > ch:
            raise ValueError("overlay inside canvas")
        if z in seen_z:
            raise ValueError("z-order unique")
        seen_z.add(z)
        row = {"name": name, "kind": kind, "x": x, "y": y,
               "width": w, "height": h, "z": z,
               "area_fraction": round(w * h / (cw * ch), 6)}
        if kind == "chroma":
            key = str(ov.get("key_colour", "")).strip().lower()
            if len(key) != 7 or key[0] != "#" or any(
                    c not in "0123456789abcdef" for c in key[1:]):
                raise ValueError("chroma key_colour #rrggbb")
            sim = float(ov.get("similarity", 0.1))
            blend = float(ov.get("blend", 0.0))
            if not 0.01 <= sim <= 1 or not 0 <= blend <= 1:
                raise ValueError("similarity 0.01..1, blend 0..1")
            row.update({"key_colour": key, "similarity": sim,
                        "blend": blend})
        rows.append(row)
    if not rows:
        raise ValueError("overlays required")
    rows.sort(key=lambda r: r["z"])
    return {"ok": True, "overlays": rows, "overlay_count": len(rows),
            "canvas_width": cw, "canvas_height": ch,
            "local_only": True, "paid_routes": False}


def editable_code_artifact_plan(scenes, tweaks=()):
    """Plan a film kept as editable code scenes, tweaked not regenerated.

    Model only (SenseNova Code2Video study; the model/generation route
    is excluded): the deliverable is editable rendering code, so a
    colour/timing/resolution tweak edits declared parameters of one
    scene and bumps only its version -- no scene is regenerated.
    """
    rows, seen = [], set()
    for sc in scenes or ():
        name = str(sc.get("name", "")).strip()
        dur = float(sc.get("duration_seconds", 0))
        params = sc.get("params") or {}
        if not name or name in seen or dur <= 0 or not isinstance(params, dict):
            raise ValueError("unique scene name, duration>0, params dict")
        seen.add(name)
        rows.append({"name": name, "duration_seconds": dur,
                     "params": dict(params), "version": 1})
    if not rows:
        raise ValueError("scenes required")
    by_name = {r["name"]: r for r in rows}
    for tw in tweaks or ():
        name = str(tw.get("scene", "")).strip()
        param = str(tw.get("param", "")).strip()
        if name not in by_name or param not in by_name[name]["params"]:
            raise ValueError("tweak targets a declared scene param")
        if "value" not in tw:
            raise ValueError("tweak value required")
        by_name[name]["params"][param] = tw["value"]
        by_name[name]["version"] += 1
    return {"ok": True, "scenes": rows,
            "total_seconds": round(sum(r["duration_seconds"] for r in rows), 6),
            "tweaks_applied": len(list(tweaks or ())),
            "regenerated_scenes": 0, "editable_source": True,
            "local_only": True, "paid_routes": False}


def rerender_variant_plan(duration_seconds, variants):
    """Plan re-rendering one approved sequence as fps/size/alpha variants.

    Model only (same study): because frames are a deterministic
    function of time, the approved sequence re-renders at another fps
    or resolution, or with alpha for compositing, without re-approval
    of content. Frame counts are exact duration*fps and must be whole.
    """
    dur = float(duration_seconds)
    if dur <= 0:
        raise ValueError("duration positive")
    rows, seen = [], set()
    for v in variants or ():
        name = str(v.get("name", "")).strip()
        fps = int(v.get("fps", 0))
        w, h = int(v.get("width", 0)), int(v.get("height", 0))
        alpha = bool(v.get("alpha", False))
        if not name or name in seen or fps <= 0 or w <= 0 or h <= 0:
            raise ValueError("unique variant name, fps/size positive")
        if not alpha and (w % 2 or h % 2):
            raise ValueError("opaque variant needs even dims")
        frames = dur * fps
        if abs(frames - round(frames)) > 1e-9:
            raise ValueError("duration*fps must be whole frames")
        seen.add(name)
        rows.append({"name": name, "fps": fps, "width": w, "height": h,
                     "alpha": alpha, "frames": int(round(frames)),
                     "background": "transparent" if alpha else "opaque"})
    if not rows:
        raise ValueError("variants required")
    return {"ok": True, "variants": rows,
            "duration_seconds": dur, "content_reapproved": False,
            "local_only": True, "paid_routes": False}


def beat_map_still_plan(beats, fps=30):
    """Plan brief -> beat map -> preview stills before any full render.

    Model only (howseen-ai/claude-motion-design study, MIT; no code
    copied): cuts land on music beats and cheap stills are probed
    first. Here beats tile the film contiguously from 0, each beat
    gets one preview still at its midpoint frame, and the full
    render is gated on every still being approved.
    """
    fps = int(fps)
    if fps <= 0:
        raise ValueError("fps positive")
    rows, cursor = [], 0.0
    for b in beats or ():
        name = str(b.get("name", "")).strip()
        dur = float(b.get("duration_seconds", 0))
        if not name or dur <= 0:
            raise ValueError("beat name and duration>0 required")
        frames = dur * fps
        if abs(frames - round(frames)) > 1e-9:
            raise ValueError("beat duration*fps must be whole frames")
        start_frame = int(round(cursor * fps))
        rows.append({"name": name, "start_seconds": round(cursor, 6),
                     "duration_seconds": dur, "start_frame": start_frame,
                     "frames": int(round(frames)),
                     "still_frame": start_frame + int(round(frames)) // 2,
                     "cut_on_beat": True})
        cursor += dur
    if not rows:
        raise ValueError("beats required")
    return {"ok": True, "beats": rows, "fps": fps,
            "total_seconds": round(cursor, 6),
            "total_frames": int(round(cursor * fps)),
            "still_frames": [r["still_frame"] for r in rows],
            "render_gated_on_stills": True,
            "local_only": True, "paid_routes": False}


def sfx_peak_align_plan(cues, sample_rate=48000):
    """Plan SFX cues so each sound's measured peak lands on its hit.

    Model only (same study): every effect lands on its measured
    peak, not its file start. Here each cue declares the hit time
    and the peak offset inside the sound; the placed start is
    hit minus offset, must not go before zero, and starts are
    sample-exact at the declared rate.
    """
    sr = int(sample_rate)
    if sr <= 0:
        raise ValueError("sample_rate positive")
    rows = []
    for c in cues or ():
        name = str(c.get("name", "")).strip()
        hit = float(c.get("hit_seconds", -1))
        peak = float(c.get("peak_offset_seconds", -1))
        if not name or hit < 0 or peak < 0:
            raise ValueError("cue name, hit>=0, peak_offset>=0 required")
        start = hit - peak
        if start < 0:
            raise ValueError("peak would land before zero")
        rows.append({"name": name, "hit_seconds": hit,
                     "peak_offset_seconds": peak,
                     "start_seconds": round(start, 6),
                     "start_sample": int(round(start * sr)),
                     "hit_sample": int(round(hit * sr))})
    if not rows:
        raise ValueError("cues required")
    rows.sort(key=lambda r: r["hit_sample"])
    return {"ok": True, "cues": rows, "sample_rate": sr,
            "cue_count": len(rows), "peak_aligned": True,
            "local_only": True, "paid_routes": False}


def ffmpeg_tool_contract_plan(tools, contract_version=1):
    """Plan a machine-readable contract for local FFmpeg edit tools.

    Model only (kajisho5/ffmpeg-skill study, MIT per listing; no code
    copied): many local tools behind one contract an agent can read.
    Here every tool declares name, inputs, outputs and self-checks;
    names are unique, nothing needs network or an API key, and the
    contract is versioned so callers can pin it.
    """
    version = int(contract_version)
    if version <= 0:
        raise ValueError("contract_version positive")
    rows, seen = [], set()
    for t in tools or ():
        name = str(t.get("name", "")).strip()
        if not name or name in seen:
            raise ValueError("unique tool name required")
        if t.get("network") or t.get("api_key"):
            raise ValueError("tools must be local, no api key")
        fields = {}
        for key in ("inputs", "outputs", "checks"):
            vals = [str(v).strip() for v in (t.get(key) or ())]
            if not vals or not all(vals) or len(set(vals)) != len(vals):
                raise ValueError(f"{key} must be unique non-empty names")
            fields[key] = vals
        seen.add(name)
        rows.append({"name": name, **fields, "local_only": True})
    if not rows:
        raise ValueError("tools required")
    return {"ok": True, "tools": rows, "tool_count": len(rows),
            "contract_version": version, "machine_readable": True,
            "local_only": True, "paid_routes": False}


def edit_review_sheet_plan(sources, steps, result_width=1080,
                           result_height=1920, safe_margin_px=64):
    """Plan one review sheet: sources, checked steps, framed result.

    Model only (same study): a single local review page shows the
    sources, every step with its checks, the result in a phone frame
    with the platform safe area, and a timeline. Here steps tile the
    result timeline contiguously from 0, every step carries checks,
    and any failed check blocks delivery by name.
    """
    srcs = [str(s).strip() for s in (sources or ())]
    if not srcs or not all(srcs):
        raise ValueError("sources required")
    w, h, margin = int(result_width), int(result_height), int(safe_margin_px)
    if w <= 0 or h <= 0 or margin < 0 or 2 * margin >= min(w, h):
        raise ValueError("result size and safe margin invalid")
    rows, failed, cursor = [], [], 0.0
    for s in steps or ():
        name = str(s.get("name", "")).strip()
        dur = float(s.get("duration_seconds", 0))
        checks = s.get("checks") or ()
        if not name or dur <= 0 or not checks:
            raise ValueError("step name, duration>0, checks required")
        crows = []
        for c in checks:
            cname = str(c.get("name", "")).strip()
            if not cname or not isinstance(c.get("passed"), bool):
                raise ValueError("check name and passed bool required")
            crows.append({"name": cname, "passed": c["passed"]})
            if not c["passed"]:
                failed.append(f"{name}:{cname}")
        rows.append({"name": name, "start_seconds": round(cursor, 6),
                     "duration_seconds": dur, "checks": crows})
        cursor += dur
    if not rows:
        raise ValueError("steps required")
    return {"ok": not failed, "sources": srcs, "steps": rows,
            "total_seconds": round(cursor, 6),
            "result": {"width": w, "height": h,
                       "safe_area": {"x": margin, "y": margin,
                                     "width": w - 2 * margin,
                                     "height": h - 2 * margin}},
            "failed_checks": failed,
            "delivery_blocked": bool(failed),
            "local_only": True, "paid_routes": False}


def role_layer_edit_plan(stages):
    """Split an edit into intent/mechanical/visual role layers.

    Modelled on a local editor where notes hold intent, FFmpeg does
    mechanical cut/trim/mux work, and code draws overlays/captions.
    Layers must appear once each, in that order, all local; any
    upload/render-farm/paid stage is rejected.
    """
    order = ("intent", "mechanical", "visual")
    tools = {"intent": ("notes", "script"), "mechanical": ("ffmpeg",),
             "visual": ("code", "pen")}
    rows = []
    for st in stages or ():
        role = str(st.get("role", "")).strip().lower()
        tool = str(st.get("tool", "")).strip().lower()
        if role not in order or tool not in tools[role]:
            raise ValueError("role/tool layer mismatch")
        if st.get("upload") or st.get("paid") or st.get("render_farm"):
            raise ValueError("local only: no upload, paid, or render farm")
        rows.append({"role": role, "tool": tool, "local_only": True})
    if [r["role"] for r in rows] != list(order):
        raise ValueError("stages must be intent, mechanical, visual once each")
    return {"ok": True, "stages": rows, "local_only": True,
            "paid_routes": False, "source_kept": True}


def notes_driven_edit_plan(notes, decisions):
    """Every edit decision must trace to a declared local note.

    Notes are read-only intent; decisions naming an unknown note,
    or with no note, are rejected so nothing is edited untraced.
    """
    ids = [str(n.get("id", "")).strip() for n in notes or ()]
    if not ids or not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("unique note ids required")
    rows = []
    for d in decisions or ():
        action = str(d.get("action", "")).strip()
        note = str(d.get("note_id", "")).strip()
        if not action or note not in ids:
            raise ValueError("decision action and known note_id required")
        rows.append({"action": action, "note_id": note, "traced": True})
    if not rows:
        raise ValueError("decisions required")
    return {"ok": True, "notes": ids, "decisions": rows,
            "decision_count": len(rows), "notes_unchanged": True,
            "local_only": True, "paid_routes": False}


def tile_repeat_plan(width, height, tile_width, tile_height):
    """Plan seamless tile-mode repeats over a canvas.

    Modelled on a pixel-art editor where tile mode repeats the
    canvas in every direction so patterns wrap: the tile must divide
    the canvas exactly (otherwise seams), and drawing coordinates
    wrap modulo the tile size. Returns repeat counts and the 3x3
    neighbour offsets used to preview wrapping.
    """
    w,h,tw,th=(int(width),int(height),int(tile_width),int(tile_height))
    if min(w,h,tw,th)<=0 or tw>w or th>h:
        raise ValueError("positive sizes, tile within canvas required")
    if w%tw or h%th:
        raise ValueError("tile must divide canvas exactly for seamless wrap")
    return {"ok":True,"width":w,"height":h,"tile_width":tw,"tile_height":th,
            "repeats_x":w//tw,"repeats_y":h//th,"tile_count":(w//tw)*(h//th),
            "seamless":True,"wrap_modulo":[tw,th],
            "neighbour_offsets":[[dx*tw,dy*th] for dy in (-1,0,1) for dx in (-1,0,1)],
            "local_only":True,"paid_routes":False}


def sprite_sheet_export_plan(frames, frame_width, frame_height,
                             columns, fps=12, padding=0):
    """Plan a spritesheet + PNG-sequence export of an animation.

    Modelled on a pixel-art animation timeline exporting PNG
    sequences and spritesheets: frames keep declared order and
    per-frame hold counts, sheet cells are laid out row-major with
    uniform padding, and sequence names are zero-padded in order.
    """
    fw,fh,cols,pad=int(frame_width),int(frame_height),int(columns),int(padding)
    fps=float(fps)
    if min(fw,fh,cols)<=0 or pad<0 or fps<=0:
        raise ValueError("frame size, columns, fps positive; padding >=0")
    rows=[]; total_hold=0
    for i,f in enumerate(frames or ()):
        name=str(f.get("name","")).strip()
        hold=int(f.get("hold_frames",1))
        if not name or hold<=0:
            raise ValueError("frame name and hold_frames>0 required")
        col,row=i%cols,i//cols
        rows.append({"name":name,"index":i,"hold_frames":hold,
                     "x":pad+col*(fw+pad),"y":pad+row*(fh+pad),
                     "sequence_name":f"frame_{i:04d}.png"})
        total_hold+=hold
    if not rows:
        raise ValueError("frames required")
    nrows=(len(rows)+cols-1)//cols
    return {"ok":True,"frames":rows,"frame_count":len(rows),
            "columns":cols,"rows":nrows,
            "sheet_width":pad+cols*(fw+pad),
            "sheet_height":pad+nrows*(fh+pad),
            "total_hold_frames":total_hold,
            "duration_seconds":round(total_hold/fps,6),"fps":fps,
            "local_only":True,"paid_routes":False}


def edit_lease_plan(holder, acquired_at, expires_at, commands,
                    base_revision=0):
    """Plan revisioned edits under one holder's edit lease.

    Modelled on a local editor where an agent takes an edit lease
    before touching a shared timeline: only the lease holder may
    apply commands, every command must land inside the lease
    window, and revisions advance one step per applied command.
    """
    holder = str(holder or "").strip()
    start, end = float(acquired_at), float(expires_at)
    base = int(base_revision)
    if not holder or end <= start or base < 0:
        raise ValueError("holder, expiry after acquire, base>=0 required")
    rows = []
    seen = set()
    for i, c in enumerate(commands or ()):
        cid = str(c.get("id", "")).strip()
        who = str(c.get("holder", holder)).strip()
        at = float(c.get("at", -1))
        if not cid or cid in seen or who != holder:
            raise ValueError("unique command id by lease holder required")
        if not (start <= at < end):
            raise ValueError("command outside lease window")
        seen.add(cid)
        rows.append({"id": cid, "holder": who, "at": at,
                     "revision": base + i + 1})
    if not rows:
        raise ValueError("commands required")
    return {"ok": True, "holder": holder, "acquired_at": start,
            "expires_at": end, "commands": rows,
            "final_revision": base + len(rows),
            "single_holder": True, "local_only": True,
            "paid_routes": False}


def dry_run_edit_plan(base_revision, commands):
    """Plan dry-run-first revisioned edit commands with undo.

    Modelled on a local editor where each command is previewed as
    a dry run before applying: the preview must not mutate the
    timeline, the expected revision must match the current one
    (stale commands are rejected), and every applied command
    keeps an undo step.
    """
    rev = int(base_revision)
    if rev < 0:
        raise ValueError("base_revision >= 0 required")
    rows = []
    seen = set()
    for c in commands or ():
        cid = str(c.get("id", "")).strip()
        expected = int(c.get("expected_revision", -1))
        if not cid or cid in seen:
            raise ValueError("unique command id required")
        if not c.get("dry_run") or not c.get("undo"):
            raise ValueError("dry_run preview and undo required")
        if expected != rev:
            raise ValueError("stale command: revision mismatch")
        seen.add(cid)
        rows.append({"id": cid, "preview_revision": rev,
                     "applied_revision": rev + 1,
                     "mutated_during_preview": False, "undo": True})
        rev += 1
    if not rows:
        raise ValueError("commands required")
    return {"ok": True, "steps": rows, "final_revision": rev,
            "preview_before_apply": True, "undo_available": True,
            "local_only": True, "paid_routes": False}


def ik_pose_frame_plan(frames, segment_lengths, pinned=()):
    """Plan frame-by-frame IK posing with preserved segment lengths.

    Modelled on a local stick-figure animator: drag a joint and IK
    moves the chain, pin a foot and it stays put, onion skin shows
    neighbouring frames. Each frame declares joint positions; every
    declared segment must keep its length (within tolerance) across
    frames, and pinned joints must not move between frames.
    """
    lengths={}
    for seg in segment_lengths or ():
        a,b=str(seg.get("a","")).strip(),str(seg.get("b","")).strip()
        ln=float(seg.get("length",0))
        if not a or not b or a==b or ln<=0 or (a,b) in lengths:
            raise ValueError("unique segment a/b with length>0 required")
        lengths[(a,b)]=ln
    if not lengths:
        raise ValueError("segment_lengths required")
    pin=[str(x).strip() for x in (pinned or ())]
    if any(not x for x in pin) or len(set(pin))!=len(pin):
        raise ValueError("unique pinned joints required")
    rows=[]; first=None
    for i,f in enumerate(frames or ()):
        joints=f.get("joints") or {}
        pos={}
        for name,xy in joints.items():
            if len(xy)!=2: raise ValueError("joint xy pair required")
            pos[str(name)]=(float(xy[0]),float(xy[1]))
        for (a,b),ln in lengths.items():
            if a not in pos or b not in pos:
                raise ValueError(f"frame {i} missing segment joint")
            d=((pos[a][0]-pos[b][0])**2+(pos[a][1]-pos[b][1])**2)**0.5
            if abs(d-ln)>1e-6:
                raise ValueError(f"segment {a}-{b} length changed frame {i}")
        for name in pin:
            if name not in pos: raise ValueError("pinned joint missing")
        if first is None: first=pos
        else:
            for name in pin:
                if pos[name]!=first[name]:
                    raise ValueError(f"pinned joint {name} moved")
        rows.append({"index":i,"joints":{k:list(v) for k,v in pos.items()},
                     "onion_prev":i-1 if i else None,
                     "onion_next":i+1})
    if len(rows)<2: raise ValueError("at least two frames required")
    rows[-1]["onion_next"]=None
    return {"ok":True,"frames":rows,"frame_count":len(rows),
            "segments":[[a,b,ln] for (a,b),ln in lengths.items()],
            "pinned":pin,"lengths_preserved":True,
            "local_only":True,"paid_routes":False}


def legacy_project_import_plan(files, supported=(".piv",".stk",".stknds",".nodes",".nodemc")):
    """Plan local import of legacy animation project files.

    Modelled on a local animator opening older Pivot/Stick Nodes
    projects: only declared local extensions are admitted, remote
    paths are rejected, and every file keeps its name/format so an
    unsupported item is named instead of silently dropped.
    """
    sup={str(x).lower() for x in (supported or ())}
    if not sup or any(not x.startswith(".") for x in sup):
        raise ValueError("supported extensions like .piv required")
    rows=[]; seen=set()
    for f in files or ():
        name=str(f.get("name","")).strip()
        if not name or name in seen or "://" in name or name.startswith("/"):
            raise ValueError("unique local relative file name required")
        ext="."+name.rsplit(".",1)[-1].lower() if "." in name else ""
        if ext not in sup:
            raise ValueError(f"unsupported legacy format: {name}")
        seen.add(name)
        rows.append({"name":name,"format":ext[1:],
                     "figures":int(f.get("figures",0)),
                     "frames":int(f.get("frames",0))})
        if rows[-1]["figures"]<0 or rows[-1]["frames"]<0:
            raise ValueError("figures/frames >=0 required")
    if not rows: raise ValueError("files required")
    return {"ok":True,"files":rows,"file_count":len(rows),
            "total_figures":sum(r["figures"] for r in rows),
            "total_frames":sum(r["frames"] for r in rows),
            "formats":sorted({r["format"] for r in rows}),
            "local_only":True,"paid_routes":False}


def whiteboard_drawon_plan(scenes, aspect="9:16", fps=30):
    """Plan whiteboard scenes drawn stroke by stroke on one timeline.

    Modelled on a local whiteboard animator: scenes tile the timeline
    in proportion to their durations, each element enters by draw-on,
    fade or pop inside its scene, transitions are hard cut, crossfade
    or wipe, and a scene voiceover trim must fit inside the scene.
    """
    sizes={"16:9":(1920,1080),"9:16":(1080,1920),"1:1":(1080,1080)}
    if aspect not in sizes: raise ValueError("aspect 16:9/9:16/1:1 required")
    if int(fps)<=0: raise ValueError("fps >0 required")
    rows=[]; seen=set(); start=0.0
    for s in scenes or ():
        sid=str(s.get("id","")).strip(); dur=float(s.get("duration",0))
        if not sid or sid in seen or dur<=0:
            raise ValueError("unique scene id and duration>0 required")
        seen.add(sid)
        trans=str(s.get("transition","cut")); tdur=float(s.get("transition_seconds",0))
        if trans not in ("cut","crossfade","wipe"):
            raise ValueError("transition cut/crossfade/wipe required")
        if tdur<0 or tdur>=dur or (trans=="cut" and tdur):
            raise ValueError("transition must fit scene; cut has no duration")
        els=[]; eseen=set()
        for e in s.get("elements") or ():
            eid=str(e.get("id","")).strip()
            style=str(e.get("entrance","draw"))
            at=float(e.get("at",0)); edur=float(e.get("seconds",0))
            if not eid or eid in eseen or style not in ("draw","fade","pop"):
                raise ValueError("unique element, entrance draw/fade/pop")
            if at<0 or edur<=0 or at+edur>dur:
                raise ValueError("element entrance must fit inside scene")
            eseen.add(eid)
            els.append({"id":eid,"entrance":style,"at":at,"seconds":edur,
                        "stroke_by_stroke":style=="draw"})
        if not els: raise ValueError("scene elements required")
        voice=s.get("voiceover") or None; vrow=None
        if voice:
            vin=float(voice.get("trim_in",0)); vout=float(voice.get("trim_out",0))
            if vin<0 or vout<=vin or vout-vin>dur:
                raise ValueError("voiceover trim must fit inside scene")
            vrow={"trim_in":vin,"trim_out":vout,"seconds":vout-vin}
        rows.append({"id":sid,"start":start,"end":start+dur,"duration":dur,
                     "frames":round(dur*int(fps)),"transition":trans,
                     "transition_seconds":tdur,"elements":els,
                     "voiceover":vrow})
        start+=dur
    if not rows: raise ValueError("scenes required")
    w,h=sizes[aspect]
    return {"ok":True,"aspect":aspect,"width":w,"height":h,"fps":int(fps),
            "scenes":rows,"scene_count":len(rows),
            "total_seconds":start,"total_frames":round(start*int(fps)),
            "local_only":True,"paid_routes":False}


def project_recovery_plan(snapshots, saved_revision, current_revision,
                          template_insert=None, existing_scene_ids=()):
    """Plan autosave crash recovery without losing unsaved work.

    Modelled on a local editor's periodic autosave: recovery picks
    the newest valid snapshot, unsaved changes block a silent close,
    and a scene template is inserted as a brand-new scene id so it
    can never overwrite an existing scene.
    """
    saved=int(saved_revision); current=int(current_revision)
    if saved<0 or current<saved:
        raise ValueError("current_revision >= saved_revision >=0 required")
    rows=[]; seen=set()
    for s in snapshots or ():
        sid=str(s.get("id","")).strip(); rev=int(s.get("revision",-1))
        at=float(s.get("at",-1)); valid=bool(s.get("valid",True))
        if not sid or sid in seen or rev<0 or at<0:
            raise ValueError("unique snapshot id, revision/at >=0 required")
        seen.add(sid); rows.append({"id":sid,"revision":rev,"at":at,
                                    "valid":valid})
    valid_rows=[r for r in rows if r["valid"]]
    recovery=max(valid_rows,key=lambda r:(r["revision"],r["at"])) if valid_rows else None
    insert=None
    if template_insert:
        new_id=str(template_insert.get("new_scene_id","")).strip()
        tpl=str(template_insert.get("template","")).strip()
        if not new_id or not tpl or new_id in set(existing_scene_ids or ()):
            raise ValueError("template insert needs a fresh scene id")
        insert={"template":tpl,"new_scene_id":new_id,"overwrites":False}
    return {"ok":True,"snapshots":rows,"snapshot_count":len(rows),
            "recovery":recovery,
            "unsaved_changes":current>saved,
            "close_requires_prompt":current>saved,
            "template_insert":insert,
            "local_only":True,"paid_routes":False}


def subtitle_cue_qc_plan(cues, max_cps=20.0, min_seconds=0.8,
                         max_seconds=7.0, exports=("srt","vtt","txt","json")):
    """Plan a local subtitle studio QC pass over timed cues.

    Modelled on a self-hosted subtitle studio: each cue shows its
    duration and characters-per-second, cues that are too fast, too
    short, too long or overlapping are warned about (named, not
    silently fixed), word timings are kept for the JSON export, and
    exports are the plain local formats srt/vtt/txt/json.
    """
    if float(max_cps)<=0 or float(min_seconds)<=0 or float(max_seconds)<float(min_seconds):
        raise ValueError("positive cps and sane duration window required")
    exp=[str(x).lower() for x in (exports or ())]
    if not exp or len(set(exp))!=len(exp) or any(x not in ("srt","vtt","txt","json") for x in exp):
        raise ValueError("exports from srt/vtt/txt/json required")
    rows=[]; seen=set(); prev_end=None
    for c in cues or ():
        cid=str(c.get("id","")).strip(); text=str(c.get("text","")).strip()
        start=float(c.get("start",-1)); end=float(c.get("end",-1))
        if not cid or cid in seen or not text or start<0 or end<=start:
            raise ValueError("unique cue id, text and end>start>=0 required")
        seen.add(cid); dur=end-start; cps=len(text)/dur
        warnings=[]
        if cps>float(max_cps): warnings.append("too_fast")
        if dur<float(min_seconds): warnings.append("too_short")
        if dur>float(max_seconds): warnings.append("too_long")
        if prev_end is not None and start<prev_end: warnings.append("overlap")
        words=[]
        for w in c.get("words") or ():
            wt=str(w.get("word","")).strip()
            ws=float(w.get("start",-1)); we=float(w.get("end",-1))
            if not wt or ws<start or we>end or we<=ws:
                raise ValueError("word timings must fit inside their cue")
            words.append({"word":wt,"start":ws,"end":we})
        rows.append({"id":cid,"text":text,"start":start,"end":end,
                     "duration":dur,"cps":round(cps,2),"warnings":warnings,
                     "words":words})
        prev_end=max(prev_end or end,end)
    if not rows: raise ValueError("cues required")
    if [r["start"] for r in rows]!=sorted(r["start"] for r in rows):
        raise ValueError("cues must be in start order")
    warned=[r["id"] for r in rows if r["warnings"]]
    return {"ok":True,"cues":rows,"cue_count":len(rows),
            "warning_count":sum(len(r["warnings"]) for r in rows),
            "warned_cues":warned,"exports":exp,
            "word_timings_in_json":"json" in exp,
            "local_only":True,"paid_routes":False}


def local_transcribe_model_plan(models, ram_gb, downloaded=()):
    """Plan hardware-aware choice of a local transcription model.

    Modelled on a self-hosted transcriber that checks the machine and
    marks each model recommended / runs well / may be slow / not
    recommended, downloads a model only on first use and then works
    offline, with no telemetry and no transcript text in logs.
    """
    ram=float(ram_gb)
    if ram<=0: raise ValueError("ram_gb >0 required")
    have={str(x) for x in (downloaded or ())}
    rows=[]; seen=set()
    for m in models or ():
        name=str(m.get("name","")).strip()
        need=float(m.get("ram_gb",0)); quality=float(m.get("quality",0))
        if not name or name in seen or need<=0 or quality<=0:
            raise ValueError("unique model name, ram_gb/quality >0 required")
        seen.add(name); ratio=need/ram
        if ratio<=0.5: mark="recommended"
        elif ratio<=0.8: mark="runs_well"
        elif ratio<=1.0: mark="may_be_slow"
        else: mark="not_recommended"
        rows.append({"name":name,"ram_gb":need,"quality":quality,
                     "mark":mark,"downloaded":name in have,
                     "download_on_first_use":name not in have})
    if not rows: raise ValueError("models required")
    usable=[r for r in rows if r["mark"]!="not_recommended"]
    if not usable: raise ValueError("no model fits this machine")
    best=max(usable,key=lambda r:(r["quality"],-r["ram_gb"]))
    return {"ok":True,"models":rows,"model_count":len(rows),
            "chosen":best["name"],"chosen_mark":best["mark"],
            "offline_after_download":True,"telemetry":False,
            "transcript_in_logs":False,
            "local_only":True,"paid_routes":False}


def repeated_take_cut_plan(words, min_phrase_words=3, max_silence=0.8,
                           pad_seconds=0.05):
    """Plan cutting repeated takes and long pauses from a transcript.

    Modelled on a local agent-driven editor: a word-level transcript
    is scanned for a phrase said twice, the earlier take is cut and
    the later kept, pauses longer than the limit are trimmed to a
    small pad, and any cut whose boundary sits too close to a kept
    word is flagged as possibly clipping it instead of silently
    applied.  Everything is local; no generative route is involved.
    """
    if int(min_phrase_words)<2 or float(max_silence)<=0 or float(pad_seconds)<0:
        raise ValueError("min_phrase_words>=2, max_silence>0, pad>=0 required")
    rows=[]; prev_end=None
    for w in words or ():
        text=str(w.get("word","")).strip()
        start=float(w.get("start",-1)); end=float(w.get("end",-1))
        if not text or start<0 or end<=start:
            raise ValueError("word text and end>start>=0 required")
        if prev_end is not None and start<prev_end:
            raise ValueError("words must not overlap")
        norm="".join(ch for ch in text.lower() if ch.isalnum())
        if not norm: raise ValueError("word needs letters or digits")
        rows.append({"word":text,"norm":norm,"start":start,"end":end})
        prev_end=end
    if len(rows)<2: raise ValueError("at least two words required")
    cut_idx=set(); cuts=[]
    n=len(rows); i=0
    while i<n:
        best=None
        for j in range(i+int(min_phrase_words),n):
            k=0
            while (i+k<j and j+k<n
                   and rows[i+k]["norm"]==rows[j+k]["norm"]):
                k+=1
            if k>=int(min_phrase_words) and (best is None or k>best[0]):
                best=(k,j)
        if best:
            k,j=best
            for t in range(i,i+k): cut_idx.add(t)
            cuts.append({"kind":"repeated_take",
                         "start":rows[i]["start"],"end":rows[i+k-1]["end"],
                         "kept_start":rows[j]["start"],
                         "phrase":" ".join(r["word"] for r in rows[i:i+k])})
            i=j+k
        else:
            i+=1
    for a,b in zip(rows,rows[1:]):
        gap=b["start"]-a["end"]
        if gap>float(max_silence):
            cuts.append({"kind":"silence",
                         "start":a["end"]+float(pad_seconds),
                         "end":b["start"]-float(pad_seconds)})
    cuts.sort(key=lambda c:c["start"])
    kept=[r for idx,r in enumerate(rows) if idx not in cut_idx]
    for c in cuts:
        c["may_clip_word"]=any(
            abs(c["start"]-r["end"])<0.08 or abs(c["end"]-r["start"])<0.08
            for r in kept)
    return {"ok":True,"cuts":cuts,"cut_count":len(cuts),
            "kept_words":[r["word"] for r in kept],
            "removed_seconds":round(sum(c["end"]-c["start"] for c in cuts),3),
            "flagged_cuts":[c for c in cuts if c["may_clip_word"]],
            "undoable_steps":len(cuts),
            "local_only":True,"paid_routes":False,
            "generative_routes":False}


def nle_handoff_plan(clips, export_format="fcpxml", captions=()):
    """Plan handing a finished timeline to a pro editor as a project.

    Modelled on a local editor that writes an FCPXML 1.10 project for
    Final Cut / DaVinci Resolve or a Final Cut Pro 7 XML (xmeml)
    project for Premiere with captions as an .srt sidecar: clips tile
    the timeline contiguously from zero, media stays as local file
    references, and nothing is uploaded anywhere.
    """
    fmt=str(export_format).lower()
    if fmt not in ("fcpxml","xmeml"):
        raise ValueError("export_format fcpxml or xmeml required")
    rows=[]; seen=set(); at=0.0
    for c in clips or ():
        cid=str(c.get("id","")).strip()
        source=str(c.get("source","")).strip()
        start=float(c.get("source_start",-1)); end=float(c.get("source_end",-1))
        if not cid or cid in seen or not source:
            raise ValueError("unique clip id and source required")
        if source.startswith(("http://","https://")):
            raise ValueError("handoff media must be local files")
        if start<0 or end<=start:
            raise ValueError("source_end>source_start>=0 required")
        seen.add(cid); dur=end-start
        rows.append({"id":cid,"source":source,"source_start":start,
                     "source_end":end,"timeline_start":at,
                     "timeline_end":at+dur,"duration":dur})
        at+=dur
    if not rows: raise ValueError("clips required")
    caps=[]
    for c in captions or ():
        text=str(c.get("text","")).strip()
        start=float(c.get("start",-1)); end=float(c.get("end",-1))
        if not text or start<0 or end<=start or end>at:
            raise ValueError("caption text inside the timeline required")
        caps.append({"text":text,"start":start,"end":end})
    return {"ok":True,"format":fmt,
            "version":"1.10" if fmt=="fcpxml" else "5",
            "project_file":"timeline.fcpxml" if fmt=="fcpxml" else "timeline.xml",
            "opens_in":(["Final Cut Pro","DaVinci Resolve"]
                        if fmt=="fcpxml" else ["Premiere Pro"]),
            "clips":rows,"clip_count":len(rows),
            "total_seconds":at,"captions":caps,
            "caption_sidecar":("captions.srt"
                               if fmt=="xmeml" and caps else None),
            "captions_embedded":bool(caps) and fmt=="fcpxml",
            "local_only":True,"paid_routes":False}


def highlight_score_plan(moments, max_clips=3, min_seconds=15,
                         max_seconds=90):
    """Plan picking shorts by hook/flow/value scores, not keywords.

    Modelled on a self-hosted long-to-shorts editor: a local word-level
    transcript is scored per candidate moment on hook, flow and value
    (each 0..10), the weighted total ranks candidates, and the best
    non-overlapping moments inside the duration window become clips
    reframed around the speaker with word-synced captions.  Scoring
    inputs are supplied by the caller; nothing leaves the machine.
    """
    if int(max_clips)<1 or float(min_seconds)<=0 or float(max_seconds)<float(min_seconds):
        raise ValueError("max_clips>=1 and 0<min<=max seconds required")
    rows=[]; seen=set()
    for m in moments or ():
        mid=str(m.get("id","")).strip()
        start=float(m.get("start",-1)); end=float(m.get("end",-1))
        if not mid or mid in seen or start<0 or end<=start:
            raise ValueError("unique moment id and end>start>=0 required")
        scores={}
        for key in ("hook","flow","value"):
            val=float(m.get(key,-1))
            if not 0<=val<=10:
                raise ValueError("hook/flow/value scores 0..10 required")
            scores[key]=val
        seen.add(mid)
        total=round(0.45*scores["hook"]+0.25*scores["flow"]
                    +0.30*scores["value"],3)
        rows.append({"id":mid,"start":start,"end":end,
                     "duration":round(end-start,3),**scores,
                     "score":total,
                     "speaker_x":float(m.get("speaker_x",0.5))})
        if not 0<=rows[-1]["speaker_x"]<=1:
            raise ValueError("speaker_x 0..1 required")
    if not rows: raise ValueError("moments required")
    ranked=sorted(rows,key=lambda r:(-r["score"],r["start"],r["id"]))
    picked=[]; skipped=[]
    for r in ranked:
        if not float(min_seconds)<=r["duration"]<=float(max_seconds):
            skipped.append({"id":r["id"],"reason":"duration"}); continue
        if any(r["start"]<p["end"] and p["start"]<r["end"] for p in picked):
            skipped.append({"id":r["id"],"reason":"overlap"}); continue
        if len(picked)>=int(max_clips):
            skipped.append({"id":r["id"],"reason":"over_limit"}); continue
        picked.append({**r,"aspect":"9:16","captions":"word_synced",
                       "reframe_center_x":r["speaker_x"]})
    if not picked: raise ValueError("no moment fits the clip window")
    picked.sort(key=lambda r:r["start"])
    return {"ok":True,"clips":picked,"clip_count":len(picked),
            "skipped":skipped,
            "weights":{"hook":0.45,"flow":0.25,"value":0.30},
            "transcription":"local","render":"local",
            "local_only":True,"paid_routes":False}


def conversational_edit_plan(clip_id, steps, style_preset=None,
                             duration_seconds=None):
    """Plan one chat instruction as a multi-step edit undone as a unit.

    Modelled on an edit-by-chatting editor: plain-language requests
    become typed tool steps (trim, filler removal, zoom, captions,
    style, music, b-roll, overlay) replayed from cached intermediates,
    a named style preset applies captions/pace/zoom/music/SFX
    together, and one undo reverts the whole plan, not one step.
    Assets must be local files; CC-BY assets keep their credit.
    """
    cid=str(clip_id).strip()
    if not cid: raise ValueError("clip_id required")
    allowed={"trim","filler_removal","zoom","captions","style",
             "music","broll","overlay","sfx","fade"}
    rows=[]; credits=[]
    for s in steps or ():
        tool=str(s.get("tool","")).strip().lower()
        if tool not in allowed:
            raise ValueError("unknown edit tool: "+tool)
        at=s.get("at_seconds")
        if at is not None:
            at=float(at)
            if at<0 or (duration_seconds is not None
                        and at>float(duration_seconds)):
                raise ValueError("step time inside the clip required")
        asset=str(s.get("asset","")).strip()
        if tool in ("music","broll","sfx") and not asset:
            raise ValueError(tool+" step needs a local asset")
        if asset.startswith(("http://","https://")):
            raise ValueError("edit assets must be local files")
        licence=str(s.get("licence","")).strip()
        credit=str(s.get("credit","")).strip()
        if licence.upper().startswith("CC-BY") and not credit:
            raise ValueError("CC-BY asset needs a credit")
        if credit: credits.append(credit)
        rows.append({"tool":tool,"at_seconds":at,
                     "asset":asset or None,
                     "params":dict(s.get("params") or {})})
    if not rows: raise ValueError("edit steps required")
    preset=None
    if style_preset is not None:
        name=str(style_preset.get("name","")).strip()
        parts=[k for k in ("captions","pace","zoom","music","sfx")
               if style_preset.get(k)]
        if not name or not parts:
            raise ValueError("style preset name and parts required")
        preset={"name":name,"applied_together":parts}
    return {"ok":True,"clip_id":cid,"steps":rows,
            "step_count":len(rows),"style_preset":preset,
            "undo":"whole_plan","undo_steps":1,
            "replay_from":"cached_intermediates",
            "credits":sorted(set(credits)),
            "local_only":True,"paid_routes":False,
            "network_routes":False}


def acoustic_filler_cut_plan(detections, min_confidence=0.7,
                             pad_seconds=0.05, keep_intentional=True):
    """Plan cuts for acoustic fillers (uh/um) found by a local model.

    Modelled on a local editor whose filler detector hears fillers
    acoustically, not from the transcript: only detections at or above
    the confidence floor are cut, each cut keeps a small pad so the
    neighbouring words are not clipped, intentional pauses (declared
    beats) are kept, and overlapping detections merge into one cut.
    Everything stays local; no cloud transcription is involved.
    """
    floor=float(min_confidence); pad=float(pad_seconds)
    if not 0<floor<=1: raise ValueError("min_confidence in (0,1] required")
    if pad<0 or pad>0.5: raise ValueError("pad_seconds in [0,0.5] required")
    cuts=[]; kept=[]
    for d in detections or ():
        start=float(d["start"]); end=float(d["end"])
        conf=float(d.get("confidence",0))
        if start<0 or end<=start:
            raise ValueError("filler span start<end required")
        if not 0<=conf<=1: raise ValueError("confidence in [0,1] required")
        if conf<floor:
            kept.append({"start":start,"end":end,"reason":"low_confidence"})
        elif keep_intentional and d.get("intentional"):
            kept.append({"start":start,"end":end,"reason":"intentional"})
        else:
            cuts.append([max(0.0,start-pad),end+pad])
    if not cuts and not kept: raise ValueError("filler detections required")
    cuts.sort(); merged=[]
    for s,e in cuts:
        if merged and s<=merged[-1][1]:
            merged[-1][1]=max(merged[-1][1],e)
        else: merged.append([s,e])
    rows=[{"start":round(s,3),"end":round(e,3),
           "seconds":round(e-s,3)} for s,e in merged]
    return {"ok":True,"cuts":rows,"cut_count":len(rows),
            "removed_seconds":round(sum(r["seconds"] for r in rows),3),
            "kept":kept,"min_confidence":floor,"pad_seconds":pad,
            "detection":"local_acoustic","local_only":True,
            "paid_routes":False,"network_routes":False}


def camera_color_match_plan(cameras, reference_id=None,
                            max_gain=1.25, style_look=None):
    """Plan matching every camera's contrast/colour to one reference.

    Modelled on a local editor's colour skill: balance contrast across
    cameras (or apply one style look to all). Each camera declares its
    measured mean luma and RGB means; the plan computes bounded gain
    and per-channel gains toward the reference camera, names cameras
    whose correction would exceed the bound instead of silently
    clipping, and applies the same named look afterwards.
    """
    rows_in=list(cameras or ())
    if len(rows_in)<2: raise ValueError("at least two cameras required")
    bound=float(max_gain)
    if bound<1 or bound>2: raise ValueError("max_gain in [1,2] required")
    seen=set(); cams=[]
    for c in rows_in:
        cid=str(c.get("id","")).strip()
        if not cid or cid in seen: raise ValueError("unique camera id required")
        seen.add(cid)
        luma=float(c["mean_luma"]); rgb=[float(v) for v in c["mean_rgb"]]
        if not 0<luma<=1 or len(rgb)!=3 or any(not 0<v<=1 for v in rgb):
            raise ValueError("mean_luma/mean_rgb in (0,1] required")
        cams.append({"id":cid,"mean_luma":luma,"mean_rgb":rgb})
    ref=None
    if reference_id is not None:
        ref=next((c for c in cams if c["id"]==str(reference_id)),None)
        if ref is None: raise ValueError("unknown reference camera")
    else:
        ref=sorted(cams,key=lambda c:c["mean_luma"])[len(cams)//2]
    rows=[]; flagged=[]
    for c in cams:
        gain=ref["mean_luma"]/c["mean_luma"]
        chan=[ref["mean_rgb"][i]/c["mean_rgb"][i] for i in range(3)]
        over=(gain>bound or gain<1/bound
              or any(g>bound or g<1/bound for g in chan))
        if over: flagged.append(c["id"])
        rows.append({"id":c["id"],"is_reference":c["id"]==ref["id"],
            "gain":round(min(max(gain,1/bound),bound),4),
            "channel_gains":[round(min(max(g,1/bound),bound),4)
                             for g in chan],
            "within_bound":not over})
    look=str(style_look).strip() if style_look else None
    if style_look is not None and not look:
        raise ValueError("style_look name required")
    return {"ok":True,"reference":ref["id"],"cameras":rows,
            "flagged":flagged,"max_gain":bound,"style_look":look,
            "look_applied_after_match":bool(look),
            "local_only":True,"paid_routes":False}


def style_rules_plan(defaults, preset=None, user_rules=None):
    """Resolve a creator's learned style rules over preset and defaults.

    Modelled on a local editor that learns its owner's style from a
    plain rules file: defaults sit at the bottom, a named preset
    overrides them, and the owner's own rules win over both. Every
    resolved key names its source, every override is listed instead of
    happening silently, and only scalar values are admitted so the
    rules file stays reviewable as text. No account or API key.
    """
    layers=[("default",defaults or {}),("preset",preset or {}),
            ("user",user_rules or {})]
    if not layers[0][1]: raise ValueError("defaults required")
    resolved={}; sources={}; overridden=[]
    for name,layer in layers:
        if not isinstance(layer,dict):
            raise ValueError("style layers must be mappings")
        for key,value in layer.items():
            k=str(key).strip()
            if not k or not all(c.isalnum() or c=="_" for c in k):
                raise ValueError("style rule key must be a plain name")
            if not isinstance(value,(str,int,float,bool)):
                raise ValueError("style rule values must be scalar")
            if isinstance(value,str) and not value.strip():
                raise ValueError("style rule text must not be empty")
            if k in resolved and resolved[k]!=value:
                overridden.append({"key":k,"from":sources[k],"to":name,
                                   "old":resolved[k],"new":value})
            resolved[k]=value; sources[k]=name
    return {"ok":True,"resolved":resolved,"sources":sources,
            "overridden":overridden,
            "user_keys":sorted(k for k,s in sources.items() if s=="user"),
            "precedence":["default","preset","user"],
            "local_only":True,"paid_routes":False,"network_routes":False}


def inbox_drop_plan(files, existing_outputs=()):
    """Plan editing whatever raw clips were dropped into a local inbox.

    Modelled on a drop-folder editor: say "edit this" and each local
    video in the inbox becomes one queued job (local transcribe,
    caption, render), audio and images are named as supporting media,
    unsupported files are skipped by name rather than failing the
    batch, remote paths are rejected, and output names never collide
    with an existing file or another job in the same batch.
    """
    rows=list(files or ())
    if not rows: raise ValueError("inbox files required")
    kinds={".mp4":"video",".mov":"video",".mkv":"video",".webm":"video",
           ".mp3":"audio",".wav":"audio",".m4a":"audio",
           ".png":"image",".jpg":"image",".jpeg":"image"}
    taken={str(x) for x in existing_outputs or ()}
    seen=set(); jobs=[]; supporting=[]; skipped=[]
    for raw in rows:
        name=str(raw).strip()
        if not name or "://" in name or name.startswith("/"):
            raise ValueError("inbox files must be local relative names")
        if name in seen: raise ValueError("duplicate inbox file")
        seen.add(name)
        stem,dot,ext=name.rpartition(".")
        kind=kinds.get("."+ext.lower()) if dot else None
        if kind is None:
            skipped.append({"file":name,"reason":"unsupported"})
        elif kind!="video":
            supporting.append({"file":name,"kind":kind})
        else:
            out=stem+"-edited.mp4"; n=2
            while out in taken:
                out=f"{stem}-edited-{n}.mp4"; n+=1
            taken.add(out)
            jobs.append({"file":name,"output":out,
                         "steps":["transcribe_local","caption",
                                  "render_local"]})
    if not jobs: raise ValueError("inbox needs at least one video")
    return {"ok":True,"jobs":jobs,"job_count":len(jobs),
            "supporting":supporting,"skipped":skipped,
            "overwrite":False,"local_only":True,
            "paid_routes":False,"network_routes":False}


def best_take_selection_plan(sentences):
    """Pick the best take of each scripted sentence, in script order.

    Modelled on a talking-head editor: raw footage holds many retakes
    of the same lines; each sentence keeps exactly one take, scored by
    completeness first then fluency (fewer fillers/pauses), every
    discarded take is named with its reason, and the kept takes tile
    the finished reel with no gaps. Local only; no paid route.
    """
    rows=list(sentences or ())
    if not rows: raise ValueError("sentences required")
    seen=set(); kept=[]; discarded=[]; cursor=0.0
    for row in rows:
        if not isinstance(row,dict): raise ValueError("sentence must be a mapping")
        sid=str(row.get("id","")).strip()
        takes=list(row.get("takes") or ())
        if not sid or sid in seen: raise ValueError("sentence ids must be unique")
        if not takes: raise ValueError("each sentence needs a take")
        seen.add(sid); scored=[]
        for t in takes:
            if not isinstance(t,dict): raise ValueError("take must be a mapping")
            tid=str(t.get("id","")).strip()
            start=float(t.get("start",-1)); end=float(t.get("end",-1))
            complete=float(t.get("completeness",-1))
            fillers=int(t.get("fillers",-1)); pauses=int(t.get("pauses",-1))
            if not tid or end<=start or start<0:
                raise ValueError("take needs id and a positive span")
            if not 0<=complete<=1 or fillers<0 or pauses<0:
                raise ValueError("take scores out of range")
            scored.append((complete,-fillers,-pauses,tid,start,end))
        scored.sort(reverse=True); best=scored[0]
        dur=round(best[5]-best[4],3)
        kept.append({"sentence":sid,"take":best[3],"source_start":best[4],
                     "source_end":best[5],"output_start":round(cursor,3),
                     "output_end":round(cursor+dur,3)})
        cursor+=dur
        for other in scored[1:]:
            discarded.append({"sentence":sid,"take":other[3],
                              "reason":"lower_score"})
    return {"ok":True,"kept":kept,"discarded":discarded,
            "sentence_count":len(kept),
            "total_seconds":round(cursor,3),
            "local_only":True,"paid_routes":False,"network_routes":False}


def face_safe_caption_plan(segments, canvas_width=1080, canvas_height=1920,
                           caption_height=140, safe_margin=64):
    """Place word-timed captions so they never cover the face.

    Modelled on face-tracked caption placement: each segment carries
    the tracked face box; the caption band goes below the face when
    it fits inside the platform safe area, otherwise above it, and a
    segment where neither fits is named blocked instead of silently
    covering the face.
    """
    rows=list(segments or ())
    if not rows: raise ValueError("segments required")
    if canvas_width<=0 or canvas_height<=0 or caption_height<=0:
        raise ValueError("canvas and caption sizes must be positive")
    if safe_margin<0 or 2*safe_margin>=canvas_height:
        raise ValueError("safe margin out of range")
    seen=set(); placed=[]; blocked=[]
    for row in rows:
        if not isinstance(row,dict): raise ValueError("segment must be a mapping")
        sid=str(row.get("id","")).strip()
        face=row.get("face") or {}
        fx=float(face.get("x",-1)); fy=float(face.get("y",-1))
        fw=float(face.get("w",0)); fh=float(face.get("h",0))
        if not sid or sid in seen: raise ValueError("segment ids must be unique")
        seen.add(sid)
        if fx<0 or fy<0 or fw<=0 or fh<=0 or fx+fw>canvas_width or fy+fh>canvas_height:
            raise ValueError("face box must sit inside the canvas")
        below=fy+fh+24; above=fy-24-caption_height
        if below+caption_height<=canvas_height-safe_margin:
            y,side=below,"below_face"
        elif above>=safe_margin:
            y,side=above,"above_face"
        else:
            blocked.append(sid); continue
        placed.append({"segment":sid,"side":side,"x":safe_margin,
                       "y":round(y,1),"width":canvas_width-2*safe_margin,
                       "height":caption_height,"covers_face":False})
    return {"ok":not blocked,"placed":placed,"blocked":blocked,
            "safe_margin":safe_margin,"local_only":True,
            "paid_routes":False,"network_routes":False}


def boundary_snap_plan(cuts, words, max_shift=0.6):
    """Snap clip boundaries to word edges so no cut lands mid-word.

    Modelled on audio-aware boundary snapping: each requested cut is
    moved to the nearest word start/end within max_shift seconds; a
    cut with no word edge in range is named unsnapped instead of
    silently slicing a spoken word in half.
    """
    rows=list(cuts or ()); ws=list(words or ())
    if not rows or not ws: raise ValueError("cuts and words required")
    if max_shift<=0: raise ValueError("max_shift must be positive")
    edges=[]
    for w in ws:
        if not isinstance(w,dict): raise ValueError("word must be a mapping")
        s=float(w.get("start",-1)); e=float(w.get("end",-1))
        if s<0 or e<=s: raise ValueError("word needs a positive span")
        edges += [s,e]
    edges=sorted(set(edges)); snapped=[]; unsnapped=[]
    for c in rows:
        t=float(c)
        if t<0: raise ValueError("cut times must be non-negative")
        near=min(edges,key=lambda x:(abs(x-t),x))
        if abs(near-t)<=max_shift:
            snapped.append({"requested":round(t,3),"snapped":round(near,3),
                            "shift":round(near-t,3),"mid_word":False})
        else:
            unsnapped.append(round(t,3))
    return {"ok":not unsnapped,"snapped":snapped,"unsnapped":unsnapped,
            "max_shift":max_shift,"local_only":True,
            "paid_routes":False,"network_routes":False}


def cursor_track_reframe_plan(points, source_width=1920, source_height=1080,
                              target_aspect=9/16, smoothing=0.35):
    """Reframe a screen recording to vertical by following the cursor.

    Modelled on cursor-tracked reframing: a crop window of the target
    aspect is centred on an exponentially smoothed cursor path and
    clamped inside the source frame, so the pointer stays visible
    without jittery jumps.
    """
    rows=list(points or ())
    if not rows: raise ValueError("cursor points required")
    if source_width<=0 or source_height<=0: raise ValueError("source size must be positive")
    if target_aspect<=0: raise ValueError("target aspect must be positive")
    if not 0<smoothing<=1: raise ValueError("smoothing must be in (0,1]")
    crop_h=float(source_height); crop_w=crop_h*target_aspect
    if crop_w>source_width:
        crop_w=float(source_width); crop_h=crop_w/target_aspect
    frames=[]; cx=cy=None; last_t=None
    for p in rows:
        if not isinstance(p,dict): raise ValueError("point must be a mapping")
        t=float(p.get("t",-1)); x=float(p.get("x",-1)); y=float(p.get("y",-1))
        if t<0 or not 0<=x<=source_width or not 0<=y<=source_height:
            raise ValueError("cursor point outside source frame")
        if last_t is not None and t<=last_t:
            raise ValueError("cursor times must increase")
        last_t=t
        cx=x if cx is None else cx+smoothing*(x-cx)
        cy=y if cy is None else cy+smoothing*(y-cy)
        left=min(max(cx-crop_w/2,0.0),source_width-crop_w)
        top=min(max(cy-crop_h/2,0.0),source_height-crop_h)
        # keep the actual cursor visible even after a fast jump
        left=min(max(left,x-crop_w+1),x) if crop_w<source_width else left
        left=min(max(left,0.0),source_width-crop_w)
        top=min(max(top,y-crop_h+1),y) if crop_h<source_height else top
        top=min(max(top,0.0),source_height-crop_h)
        frames.append({"t":round(t,3),"x":round(left,1),"y":round(top,1),
                       "width":round(crop_w,1),"height":round(crop_h,1),
                       "cursor_visible":left<=x<=left+crop_w and top<=y<=top+crop_h})
    return {"ok":all(f["cursor_visible"] for f in frames),"frames":frames,
            "frame_count":len(frames),"local_only":True,
            "paid_routes":False,"network_routes":False}


def visual_recipe_registry_plan(recipes, scenes):
    """Register versioned, media-named visual recipes for scenes.

    Modelled on a whiteboard engine's versioned recipe catalogue: each
    recipe has a stable name, an integer version and a media kind, and
    every scene must pin an exact registered name+version so a render
    never silently drifts to a newer look.
    """
    rows=list(recipes or ()); sc=list(scenes or ())
    if not rows or not sc: raise ValueError("recipes and scenes required")
    reg={}
    for r in rows:
        if not isinstance(r,dict): raise ValueError("recipe must be a mapping")
        name=str(r.get("name","")).strip(); media=str(r.get("media","")).strip()
        ver=r.get("version")
        if not name or not media: raise ValueError("recipe needs name and media")
        if not isinstance(ver,int) or isinstance(ver,bool) or ver<1:
            raise ValueError("recipe version must be a positive integer")
        if (name,ver) in reg: raise ValueError("duplicate recipe name+version")
        reg[(name,ver)]=media
    seen=set(); pinned=[]; unknown=[]
    for s in sc:
        if not isinstance(s,dict): raise ValueError("scene must be a mapping")
        sid=str(s.get("id","")).strip()
        name=str(s.get("recipe","")).strip(); ver=s.get("version")
        if not sid or sid in seen: raise ValueError("scene ids must be unique")
        seen.add(sid)
        if (name,ver) not in reg:
            unknown.append(sid); continue
        pinned.append({"scene":sid,"recipe":name,"version":ver,
                       "media":reg[(name,ver)]})
    return {"ok":not unknown,"pinned":pinned,"unknown":unknown,
            "recipe_count":len(reg),"local_only":True,
            "paid_routes":False,"network_routes":False}


def scene_asset_pair_plan(scenes):
    """Keep one registered colour+line-art asset pair per scene.

    Modelled on storyboard/line-art pairing: the line art must be
    derived locally from that scene's exact colour file (matching
    source id), never generated separately, so what is drawn on the
    board is provably the same picture as the approved storyboard.
    """
    rows=list(scenes or ())
    if not rows: raise ValueError("scenes required")
    seen=set(); pairs=[]; mismatched=[]
    for s in rows:
        if not isinstance(s,dict): raise ValueError("scene must be a mapping")
        sid=str(s.get("id","")).strip()
        colour=str(s.get("colour","")).strip()
        line=str(s.get("line_art","")).strip()
        derived=str(s.get("line_derived_from","")).strip()
        method=str(s.get("line_method","")).strip()
        if not sid or sid in seen: raise ValueError("scene ids must be unique")
        seen.add(sid)
        if not colour or not line:
            raise ValueError("scene needs colour and line_art assets")
        if method not in ("local_extract","hand_drawn"):
            raise ValueError("line art must be local_extract or hand_drawn")
        if derived!=colour:
            mismatched.append(sid); continue
        pairs.append({"scene":sid,"colour":colour,"line_art":line,
                      "line_method":method,"registered_pair":True})
    return {"ok":not mismatched,"pairs":pairs,"mismatched":mismatched,
            "pair_count":len(pairs),"local_only":True,
            "paid_routes":False,"network_routes":False}


def ink_component_order_plan(components, duration=8.0):
    """Order ink components the way a hand would draw them.

    Modelled on whiteboard-image animation: containers before their
    contents, shapes before their labels, text in reading order and
    small dots attached after the glyph they belong to.  Each time
    slot scales with the square root of area so one big fill cannot
    hog the whole timeline; slots tile the duration exactly.
    """
    import math
    rows=list(components or ())
    if not rows: raise ValueError("components required")
    if not isinstance(duration,(int,float)) or isinstance(duration,bool) or duration<=0:
        raise ValueError("duration must be positive")
    kinds={"container":0,"shape":1,"fill":2,"text":3,"dot":4}
    by_id={}
    for r in rows:
        if not isinstance(r,dict): raise ValueError("component must be a mapping")
        cid=str(r.get("id","")).strip(); kind=str(r.get("kind","")).strip()
        area=r.get("area")
        if not cid or cid in by_id: raise ValueError("component ids must be unique")
        if kind not in kinds: raise ValueError("unknown component kind")
        if not isinstance(area,(int,float)) or isinstance(area,bool) or area<=0:
            raise ValueError("area must be positive")
        by_id[cid]=r
    for r in rows:
        for key in ("parent","label_for","glyph"):
            ref=r.get(key)
            if ref is not None and str(ref).strip() not in by_id:
                raise ValueError("component reference must exist")
        if r.get("kind")=="dot" and not r.get("glyph"):
            raise ValueError("dot needs its glyph")
    def depth(cid,seen=()):
        if cid in seen: raise ValueError("parent cycle")
        parent=by_id[cid].get("parent")
        if not parent: return 0
        return 1+depth(str(parent).strip(),seen+(cid,))
    def key(r):
        reading=r.get("reading_order",0)
        if not isinstance(reading,(int,float)) or isinstance(reading,bool):
            raise ValueError("reading_order must be numeric")
        return (depth(str(r["id"]).strip()),kinds[r["kind"]],
                reading if r["kind"]=="text" else 0,
                str(r["id"]).strip())
    ordered=sorted(rows,key=key)
    weights=[math.sqrt(float(r["area"])) for r in ordered]
    total=sum(weights); t=0.0; slots=[]
    for r,w in zip(ordered,weights):
        span=float(duration)*w/total
        slots.append({"id":str(r["id"]).strip(),"kind":r["kind"],
                      "start":round(t,6),"end":round(t+span,6),
                      "weight":round(w,6)})
        t+=span
    slots[-1]["end"]=round(float(duration),6)
    return {"ok":True,"order":[s["id"] for s in slots],"slots":slots,
            "duration":float(duration),"local_only":True,
            "paid_routes":False,"network_routes":False}


def stroke_reveal_time_plan(strokes, total_frames=240, brush_threshold=10000):
    """Assign every stroke a reveal window and reveal mode.

    Modelled on skeleton-following whiteboard reveal: an open stroke
    starts at a real endpoint (a V starts at a tip, not the apex), a
    closed outline gets one travelling front, text is written word
    by word, and a fill follows its region outline with an angled
    sweep when small or bristled brush strokes when large.  Windows
    tile the frame budget in order, weighted by sqrt(pixels).
    """
    import math
    rows=list(strokes or ())
    if not rows: raise ValueError("strokes required")
    if not isinstance(total_frames,int) or isinstance(total_frames,bool) or total_frames<len(rows):
        raise ValueError("total_frames must cover every stroke")
    if not isinstance(brush_threshold,(int,float)) or brush_threshold<=0:
        raise ValueError("brush_threshold must be positive")
    seen=set(); outlined=set(); prepared=[]
    for r in rows:
        if not isinstance(r,dict): raise ValueError("stroke must be a mapping")
        sid=str(r.get("id","")).strip(); kind=str(r.get("kind","")).strip()
        region=str(r.get("region","")).strip(); pixels=r.get("pixels")
        if not sid or sid in seen: raise ValueError("stroke ids must be unique")
        seen.add(sid)
        if kind not in ("outline","fill","text"):
            raise ValueError("unknown stroke kind")
        if not region: raise ValueError("stroke needs a region")
        if not isinstance(pixels,(int,float)) or isinstance(pixels,bool) or pixels<=0:
            raise ValueError("pixels must be positive")
        closed=bool(r.get("closed",False)); endpoints=r.get("endpoints",0)
        if not isinstance(endpoints,int) or isinstance(endpoints,bool) or endpoints<0:
            raise ValueError("endpoints must be a non-negative integer")
        if kind=="outline" and closed:
            if endpoints!=0: raise ValueError("closed outline has no endpoints")
            mode="travelling_front"
        elif kind=="outline":
            if endpoints<1: raise ValueError("open outline needs an endpoint")
            mode="endpoint_skeleton"
        elif kind=="text":
            mode="word_write"
        else:
            if region not in outlined:
                raise ValueError("fill needs its region outline first")
            mode="bristled_brush" if pixels>=brush_threshold else "angled_sweep"
        if kind=="outline": outlined.add(region)
        prepared.append((sid,kind,region,mode,math.sqrt(float(pixels))))
    total=sum(p[4] for p in prepared); frame=0; windows=[]
    for i,(sid,kind,region,mode,w) in enumerate(prepared):
        if i==len(prepared)-1:
            end=total_frames
        else:
            end=max(frame+1,round(total_frames*sum(p[4] for p in prepared[:i+1])/total))
            end=min(end,total_frames-(len(prepared)-i-1))
        windows.append({"id":sid,"kind":kind,"region":region,"mode":mode,
                        "start_frame":frame,"end_frame":end,
                        "fronts":1 if mode=="travelling_front" else None})
        frame=end
    return {"ok":True,"windows":windows,"total_frames":total_frames,
            "local_only":True,"paid_routes":False,"network_routes":False}


def render_whiteboard_drawon(image_path, out_mp4, duration=8.0, fps=24,
                             hold_seconds=1.0, ink_threshold=180,
                             overwrite=False):
    """Render a finished ink-on-light image as a draw-on MP4, locally.

    Executable counterpart of :func:`ink_component_order_plan`: the ink
    pixels of *image_path* are split into 8-connected components, the
    components are ordered top-to-bottom/left-to-right in row bands and
    timed by that plan (slots scale with sqrt(area)), and inside each
    component pixels appear in breadth-first order from its
    topmost-leftmost ink pixel, so a stroke grows from one end instead
    of fading in.  Frames stream to a local ffmpeg (libx264, yuv420p);
    the finished image is then held for *hold_seconds*.  No network, no
    model, no paid route — Pillow + NumPy + ffmpeg only.

    Returns a JSON-serialisable report (components, slots, frame count,
    output path and SHA-256) so callers can keep it beside the MP4.
    Refuses to overwrite *out_mp4* unless ``overwrite=True``; a blank
    (ink-free) image is rejected instead of rendering an empty video.
    """
    import hashlib
    import os
    import shutil
    import subprocess
    from collections import deque

    if not isinstance(duration, (int, float)) or isinstance(duration, bool) \
            or duration <= 0:
        raise ValueError("duration must be positive")
    if not isinstance(hold_seconds, (int, float)) \
            or isinstance(hold_seconds, bool) or hold_seconds < 0:
        raise ValueError("hold_seconds must be non-negative")
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if not isinstance(ink_threshold, (int, float)) \
            or isinstance(ink_threshold, bool) \
            or not 0 < ink_threshold < 255:
        raise ValueError("ink_threshold must be between 0 and 255")
    if not os.path.isfile(image_path):
        raise ValueError("image_path must be an existing file")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    import numpy as np
    from PIL import Image

    with Image.open(image_path) as img:
        rgb = np.asarray(img.convert("RGB")).copy()
    height, width = rgb.shape[:2]
    if width < 2 or height < 2:
        raise ValueError("image too small to render")
    # H.264 yuv420p needs even dimensions: pad right/bottom with the
    # border colour instead of cropping the drawing.
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    background = np.median(border, axis=0).astype(np.uint8)
    pad_w, pad_h = width % 2, height % 2
    if pad_w or pad_h:
        padded = np.tile(background, (height + pad_h, width + pad_w, 1))
        padded[:height, :width] = rgb
        rgb = padded
        height, width = rgb.shape[:2]

    ink = rgb.min(axis=2) < ink_threshold
    if not ink.any():
        raise ValueError("image has no ink below ink_threshold")

    # 8-connected ink components, each in BFS reveal order.
    visited = np.zeros_like(ink)
    components = []
    neighbours = [(-1, -1), (-1, 0), (-1, 1), (0, -1),
                  (0, 1), (1, -1), (1, 0), (1, 1)]
    for sy, sx in np.argwhere(ink):
        if visited[sy, sx]:
            continue
        pixels = []
        queue = deque([(int(sy), int(sx))])
        visited[sy, sx] = True
        while queue:
            cy, cx = queue.popleft()
            pixels.append((cy, cx))
            for dy, dx in neighbours:
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < height and 0 <= nx < width \
                        and ink[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((ny, nx))
        ys = [p[0] for p in pixels]
        xs = [p[1] for p in pixels]
        # Re-walk the component from its topmost-leftmost pixel so the
        # reveal front travels along the stroke.
        pixel_set = set(pixels)
        start = min(pixels, key=lambda p: (p[0] + p[1], p[0]))
        ordered, seen = [], {start}
        queue = deque([start])
        while queue:
            cy, cx = queue.popleft()
            ordered.append((cy, cx))
            for dy, dx in neighbours:
                nxt = (cy + dy, cx + dx)
                if nxt in pixel_set and nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        components.append({
            "pixels": ordered,
            "area": len(ordered),
            "bbox": [min(xs), min(ys), max(xs), max(ys)],
        })

    band = max(16, height // 12)
    components.sort(key=lambda c: (c["bbox"][1] // band, c["bbox"][0],
                                   c["bbox"][1]))
    plan = ink_component_order_plan(
        [{"id": f"c{i}", "kind": "text", "area": c["area"],
          "reading_order": i} for i, c in enumerate(components)],
        duration=float(duration))

    draw_frames = max(1, round(float(duration) * fps))
    total_frames = draw_frames + round(float(hold_seconds) * fps)
    reveal = np.full((height, width), -1, dtype=np.int32)
    detail = []
    for comp, slot in zip(components, plan["slots"]):
        start_f = min(draw_frames - 1, round(slot["start"] * fps))
        end_f = max(start_f + 1, min(draw_frames, round(slot["end"] * fps)))
        span = end_f - start_f
        for rank, (py, px) in enumerate(comp["pixels"]):
            reveal[py, px] = start_f + min(
                span - 1, int(rank / comp["area"] * span))
        detail.append({"id": slot["id"], "area": comp["area"],
                       "bbox": comp["bbox"], "start": slot["start"],
                       "end": slot["end"]})

    ys, xs = np.nonzero(ink)
    order = np.argsort(reveal[ys, xs], kind="stable")
    ys, xs = ys[order], xs[order]
    frames_of = reveal[ys, xs]

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        canvas = np.tile(background, (height, width, 1))
        ptr = 0
        for frame in range(total_frames):
            while ptr < len(ys) and frames_of[ptr] <= frame:
                canvas[ys[ptr], xs[ptr]] = rgb[ys[ptr], xs[ptr]]
                ptr += 1
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4), "sha256": digest.hexdigest(),
            "width": width, "height": height, "fps": fps,
            "duration": float(duration), "hold_seconds": float(hold_seconds),
            "frames": total_frames, "ink_pixels": int(ink.sum()),
            "component_count": len(components), "components": detail,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Scene-JSON deterministic renderer (tmd-anim model, studied 2026-12-06)
#
# chenxiangning/tmd-anim (MIT, HEAD 1f05cb69): an agent-driven technical
# animation editor where agents write scene JSON and humans refine it in
# an editor; rendering is a deterministic (project, t) function, so the
# preview and the frame-by-frame export share one drawFrame path, and the
# project exports scene JSON, standalone HTML and MP4.  Kept here, in
# Pen-local Python: a scene-JSON project (scenes of rect/ellipse/line/
# text elements with start/end windows) rendered by one pure
# draw_scene_frame(project, t) used both for preview frames and for the
# exported MP4.  Excluded: the TypeScript/Vite/Tauri editor, WebCodecs
# MP4 encoding (browser-dependent), macOS system TTS, desktop packaging
# and signing.  No network, no model, no paid route — Pillow + NumPy +
# ffmpeg only.  Model only: no code, text or assets copied from tmd-anim.
# ---------------------------------------------------------------------------

_SCENE_JSON_KINDS = ("rect", "ellipse", "line", "text")
_SCENE_JSON_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _scene_json_colour(value):
    """Normalise a colour to an ``(r, g, b)`` tuple, or ``None``.

    Accepts a 3-item ``[r, g, b]`` list/tuple of ints 0-255 or a
    ``"#RRGGBB"`` string; anything else is not a colour.
    """
    if isinstance(value, str):
        text = value.strip()
        if len(text) == 7 and text.startswith("#"):
            try:
                return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))
            except ValueError:
                return None
        return None
    if isinstance(value, (list, tuple)) and len(value) == 3:
        if all(isinstance(c, int) and not isinstance(c, bool)
               and 0 <= c <= 255 for c in value):
            return tuple(value)
    return None


def _scene_json_number(value):
    """True for a JSON number (int/float, not bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_scene_json(project):
    """Validate a scene-JSON project; return a list of error strings.

    Empty list means the project renders.  Checks the canvas, the
    background colour, every scene window (``0 <= start < end``,
    unique ids, non-empty scene list) and every element (known kind,
    required numeric fields, element window inside its scene window,
    non-empty text, positive sizes/widths, valid colours).
    """
    errors = []
    if not isinstance(project, dict):
        return ["project must be an object"]
    width = project.get("width")
    height = project.get("height")
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 2 <= width <= 4096:
        errors.append("width must be an integer 2..4096")
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 2 <= height <= 4096:
        errors.append("height must be an integer 2..4096")
    if _scene_json_colour(project.get("background")) is None:
        errors.append("background must be an [r, g, b] colour or #RRGGBB")
    scenes = project.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes must be a non-empty list")
        return errors
    seen_ids = set()
    for si, scene in enumerate(scenes):
        where = f"scenes[{si}]"
        if not isinstance(scene, dict):
            errors.append(f"{where} must be an object")
            continue
        sid = scene.get("id")
        if not isinstance(sid, str) or not sid:
            errors.append(f"{where}.id must be a non-empty string")
        elif sid in seen_ids:
            errors.append(f"{where}.id {sid!r} is duplicated")
        else:
            seen_ids.add(sid)
        start, end = scene.get("start"), scene.get("end")
        if not _scene_json_number(start) or not _scene_json_number(end) \
                or not 0 <= start < end:
            errors.append(f"{where} needs 0 <= start < end")
            continue
        elements = scene.get("elements")
        if not isinstance(elements, list):
            errors.append(f"{where}.elements must be a list")
            continue
        for ei, el in enumerate(elements):
            ewhere = f"{where}.elements[{ei}]"
            if not isinstance(el, dict):
                errors.append(f"{ewhere} must be an object")
                continue
            kind = el.get("kind")
            if kind not in _SCENE_JSON_KINDS:
                errors.append(f"{ewhere}.kind must be one of "
                              f"{list(_SCENE_JSON_KINDS)}")
                continue
            estart = el.get("start", start)
            eend = el.get("end", end)
            if not _scene_json_number(estart) \
                    or not _scene_json_number(eend) \
                    or not start <= estart < eend <= end:
                errors.append(f"{ewhere} needs start/end inside "
                              f"its scene window")
            if _scene_json_colour(el.get("fill")) is None:
                errors.append(f"{ewhere}.fill must be a colour")
            if kind in ("rect", "ellipse"):
                for field in ("x", "y", "w", "h"):
                    if not _scene_json_number(el.get(field)):
                        errors.append(f"{ewhere}.{field} must be a number")
                for field in ("w", "h"):
                    if _scene_json_number(el.get(field)) \
                            and el[field] <= 0:
                        errors.append(f"{ewhere}.{field} must be positive")
                if el.get("outline") is not None \
                        and _scene_json_colour(el.get("outline")) is None:
                    errors.append(f"{ewhere}.outline must be a colour")
            elif kind == "line":
                for field in ("x1", "y1", "x2", "y2"):
                    if not _scene_json_number(el.get(field)):
                        errors.append(f"{ewhere}.{field} must be a number")
                width_v = el.get("width", 1)
                if not _scene_json_number(width_v) or width_v <= 0:
                    errors.append(f"{ewhere}.width must be positive")
            else:  # text
                for field in ("x", "y"):
                    if not _scene_json_number(el.get(field)):
                        errors.append(f"{ewhere}.{field} must be a number")
                if not isinstance(el.get("text"), str) or not el["text"]:
                    errors.append(f"{ewhere}.text must be non-empty")
                size = el.get("size", 32)
                if not isinstance(size, int) or isinstance(size, bool) \
                        or size <= 0:
                    errors.append(f"{ewhere}.size must be a positive int")
    return errors


def draw_scene_frame(project, t):
    """Draw one frame of a scene-JSON project at time ``t`` (seconds).

    Pure and deterministic: the same project and ``t`` always produce
    the same RGB array.  This is the single ``drawFrame(project, t)``
    path shared by preview (call it directly) and export (the renderer
    below calls it once per frame).  Scenes draw in order, so a later
    scene paints over an earlier one; an element draws only while its
    window (default: its scene's window) contains ``t``.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    errors = validate_scene_json(project)
    if errors:
        raise ValueError("; ".join(errors))
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    width, height = project["width"], project["height"]
    img = Image.new("RGB", (width, height),
                    _scene_json_colour(project["background"]))
    draw = ImageDraw.Draw(img)
    fonts = {}

    def font_for(size):
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    for scene in project["scenes"]:
        if not scene["start"] <= t < scene["end"]:
            continue
        for el in scene["elements"]:
            estart = el.get("start", scene["start"])
            eend = el.get("end", scene["end"])
            if not estart <= t < eend:
                continue
            fill = _scene_json_colour(el["fill"])
            kind = el["kind"]
            if kind == "rect":
                draw.rectangle([el["x"], el["y"],
                                el["x"] + el["w"], el["y"] + el["h"]],
                               fill=fill,
                               outline=_scene_json_colour(el["outline"])
                               if el.get("outline") is not None else None,
                               width=int(el.get("outline_width", 1)))
            elif kind == "ellipse":
                draw.ellipse([el["x"], el["y"],
                              el["x"] + el["w"], el["y"] + el["h"]],
                             fill=fill,
                             outline=_scene_json_colour(el["outline"])
                             if el.get("outline") is not None else None,
                             width=int(el.get("outline_width", 1)))
            elif kind == "line":
                draw.line([el["x1"], el["y1"], el["x2"], el["y2"]],
                          fill=fill, width=int(el.get("width", 1)))
            else:  # text
                draw.text((el["x"], el["y"]), el["text"], fill=fill,
                          font=font_for(int(el.get("size", 32))))
    return np.asarray(img).copy()


def render_scene_json(project, out_mp4, fps=24, overwrite=False):
    """Render a scene-JSON project to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_scene_frame` — the same
    function a preview caller uses — so the exported video is exactly
    what the preview shows.  Frames stream to a local ffmpeg (libx264,
    yuv420p); the canvas is padded to even dimensions with the
    background colour when needed.  Before encoding, the frame at the
    middle of the project is drawn twice and compared byte for byte,
    proving the render path is deterministic.  Returns a
    JSON-serialisable report (frame count, scene/element counts, output
    path and SHA-256).  Refuses to overwrite *out_mp4* unless
    ``overwrite=True``; an invalid project is rejected with the
    validation errors instead of rendering.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    errors = validate_scene_json(project)
    if errors:
        raise ValueError("; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = project["width"], project["height"]
    background = _scene_json_colour(project["background"])
    duration = max(scene["end"] for scene in project["scenes"])
    total_frames = max(1, round(float(duration) * fps))
    element_count = sum(len(s["elements"]) for s in project["scenes"])
    # Preview == export proof: the same (project, t) drawn twice must
    # be byte-identical.
    mid_t = duration / 2.0
    deterministic = draw_scene_frame(project, mid_t).tobytes() == \
        draw_scene_frame(project, mid_t).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_scene_frame(project, frame / fps)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant",
                             constant_values=0)
                arr[:, width:, :] = background
                arr[height:, :, :] = background
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4), "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "scenes": len(project["scenes"]), "elements": element_count,
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def procedural_foley_plan(actions, loudness_lufs=-14.0, true_peak_dbfs=-1.5,
                          music_duck_db=-12.0):
    """Plan procedural foley for sketch/erase/page actions, mastered locally.

    Model only, original code, after handanim's voiceanim: every sketch,
    eraser, page-turn and paper-crumple action synthesises its own chalk,
    wipe or paper sound from the action itself (no stock SFX, no recorded
    foley, no voice model), background music ducks under the voice, and
    the master is levelled to -14 LUFS stereo with a -1.5 dBFS true-peak
    limiter. Plan only; synthesises and mixes nothing.
    """
    sounds = {"sketch": "chalk", "erase": "eraser_wipe",
              "page_turn": "paper_turn", "paper_crumple": "paper_crumple"}
    lufs = float(loudness_lufs)
    if not -24 <= lufs <= -9:
        raise ValueError("loudness_lufs must be -24..-9")
    peak = float(true_peak_dbfs)
    if not -3 <= peak <= 0:
        raise ValueError("true_peak_dbfs must be -3..0")
    duck = float(music_duck_db)
    if not -30 <= duck <= -3:
        raise ValueError("music_duck_db must be -30..-3")
    rows = list(actions or ())
    if not rows:
        raise ValueError("at least one action is required")
    events, cursor = [], 0.0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"action {i} must be a mapping")
        kind = str(row.get("kind") or "").strip()
        if kind not in sounds:
            raise ValueError(f"action {i} unknown kind {kind!r}")
        start = float(row.get("start_seconds") or 0)
        dur = float(row.get("duration_seconds") or 0)
        if start < 0 or dur <= 0 or dur > 30:
            raise ValueError(f"action {i} needs start >= 0, duration 0..30s")
        if start < cursor - 1e-9:
            raise ValueError(f"action {i} overlaps the previous action")
        events.append({"index": i, "kind": kind, "sound": sounds[kind],
                       "start_seconds": round(start, 3),
                       "end_seconds": round(start + dur, 3),
                       "music_duck_db": duck})
        cursor = start + dur
    return {"ok": True, "events": events, "event_count": len(events),
            "duration_seconds": round(cursor, 3),
            "loudness_lufs": lufs, "true_peak_dbfs": peak,
            "music_duck_db": duck, "master": "-14 LUFS stereo",
            "synthesised": True, "stock_sfx": False,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def eraser_correction_plan(draft, fixed, erase_seconds=0.8,
                           redraw_seconds=0.6, glow_hint=True):
    """Plan an erase-and-replace correction of one on-screen object.

    Model only, original code, after handanim's Eraser: a draft object is
    wiped away (with a glow-dot hint marking the eraser) and a corrected
    object is drawn in its place, in the same region, so the correction
    reads as one continuous thought instead of a jump cut. The replacement
    must cover the draft's region, and must actually say something
    different, or there is nothing to correct. Plan only; erases and
    draws nothing.
    """
    def _box(obj, name):
        if not isinstance(obj, dict):
            raise ValueError(f"{name} must be a mapping")
        text = str(obj.get("text") or "").strip()
        if not text:
            raise ValueError(f"{name} needs text")
        try:
            x, y = float(obj["x"]), float(obj["y"])
            w, h = float(obj["width"]), float(obj["height"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"{name} needs x, y, width, height") from None
        if w <= 0 or h <= 0:
            raise ValueError(f"{name} needs a positive box")
        return {"text": text, "x": x, "y": y, "width": w, "height": h}

    d = _box(draft, "draft")
    f = _box(fixed, "fixed")
    if f["text"] == d["text"]:
        raise ValueError("fixed text must differ from the draft")
    erase = float(erase_seconds)
    redraw = float(redraw_seconds)
    if not 0.2 <= erase <= 3:
        raise ValueError("erase_seconds must be 0.2..3")
    if not 0.2 <= redraw <= 5:
        raise ValueError("redraw_seconds must be 0.2..5")
    ix = max(0.0, min(d["x"] + d["width"], f["x"] + f["width"])
             - max(d["x"], f["x"]))
    iy = max(0.0, min(d["y"] + d["height"], f["y"] + f["height"])
             - max(d["y"], f["y"]))
    overlap = (ix * iy) / (d["width"] * d["height"])
    if overlap < 0.8:
        raise ValueError("fixed object must cover >=80% of the draft region")
    return {"ok": True,
            "steps": [{"action": "erase", "object": d["text"],
                       "start_seconds": 0.0,
                       "end_seconds": round(erase, 3),
                       "glow_hint": bool(glow_hint)},
                      {"action": "redraw", "object": f["text"],
                       "start_seconds": round(erase, 3),
                       "end_seconds": round(erase + redraw, 3)}],
            "region": {"x": d["x"], "y": d["y"],
                       "width": d["width"], "height": d["height"]},
            "overlap": round(overlap, 4),
            "duration_seconds": round(erase + redraw, 3),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Paper-collage layers + checkpoint resume (paper-collage-video model).
# ---------------------------------------------------------------------------
# Model only, original code, after cyberlesterr/paper-collage-video
# (HEAD d6b9a422, MIT, v0.19.0): a local, config-driven paper-cut
# layered video pipeline with human approval gates, checkpoint resume,
# preview rendering and technical acceptance checks. The Pen takes only
# the model: layered torn-paper scenes, a staged project contract, and
# resume-from-last-checkpoint. Excluded: the Remotion/Node runtime (the
# Pen stays Python + Pillow + ffmpeg), paid image/voice providers, and
# the demo media (not MIT — see that repo's ASSET_LICENSES.md).
# The Pen's own distinction from its existing project_recovery_plan:
# that plan recovers from an autosave after a crash; checkpoint resume
# below resumes a staged production from the last completed checkpoint.


def _collage_hex(value, name):
    """Parse a ``#RRGGBB`` colour into an ``(r, g, b)`` tuple."""
    import re

    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",
                                                      value):
        raise ValueError(f"{name} must be a #RRGGBB colour")
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def paper_collage_layer_plan(layers, width=1080, height=1920):
    """Validate a layered paper-cut scene stack.

    Each layer is a mapping with ``name`` (unique, non-empty), ``z``
    (unique integer; lower is further back), ``depth`` (0..1 parallax
    factor; nearer layers move more), ``box`` (``[x, y, w, h]`` inside
    the canvas), ``fill`` (``#RRGGBB`` paper colour), ``torn_edge``
    (bool, default True), ``shadow`` (bool, default True),
    ``enter_seconds`` (default 0.0) and ``exit_seconds`` (default
    None, meaning the layer stays to the end of the scene).

    Rules: at least one layer; ``z`` unique; ``depth`` strictly
    increasing with ``z`` (a nearer layer must parallax more than the
    one behind it); every box inside the canvas with positive size;
    ``enter_seconds`` before ``exit_seconds`` when an exit is given.
    Plan only; draws nothing. Returns the layers in ``z`` order plus
    the scene duration implied by the latest exit (None when a layer
    has no exit).
    """
    if not isinstance(layers, (list, tuple)) or not layers:
        raise ValueError("layers must be a non-empty list")
    try:
        width = float(width)
        height = float(height)
    except (TypeError, ValueError):
        raise ValueError("width and height must be numbers") from None
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    seen_names = set()
    seen_z = set()
    cleaned = []
    for layer in layers:
        if not isinstance(layer, dict):
            raise ValueError("each layer must be a mapping")
        name = str(layer.get("name") or "").strip()
        if not name:
            raise ValueError("each layer needs a name")
        if name in seen_names:
            raise ValueError(f"duplicate layer name: {name}")
        seen_names.add(name)
        z = layer.get("z")
        if not isinstance(z, int) or isinstance(z, bool):
            raise ValueError(f"layer {name} needs an integer z")
        if z in seen_z:
            raise ValueError(f"duplicate layer z: {z}")
        seen_z.add(z)
        try:
            depth = float(layer.get("depth"))
        except (TypeError, ValueError):
            raise ValueError(f"layer {name} needs a depth 0..1") from None
        if not 0.0 <= depth <= 1.0:
            raise ValueError(f"layer {name} depth must be 0..1")
        try:
            x, y, w, h = (float(v) for v in layer["box"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"layer {name} needs box [x, y, w, h]") from None
        if w <= 0 or h <= 0:
            raise ValueError(f"layer {name} needs a positive box")
        if x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError(f"layer {name} box leaves the canvas")
        fill = _collage_hex(layer.get("fill"), f"layer {name} fill")
        try:
            enter = float(layer.get("enter_seconds", 0.0))
        except (TypeError, ValueError):
            raise ValueError(f"layer {name} enter_seconds must be a number") from None
        if enter < 0:
            raise ValueError(f"layer {name} enter_seconds must be >= 0")
        exit_seconds = layer.get("exit_seconds")
        if exit_seconds is not None:
            try:
                exit_seconds = float(exit_seconds)
            except (TypeError, ValueError):
                raise ValueError(
                    f"layer {name} exit_seconds must be a number") from None
            if exit_seconds <= enter:
                raise ValueError(
                    f"layer {name} exit_seconds must be after enter_seconds")
        cleaned.append({"name": name, "z": z, "depth": depth,
                        "box": [x, y, w, h],
                        "fill": layer.get("fill"),
                        "torn_edge": bool(layer.get("torn_edge", True)),
                        "shadow": bool(layer.get("shadow", True)),
                        "enter_seconds": enter,
                        "exit_seconds": exit_seconds})
    cleaned.sort(key=lambda item: item["z"])
    for prev, nxt in zip(cleaned, cleaned[1:]):
        if not nxt["depth"] > prev["depth"]:
            raise ValueError(
                "depth must strictly increase with z: layer "
                f"{nxt['name']} (depth {nxt['depth']}) is in front of "
                f"{prev['name']} (depth {prev['depth']}) but moves less")
    exits = [item["exit_seconds"] for item in cleaned
             if item["exit_seconds"] is not None]
    return {"ok": True, "layers": cleaned,
            "layer_count": len(cleaned),
            "depth_min": cleaned[0]["depth"],
            "depth_max": cleaned[-1]["depth"],
            "duration_seconds": max(exits) if exits else None,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def checkpoint_resume_plan(stages, completed=(), failed_stage=None,
                           approved_gates=()):
    """Plan resuming a staged production from its last checkpoint.

    ``stages`` is the ordered production contract: each stage is a
    mapping with ``name`` (unique, non-empty) and optional ``gate``
    (the human approval gate that must pass before the stage runs,
    e.g. ``"style_sample"``, ``"storyboard"``, ``"preview"``).
    ``completed`` names the stages already finished; ``failed_stage``
    names the stage that was interrupted or failed; ``approved_gates``
    names the gates the human already approved.

    Rules: completed stages must be an exact prefix of the stage
    order (production is sequential — a later stage cannot be done
    while an earlier one is not); a failed stage must be the first
    incomplete stage. The resume point is the failed stage (re-run
    it), else the first incomplete stage whose gate is approved or
    absent; when the first incomplete stage waits on an unapproved
    gate, nothing is runnable yet. ``blocked`` lists the incomplete
    stages that cannot run until an earlier stage finishes;
    ``waiting_approval`` lists the incomplete stages whose gate is
    still unapproved. Plan only; runs nothing.
    """
    if not isinstance(stages, (list, tuple)) or not stages:
        raise ValueError("stages must be a non-empty list")
    names = []
    gates = {}
    for stage in stages:
        if not isinstance(stage, dict):
            raise ValueError("each stage must be a mapping")
        name = str(stage.get("name") or "").strip()
        if not name:
            raise ValueError("each stage needs a name")
        if name in gates:
            raise ValueError(f"duplicate stage name: {name}")
        gate = stage.get("gate")
        if gate is not None:
            gate = str(gate).strip()
            if not gate:
                raise ValueError(f"stage {name} gate must be non-empty")
        names.append(name)
        gates[name] = gate
    completed = [str(item) for item in (completed or ())]
    for item in completed:
        if item not in gates:
            raise ValueError(f"completed stage is not in the contract: {item}")
    if completed != names[:len(completed)]:
        raise ValueError(
            "completed stages must be a prefix of the stage order: "
            f"{completed} is not {names[:len(completed)]}")
    approved = {str(item) for item in (approved_gates or ())}
    incomplete = names[len(completed):]
    if failed_stage is not None:
        failed_stage = str(failed_stage)
        if not incomplete or failed_stage != incomplete[0]:
            raise ValueError(
                "failed_stage must be the first incomplete stage: "
                f"{failed_stage} is not {incomplete[0] if incomplete else None}")
    if not incomplete:
        return {"ok": True, "resume_from": None, "rerun": None,
                "skip": completed, "blocked": [], "waiting_approval": [],
                "done": True, "local_only": True, "paid_routes": False,
                "network_routes": False}
    if failed_stage is not None:
        resume_from = failed_stage
        rerun = failed_stage
    else:
        first = incomplete[0]
        gate = gates[first]
        if gate is not None and gate not in approved:
            return {"ok": True, "resume_from": None, "rerun": None,
                    "skip": completed, "blocked": incomplete[1:],
                    "waiting_approval": [
                        item for item in incomplete
                        if gates[item] is not None
                        and gates[item] not in approved],
                    "done": False, "local_only": True, "paid_routes": False,
                    "network_routes": False}
        resume_from = first
        rerun = None
    return {"ok": True, "resume_from": resume_from, "rerun": rerun,
            "skip": completed,
            "blocked": [item for item in incomplete
                        if item != resume_from],
            "waiting_approval": [
                item for item in incomplete if item != resume_from
                and gates[item] is not None and gates[item] not in approved],
            "done": False, "local_only": True, "paid_routes": False,
            "network_routes": False}


def _torn_polygon(box, seed, tear=6.0, step=28.0):
    """A rectangle whose edges wobble like torn paper.

    Deterministic per ``seed``: interior edge points jitter by up to
    ``tear`` px, corners stay exact so the polygon never self-crosses.
    """
    import random

    rng = random.Random(seed)
    x, y, w, h = box
    pts = []

    def _jitter(value):
        return value + rng.uniform(-tear, tear)

    nx = max(1, int(w // step))
    for i in range(nx + 1):
        px = x + w * i / nx
        pts.append((px, y if i in (0, nx) else _jitter(y)))
    ny = max(1, int(h // step))
    for i in range(1, ny + 1):
        py = y + h * i / ny
        pts.append((x + w if i == ny else _jitter(x + w), py))
    for i in range(1, nx + 1):
        px = x + w - w * i / nx
        pts.append((px, y + h if i == nx else _jitter(y + h)))
    for i in range(1, ny):
        py = y + h - h * i / ny
        pts.append((x if i == 0 else _jitter(x), py))
    return pts


def _collage_window_alpha(t, enter, exit_seconds, fade=0.3):
    """Fade a layer in after ``enter`` and out before ``exit_seconds``."""
    if t < enter:
        return 0.0
    if exit_seconds is not None and t >= exit_seconds:
        return 0.0
    alpha = 1.0
    if t < enter + fade:
        alpha = min(alpha, (t - enter) / fade)
    if exit_seconds is not None and t > exit_seconds - fade:
        alpha = min(alpha, (exit_seconds - t) / fade)
    return max(0.0, min(1.0, alpha))


def draw_paper_collage_frame(scene, t):
    """Draw one frame of a paper-collage scene at time ``t`` (seconds).

    Pure and deterministic: the same ``(scene, t)`` always draws the
    same pixels, so this function is both the preview and the export
    path. Each layer is a torn-edge paper piece (seeded per layer
    name) with a cream fringe and a soft drop shadow; a slow push-in
    scales the whole scene about its centre while nearer layers drift
    further sideways (parallax by ``depth``). Layers fade in/out
    around their enter/exit windows. Returns an RGB NumPy array.
    """
    import hashlib

    from PIL import Image, ImageDraw, ImageFilter

    import numpy as np

    width = scene["width"]
    height = scene["height"]
    duration = float(scene["duration"])
    if duration <= 0:
        raise ValueError("scene duration must be positive")
    if not 0.0 <= t <= duration:
        raise ValueError("t must be inside the scene duration")
    plan = paper_collage_layer_plan(scene["layers"], width, height)
    background = _collage_hex(scene["background"], "scene background")
    frame = Image.new("RGBA", (width, height), background + (255,))
    cx, cy = width / 2.0, height / 2.0
    progress = t / duration
    scale = 1.0 + 0.05 * progress
    for layer in plan["layers"]:
        alpha = _collage_window_alpha(t, layer["enter_seconds"],
                                      layer["exit_seconds"])
        if alpha <= 0.0:
            continue
        seed = int(hashlib.sha256(
            layer["name"].encode("utf-8")).hexdigest()[:8], 16)
        box = layer["box"]
        pts = _torn_polygon(box, seed) if layer["torn_edge"] else [
            (box[0], box[1]), (box[0] + box[2], box[1]),
            (box[0] + box[2], box[1] + box[3]),
            (box[0], box[1] + box[3])]
        dx = layer["depth"] * 18.0 * (progress - 0.5)

        def _move(point):
            return (cx + (point[0] - cx) * scale + dx,
                    cy + (point[1] - cy) * scale)

        moved = [_move(point) for point in pts]
        fill = _collage_hex(layer["fill"], "layer fill")
        a = int(round(255 * alpha))
        if layer["shadow"]:
            shadow_pts = [(px + 7, py + 9) for px, py in moved]
            shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            ImageDraw.Draw(shadow).polygon(
                shadow_pts, fill=(0, 0, 0, int(70 * alpha)))
            frame.alpha_composite(
                shadow.filter(ImageFilter.GaussianBlur(5)))
        # Cream fringe: the same torn shape, slightly larger, behind
        # the fill — the torn-paper edge the collage look depends on.
        fringe_cx = sum(px for px, _ in moved) / len(moved)
        fringe_cy = sum(py for _, py in moved) / len(moved)
        fringe = [(fringe_cx + (px - fringe_cx) * 1.03,
                   fringe_cy + (py - fringe_cy) * 1.03)
                  for px, py in moved]
        piece = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(piece)
        draw.polygon(fringe, fill=(245, 235, 215, a))
        draw.polygon(moved, fill=fill + (a,))
        frame.alpha_composite(piece)
    return np.array(frame.convert("RGB"))


def render_paper_collage_scene(scene, out_mp4, fps=24, overwrite=False):
    """Render a paper-collage scene to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_paper_collage_frame` — the
    same function a preview caller uses — so the exported video is
    exactly what the preview shows. Frames stream to a local ffmpeg
    (libx264, yuv420p); the canvas is padded to even dimensions with
    the background colour when needed. Before encoding, the frame at
    the middle of the scene is drawn twice and compared byte for byte,
    proving the render path is deterministic. Returns a
    JSON-serialisable report (frame count, layer count, output path
    and SHA-256). Refuses to overwrite *out_mp4* unless
    ``overwrite=True``; an invalid scene is rejected with the plan
    errors instead of rendering.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    width = scene["width"]
    height = scene["height"]
    duration = float(scene["duration"])
    if duration <= 0:
        raise ValueError("scene duration must be positive")
    plan = paper_collage_layer_plan(scene["layers"], width, height)
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")
    background = _collage_hex(scene["background"], "scene background")
    total_frames = max(1, round(duration * fps))
    mid_t = duration / 2.0
    deterministic = draw_paper_collage_frame(scene, mid_t).tobytes() == \
        draw_paper_collage_frame(scene, mid_t).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_paper_collage_frame(scene, frame / fps)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant",
                             constant_values=0)
                arr[:, width:, :] = background
                arr[height:, :, :] = background
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4), "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": duration, "frames": total_frames,
            "layers": plan["layer_count"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}

_DIARY_PAPER = (245, 235, 215)


def diary_page_reveal_plan(width=540, height=960, text_band_height=140,
                           text_seconds=1.0, grayscale_seconds=1.0,
                           colour_seconds=1.0, style_id=None):
    """Validate a diary-page layered reveal (story-to-handdrawn-video model).

    A finished diary-comic master page is revealed in three phases, in
    this fixed order: the handwritten text band first (left-to-right
    wipe), then the illustration as locally derived grayscale (the gray
    layer comes from the same master, so text, gray and colour can never
    drift apart), then the full-colour illustration. ``text_band_height``
    is the top band of the page that holds the text; the rest is art.
    ``style_id`` optionally pins the style recipe the page was drawn
    with (e.g. ``"HS-128"``); a style change means a new master, never
    a re-tint of the old one.

    Rules: canvas positive; text band positive and shorter than the
    page; every phase longer than zero; phases in the fixed order.
    Plan only; draws nothing. Returns the cleaned plan with the total
    duration (the sum of the three phases).
    """
    try:
        width = int(width)
        height = int(height)
        text_band_height = int(text_band_height)
    except (TypeError, ValueError):
        raise ValueError(
            "width, height and text_band_height must be integers") from None
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if text_band_height <= 0 or text_band_height >= height:
        raise ValueError("text_band_height must be inside the page height")
    phases = {}
    for name, value in (("text_seconds", text_seconds),
                        ("grayscale_seconds", grayscale_seconds),
                        ("colour_seconds", colour_seconds)):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a number") from None
        if value <= 0:
            raise ValueError(f"{name} must be > 0")
        phases[name] = value
    if style_id is not None:
        style_id = str(style_id).strip()
        if not style_id:
            raise ValueError("style_id must be a non-empty string")
    duration = (phases["text_seconds"] + phases["grayscale_seconds"]
                + phases["colour_seconds"])
    return {"ok": True, "width": width, "height": height,
            "text_band_height": text_band_height,
            "phases": ("text", "grayscale", "colour"),
            "text_seconds": phases["text_seconds"],
            "grayscale_seconds": phases["grayscale_seconds"],
            "colour_seconds": phases["colour_seconds"],
            "duration": duration, "style_id": style_id,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def page_flip_plan(pages, duration_per_page=3.0, curl_seconds=0.6):
    """Validate a page-flip run over ordered master pages
    (story-to-handdrawn-video model).

    Whole pages are kept intact — no re-drawing, no re-cutting — and
    each turn curls from the bottom-right corner. The next page stays
    hidden until the curl passes halfway, so a page never shows before
    its turn. ``pages`` is the ordered list of unique page names
    (master-page ids or paths). Rules: at least two pages; names unique
    and non-empty; ``duration_per_page`` > 0;
    ``0 < curl_seconds < duration_per_page``. Plan only; renders
    nothing.
    """
    if not isinstance(pages, (list, tuple)) or len(pages) < 2:
        raise ValueError("page_flip needs at least two pages")
    seen = set()
    cleaned = []
    for page in pages:
        name = str(page or "").strip()
        if not name:
            raise ValueError("each page needs a non-empty name")
        if name in seen:
            raise ValueError(f"duplicate page: {name}")
        seen.add(name)
        cleaned.append(name)
    try:
        duration_per_page = float(duration_per_page)
        curl_seconds = float(curl_seconds)
    except (TypeError, ValueError):
        raise ValueError(
            "duration_per_page and curl_seconds must be numbers") from None
    if duration_per_page <= 0:
        raise ValueError("duration_per_page must be > 0")
    if not 0 < curl_seconds < duration_per_page:
        raise ValueError("curl_seconds must be inside one page duration")
    return {"ok": True, "pages": cleaned, "page_count": len(cleaned),
            "duration_per_page": duration_per_page,
            "curl_seconds": curl_seconds,
            "curl_from": "bottom-right",
            "next_page_visible_after": 0.5,
            "duration": duration_per_page * len(cleaned),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def draw_diary_reveal_frame(master, t, plan):
    """Draw one frame of a diary-page layered reveal at time ``t``.

    Pure and deterministic: the same ``(master, t, plan)`` always draws
    the same pixels, so this function is both the preview and the export
    path. Phase 1 reveals the text band left to right; the art region
    stays blank cream paper. Phase 2 fades the art in as the grayscale
    of the master, derived locally from that same master. Phase 3
    crossfades grayscale into full colour. ``master`` is an RGB NumPy
    array whose shape must match the plan canvas. Returns an RGB
    NumPy array.
    """
    import numpy as np

    if not isinstance(master, np.ndarray) or master.ndim != 3 \
            or master.shape[2] != 3:
        raise ValueError("master must be an RGB NumPy array")
    height, width = int(master.shape[0]), int(master.shape[1])
    plan = diary_page_reveal_plan(width, height, plan["text_band_height"],
                                  plan["text_seconds"],
                                  plan["grayscale_seconds"],
                                  plan["colour_seconds"],
                                  plan.get("style_id"))
    duration = plan["duration"]
    if not 0.0 <= t <= duration:
        raise ValueError("t must be inside the reveal duration")
    text_band = plan["text_band_height"]
    text_end = plan["text_seconds"]
    gray_end = text_end + plan["grayscale_seconds"]
    frame = np.zeros((height, width, 3), dtype=np.float32)
    frame[:, :] = _DIARY_PAPER
    # Text band: left-to-right wipe, finished once phase 1 ends.
    wipe = min(1.0, max(0.0, t / text_end)) if text_end > 0 else 1.0
    wipe_x = int(round(width * wipe))
    if wipe_x > 0:
        frame[:text_band, :wipe_x] = master[:text_band, :wipe_x]
    if t > text_end:
        art = master[text_band:].astype(np.float32)
        gray = (0.299 * art[:, :, 0] + 0.587 * art[:, :, 1]
                + 0.114 * art[:, :, 2])
        gray = np.repeat(gray[:, :, None], 3, axis=2)
        if t <= gray_end:
            p = (t - text_end) / plan["grayscale_seconds"]
            frame[text_band:] = (np.asarray(_DIARY_PAPER, dtype=np.float32)
                                 * (1.0 - p) + gray * p)
        else:
            q = (t - gray_end) / plan["colour_seconds"]
            frame[text_band:] = gray * (1.0 - q) + art * q
    return np.clip(np.rint(frame), 0, 255).astype(np.uint8)


def render_diary_page_reveal(master_path, out_mp4, fps=24, overwrite=False,
                             text_band_height=140, text_seconds=1.0,
                             grayscale_seconds=1.0, colour_seconds=1.0,
                             style_id=None):
    """Render a diary-page layered reveal to an MP4, locally and
    deterministically.

    The master page is a finished image (text + illustration); the
    grayscale layer is derived from it locally, so the three reveal
    layers share one composition exactly. Every frame is produced by
    :func:`draw_diary_reveal_frame` — the same function a preview caller
    uses — so the exported video is exactly what the preview shows.
    Frames stream to a local ffmpeg (libx264, yuv420p); the canvas is
    padded to even dimensions with the paper colour when needed. Before
    encoding, the frame at the middle of the reveal is drawn twice and
    compared byte for byte, proving the render path is deterministic.
    Returns a JSON-serialisable report (frame count, phases, style id,
    output path and SHA-256). Refuses to overwrite *out_mp4* unless
    ``overwrite=True``; an invalid master or plan is rejected with the
    plan errors instead of rendering.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    from PIL import Image

    import numpy as np

    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    if not os.path.exists(master_path):
        raise ValueError(f"master page not found: {master_path}")
    master = np.array(Image.open(master_path).convert("RGB"))
    height, width = int(master.shape[0]), int(master.shape[1])
    plan = diary_page_reveal_plan(width, height, text_band_height,
                                  text_seconds, grayscale_seconds,
                                  colour_seconds, style_id)
    duration = plan["duration"]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")
    total_frames = max(1, round(duration * fps))
    mid_t = duration / 2.0
    deterministic = draw_diary_reveal_frame(master, mid_t, plan).tobytes() == \
        draw_diary_reveal_frame(master, mid_t, plan).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_diary_reveal_frame(master, frame / fps, plan)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant",
                             constant_values=0)
                arr[:, width:, :] = _DIARY_PAPER
                arr[height:, :, :] = _DIARY_PAPER
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise
    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4), "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": duration, "frames": total_frames,
            "master": str(master_path),
            "phases": plan["phases"],
            "text_seconds": plan["text_seconds"],
            "grayscale_seconds": plan["grayscale_seconds"],
            "colour_seconds": plan["colour_seconds"],
            "style_id": plan["style_id"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Reddit-thread video (RedditVideoMakerBot model — GPL-3.0, lesson-only:
# reimplemented from scratch here; no code, assets or media copied).
#
# The model: a text thread (post + comments) becomes a 9:16 video — the
# post and each comment appear as a card over a dimmed moving backdrop,
# one card per spoken segment, with the words of the active card lighting
# up as they are "spoken". The Pen version is fully local: the thread is
# a local dict/JSON the owner supplies (no Reddit API, no Playwright
# screenshots, no cloud TTS, no gameplay footage); the backdrop is a
# procedural gradient with drifting soft light, and segment durations
# come from a declared words-per-minute rate, never from a guess.
# ---------------------------------------------------------------------------

_THREAD_BG_TOP = (16, 16, 24)
_THREAD_BG_BOTTOM = (40, 36, 56)
_THREAD_CARD = (34, 34, 44)
_THREAD_CARD_EDGE = (74, 74, 92)
_THREAD_CARD_DIM = (26, 26, 34)
_THREAD_CARD_EDGE_DIM = (54, 54, 68)
_THREAD_HEADER = (22, 22, 30)
_THREAD_TEXT = (226, 226, 232)
_THREAD_MUTED = (148, 148, 160)
_THREAD_ACCENT = (255, 140, 66)
_THREAD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_THREAD_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_THREAD_SLIDE_SECONDS = 0.35
_THREAD_MAX_TITLE_WORDS = 60
_THREAD_MAX_COMMENT_WORDS = 120


def _thread_font(size, bold=False):
    """Load a DejaVu font at ``size``; fall back to Pillow's default."""
    from PIL import ImageFont

    path = _THREAD_FONT_BOLD if bold else _THREAD_FONT
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def _thread_wrap_words(draw, words, font, max_width):
    """Greedy word wrap; returns lines of ``(word, x_offset)`` pairs."""
    lines = []
    current = []
    x = 0
    space_w = draw.textlength(" ", font=font)
    for word in words:
        w = draw.textlength(word, font=font)
        if not current:
            wx = 0
        else:
            wx = x + space_w
        if current and wx + w > max_width:
            lines.append(current)
            current = [(word, 0)]
            x = int(round(w))
        else:
            current.append((word, int(round(wx))))
            x = int(round(wx + w))
    if current:
        lines.append(current)
    return lines


def thread_video_plan(thread, width=540, height=960, wpm=150.0,
                      min_segment_seconds=1.5, title_pad_seconds=0.8,
                      comment_pad_seconds=0.4):
    """Validate a Reddit-thread-style video plan (RedditVideoMakerBot model).

    ``thread`` is a local dict with ``title``, ``subreddit`` and
    ``author`` (non-empty strings), optional ``upvotes`` (int >= 0) and
    ``comments`` — a list of dicts with ``author`` and ``text``
    (non-empty strings) plus optional ``upvotes``. The title is segment
    0; each comment is one later segment, in order. A segment lasts
    ``max(min_segment_seconds, words / wpm * 60 + pad)`` — the title pad
    is longer than the comment pad so the post can settle before the
    first reply. Segments tile the timeline contiguously from 0, so
    there is no dead time and no overlap. Word caps (60 title, 120 per
    comment) keep every card fittable on the canvas. Plan only; draws
    nothing. Returns the cleaned plan with segments, durations and the
    total duration.
    """
    if not isinstance(thread, dict):
        raise ValueError("thread must be a dict")
    title = str(thread.get("title") or "").strip()
    subreddit = str(thread.get("subreddit") or "").strip()
    author = str(thread.get("author") or "").strip()
    if not title:
        raise ValueError("thread needs a non-empty title")
    if not subreddit:
        raise ValueError("thread needs a non-empty subreddit")
    if not author:
        raise ValueError("thread needs a non-empty author")
    upvotes = thread.get("upvotes", 0)
    if isinstance(upvotes, bool) or not isinstance(upvotes, int) \
            or upvotes < 0:
        raise ValueError("upvotes must be an int >= 0")
    comments = thread.get("comments", [])
    if not isinstance(comments, (list, tuple)):
        raise ValueError("comments must be a list")
    cleaned_comments = []
    for i, comment in enumerate(comments):
        if not isinstance(comment, dict):
            raise ValueError(f"comment {i} must be a dict")
        cauthor = str(comment.get("author") or "").strip()
        ctext = str(comment.get("text") or "").strip()
        if not cauthor:
            raise ValueError(f"comment {i} needs a non-empty author")
        if not ctext:
            raise ValueError(f"comment {i} needs non-empty text")
        cupvotes = comment.get("upvotes", 0)
        if isinstance(cupvotes, bool) or not isinstance(cupvotes, int) \
                or cupvotes < 0:
            raise ValueError(f"comment {i} upvotes must be an int >= 0")
        cleaned_comments.append({"author": cauthor, "text": ctext,
                                 "upvotes": cupvotes})
    try:
        width = int(width)
        height = int(height)
    except (TypeError, ValueError):
        raise ValueError("width and height must be integers") from None
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    try:
        wpm = float(wpm)
        min_segment_seconds = float(min_segment_seconds)
        title_pad_seconds = float(title_pad_seconds)
        comment_pad_seconds = float(comment_pad_seconds)
    except (TypeError, ValueError):
        raise ValueError(
            "wpm, min_segment_seconds and pads must be numbers") from None
    if wpm <= 0:
        raise ValueError("wpm must be > 0")
    if min_segment_seconds <= 0:
        raise ValueError("min_segment_seconds must be > 0")
    if title_pad_seconds < 0 or comment_pad_seconds < 0:
        raise ValueError("pads must be >= 0")
    title_words = title.split()
    if len(title_words) > _THREAD_MAX_TITLE_WORDS:
        raise ValueError(
            f"title has {len(title_words)} words, max "
            f"{_THREAD_MAX_TITLE_WORDS}")
    for i, comment in enumerate(cleaned_comments):
        words = len(comment["text"].split())
        if words > _THREAD_MAX_COMMENT_WORDS:
            raise ValueError(
                f"comment {i} has {words} words, max "
                f"{_THREAD_MAX_COMMENT_WORDS}")
    segments = []
    cursor = 0.0

    def _add(kind, index, text, pad):
        nonlocal cursor
        words = len(text.split())
        duration = max(min_segment_seconds,
                       words / wpm * 60.0 + pad)
        segments.append({"kind": kind, "index": index, "text": text,
                         "words": words, "start": cursor,
                         "end": cursor + duration, "duration": duration})
        cursor += duration

    _add("title", 0, title, title_pad_seconds)
    for i, comment in enumerate(cleaned_comments):
        _add("comment", i, comment["text"], comment_pad_seconds)
    return {"ok": True, "width": width, "height": height,
            "subreddit": subreddit, "author": author,
            "upvotes": upvotes, "comments": cleaned_comments,
            "segments": segments, "duration": cursor,
            "wpm": wpm, "min_segment_seconds": min_segment_seconds,
            "title_pad_seconds": title_pad_seconds,
            "comment_pad_seconds": comment_pad_seconds,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def draw_thread_frame(thread, t, plan):
    """Draw one frame of a thread video at time ``t``.

    Pure and deterministic: the same ``(thread, t, plan)`` always draws
    the same pixels, so this function is both the preview and the export
    path. The backdrop is a dark vertical gradient with two soft light
    blobs drifting slowly and a slow whole-frame breathing gain, so the
    frame is never a still image. A header bar names the subreddit, the
    author and the post upvotes. The active segment's card slides up
    from the bottom over 0.35 s (ease-out cubic) into its slot; earlier
    cards sit dimmed above it, scrolled up as the thread advances.
    Inside the active card the words spoken so far (by elapsed fraction
    of the segment) are bright and the rest are muted, like the
    word-synced captions of the model. ``t`` must be inside the plan
    duration. Returns an RGB NumPy array.
    """
    import math

    import numpy as np
    from PIL import Image, ImageDraw

    plan = thread_video_plan(
        thread, plan["width"], plan["height"], plan["wpm"],
        plan["min_segment_seconds"], plan["title_pad_seconds"],
        plan["comment_pad_seconds"])
    duration = plan["duration"]
    if not 0.0 <= t <= duration:
        raise ValueError("t must be inside the thread duration")
    width, height = plan["width"], plan["height"]
    margin = 24
    header_h = 64
    card_w = width - 2 * margin
    inner_w = card_w - 2 * 16
    # Backdrop: vertical gradient, slow breathing gain, two drifting
    # soft light blobs (pure functions of t — deterministic).
    ys = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    top = np.asarray(_THREAD_BG_TOP, dtype=np.float32)
    bottom = np.asarray(_THREAD_BG_BOTTOM, dtype=np.float32)
    frame = (top[None, None, :] * (1.0 - ys[:, :, None])
             + bottom[None, None, :] * ys[:, :, None])
    frame = np.repeat(frame, width, axis=1)
    gain = 1.0 + 0.06 * math.sin(0.15 * t)
    frame = frame * gain
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    for cx0, cy0, radius, tint, speed in (
            (0.28, 0.32, 0.34, (26, 18, 8), 0.11),
            (0.72, 0.68, 0.38, (10, 16, 28), 0.07)):
        cx = (cx0 + 0.10 * math.sin(speed * t)) * width
        cy = (cy0 + 0.08 * math.cos(speed * t + 1.0)) * height
        r = radius * width
        fall = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * r * r))
        frame += (fall[:, :, None]
                  * np.asarray(tint, dtype=np.float32)[None, None, :])
    img = Image.fromarray(
        np.clip(np.rint(frame), 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img, "RGBA")
    # Header bar.
    draw.rectangle([0, 0, width, header_h], fill=_THREAD_HEADER)
    draw.text((margin, 10), f"r/{plan['subreddit']}",
              font=_thread_font(22, bold=True), fill=_THREAD_TEXT)
    draw.text((margin, 38),
              f"u/{plan['author']}  ·  {plan['upvotes']} upvotes",
              font=_thread_font(19), fill=_THREAD_MUTED)
    # Active segment.
    active = len(plan["segments"]) - 1
    for i, seg in enumerate(plan["segments"]):
        if seg["start"] <= t < seg["end"] or (
                i == len(plan["segments"]) - 1 and t >= seg["end"]):
            active = i
            break
    slot_y = header_h + 28

    def card_layout(seg):
        if seg["kind"] == "title":
            font = _thread_font(26, bold=True)
            line_h, head_h = 34, 24
        else:
            font = _thread_font(22)
            line_h, head_h = 29, 26
        lines = _thread_wrap_words(
            draw, seg["text"].split(), font, inner_w)
        height_px = 14 + head_h + 8 + len(lines) * line_h + 14
        return lines, font, line_h, head_h, height_px

    layouts = [card_layout(seg) for seg in plan["segments"]]
    # Stack: active card in its slot; earlier cards above, dimmed.
    tops = {}
    cursor_y = slot_y
    for i in range(active, -1, -1):
        tops[i] = cursor_y
        cursor_y -= 12 + layouts[i][4]
    for i in range(active, -1, -1):
        seg = plan["segments"][i]
        lines, font, line_h, head_h, card_h = layouts[i]
        y = tops[i]
        if i == active:
            slide = t - seg["start"]
            if slide < _THREAD_SLIDE_SECONDS:
                p = slide / _THREAD_SLIDE_SECONDS
                ease = 1.0 - (1.0 - p) ** 3
                y += (1.0 - ease) * (height - slot_y)
        dimmed = i < active
        fill = _THREAD_CARD_DIM if dimmed else _THREAD_CARD
        edge = _THREAD_CARD_EDGE_DIM if dimmed else _THREAD_CARD_EDGE
        y0 = int(round(y))
        draw.rounded_rectangle(
            [margin, y0, margin + card_w, y0 + card_h], radius=14,
            fill=fill, outline=edge, width=2)
        tx = margin + 16
        if seg["kind"] == "title":
            draw.text((tx, y0 + 14),
                      f"u/{plan['author']}  ·  {plan['upvotes']} upvotes",
                      font=_thread_font(19), fill=_THREAD_MUTED)
        else:
            comment = plan["comments"][seg["index"]]
            draw.text((tx, y0 + 14), f"u/{comment['author']}",
                      font=_thread_font(20, bold=True),
                      fill=_THREAD_ACCENT)
            up_x = tx + draw.textlength(
                f"u/{comment['author']}  ", font=_thread_font(20, bold=True))
            draw.text((up_x, y0 + 14),
                      f"·  {comment['upvotes']} upvotes",
                      font=_thread_font(19), fill=_THREAD_MUTED)
        # Body words: spoken ones bright, the rest muted (active card
        # only; earlier cards are all muted).
        if i == active:
            frac = (t - seg["start"]) / seg["duration"]
            spoken = int(len(seg["text"].split())
                         * min(1.0, max(0.0, frac)))
        else:
            spoken = 0
        word_no = 0
        for li, line in enumerate(lines):
            ly = y0 + 14 + head_h + 8 + li * line_h
            for word, wx in line:
                fill_w = (_THREAD_TEXT if word_no < spoken
                          else _THREAD_MUTED)
                draw.text((tx + wx, ly), word, font=font, fill=fill_w)
                word_no += 1
    # Scrolled-up cards may overlap the header bar; repaint it last so
    # the subreddit line is never covered.
    draw.rectangle([0, 0, width, header_h], fill=_THREAD_HEADER)
    draw.text((margin, 10), f"r/{plan['subreddit']}",
              font=_thread_font(22, bold=True), fill=_THREAD_TEXT)
    draw.text((margin, 38),
              f"u/{plan['author']}  ·  {plan['upvotes']} upvotes",
              font=_thread_font(19), fill=_THREAD_MUTED)
    return np.array(img)


def render_thread_video(thread, out_mp4, fps=24, overwrite=False,
                        width=540, height=960, wpm=150.0,
                        min_segment_seconds=1.5, title_pad_seconds=0.8,
                        comment_pad_seconds=0.4):
    """Render a thread video to an MP4, locally and deterministically.

    ``thread`` is a thread dict (see :func:`thread_video_plan`) or a
    path to a JSON file holding one. Every frame is produced by
    :func:`draw_thread_frame` — the same function a preview caller
    uses — so the exported video is exactly what the preview shows.
    Frames stream to a local ffmpeg (libx264, yuv420p); the canvas is
    padded to even dimensions with the backdrop colour when needed.
    Before encoding, the frame at the middle of the video is drawn twice
    and compared byte for byte, proving the render path is
    deterministic. Returns a JSON-serialisable report (frame count,
    duration, segments, subreddit, output path and SHA-256). Refuses to
    overwrite *out_mp4* unless ``overwrite=True``; an invalid thread or
    plan is rejected with the plan errors instead of rendering.
    """
    import hashlib
    import json
    import os
    import shutil
    import subprocess

    import numpy as np

    if isinstance(thread, (str, os.PathLike)):
        with open(thread, "r", encoding="utf-8") as fh:
            thread = json.load(fh)
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    plan = thread_video_plan(thread, width, height, wpm,
                             min_segment_seconds, title_pad_seconds,
                             comment_pad_seconds)
    duration = plan["duration"]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")
    total_frames = max(1, round(duration * fps))
    mid_t = duration / 2.0
    deterministic = draw_thread_frame(thread, mid_t, plan).tobytes() == \
        draw_thread_frame(thread, mid_t, plan).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame_no in range(total_frames):
            arr = draw_thread_frame(thread, frame_no / fps, plan)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = _THREAD_BG_BOTTOM
                arr[height:, :, :] = _THREAD_BG_BOTTOM
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise
    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": duration, "frames": total_frames,
            "subreddit": plan["subreddit"],
            "segments": len(plan["segments"]),
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Motion IR + Anti-Flop gates (design-os-svg-animation model, PolyForm
# Shield 1.0.0 — model only, no code copied, no clone/install).
#
# A motion IR is a declarative JSON timeline: shape tracks with keyframed
# transforms, one optional camera track (decoupled from the pointer) and
# one optional pointer track with click hotspots.  Every time is quantized
# to the virtual clock (frame grid): ``t_q = round(t*fps)/fps``.  Eleven
# anti-flop gates (0..10) verify the IR before any frame is drawn; the
# renderer refuses an IR whose plan is not ok.  One pure deterministic
# ``drawFrame(ir, t)`` is shared by preview and export, with an optional
# 3-subframe shutter motion blur.
# ---------------------------------------------------------------------------

_MOTION_IR_SHAPE_KINDS = ("rect", "ellipse", "line", "text")
_MOTION_IR_GATE_NAMES = (
    "schema", "clock", "keyframes", "bounds", "camera", "hotspots",
    "text", "tracks", "determinism", "export", "showreel",
)
_MOTION_IR_MAX_FRAMES = 3600


def _motion_ir_quantize(t, fps):
    return round(float(t) * fps) / fps


def _motion_ir_clean(motion_ir, fps):
    """Return a cleaned copy of a motion IR with every time quantized.

    Assumes the input passed the structural checks (dict input, known
    kinds, keyframe lists present).  Keyframe and hotspot times are
    snapped to the frame grid; everything else is copied through.
    """
    cleaned = {"width": motion_ir["width"], "height": motion_ir["height"],
               "background": motion_ir["background"],
               "duration": float(motion_ir["duration"]), "tracks": []}
    for track in motion_ir["tracks"]:
        ct = dict(track)
        ct["keyframes"] = [dict(kf) for kf in track["keyframes"]]
        for kf in ct["keyframes"]:
            kf["t"] = _motion_ir_quantize(kf["t"], fps)
        if track["kind"] == "pointer" and track.get("hotspots"):
            ct["hotspots"] = [dict(hs) for hs in track["hotspots"]]
            for hs in ct["hotspots"]:
                hs["t"] = _motion_ir_quantize(hs["t"], fps)
        cleaned["tracks"].append(ct)
    return cleaned


def _motion_ir_sample(keyframes, t):
    """Linearly interpolate the numeric fields of sorted keyframes at ``t``.

    Holds the first keyframe before its time and the last one after it.
    Non-numeric fields are held from the earlier keyframe.
    """
    if t <= keyframes[0]["t"]:
        return dict(keyframes[0])
    if t >= keyframes[-1]["t"]:
        return dict(keyframes[-1])
    for a, b in zip(keyframes, keyframes[1:]):
        if a["t"] <= t <= b["t"]:
            span = b["t"] - a["t"]
            f = 0.0 if span == 0 else (t - a["t"]) / span
            out = dict(a)
            for key in set(a) | set(b):
                if key == "t":
                    continue
                va, vb = a.get(key), b.get(key)
                if isinstance(va, (int, float)) and not isinstance(va, bool) \
                        and isinstance(vb, (int, float)) \
                        and not isinstance(vb, bool):
                    out[key] = va + (vb - va) * f
                elif key not in out:
                    out[key] = vb
            out["t"] = t
            return out
    return dict(keyframes[-1])


def motion_ir_plan(motion_ir, fps=60, hotspot_tolerance_px=1.0):
    """Validate a declarative vector-motion IR and run 11 anti-flop gates.

    ``motion_ir`` is a dict with ``width``, ``height``, ``background``
    (colour), ``duration`` (seconds > 0) and ``tracks`` — a non-empty
    list.  A shape track has ``id``, ``kind`` (``rect``/``ellipse``/
    ``line``/``text``), ``fill`` and ``keyframes`` (``t`` plus the
    shape's numbers; ``opacity`` 0..1 and ``scale`` > 0 default to 1;
    text tracks carry ``text`` and ``size`` at track level).  A camera
    track has keyframes with ``cx``, ``cy`` and ``zoom`` > 0; a pointer
    track has ``x``/``y`` keyframes and optional ``hotspots`` (``t``,
    ``x``, ``y``, ``label``).

    Gates 0..10 (``schema``, ``clock``, ``keyframes``, ``bounds``,
    ``camera``, ``hotspots``, ``text``, ``tracks``, ``determinism``,
    ``export``, ``showreel``) are evaluated in order and reported with
    a pass/fail flag and a detail string; the plan's ``ok`` is True only
    when every gate passes.  Off-grid times are snapped to the frame
    grid in the returned ``quantized`` IR and the worst snap is
    reported, but gate 1 still fails so authors fix their timeline.
    Raises ``ValueError`` only for input so malformed the gates cannot
    be evaluated at all (not a dict, tracks missing/not a list, a track
    that is not a dict, an unknown kind, keyframes missing/not a list).
    Plan only; draws nothing.
    """
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    try:
        tol = float(hotspot_tolerance_px)
    except (TypeError, ValueError):
        raise ValueError(
            "hotspot_tolerance_px must be a number") from None
    if tol < 0:
        raise ValueError("hotspot_tolerance_px must be >= 0")
    if not isinstance(motion_ir, dict):
        raise ValueError("motion_ir must be a dict")
    tracks = motion_ir.get("tracks")
    if not isinstance(tracks, list):
        raise ValueError("motion_ir tracks must be a list")

    gates = {name: {"gate": i, "name": name, "pass": True, "detail": ""}
             for i, name in enumerate(_MOTION_IR_GATE_NAMES)}

    def fail(name, detail):
        gates[name]["pass"] = False
        gates[name]["detail"] = detail

    width, height = motion_ir.get("width"), motion_ir.get("height")
    canvas_ok = isinstance(width, int) and not isinstance(width, bool) \
        and 2 <= width <= 4096 \
        and isinstance(height, int) and not isinstance(height, bool) \
        and 2 <= height <= 4096
    duration = motion_ir.get("duration")
    duration_ok = _scene_json_number(duration) and duration > 0
    background_ok = _scene_json_colour(motion_ir.get("background")) \
        is not None
    usable = []
    for ti, track in enumerate(tracks):
        where = f"tracks[{ti}]"
        if not isinstance(track, dict):
            fail("schema", f"{where} must be an object")
            continue
        tid = track.get("id")
        if not isinstance(tid, str) or not tid:
            fail("schema", f"{where}.id must be a non-empty string")
        kind = track.get("kind")
        if kind not in _MOTION_IR_SHAPE_KINDS + ("camera", "pointer"):
            fail("schema", f"{where}.kind must be a shape, camera or "
                           f"pointer kind")
            continue
        keyframes = track.get("keyframes")
        if not isinstance(keyframes, list):
            raise ValueError(f"{where}.keyframes must be a list")
        usable.append(track)
    if not canvas_ok:
        fail("schema", "width/height must be integers 2..4096")
    if not duration_ok:
        fail("schema", "duration must be a number > 0")
    if not background_ok:
        fail("schema", "background must be an [r, g, b] colour or "
                       "#RRGGBB")
    if not tracks:
        fail("schema", "tracks must be a non-empty list")

    # Gate 1 — clock: every authored time exactly on the frame grid.
    off_grid = []
    max_snap = 0.0
    for track in usable:
        for kf in track["keyframes"]:
            if not isinstance(kf, dict) or not _scene_json_number(kf.get("t")):
                continue
            snap = abs(_motion_ir_quantize(kf["t"], fps) - float(kf["t"]))
            max_snap = max(max_snap, snap)
            if snap > 1e-9:
                off_grid.append(f"{track.get('id')}@{kf['t']}")
        if track["kind"] == "pointer":
            for hs in track.get("hotspots") or []:
                if not isinstance(hs, dict) \
                        or not _scene_json_number(hs.get("t")):
                    continue
                snap = abs(_motion_ir_quantize(hs["t"], fps)
                           - float(hs["t"]))
                max_snap = max(max_snap, snap)
                if snap > 1e-9:
                    off_grid.append(f"{track.get('id')} hotspot@{hs['t']}")
    if off_grid:
        fail("clock", "off-grid times (snapped in the plan): "
                      + ", ".join(off_grid[:5]))
    else:
        gates["clock"]["detail"] = "all times on the frame grid"

    # Gate 2 — keyframes: at least one per track, strictly increasing.
    for track in usable:
        keyframes = track["keyframes"]
        if not keyframes:
            fail("keyframes",
                 f"{track.get('id')!r} needs at least one keyframe")
            continue
        times = []
        bad = False
        for kf in keyframes:
            if not isinstance(kf, dict) \
                    or not _scene_json_number(kf.get("t")):
                bad = True
                break
            times.append(_motion_ir_quantize(kf["t"], fps))
        if bad:
            fail("keyframes",
                 f"{track.get('id')!r} keyframes need numeric t")
            continue
        if any(b <= a for a, b in zip(times, times[1:])):
            fail("keyframes",
                 f"{track.get('id')!r} keyframe times must strictly "
                 f"increase after quantization")

    # Gate 3 — bounds: every shape at least partly on canvas.
    if canvas_ok:
        for track in usable:
            kind = track["kind"]
            if kind in ("camera", "pointer"):
                continue
            for kf in track["keyframes"]:
                if not isinstance(kf, dict):
                    continue
                scale = kf.get("scale", 1.0)
                opacity = kf.get("opacity", 1.0)
                if not _scene_json_number(scale) or scale <= 0:
                    fail("bounds", f"{track.get('id')!r} scale must be > 0")
                    break
                if not _scene_json_number(opacity) \
                        or not 0 <= opacity <= 1:
                    fail("bounds",
                         f"{track.get('id')!r} opacity must be 0..1")
                    break
                if kind in ("rect", "ellipse"):
                    nums = [kf.get(f) for f in ("x", "y", "w", "h")]
                    if not all(_scene_json_number(v) for v in nums):
                        fail("bounds",
                             f"{track.get('id')!r} needs numeric x/y/w/h")
                        break
                    if kf["w"] <= 0 or kf["h"] <= 0:
                        fail("bounds",
                             f"{track.get('id')!r} w/h must be positive")
                        break
                    x0, y0 = kf["x"], kf["y"]
                    x1, y1 = x0 + kf["w"] * scale, y0 + kf["h"] * scale
                    if x1 <= 0 or x0 >= width or y1 <= 0 or y0 >= height:
                        fail("bounds",
                             f"{track.get('id')!r} is fully off-canvas")
                        break
                elif kind == "line":
                    nums = [kf.get(f) for f in ("x1", "y1", "x2", "y2")]
                    if not all(_scene_json_number(v) for v in nums):
                        fail("bounds",
                             f"{track.get('id')!r} needs numeric "
                             f"x1/y1/x2/y2")
                        break
                    xs, ys = (kf["x1"], kf["x2"]), (kf["y1"], kf["y2"])
                    if (max(xs) <= 0 or min(xs) >= width
                            or max(ys) <= 0 or min(ys) >= height):
                        fail("bounds",
                             f"{track.get('id')!r} is fully off-canvas")
                        break
                else:  # text
                    if not _scene_json_number(kf.get("x")) \
                            or not _scene_json_number(kf.get("y")):
                        fail("bounds",
                             f"{track.get('id')!r} needs numeric x/y")
                        break

    # Gate 4 — camera: at most one, window inside the canvas.
    cameras = [t for t in usable if t["kind"] == "camera"]
    if len(cameras) > 1:
        fail("camera", "at most one camera track")
    elif cameras and canvas_ok:
        for kf in cameras[0]["keyframes"]:
            if not isinstance(kf, dict):
                continue
            zoom = kf.get("zoom")
            cx, cy = kf.get("cx"), kf.get("cy")
            if not _scene_json_number(zoom) or zoom <= 0:
                fail("camera", "camera zoom must be > 0")
                break
            if not _scene_json_number(cx) or not _scene_json_number(cy):
                fail("camera", "camera needs numeric cx/cy")
                break
            if cx - width / (2 * zoom) < 0 \
                    or cx + width / (2 * zoom) > width \
                    or cy - height / (2 * zoom) < 0 \
                    or cy + height / (2 * zoom) > height:
                fail("camera", "camera window leaves the canvas "
                               f"at t={kf.get('t')}")
                break

    # Gate 5 — hotspots: each within tolerance of the pointer path.
    pointers = [t for t in usable if t["kind"] == "pointer"]
    if len(pointers) > 1:
        fail("hotspots", "at most one pointer track")
    elif pointers:
        pointer = pointers[0]
        pointer_numeric = all(
            isinstance(kf, dict)
            and _scene_json_number(kf.get("t"))
            and _scene_json_number(kf.get("x"))
            and _scene_json_number(kf.get("y"))
            for kf in pointer["keyframes"])
        if not pointer_numeric:
            fail("hotspots", "pointer keyframes need numeric t/x/y")
            hotspots = []
        else:
            hotspots = pointer.get("hotspots") or []
        for hs in hotspots:
            if not isinstance(hs, dict):
                fail("hotspots", "hotspot must be an object")
                break
            label = hs.get("label")
            if not isinstance(label, str) or not label:
                fail("hotspots", "hotspot needs a non-empty label")
                break
            ht = hs.get("t")
            if not _scene_json_number(ht) \
                    or not duration_ok \
                    or not 0 <= ht <= duration:
                fail("hotspots", f"hotspot {label!r} t must be inside "
                                 f"[0, duration]")
                break
            if not _scene_json_number(hs.get("x")) \
                    or not _scene_json_number(hs.get("y")):
                fail("hotspots", f"hotspot {label!r} needs numeric x/y")
                break
            pos = _motion_ir_sample(pointer["keyframes"],
                                    _motion_ir_quantize(ht, fps))
            dx = float(pos.get("x", 0)) - float(hs["x"])
            dy = float(pos.get("y", 0)) - float(hs["y"])
            if (dx * dx + dy * dy) ** 0.5 > tol:
                fail("hotspots",
                     f"hotspot {label!r} is "
                     f"{(dx * dx + dy * dy) ** 0.5:.2f}px from the "
                     f"pointer path (tolerance {tol:g}px)")
                break

    # Gate 6 — text: non-empty text, positive size, box on canvas.
    if canvas_ok:
        for track in usable:
            if track["kind"] != "text":
                continue
            text = track.get("text")
            size = track.get("size", 32)
            if not isinstance(text, str) or not text:
                fail("text", f"{track.get('id')!r} text must be non-empty")
                break
            if not isinstance(size, int) or isinstance(size, bool) \
                    or size <= 0:
                fail("text", f"{track.get('id')!r} size must be a "
                             f"positive int")
                break
            est_w = len(text) * size * 0.6
            for kf in track["keyframes"]:
                if not isinstance(kf, dict):
                    continue
                if not _scene_json_number(kf.get("x")) \
                        or not _scene_json_number(kf.get("y")):
                    fail("text", f"{track.get('id')!r} needs numeric x/y")
                    break
                if kf["x"] + est_w <= 0 or kf["x"] >= width \
                        or kf["y"] + size <= 0 or kf["y"] >= height:
                    fail("text", f"{track.get('id')!r} is fully "
                                 f"off-canvas")
                    break
            else:
                continue
            break

    # Gate 7 — tracks: unique ids.
    ids = [t.get("id") for t in usable
           if isinstance(t.get("id"), str) and t.get("id")]
    if len(ids) != len(set(ids)):
        seen = set()
        dup = next(i for i in ids if i in seen or seen.add(i))
        fail("tracks", f"duplicate track id {dup!r}")

    # Gate 8 — determinism: cleaning the IR twice gives the same plan.
    cleaned = None
    try:
        cleaned = _motion_ir_clean(motion_ir, fps)
        if _motion_ir_clean(motion_ir, fps) != cleaned:
            fail("determinism", "cleaning the IR is not reproducible")
        import json as _json
        if _json.loads(_json.dumps(cleaned)) != cleaned:
            fail("determinism", "cleaned IR is not JSON-stable")
    except (KeyError, TypeError, ValueError):
        fail("determinism", "IR cannot be cleaned deterministically")

    # Gate 9 — export: fps/resolution declared, integer frame count.
    frames = None
    if duration_ok:
        frames = max(1, round(float(duration) * fps))
        if abs(frames / fps - float(duration)) > 0.5 / fps:
            fail("export", "duration does not land on the frame grid")
    else:
        fail("export", "duration unknown")

    # Gate 10 — showreel: frame budget fits a local render.
    if frames is not None:
        if frames > _MOTION_IR_MAX_FRAMES:
            fail("showreel",
                 f"{frames} frames exceeds the local cap "
                 f"{_MOTION_IR_MAX_FRAMES}")
        else:
            gates["showreel"]["detail"] = (
                f"{frames} frames; 3-subframe blur clamps one sample "
                f"at the first/last frame only")

    gate_list = [gates[name] for name in _MOTION_IR_GATE_NAMES]
    return {"ok": all(g["pass"] for g in gate_list),
            "gates": gate_list,
            "gates_passed": f"{sum(g['pass'] for g in gate_list)}/11",
            "fps": fps, "duration": float(duration) if duration_ok else None,
            "frames": frames, "width": width, "height": height,
            "tracks": len(usable),
            "camera": bool(cameras), "pointer": bool(pointers),
            "max_snap_seconds": max_snap,
            "quantized": cleaned,
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def _motion_ir_camera_sample(cleaned, t):
    for track in cleaned["tracks"]:
        if track["kind"] == "camera":
            return _motion_ir_sample(track["keyframes"], t)
    return None


def _motion_ir_draw_single(cleaned, t, fps):
    """Draw one quantized frame of a cleaned motion IR (no blur)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    width, height = cleaned["width"], cleaned["height"]
    base = Image.new("RGB", (width, height),
                     _scene_json_colour(cleaned["background"]))
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cam = _motion_ir_camera_sample(cleaned, t)
    if cam is None:
        cx, cy, zoom = width / 2.0, height / 2.0, 1.0
    else:
        cx, cy, zoom = float(cam["cx"]), float(cam["cy"]), float(cam["zoom"])

    def sx(x):
        return (float(x) - cx) * zoom + width / 2.0

    def sy(y):
        return (float(y) - cy) * zoom + height / 2.0

    fonts = {}

    def font_for(size):
        size = max(1, int(round(size)))
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    for track in cleaned["tracks"]:
        kind = track["kind"]
        if kind in ("camera", "pointer"):
            continue
        kf = _motion_ir_sample(track["keyframes"], t)
        opacity = float(kf.get("opacity", 1.0))
        alpha = max(0, min(255, int(round(opacity * 255))))
        fill = _scene_json_colour(track["fill"]) + (alpha,)
        scale = float(kf.get("scale", 1.0))
        if kind == "rect":
            draw.rectangle([sx(kf["x"]), sy(kf["y"]),
                            sx(kf["x"] + kf["w"] * scale),
                            sy(kf["y"] + kf["h"] * scale)], fill=fill)
        elif kind == "ellipse":
            draw.ellipse([sx(kf["x"]), sy(kf["y"]),
                          sx(kf["x"] + kf["w"] * scale),
                          sy(kf["y"] + kf["h"] * scale)], fill=fill)
        elif kind == "line":
            wdt = max(1, int(round(float(
                kf.get("width", track.get("width", 1))) * zoom)))
            draw.line([sx(kf["x1"]), sy(kf["y1"]),
                       sx(kf["x2"]), sy(kf["y2"])], fill=fill, width=wdt)
        else:  # text
            size = float(kf.get("size", track.get("size", 32))) * zoom
            draw.text((sx(kf["x"]), sy(kf["y"])), track["text"],
                      fill=fill, font=font_for(size))
    for track in cleaned["tracks"]:
        if track["kind"] != "pointer":
            continue
        kf = _motion_ir_sample(track["keyframes"], t)
        px, py = sx(kf["x"]), sy(kf["y"])
        draw.ellipse([px - 11, py - 11, px + 11, py + 11],
                     outline=(220, 60, 40, 255), width=2)
        draw.ellipse([px - 7, py - 7, px + 7, py + 7],
                     fill=(220, 60, 40, 255))
    out = Image.alpha_composite(base.convert("RGBA"), overlay)
    return np.asarray(out.convert("RGB")).copy()


def draw_motion_ir_frame(motion_ir, t, plan=None, subframes=1, fps=60):
    """Draw one frame of a motion IR at time ``t`` (seconds).

    Pure and deterministic: the same IR and ``t`` always produce the
    same RGB array.  ``t`` is quantized to the virtual clock
    (``round(t*fps)/fps``) before drawing, so preview and export — both
    call this function — can never drift apart.  With ``subframes=3``
    the frame is the mean of three draws at ``t - dt``, ``t`` and
    ``t + dt`` (``dt = 1/(3*fps)``), a 3-subframe shutter motion blur;
    ``subframes=1`` draws once.  Raises ``ValueError`` when the plan
    fails any anti-flop gate.
    """
    import numpy as np

    if subframes not in (1, 3):
        raise ValueError("subframes must be 1 or 3")
    if plan is None:
        plan = motion_ir_plan(motion_ir, fps=fps)
    if not plan["ok"]:
        failed = [g["name"] for g in plan["gates"] if not g["pass"]]
        raise ValueError("motion IR fails anti-flop gates: "
                         + ", ".join(failed))
    fps = plan["fps"]
    duration = plan["duration"]
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    t_q = min(max(_motion_ir_quantize(t, fps), 0.0), duration)
    cleaned = plan["quantized"]
    if subframes == 1:
        return _motion_ir_draw_single(cleaned, t_q, fps)
    dt = 1.0 / (3 * fps)
    samples = [_motion_ir_draw_single(
        cleaned, min(max(t_q + off, 0.0), duration), fps)
        for off in (-dt, 0.0, dt)]
    return np.mean(np.stack(samples), axis=0).astype("uint8")


def render_motion_ir(motion_ir, out_mp4, fps=60, overwrite=False,
                     motion_blur=False):
    """Render a motion IR to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_motion_ir_frame` — the same
    function a preview caller uses — so the exported video is exactly
    what the preview shows.  Frames stream to a local ffmpeg (libx264,
    yuv420p); the canvas is padded to even dimensions with the
    background colour when needed.  Before encoding, the frame at the
    middle of the project is drawn twice and compared byte for byte,
    proving the render path is deterministic.  An IR that fails any
    anti-flop gate is rejected instead of rendering.  Returns a
    JSON-serialisable report (frame count, gate result, output path and
    SHA-256).  Refuses to overwrite *out_mp4* unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    plan = motion_ir_plan(motion_ir, fps=fps)
    if not plan["ok"]:
        failed = [g["name"] for g in plan["gates"] if not g["pass"]]
        raise ValueError("motion IR fails anti-flop gates: "
                         + ", ".join(failed))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = plan["width"], plan["height"]
    background = _scene_json_colour(motion_ir["background"])
    duration = plan["duration"]
    total_frames = plan["frames"]
    subframes = 3 if motion_blur else 1
    # Preview == export proof: the same (ir, t) drawn twice must be
    # byte-identical.
    mid_t = duration / 2.0
    deterministic = draw_motion_ir_frame(
        motion_ir, mid_t, plan, subframes).tobytes() == \
        draw_motion_ir_frame(motion_ir, mid_t, plan, subframes).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_motion_ir_frame(motion_ir, frame / fps, plan,
                                       subframes)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant",
                             constant_values=0)
                arr[:, width:, :] = background
                arr[height:, :, :] = background
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "tracks": plan["tracks"], "camera": plan["camera"],
            "pointer": plan["pointer"],
            "gates_passed": plan["gates_passed"],
            "motion_blur": bool(motion_blur),
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Phone walkthrough (splat-walkthrough model)
#
# Model only (michaelrubloff/splat-walkthrough, Apache-2.0, 2026-12-03 —
# nothing cloned, installed or copied; the Pen has no Gaussian-splat
# input, so the model is re-built from scratch in 2D): a walk through a
# place with stops and things to look at, rendered through a simulated
# phone camera — gait bob tied to the distance actually walked, a hand
# shake that is a deterministic function of the frame index, and a
# stabilizer that trails the walker's position, so preview and export
# can never drift apart.  The Pen's world is a code-drawn 2D place
# (landmarks as shapes on a wide canvas), not a .ply scan; the voice,
# portal and scan-survey parts of the skill are not modelled here.
# ---------------------------------------------------------------------------

_WALKTHROUGH_KINDS = ("rect", "circle", "arch")
_WALKTHROUGH_FOCUS = (220, 60, 40)


def _walkthrough_smoothstep(f):
    """Smoothstep easing: 0 at the ends of a leg, 1 in the middle."""
    f = max(0.0, min(1.0, float(f)))
    return f * f * (3.0 - 2.0 * f)


def _walkthrough_jitter(frame, seed):
    """Deterministic hand-shake offset in [-1, 1] for one frame index.

    A sin-hash, never the wall clock: the same frame always shakes the
    same way, so a re-render is byte-identical.
    """
    import math
    v = math.sin(float(frame) * 12.9898 + float(seed) * 78.233) * 43758.5453
    return 2.0 * (v - math.floor(v)) - 1.0


def walkthrough_plan(walkthrough, fps=24, width=540, height=960,
                     walk_speed=200.0, stride_px=90.0, bob_px=5.0,
                     shake_px=1.5, lag_s=0.12):
    """Validate a phone walkthrough and time it out, frame by frame.

    ``walkthrough`` is a dict with ``world`` (``width``, ``height``,
    ``background``, optional ``ground`` + ``ground_y``, ``landmarks`` —
    each ``id``/``kind`` rect|circle|arch/``x``/``y``/``w``/``h``/
    ``fill``/``label``) and ``stops`` (each ``x``/``y``/``dwell`` seconds
    and ``look`` — a landmark id or ``None``).

    The timeline is: dwell at stop 0, walk to stop 1, dwell, walk, ...,
    dwell at the last stop.  Leg time is distance / ``walk_speed``; a
    walk faster than 500 px/s reads as a render, not a walk, and slower
    than 80 px/s is a crawl, so both are rejected.  Returns a plan with
    ``ok``/``errors``, per-leg and per-stop times in seconds and frames,
    ``step_hz`` (walk speed / stride), and the camera parameters.  A
    plan that is not ``ok`` is refused by the renderer instead of
    rendering.
    """
    import math
    errors = []
    plan = {"ok": False, "errors": errors, "fps": fps, "width": width,
            "height": height, "walk_speed": walk_speed,
            "stride_px": stride_px, "bob_px": bob_px,
            "shake_px": shake_px, "lag_s": lag_s}
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
    if not isinstance(width, int) or isinstance(width, bool) or width <= 0:
        errors.append("width must be a positive integer")
    if not isinstance(height, int) or isinstance(height, bool) \
            or height <= 0:
        errors.append("height must be a positive integer")
    if not _scene_json_number(walk_speed) \
            or not 80.0 <= float(walk_speed) <= 500.0:
        errors.append("walk_speed must be 80..500 px/s (a phone walk, "
                      "not a fly-through)")
    if not _scene_json_number(stride_px) \
            or not 30.0 <= float(stride_px) <= 200.0:
        errors.append("stride_px must be 30..200")
    if not _scene_json_number(bob_px) or not 0.0 <= float(bob_px) <= 20.0:
        errors.append("bob_px must be 0..20")
    if not _scene_json_number(shake_px) \
            or not 0.0 <= float(shake_px) <= 5.0:
        errors.append("shake_px must be 0..5")
    if not _scene_json_number(lag_s) or not 0.0 <= float(lag_s) <= 0.5:
        errors.append("lag_s must be 0..0.5 s")
    world = walkthrough.get("world") if isinstance(walkthrough, dict) \
        else None
    stops = walkthrough.get("stops") if isinstance(walkthrough, dict) \
        else None
    if not isinstance(walkthrough, dict):
        errors.append("walkthrough must be a dict")
        return plan
    landmarks = {}
    if not isinstance(world, dict):
        errors.append("world must be a dict")
        return plan
    ww = world.get("width")
    wh = world.get("height")
    if not _scene_json_number(ww) or float(ww) <= 0:
        errors.append("world.width must be a positive number")
    if not _scene_json_number(wh) or float(wh) <= 0:
        errors.append("world.height must be a positive number")
    if _scene_json_colour(world.get("background")) is None:
        errors.append("world.background must be a colour")
    if "ground" in world and world["ground"] is not None \
            and _scene_json_colour(world.get("ground")) is None:
        errors.append("world.ground must be a colour")
    if "ground_y" in world and world["ground_y"] is not None \
            and (not _scene_json_number(world["ground_y"])
                 or float(world["ground_y"]) < 0):
        errors.append("world.ground_y must be a non-negative number")
    if not isinstance(world.get("landmarks"), list):
        errors.append("world.landmarks must be a list")
        world = dict(world, landmarks=[])
    for lm in world["landmarks"]:
        if not isinstance(lm, dict):
            errors.append("landmark must be a dict")
            continue
        lid = lm.get("id")
        if not isinstance(lid, str) or not lid:
            errors.append("landmark id must be a non-empty string")
            continue
        if lid in landmarks:
            errors.append(f"duplicate landmark id: {lid}")
            continue
        if lm.get("kind") not in _WALKTHROUGH_KINDS:
            errors.append(f"landmark {lid}: unknown kind "
                          f"{lm.get('kind')!r}")
            continue
        bad = False
        for key in ("x", "y", "w", "h"):
            if not _scene_json_number(lm.get(key)):
                errors.append(f"landmark {lid}: {key} must be a number")
                bad = True
        if bad:
            continue
        if float(lm["w"]) <= 0 or float(lm["h"]) <= 0:
            errors.append(f"landmark {lid}: w/h must be positive")
            continue
        if _scene_json_number(ww) and _scene_json_number(wh) and (
                float(lm["x"]) < 0 or float(lm["y"]) < 0
                or float(lm["x"]) + float(lm["w"]) > float(ww)
                or float(lm["y"]) + float(lm["h"]) > float(wh)):
            errors.append(f"landmark {lid}: box outside the world")
            continue
        if _scene_json_colour(lm.get("fill")) is None:
            errors.append(f"landmark {lid}: fill must be a colour")
            continue
        if not isinstance(lm.get("label", ""), str):
            errors.append(f"landmark {lid}: label must be a string")
            continue
        landmarks[lid] = lm
    if not isinstance(stops, list) or len(stops) < 2:
        errors.append("stops must be a list of at least 2 stops")
        return plan
    for i, stop in enumerate(stops):
        if not isinstance(stop, dict):
            errors.append(f"stop {i}: must be a dict")
            continue
        for key in ("x", "y"):
            if not _scene_json_number(stop.get(key)):
                errors.append(f"stop {i}: {key} must be a number")
        if _scene_json_number(ww) and _scene_json_number(wh) \
                and _scene_json_number(stop.get("x")) \
                and _scene_json_number(stop.get("y")) and (
                float(stop["x"]) < 0 or float(stop["y"]) < 0
                or float(stop["x"]) > float(ww)
                or float(stop["y"]) > float(wh)):
            errors.append(f"stop {i}: outside the world")
        if not _scene_json_number(stop.get("dwell")) \
                or float(stop.get("dwell", -1)) < 0:
            errors.append(f"stop {i}: dwell must be >= 0 seconds")
        look = stop.get("look")
        if look is not None and look not in landmarks:
            errors.append(f"stop {i}: look target {look!r} is not a "
                          "landmark")
        elif look is not None and _scene_json_number(ww) \
                and _scene_json_number(wh) \
                and _scene_json_number(stop.get("x")) \
                and _scene_json_number(stop.get("y")) \
                and 0 <= float(stop["x"]) <= float(ww) \
                and 0 <= float(stop["y"]) <= float(wh):
            # The look target must actually be in frame at its stop:
            # same framing the camera uses (walker at the lower third),
            # without bob/shake/lag.  The whole landmark — plus the
            # focus ring's margin — must fit; a centre in frame with
            # the rest cut off is refused, not rendered half-cut.
            lm = landmarks[look]
            if float(ww) > width:
                cx = max(width / 2.0,
                         min(float(ww) - width / 2.0, float(stop["x"])))
            else:
                cx = float(ww) / 2.0
            cy_raw = float(stop["y"]) - height / 6.0
            if float(wh) > height:
                cy = max(height / 2.0,
                         min(float(wh) - height / 2.0, cy_raw))
            else:
                cy = float(wh) / 2.0
            margin = 12.0
            if not (cx - width / 2.0 + margin
                    <= float(lm["x"])
                    and float(lm["x"]) + float(lm["w"])
                    <= cx + width / 2.0 - margin
                    and cy - height / 2.0 + margin
                    <= float(lm["y"])
                    and float(lm["y"]) + float(lm["h"])
                    <= cy + height / 2.0 - margin):
                errors.append(f"stop {i}: look target {look!r} is not "
                              "fully in frame from this stop")
    if errors:
        return plan
    legs = []
    timed_stops = []
    t = 0.0
    travelled = 0.0
    for i, stop in enumerate(stops):
        arrival = t
        departure = arrival + float(stop["dwell"])
        timed_stops.append({
            "index": i, "x": float(stop["x"]), "y": float(stop["y"]),
            "dwell": float(stop["dwell"]), "look": stop.get("look"),
            "arrival": arrival, "departure": departure,
            "arrival_frame": int(round(arrival * fps)),
            "departure_frame": int(round(departure * fps)),
            "distance_travelled": travelled})
        t = departure
        if i + 1 < len(stops):
            nxt = stops[i + 1]
            dist = math.hypot(float(nxt["x"]) - float(stop["x"]),
                              float(nxt["y"]) - float(stop["y"]))
            if dist <= 0:
                errors.append(f"leg {i}: stops {i} and {i + 1} are the "
                              "same point")
                return plan
            leg_dur = dist / float(walk_speed)
            legs.append({"index": i, "from": i, "to": i + 1,
                         "distance": dist, "duration": leg_dur,
                         "start": t, "end": t + leg_dur,
                         "start_frame": int(round(t * fps)),
                         "end_frame": int(round((t + leg_dur) * fps))})
            travelled += dist
            t += leg_dur
    duration = t
    plan.update({"ok": True, "duration": duration,
                 "frames": int(round(duration * fps)),
                 "legs": legs, "stops": timed_stops,
                 "step_hz": float(walk_speed) / float(stride_px),
                 "landmarks": landmarks,
                 "world": {"width": float(ww), "height": float(wh),
                           "background": world["background"],
                           "ground": world.get("ground"),
                           "ground_y": world.get("ground_y")}})
    return plan


def _walkthrough_position(plan, t):
    """Walker position at ``t``: ``(x, y, moving, distance, focus_id)``.

    Pure function of ``t``.  ``moving`` is 0 while dwelling and peaks
    mid-leg; ``distance`` is the ground covered so far, which drives
    the gait bob; ``focus_id`` is the stop's look target while dwelling
    and the destination's look target in the last quarter of a leg
    (focus settles as the walker arrives).
    """
    duration = plan["duration"]
    t = max(0.0, min(float(t), duration))
    for i, stop in enumerate(plan["stops"]):
        if t < stop["departure"]:
            return (stop["x"], stop["y"], 0.0,
                    stop["distance_travelled"], stop["look"])
        if i + 1 < len(plan["stops"]):
            leg = plan["legs"][i]
            if t <= leg["end"]:
                f = (t - leg["start"]) / leg["duration"]
                s = _walkthrough_smoothstep(f)
                nxt = plan["stops"][i + 1]
                x = stop["x"] + (nxt["x"] - stop["x"]) * s
                y = stop["y"] + (nxt["y"] - stop["y"]) * s
                import math
                moving = math.sin(math.pi * f)
                distance = (stop["distance_travelled"]
                            + s * leg["distance"])
                focus = nxt["look"] if f >= 0.75 else None
                return (x, y, moving, distance, focus)
    last = plan["stops"][-1]
    return (last["x"], last["y"], 0.0, last["distance_travelled"],
            last["look"])


def _walkthrough_camera(plan, t, fps):
    """Phone-camera centre ``(cx, cy)`` at ``t``.

    The stabilizer trails the walker: the centre is the walker's
    position ``lag_s`` seconds ago.  Gait bob is a sine of the distance
    actually walked (one bob per stride), scaled by how much the walker
    is moving, and a deterministic per-frame hand shake is added.  The
    walker sits at the lower third of the frame, the way a phone
    walkthrough frames a place.
    """
    import math
    lag = plan["lag_s"]
    t_cam = max(0.0, float(t) - lag)
    x, y, moving, distance, _focus = _walkthrough_position(plan, t_cam)
    bob = -plan["bob_px"] * moving * math.sin(
        2.0 * math.pi * distance / plan["stride_px"])
    frame = int(round(float(t) * fps))
    jx = plan["shake_px"] * _walkthrough_jitter(frame, 1)
    jy = plan["shake_px"] * _walkthrough_jitter(frame, 2)
    width, height = plan["width"], plan["height"]
    world_w = plan["world"]["width"]
    world_h = plan["world"]["height"]
    if world_w > width:
        cx = max(width / 2.0, min(world_w - width / 2.0, x + jx))
    else:
        cx = world_w / 2.0 + jx
    cy_raw = y - height / 6.0 + bob + jy
    if world_h > height:
        cy = max(height / 2.0, min(world_h - height / 2.0, cy_raw))
    else:
        cy = world_h / 2.0 + bob + jy
    return cx, cy


def draw_walkthrough_frame(walkthrough, t, plan=None, fps=24):
    """Draw one frame of a phone walkthrough at time ``t`` (seconds).

    Pure and deterministic: the same walkthrough and ``t`` always
    produce the same RGB array.  ``t`` is clamped to the walk duration;
    the camera is the phone camera from :func:`_walkthrough_camera`
    (gait bob, hand shake, stabilizer lag), the world is drawn from the
    walkthrough's own landmarks, and the current look target — when the
    walker is dwelling on it or arriving at it — gets a focus ring.
    Raises ``ValueError`` when the plan is not ``ok``.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if plan is None:
        plan = walkthrough_plan(walkthrough, fps=fps)
    if not plan["ok"]:
        raise ValueError("walkthrough plan not ok: "
                         + "; ".join(plan["errors"]))
    fps = plan["fps"]
    duration = plan["duration"]
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    t = min(max(float(t), 0.0), duration)
    width, height = plan["width"], plan["height"]
    world = walkthrough["world"]
    cx, cy = _walkthrough_camera(plan, t, fps)
    _x, _y, _m, _d, focus = _walkthrough_position(plan, t)

    def sx(x):
        return float(x) - cx + width / 2.0

    def sy(y):
        return float(y) - cy + height / 2.0

    base = Image.new("RGB", (width, height),
                     _scene_json_colour(world["background"]))
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    ground = world.get("ground")
    ground_y = world.get("ground_y")
    if ground is not None and ground_y is not None:
        draw.rectangle([0, sy(float(ground_y)), width, height],
                       fill=_scene_json_colour(ground) + (255,))
    fonts = {}

    def font_for(size):
        size = max(1, int(round(size)))
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    for lm in world["landmarks"]:
        x0, y0 = sx(lm["x"]), sy(lm["y"])
        x1, y1 = sx(lm["x"] + lm["w"]), sy(lm["y"] + lm["h"])
        if x1 < 0 or y1 < 0 or x0 > width or y0 > height:
            continue
        fill = _scene_json_colour(lm["fill"]) + (255,)
        if lm["kind"] == "rect":
            draw.rectangle([x0, y0, x1, y1], fill=fill)
        elif lm["kind"] == "circle":
            draw.ellipse([x0, y0, x1, y1], fill=fill)
        else:  # arch: dome on a rectangular body
            draw.rectangle([x0, y0 + (y1 - y0) * 0.3, x1, y1], fill=fill)
            draw.ellipse([x0, y0, x1, y0 + (y1 - y0) * 0.6], fill=fill)
        label = lm.get("label", "")
        if label:
            ly = y0 - 26
            if ly < 0:
                ly = y1 + 4
            colour = (_WALKTHROUGH_FOCUS + (255,)
                      if lm["id"] == focus else (32, 32, 32, 255))
            draw.text((x0, ly), label, fill=colour,
                      font=font_for(24))
    if focus is not None:
        lm = plan["landmarks"][focus]
        x0, y0 = sx(lm["x"]) - 10, sy(lm["y"]) - 10
        x1, y1 = sx(lm["x"] + lm["w"]) + 10, sy(lm["y"] + lm["h"]) + 10
        draw.rectangle([x0, y0, x1, y1],
                       outline=_WALKTHROUGH_FOCUS + (255,), width=3)
    out = Image.alpha_composite(base.convert("RGBA"), overlay)
    return np.asarray(out.convert("RGB")).copy()


def render_walkthrough(walkthrough, out_mp4, fps=24, overwrite=False,
                       walk_speed=200.0, stride_px=90.0, bob_px=5.0,
                       shake_px=1.5, lag_s=0.12):
    """Render a phone walkthrough to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_walkthrough_frame` — the
    same function a preview caller uses — so the exported video is
    exactly what the preview shows.  Frames stream to a local ffmpeg
    (libx264, yuv420p); the canvas is padded to even dimensions with
    the background colour when needed.  Before encoding, the frame at
    the middle of the walk is drawn twice and compared byte for byte,
    proving the render path is deterministic.  A walkthrough whose
    plan is not ``ok`` is rejected instead of rendering.  Returns a
    JSON-serialisable report (frame count, output path and SHA-256).
    Refuses to overwrite *out_mp4* unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    plan = walkthrough_plan(walkthrough, fps=fps, walk_speed=walk_speed,
                            stride_px=stride_px, bob_px=bob_px,
                            shake_px=shake_px, lag_s=lag_s)
    if not plan["ok"]:
        raise ValueError("walkthrough plan not ok: "
                         + "; ".join(plan["errors"]))
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = plan["width"], plan["height"]
    background = _scene_json_colour(walkthrough["world"]["background"])
    duration = plan["duration"]
    total_frames = plan["frames"]
    # Preview == export proof: the same (walkthrough, t) drawn twice
    # must be byte-identical.
    mid_t = duration / 2.0
    deterministic = draw_walkthrough_frame(
        walkthrough, mid_t, plan).tobytes() == draw_walkthrough_frame(
            walkthrough, mid_t, plan).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_walkthrough_frame(walkthrough, frame / fps, plan)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant",
                             constant_values=0)
                arr[:, width:, :] = background
                arr[height:, :, :] = background
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "stops": len(plan["stops"]), "legs": len(plan["legs"]),
            "walk_speed": float(walk_speed),
            "step_hz": plan["step_hz"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# Launch film: Lens shot vocabulary + six-slot structure (lieflat-code-video model)
# Model only (larashero3-dotcom/lieflat-code-video, PolyForm Noncommercial 1.0.0,
# HEAD 24724327, 195 stars, created 2026-10-31 — model only, no clone/install/
# copy): a "Lens" of 64 animated motion references in 8 chapters, a launch-film
# structure Hook -> Ask -> Work -> Proof -> Handoff -> Close, and rendered-film
# checks (blank frames, freezes, pacing). The Pen keeps the vocabulary and the
# structure as planning contracts and renders them with its own film_camera
# moves (no new camera math); the Remotion/Node runtime, the paid full
# template library and the showreel assets are excluded. Rendered-film
# blank/freeze/pacing checks already live in film_check.py (frozen spans,
# audio presence, film gate) and are not duplicated here.
# ---------------------------------------------------------------------------

LENS_CHAPTERS = {
    1: "camera movement",
    2: "transitions & handoffs",
    3: "more cameras & transitions",
    4: "physics & rhythm",
    5: "product interfaces",
    6: "typography & claims",
    7: "proof & data",
    8: "rhythm, interfaces & endings",
}

_LAUNCH_SLOTS = ("Hook", "Ask", "Work", "Proof", "Handoff", "Close")

_LAUNCH_BACKDROPS = {
    "Hook": "#274156",
    "Ask": "#3d5a80",
    "Work": "#2f6f5e",
    "Proof": "#8a6d00",
    "Handoff": "#5b3a6e",
    "Close": "#1f1f1f",
}

_LENS_CHAPTER_SHORT = {
    1: "camera",
    2: "transitions",
    3: "cameras+",
    4: "rhythm",
    5: "product UI",
    6: "type",
    7: "proof",
    8: "endings",
}

_LENS_PAD = 300  # overscan around the frame so pans never expose an edge

# name -> chapter, duration bounds (seconds), film_camera move template,
# parameter bounds. A template may be one move dict or a list applied in
# order; a "zoom" param on a slow-push move sets target = 1 + zoom.
_LENS_SHOTS = {
    "dolly_in": {"chapter": 1, "duration": (1.0, 4.0),
                 "move": {"kind": "log-push-in", "zoom": 0.12},
                 "params": {"zoom": (0.05, 0.30)}},
    "pull_back": {"chapter": 1, "duration": (1.0, 4.0),
                  "move": {"kind": "pull-out", "zoom": 0.12},
                  "params": {"zoom": (0.05, 0.30)}},
    "pan": {"chapter": 1, "duration": (0.8, 4.0),
            "move": {"kind": "pan", "dx": 0.20, "dy": 0.0},
            "params": {"dx": (-0.30, 0.30), "dy": (-0.20, 0.20)}},
    "tracking": {"chapter": 1, "duration": (1.0, 4.0),
                 "move": [{"kind": "pan", "dx": 0.20},
                          {"kind": "push-in", "zoom": 0.05}],
                 "params": {"dx": (-0.30, 0.30), "zoom": (0.0, 0.10)}},
    "orbit": {"chapter": 1, "duration": (1.5, 5.0),
              "move": [{"kind": "pan", "dx": 0.15},
                       {"kind": "slow-push", "target": 1.05}],
              "params": {"dx": (-0.25, 0.25), "zoom": (0.0, 0.10)}},
    "crane_up": {"chapter": 1, "duration": (1.0, 4.0),
                 "move": {"kind": "tilt", "dy": -0.12},
                 "params": {"dy": (-0.20, -0.05)}},
    "dolly_zoom": {"chapter": 1, "duration": (1.0, 3.0),
                   "move": {"kind": "log-push-in", "zoom": 0.18},
                   "params": {"zoom": (0.10, 0.25)}},
    "whip_pan": {"chapter": 1, "duration": (0.4, 1.2),
                 "move": {"kind": "pan", "dx": 0.35, "dy": 0.0},
                 "params": {"dx": (-0.45, 0.45), "dy": (-0.05, 0.05)}},
    "freeze_frame": {"chapter": 4, "duration": (0.5, 3.0),
                     "move": {"kind": "static"}, "params": {}},
    "end_lockup": {"chapter": 8, "duration": (1.0, 3.0),
                   "move": {"kind": "static"}, "params": {}},
}


def _lens_resolve_move(template, params):
    """Resolve a Lens move template with the validated ``params``.

    Copies the template (never mutates the vocabulary) and writes each
    param into the move dict that carries that key; a ``zoom`` param on
    a ``slow-push`` move sets ``target = 1 + zoom`` instead.
    """
    import copy

    move = copy.deepcopy(template)
    moves = move if isinstance(move, list) else [move]
    for key, value in params.items():
        for m in moves:
            if key in m:
                m[key] = value
            elif key == "zoom" and m.get("kind") == "slow-push":
                m["target"] = 1.0 + float(value)
    return move


def lens_shot_plan(name, duration, fps=24, **params):
    """Validate one named Lens shot and resolve its camera move.

    ``name`` is one of the :data:`_LENS_SHOTS` entries (8 camera moves
    from Lens chapter 1, ``freeze_frame`` from chapter 4 and
    ``end_lockup`` from chapter 8); ``duration`` must sit inside that
    shot's bounds and every param inside its bounds. A pan that moves
    less than 0.05 in both axes, a tracking/orbit/whip-pan below its
    minimum travel, and any unknown param are rejected. Returns a plan
    with ``ok``/``errors``, the chapter, the resolved ``move`` (a
    ``film_camera`` move dict, or a list of them, applied in order by
    the renderer) and the frame count at ``fps``.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "shot": name, "fps": fps,
            "duration": duration, "params": dict(params)}
    spec = _LENS_SHOTS.get(name) if isinstance(name, str) else None
    if spec is None:
        errors.append(f"unknown lens shot: {name!r}")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
    lo, hi = spec["duration"]
    if not _scene_json_number(duration) \
            or not lo <= float(duration) <= hi:
        errors.append(f"{name} duration must be {lo}..{hi} s")
    for key in params:
        if key not in spec["params"]:
            errors.append(f"{name}: unknown param {key!r}")
    for key, (plo, phi) in spec["params"].items():
        value = params.get(key)
        if value is None:
            continue
        if not _scene_json_number(value) \
                or not plo <= float(value) <= phi:
            errors.append(f"{name} param {key} must be {plo}..{phi}")
    if name == "pan":
        dx = params.get("dx", 0.20)
        dy = params.get("dy", 0.0)
        if _scene_json_number(dx) and _scene_json_number(dy) \
                and abs(float(dx)) < 0.05 and abs(float(dy)) < 0.05:
            errors.append("pan must move at least 0.05 in x or y")
    if name == "tracking":
        dx = params.get("dx", 0.20)
        if _scene_json_number(dx) and abs(float(dx)) < 0.05:
            errors.append("tracking dx must move at least 0.05")
    if name == "orbit":
        dx = params.get("dx", 0.15)
        if _scene_json_number(dx) and abs(float(dx)) < 0.10:
            errors.append("orbit dx must move at least 0.10")
    if name == "whip_pan":
        dx = params.get("dx", 0.35)
        if _scene_json_number(dx) and abs(float(dx)) < 0.25:
            errors.append("whip_pan dx must move at least 0.25")
    if errors:
        return plan
    plan["chapter"] = spec["chapter"]
    plan["chapter_name"] = LENS_CHAPTERS[spec["chapter"]]
    plan["move"] = _lens_resolve_move(spec["move"], params)
    plan["frames"] = int(round(float(duration) * fps))
    plan["ok"] = True
    return plan


def launch_film_structure_plan(slots, fps=24, width=540, height=960):
    """Validate a six-slot launch film: Hook -> Ask -> Work -> Proof
    -> Handoff -> Close.

    ``slots`` is a list of six dicts, one per slot in order, each with
    ``shot`` (a Lens shot name), ``duration`` (seconds) and optional
    ``title`` (default: the slot name), ``backdrop`` (a colour, default:
    the slot's palette colour) and ``params`` (passed to
    :func:`lens_shot_plan`). The Close slot must be an ``end_lockup``;
    slot durations tile contiguously from 0 and the whole film must be
    6..30 s. Returns a plan with ``ok``/``errors``, per-slot windows
    (``start``/``end`` in seconds, ``frames``) and the resolved
    ``shot_plan`` of every slot. A plan that is not ``ok`` is refused
    by the renderer instead of rendering.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "fps": fps, "width": width,
            "height": height, "slots": [], "duration": 0.0, "frames": 0}
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0:
        errors.append("width must be a positive integer")
    if not isinstance(height, int) or isinstance(height, bool) \
            or height <= 0:
        errors.append("height must be a positive integer")
    if not isinstance(slots, list) or len(slots) != len(_LAUNCH_SLOTS):
        errors.append(f"slots must be a list of {len(_LAUNCH_SLOTS)} "
                      "slot dicts (Hook..Close)")
        return plan
    total = 0.0
    total_frames = 0
    for i, slot in enumerate(slots):
        want = _LAUNCH_SLOTS[i]
        if not isinstance(slot, dict):
            errors.append(f"slot {i}: must be a dict")
            continue
        if slot.get("slot") != want:
            errors.append(f"slot {i} must be {want!r}, "
                          f"got {slot.get('slot')!r}")
            continue
        shot = slot.get("shot")
        duration = slot.get("duration")
        title = slot.get("title", want)
        if not isinstance(title, str) or not title:
            errors.append(f"{want}: title must be a non-empty string")
            continue
        backdrop = slot.get("backdrop", _LAUNCH_BACKDROPS[want])
        if _scene_json_colour(backdrop) is None:
            errors.append(f"{want}: backdrop must be a colour")
            continue
        params = slot.get("params", {})
        if not isinstance(params, dict):
            errors.append(f"{want}: params must be a dict")
            continue
        shot_plan = lens_shot_plan(shot, duration, fps=fps, **params)
        if not shot_plan["ok"]:
            errors.extend(f"{want}: {e}" for e in shot_plan["errors"])
            continue
        if want == "Close" and shot != "end_lockup":
            errors.append("Close must be an end_lockup shot")
            continue
        start = total
        total += float(duration)
        total_frames += shot_plan["frames"]
        plan["slots"].append({
            "slot": want, "shot": shot, "title": title,
            "backdrop": backdrop, "params": dict(params),
            "duration": float(duration), "start": start,
            "end": total, "frames": shot_plan["frames"],
            "shot_plan": shot_plan})
    if errors:
        return plan
    if not 6.0 <= total <= 30.0:
        errors.append("launch film must be 6..30 s total")
        return plan
    plan["duration"] = total
    plan["frames"] = total_frames
    plan["ok"] = True
    return plan


def _lens_adjust_move(move, width, height):
    """Rescale a pan/tilt move from final-frame fractions to the
    padded frame the renderer applies it to.

    The renderer draws the scene on a frame padded by ``_LENS_PAD`` on
    every side and crops the centre afterwards, so a pan fraction must
    be measured against the final frame, not the padded one; zoom is
    scale-invariant about the centre and needs no adjustment.
    """
    import copy

    m = copy.deepcopy(move)
    kind = m.get("kind")
    if kind == "pan":
        m["dx"] = float(m.get("dx", 0.0)) * width / (width + 2 * _LENS_PAD)
        m["dy"] = float(m.get("dy", 0.0)) * height / (height + 2 * _LENS_PAD)
    elif kind == "tilt":
        m["dy"] = float(m.get("dy", 0.0)) * height / (height + 2 * _LENS_PAD)
    return m


def draw_lens_shot_frame(shot_plan, t, scene=None, width=540, height=960):
    """Draw one frame of a Lens shot at time ``t`` (seconds).

    Pure and deterministic: the same shot plan, scene and ``t`` always
    produce the same RGB array. ``scene`` is a dict with ``title``,
    ``backdrop`` (a colour) and optional ``slot``; the scene is a solid
    backdrop with a cream product card (title, shot name, Lens chapter)
    and a slot chip, and all motion comes from the shot's resolved
    ``film_camera`` move, applied to a frame padded with the backdrop
    colour so pans never expose an edge. The slot chip is a frame
    label, drawn after the move so a pan can never clip it. Raises
    ``ValueError`` when the shot plan is not ``ok``.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    import film_camera

    if not isinstance(shot_plan, dict) or not shot_plan.get("ok"):
        errors = shot_plan.get("errors") if isinstance(shot_plan, dict) \
            else ["shot_plan must be a dict"]
        raise ValueError("lens shot plan not ok: " + "; ".join(errors))
    duration = float(shot_plan["duration"])
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    t = min(max(float(t), 0.0), duration)
    scene = scene or {}
    title = scene.get("title", shot_plan["shot"])
    backdrop = _scene_json_colour(scene.get("backdrop", "#274156"))
    slot = scene.get("slot", "")
    fonts = {}

    def font_for(size):
        size = max(1, int(round(size)))
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    base = Image.new("RGB", (width, height), backdrop)
    draw = ImageDraw.Draw(base)
    card = [56, 330, width - 56, 640]
    draw.rounded_rectangle(card, radius=24, fill=(245, 235, 215))
    draw.rectangle([card[0] + 20, card[1] + 24, card[2] - 20,
                    card[1] + 40], fill=(217, 93, 57))
    title_font = font_for(46)
    tw = draw.textlength(title, font=title_font)
    draw.text(((width - tw) / 2, card[1] + 72), title, fill=(31, 31, 31),
              font=title_font)
    shot_font = font_for(30)
    shot = shot_plan["shot"]
    tw = draw.textlength(shot, font=shot_font)
    draw.text(((width - tw) / 2, card[1] + 150), shot, fill=(90, 90, 90),
              font=shot_font)
    cap_font = font_for(22)
    caption = (f"Lens ch. {shot_plan['chapter']} — "
               f"{_LENS_CHAPTER_SHORT[shot_plan['chapter']]}")
    tw = draw.textlength(caption, font=cap_font)
    draw.text(((width - tw) / 2, card[1] + 206), caption,
              fill=(120, 120, 120), font=cap_font)
    pad = _LENS_PAD
    padded = Image.new("RGB", (width + 2 * pad, height + 2 * pad),
                       backdrop)
    padded.paste(base, (pad, pad))
    arr = np.asarray(padded)
    moves = shot_plan["move"]
    if not isinstance(moves, list):
        moves = [moves]
    for move in moves:
        arr = film_camera.camera_transform(
            arr, t, duration, _lens_adjust_move(move, width, height))
    out = np.asarray(arr[pad:pad + height, pad:pad + width]).copy()
    if slot:
        # Slot chip is a frame label, not scene content: draw it after
        # the camera move so a pan can never clip it, in cream on any
        # backdrop (a dark chip vanishes on the dark Close backdrop).
        img = Image.fromarray(out)
        overlay = ImageDraw.Draw(img)
        chip = slot.upper()
        font = font_for(26)
        tw = overlay.textlength(chip, font=font)
        overlay.rounded_rectangle([36, 36, 36 + tw + 28, 36 + 46],
                                  radius=12, fill=(245, 235, 215))
        overlay.text((36 + 14, 36 + 8), chip, fill=(31, 31, 31),
                     font=font)
        out = np.asarray(img)
    return out


def _launch_frame_at(plan, t):
    """Draw the launch-film frame at absolute time ``t``."""
    t = min(max(float(t), 0.0), plan["duration"])
    slots = plan["slots"]
    for slot in slots:
        if slot["start"] <= t < slot["end"]:
            return draw_lens_shot_frame(
                slot["shot_plan"], t - slot["start"], slot,
                plan["width"], plan["height"])
    last = slots[-1]
    return draw_lens_shot_frame(
        last["shot_plan"], last["duration"], last,
        plan["width"], plan["height"])


def render_launch_film(structure_plan, out_mp4, fps=24, overwrite=False):
    """Render a six-slot launch film to an MP4, locally and
    deterministically.

    Every frame is produced by :func:`draw_lens_shot_frame` — the same
    function a preview caller uses — so the exported video is exactly
    what the preview shows. Frames stream to a local ffmpeg (libx264,
    yuv420p). Before encoding, the frame at the middle of the film is
    drawn twice and compared byte for byte, proving the render path is
    deterministic. A structure plan that is not ``ok`` is rejected
    instead of rendering. Returns a JSON-serialisable report (frame
    count, output path and SHA-256). Refuses to overwrite *out_mp4*
    unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(structure_plan, dict) or not structure_plan.get("ok"):
        errors = structure_plan.get("errors") \
            if isinstance(structure_plan, dict) \
            else ["structure_plan must be a dict"]
        raise ValueError("launch film structure plan not ok: "
                         + "; ".join(errors))
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = structure_plan["width"], structure_plan["height"]
    duration = structure_plan["duration"]
    total_frames = structure_plan["frames"]
    # Preview == export proof: the same (plan, t) drawn twice must be
    # byte-identical.
    mid_t = duration / 2.0
    deterministic = _launch_frame_at(
        structure_plan, mid_t).tobytes() == _launch_frame_at(
            structure_plan, mid_t).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    background = _scene_json_colour(
        structure_plan["slots"][0]["backdrop"])

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for slot in structure_plan["slots"]:
            for frame in range(slot["frames"]):
                arr = draw_lens_shot_frame(
                    slot["shot_plan"], frame / fps, slot, width, height)
                if pad_w or pad_h:
                    arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                                 mode="constant", constant_values=0)
                    arr[:, width:, :] = background
                    arr[height:, :, :] = background
                proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "slots": [s["slot"] for s in structure_plan["slots"]],
            "shots": [s["shot"] for s in structure_plan["slots"]],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


_ANIMATIC_ASPECTS = {
    "9:16": (540, 960),
    "16:9": (960, 540),
    "1:1": (720, 720),
}


def vo_word_budget_plan(script, target_seconds, aspect="9:16", wpm=150,
                        reading_wpm=180):
    """Gate a brief on its voiceover word budget.

    Model only (alirezarezvani/claude-skills video-studio study, MIT --
    nothing copied; original code): the director derives the aspect and
    the VO word budget from the target length before any scene is built
    (150 wpm spoken, 180 wpm reading). A script over budget is refused
    with the exact words to cut -- the last ``words_to_cut`` words of
    the script, named -- instead of speeding the voice up. Returns a
    plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "aspect": aspect,
            "target_seconds": target_seconds, "wpm": wpm,
            "local_only": True, "paid_routes": False}
    if not isinstance(script, str) or not script.strip():
        errors.append("script must be a non-empty string")
        return plan
    if not _scene_json_number(target_seconds) \
            or not 2 <= float(target_seconds) <= 600:
        errors.append("target_seconds must be 2..600")
        return plan
    dims = _ANIMATIC_ASPECTS.get(aspect) if isinstance(aspect, str) \
        else None
    if dims is None:
        errors.append("aspect must be 9:16, 16:9 or 1:1")
        return plan
    if not _scene_json_number(wpm) or not 60 <= float(wpm) <= 300:
        errors.append("wpm must be 60..300")
        return plan
    if not _scene_json_number(reading_wpm) \
            or not 60 <= float(reading_wpm) <= 400:
        errors.append("reading_wpm must be 60..400")
        return plan
    words = script.split()
    budget = int(float(target_seconds) * float(wpm) / 60.0)
    spoken = len(words) / float(wpm) * 60.0
    reading = len(words) / float(reading_wpm) * 60.0
    plan.update({"word_count": len(words), "word_budget": budget,
                 "spoken_seconds": round(spoken, 3),
                 "reading_seconds": round(reading, 3),
                 "width": dims[0], "height": dims[1]})
    if len(words) > budget:
        excess = len(words) - budget
        plan["words_to_cut"] = excess
        plan["cut_words"] = words[-excess:]
        errors.append(
            f"script is {len(words)} words, budget is {budget} at "
            f"{wpm} wpm for {target_seconds} s -- cut {excess} words")
        return plan
    plan["ok"] = True
    plan["headroom_words"] = budget - len(words)
    return plan


def upgrade_manifest_plan(shots, aspect="9:16", fps=24):
    """Plan the provider-neutral upgrade manifest for an animatic.

    Model only (alirezarezvani/claude-skills video-studio study, MIT --
    nothing copied; original code): every shot carries a prompt, a
    spoken line, a camera-intent sentence and a duration; shots marked
    ``upgrade`` stay greybox placeholders and must never carry a
    keyframe -- a greybox placeholder is never sent as a keyframe --
    while a code shot needs its first and last keyframes named. Shots
    tile one contiguous timeline from zero. Returns a plan; renders
    nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "aspect": aspect, "fps": fps,
            "local_only": True, "paid_routes": False,
            "network_routes": False}
    dims = _ANIMATIC_ASPECTS.get(aspect) if isinstance(aspect, str) \
        else None
    if dims is None:
        errors.append("aspect must be 9:16, 16:9 or 1:1")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not shots or not isinstance(shots, list):
        errors.append("at least one shot is required")
        return plan
    seen, rows, cursor, greybox = set(), [], 0.0, 0
    for shot in shots:
        sid = str(shot.get("id", "")).strip() \
            if isinstance(shot, dict) else ""
        if not sid or sid in seen:
            errors.append("shot ids must be unique and non-empty")
            return plan
        seen.add(sid)
        prompt = str(shot.get("prompt", "")).strip()
        say = str(shot.get("say", "")).strip()
        intent = str(shot.get("camera_intent", "")).strip()
        duration = shot.get("duration")
        if not prompt:
            errors.append(f"shot {sid} prompt is required")
            return plan
        if not say:
            errors.append(f"shot {sid} say line is required")
            return plan
        if not intent:
            errors.append(f"shot {sid} camera_intent is required")
            return plan
        if not _scene_json_number(duration) \
                or not 0 < float(duration) <= 30:
            errors.append(f"shot {sid} duration must be 0..30 s")
            return plan
        upgrade = bool(shot.get("upgrade", False))
        first = str(shot.get("first_keyframe", "") or "").strip()
        last = str(shot.get("last_keyframe", "") or "").strip()
        if upgrade:
            if first or last:
                errors.append(
                    f"shot {sid} is a greybox placeholder: a keyframe "
                    "must never be sent for it")
                return plan
            greybox += 1
        else:
            if not first or not last:
                errors.append(
                    f"shot {sid} needs first_keyframe and last_keyframe")
                return plan
        duration = float(duration)
        rows.append({"id": sid, "prompt": prompt, "say": say,
                     "camera_intent": intent, "duration": duration,
                     "start": round(cursor, 3),
                     "end": round(cursor + duration, 3),
                     "frames": int(round(duration * fps)),
                     "upgrade": upgrade,
                     "first_keyframe": first if not upgrade else "",
                     "last_keyframe": last if not upgrade else ""})
        cursor += duration
    plan["ok"] = True
    plan["shots"] = rows
    plan["shot_count"] = len(rows)
    plan["total_seconds"] = round(cursor, 3)
    plan["frames"] = sum(r["frames"] for r in rows)
    plan["greybox_count"] = greybox
    plan["width"], plan["height"] = dims
    return plan


def _animatic_wrap(draw, words, font, max_width):
    """Wrap words into lines that fit ``max_width`` (pixels)."""
    lines, line = [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _animatic_shot_at(manifest, t):
    """Return (shot, local_t) for absolute time ``t``."""
    duration = manifest["total_seconds"]
    t = min(max(float(t), 0.0), duration)
    for shot in manifest["shots"]:
        if shot["start"] <= t < shot["end"]:
            return shot, t - shot["start"]
    last = manifest["shots"][-1]
    return last, last["duration"]


def draw_animatic_frame(manifest, t):
    """Draw one frame of a greybox animatic at time ``t`` (seconds).

    Pure and deterministic: the same manifest and ``t`` always produce
    the same RGB array. The current shot is a labelled plate -- grey
    for an upgrade (greybox) shot, teal for a code shot -- with its
    camera intent underneath, the spoken line word by word at the
    bottom (past words lit, the current word amber, future words dim)
    and a progress bar. Raises ``ValueError`` when the manifest plan
    is not ``ok``.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(manifest, dict) or not manifest.get("ok"):
        errors = manifest.get("errors") if isinstance(manifest, dict) \
            else ["manifest must be a dict"]
        raise ValueError("animatic manifest not ok: " + "; ".join(errors))
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    width, height = manifest["width"], manifest["height"]
    shot, local_t = _animatic_shot_at(manifest, t)
    index = manifest["shots"].index(shot)
    fonts = {}

    def font_for(size):
        size = max(1, int(round(size)))
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    img = Image.new("RGB", (width, height), (35, 42, 51))
    draw = ImageDraw.Draw(img)
    chip = f"SHOT {index + 1}/{manifest['shot_count']} — {shot['id']}"
    chip_font = font_for(24)
    tw = draw.textlength(chip, font=chip_font)
    draw.rounded_rectangle([36, 36, 36 + tw + 28, 36 + 44], radius=11,
                           fill=(245, 235, 215))
    draw.text((36 + 14, 36 + 8), chip, fill=(31, 31, 31), font=chip_font)
    plate = [48, 150, width - 48, 640]
    if shot["upgrade"]:
        draw.rounded_rectangle(plate, radius=20, fill=(150, 150, 150),
                               outline=(200, 200, 200), width=3)
        tag_font = font_for(40)
        tag = "GREYBOX"
        tw = draw.textlength(tag, font=tag_font)
        draw.text(((width - tw) / 2, 300), tag, fill=(31, 31, 31),
                  font=tag_font)
        sub_font = font_for(24)
        sub_lines = _animatic_wrap(
            draw, "upgrade pending — placeholder only".split(),
            sub_font, plate[2] - plate[0] - 64)
        y = 360
        for line in sub_lines:
            tw = draw.textlength(line, font=sub_font)
            draw.text(((width - tw) / 2, y), line, fill=(60, 60, 60),
                      font=sub_font)
            y += 34
    else:
        draw.rounded_rectangle(plate, radius=20, fill=(31, 78, 95),
                               outline=(120, 180, 195), width=3)
        prompt_font = font_for(30)
        lines = _animatic_wrap(draw, shot["prompt"].split(),
                               prompt_font, plate[2] - plate[0] - 64)
        y = 300
        for line in lines:
            tw = draw.textlength(line, font=prompt_font)
            draw.text(((width - tw) / 2, y), line, fill=(245, 235, 215),
                      font=prompt_font)
            y += 44
    intent_font = font_for(22)
    lines = _animatic_wrap(draw, shot["camera_intent"].split(),
                           intent_font, width - 96)
    y = 668
    for line in lines:
        tw = draw.textlength(line, font=intent_font)
        draw.text(((width - tw) / 2, y), line, fill=(180, 188, 198),
                  font=intent_font)
        y += 32
    words = shot["say"].split()
    per_word = shot["duration"] / len(words)
    caption_font = font_for(28)
    cap_lines, line = [], []
    for i, word in enumerate(words):
        if line and draw.textlength(
                " ".join(w for w, _ in line + [(word, i)]),
                font=caption_font) > width - 96:
            cap_lines.append(line)
            line = []
        line.append((word, i))
    if line:
        cap_lines.append(line)
    y = 740
    for line_words in cap_lines:
        total_w = draw.textlength(
            " ".join(w for w, _ in line_words), font=caption_font)
        x = (width - total_w) / 2
        for word, wi in line_words:
            w_start = wi * per_word
            w_end = w_start + per_word
            if local_t >= w_end:
                fill = (245, 235, 215)
            elif local_t >= w_start:
                fill = (232, 163, 61)
            else:
                fill = (120, 128, 138)
            draw.text((x, y), word, fill=fill, font=caption_font)
            x += draw.textlength(word + " ", font=caption_font)
        y += 42
    bar_y = height - 60
    draw.rectangle([48, bar_y, width - 48, bar_y + 12], fill=(80, 88, 98))
    frac = min(max(float(t) / manifest["total_seconds"], 0.0), 1.0)
    draw.rectangle([48, bar_y, 48 + (width - 96) * frac, bar_y + 12],
                   fill=(232, 163, 61))
    return np.asarray(img)


def render_animatic(manifest, out_mp4, fps=24, overwrite=False):
    """Render a greybox animatic to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_animatic_frame` -- the same
    function a preview caller uses -- so the exported video is exactly
    what the preview shows. Frames stream to a local ffmpeg (libx264,
    yuv420p). Before encoding, the frame at the middle of the film is
    drawn twice and compared byte for byte, proving the render path is
    deterministic. A manifest plan that is not ``ok`` is rejected
    instead of rendering. Returns a JSON-serialisable report (frame
    count, output path and SHA-256). Refuses to overwrite *out_mp4*
    unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(manifest, dict) or not manifest.get("ok"):
        errors = manifest.get("errors") if isinstance(manifest, dict) \
            else ["manifest must be a dict"]
        raise ValueError("animatic manifest not ok: " + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != manifest["fps"]:
        raise ValueError("fps must match the manifest fps")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = manifest["width"], manifest["height"]
    duration = manifest["total_seconds"]
    total_frames = manifest["frames"]
    mid_t = duration / 2.0
    deterministic = draw_animatic_frame(
        manifest, mid_t).tobytes() == draw_animatic_frame(
            manifest, mid_t).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    background = (35, 42, 51)

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for shot in manifest["shots"]:
            for frame in range(shot["frames"]):
                arr = draw_animatic_frame(
                    manifest, shot["start"] + frame / fps)
                if pad_w or pad_h:
                    arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                                 mode="constant", constant_values=0)
                    arr[:, width:, :] = background
                    arr[height:, :, :] = background
                proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "shots": [s["id"] for s in manifest["shots"]],
            "greybox_count": manifest["greybox_count"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}

# ---------------------------------------------------------------------------
# Procedural style kits (cth9191/animate model, MIT -- model only,
# nothing copied; original code). A style is a plug-in: the story
# grammar, the timing and the renderer stay the same; the style
# supplies the drawing kit. One piece, one style, one hero (here a
# "spark") that gains a ray each beat; every format is laid out for
# its own shape, never cropped. Headless-browser / Node / ElevenLabs
# routes are excluded: the Pen renders with Pillow + NumPy + ffmpeg.
# ---------------------------------------------------------------------------

_STYLE_KIT_CATALOGUE = {
    "cut_paper": {
        "paper": (245, 235, 215),
        "inks": [(200, 120, 20), (160, 40, 40), (40, 110, 50)],
        "accent": (200, 120, 20), "texture": "torn", "boil": False,
        "line_weight": (2, 6)},
    "crosshatch": {
        "paper": (245, 232, 205), "inks": [(30, 40, 80)],
        "accent": (30, 40, 80), "texture": "hatch", "boil": True,
        "line_weight": (1, 5)},
    "riso": {
        "paper": (250, 246, 235),
        "inks": [(0, 120, 140), (200, 40, 90), (235, 170, 0)],
        "accent": (200, 40, 90), "texture": "halftone", "boil": False,
        "line_weight": (1, 4), "misregistration": (0, 6)},
    "sketchbook": {
        "paper": (250, 248, 240), "inks": [(60, 60, 60)],
        "accent": (200, 60, 40), "texture": "grain", "boil": False,
        "line_weight": (1, 6)},
    "math": {
        "paper": (12, 12, 16),
        "inks": [(232, 163, 61), (31, 120, 140)],
        "accent": (232, 163, 61), "texture": "grid", "boil": False,
        "line_weight": (1, 5)},
    "pixel": {
        "paper": (245, 235, 215),
        "inks": [(200, 120, 20), (30, 30, 90)],
        "accent": (200, 120, 20), "texture": "pixel", "boil": False,
        "line_weight": (1, 2), "pixel_scale": (2, 8)},
    "isometric": {
        "paper": (250, 250, 248), "inks": [(30, 30, 30)],
        "accent": (160, 40, 40), "texture": "iso", "boil": False,
        "line_weight": (1, 3)},
}

_STYLE_GRAMMAR_FORMATS = ("chronology", "mission", "explainer", "story")


def _style_rgb(value):
    """True when ``value`` is an RGB triple of ints 0..255."""
    return (isinstance(value, (list, tuple)) and len(value) == 3
            and all(isinstance(c, int) and not isinstance(c, bool)
                    and 0 <= c <= 255 for c in value))


def style_kit_plan(style, line_weight=None, seed=7, inks=None,
                   pixel_scale=4, misregistration=2):
    """Plan one procedural style kit (a drawing plug-in, not a render).

    Model only (cth9191/animate study, MIT -- nothing copied): the
    style supplies the palette, the texture and the line habits; the
    story grammar, timing and renderer stay shared. ``style`` must be
    one of the seven built-in kits (cut_paper, crosshatch, riso,
    sketchbook, math, pixel, isometric). ``line_weight`` must sit in
    the kit's own range; ``riso`` needs exactly three inks (the
    three-ink risograph print); ``pixel`` needs an integer
    ``pixel_scale`` 2..8 (drawn at the true low resolution, upscaled
    nearest-neighbour); ``misregistration`` 0..6 px applies to riso
    only. Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    entry = _STYLE_KIT_CATALOGUE.get(style) \
        if isinstance(style, str) else None
    if entry is None:
        errors.append(
            "style must be one of " + ", ".join(
                sorted(_STYLE_KIT_CATALOGUE)))
        return plan
    lo, hi = entry["line_weight"]
    if line_weight is None:
        line_weight = min(3, hi)
    if not isinstance(line_weight, int) or isinstance(line_weight, bool) \
            or not lo <= line_weight <= hi:
        errors.append(
            f"line_weight for {style} must be an integer {lo}..{hi}")
        return plan
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        errors.append("seed must be a non-negative integer")
        return plan
    if inks is None:
        inks = [tuple(c) for c in entry["inks"]]
    else:
        if not isinstance(inks, (list, tuple)) \
                or not all(_style_rgb(c) for c in inks):
            errors.append("inks must be a list of RGB triples")
            return plan
        inks = [tuple(c) for c in inks]
        if style == "riso" and len(inks) != 3:
            errors.append("riso needs exactly three inks")
            return plan
        if style != "riso" and not 1 <= len(inks) <= 4:
            errors.append(f"{style} needs 1..4 inks")
            return plan
    if style == "pixel":
        plo, phi = entry["pixel_scale"]
        if not isinstance(pixel_scale, int) \
                or isinstance(pixel_scale, bool) \
                or not plo <= pixel_scale <= phi:
            errors.append(
                f"pixel_scale for pixel must be an integer {plo}..{phi}")
            return plan
    else:
        pixel_scale = 1
    if style == "riso":
        mlo, mhi = entry["misregistration"]
        if not isinstance(misregistration, int) \
                or isinstance(misregistration, bool) \
                or not mlo <= misregistration <= mhi:
            errors.append(
                f"misregistration for riso must be an integer "
                f"{mlo}..{mhi}")
            return plan
    else:
        misregistration = 0
    plan["ok"] = True
    plan["kit"] = {
        "style": style, "paper": tuple(entry["paper"]),
        "inks": inks, "accent": tuple(entry["accent"]),
        "texture": entry["texture"], "boil": bool(entry["boil"]),
        "line_weight": line_weight, "seed": seed,
        "pixel_scale": pixel_scale, "misregistration": misregistration}
    return plan


def story_grammar_plan(format, beats, duration, hero, fps=24,
                       width=540, height=960):
    """Plan the story grammar for one style-kit piece.

    Model only (cth9191/animate study, MIT -- nothing copied): the
    grammar every piece follows -- one constant (the hero is named in
    every beat), colour means one thing (only the hero wears the
    accent), silence before the payoff (the beat right before the
    last must be silent), and the end is the start changed (the first
    and last beats carry different hero states). Beats tile one
    contiguous timeline from zero; their durations must sum to
    ``duration``. Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if format not in _STYLE_GRAMMAR_FORMATS:
        errors.append(
            "format must be one of " + ", ".join(
                _STYLE_GRAMMAR_FORMATS))
        return plan
    if not isinstance(hero, str) or not hero.strip():
        errors.append("hero must be a non-empty name")
        return plan
    hero = hero.strip()
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    if not _scene_json_number(duration) or not 2 <= float(duration) <= 120:
        errors.append("duration must be 2..120 s")
        return plan
    if not beats or not isinstance(beats, list) or len(beats) < 2:
        errors.append("at least two beats are required")
        return plan
    duration = float(duration)
    seen, rows, cursor = set(), [], 0.0
    for beat in beats:
        if not isinstance(beat, dict):
            errors.append("each beat must be a dict")
            return plan
        bid = str(beat.get("id", "")).strip()
        if not bid or bid in seen:
            errors.append("beat ids must be unique and non-empty")
            return plan
        seen.add(bid)
        text = str(beat.get("text", "")).strip()
        if not text:
            errors.append(f"beat {bid} text is required")
            return plan
        if hero.lower() not in text.lower():
            errors.append(
                f"beat {bid} must name the hero ({hero}): one constant")
            return plan
        state = str(beat.get("state", "")).strip()
        if not state:
            errors.append(f"beat {bid} state is required")
            return plan
        beat_duration = beat.get("duration")
        if not _scene_json_number(beat_duration) \
                or not 0 < float(beat_duration) <= 60:
            errors.append(f"beat {bid} duration must be 0..60 s")
            return plan
        silence = beat.get("silence", False)
        if not isinstance(silence, bool):
            errors.append(f"beat {bid} silence must be a boolean")
            return plan
        beat_duration = float(beat_duration)
        rows.append({"id": bid, "text": text, "state": state,
                     "silence": silence, "duration": beat_duration,
                     "start": round(cursor, 3),
                     "end": round(cursor + beat_duration, 3),
                     "frames": int(round(beat_duration * fps))})
        cursor += beat_duration
    if abs(cursor - duration) > 0.001:
        errors.append(
            f"beat durations sum to {cursor:.3f} s, not {duration:.3f} s")
        return plan
    if rows[0]["state"] == rows[-1]["state"]:
        errors.append(
            "the end must be the start changed: first and last beat "
            "states must differ")
        return plan
    if not rows[-2]["silence"]:
        errors.append(
            "silence before the payoff: the beat before the last "
            "must be silent")
        return plan
    plan["ok"] = True
    plan["format"] = format
    plan["hero"] = hero
    plan["beats"] = rows
    plan["beat_count"] = len(rows)
    plan["total_seconds"] = duration
    plan["frames"] = sum(r["frames"] for r in rows)
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = height
    return plan


def _style_beat_at(grammar, t):
    """Return (beat, local_t, index) for absolute time ``t``."""
    duration = grammar["total_seconds"]
    t = min(max(float(t), 0.0), duration)
    for index, beat in enumerate(grammar["beats"]):
        if beat["start"] <= t < beat["end"]:
            return beat, t - beat["start"], index
    last = grammar["beats"][-1]
    return last, last["duration"], len(grammar["beats"]) - 1


def _style_spark_rays(draw, cx, cy, r, rays, colour, width):
    """Draw ``rays`` rays out of a spark centre (one more per beat)."""
    import math

    for i in range(rays):
        angle = -math.pi / 2 + 2 * math.pi * i / max(rays, 1)
        x2 = cx + (r + 34) * math.cos(angle)
        y2 = cy + (r + 34) * math.sin(angle)
        x1 = cx + (r + 6) * math.cos(angle)
        y1 = cy + (r + 6) * math.sin(angle)
        draw.line([x1, y1, x2, y2], fill=colour, width=width)


def _style_jagged_disc(rng, cx, cy, r, jitter=8, points=18):
    """A torn-paper disc: radius jittered per vertex, seeded."""
    import math

    pts = []
    for i in range(points):
        angle = 2 * math.pi * i / points
        rr = r + rng.uniform(-jitter, jitter)
        pts.append((cx + rr * math.cos(angle), cy + rr * math.sin(angle)))
    return pts


def _style_halftone_disc(draw, cx, cy, r, angle_deg, spacing, dot_r,
                         colour):
    """Halftone screen: dots on a grid rotated by ``angle_deg``."""
    import math

    angle = math.radians(angle_deg)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    span = int(r * 1.5) + spacing
    for gx in range(-span, span + 1, spacing):
        for gy in range(-span, span + 1, spacing):
            rx = gx * cos_a - gy * sin_a
            ry = gx * sin_a + gy * cos_a
            if rx * rx + ry * ry <= r * r:
                x, y = cx + rx, cy + ry
                draw.ellipse([x - dot_r, y - dot_r, x + dot_r, y + dot_r],
                             fill=colour)


def draw_style_frame(kit, grammar, t):
    """Draw one frame of a style-kit piece at time ``t`` (seconds).

    Pure and deterministic: the same kit, grammar and ``t`` always
    produce the same RGB array. The scene is shared -- a spark hero
    that gains one ray each beat, a beat chip, the beat line at the
    bottom and a progress bar -- and each style draws it with its own
    kit: cut paper tears the disc and the caption band, crosshatch
    boils its ink line on 2s (the line changes every second frame),
    riso prints three halftone inks at their own angles with a small
    misregistration, sketchbook adds grain and graphite, math puts
    the spark on a colour-coded sine curve, pixel draws at the true
    low resolution and upscales nearest-neighbour, isometric seats
    the spark on a hairline slab. Raises ``ValueError`` when either
    plan is not ``ok``.
    """
    import math
    import random

    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(kit, dict) or not kit.get("ok") \
            or "kit" not in kit:
        errors = kit.get("errors") if isinstance(kit, dict) \
            else ["kit must be a dict"]
        raise ValueError("style kit not ok: " + "; ".join(errors))
    if not isinstance(grammar, dict) or not grammar.get("ok"):
        errors = grammar.get("errors") if isinstance(grammar, dict) \
            else ["grammar must be a dict"]
        raise ValueError("story grammar not ok: " + "; ".join(errors))
    if not _scene_json_number(t) or t < 0:
        raise ValueError("t must be a non-negative number")
    k = kit["kit"]
    style = k["style"]
    width, height = grammar["width"], grammar["height"]
    fps = grammar["fps"]
    beat, local_t, index = _style_beat_at(grammar, t)
    rng = random.Random(k["seed"] + index)
    fonts = {}

    def font_for(size):
        size = max(1, int(round(size)))
        if size not in fonts:
            try:
                fonts[size] = ImageFont.truetype(_SCENE_JSON_FONT, size)
            except (OSError, ValueError):
                fonts[size] = ImageFont.load_default()
        return fonts[size]

    if style == "pixel":
        scale = k["pixel_scale"]
        small_w, small_h = width // scale, height // scale
        small = Image.new("RGB", (small_w, small_h), k["paper"])
        sd = ImageDraw.Draw(small)
        scx, scy, sr = small_w // 2, small_h // 3, small_h // 12
        sd.ellipse([scx - sr, scy - sr, scx + sr, scy + sr],
                   fill=k["accent"])
        _style_spark_rays(sd, scx, scy, sr, 4 + index, k["accent"], 2)
        sd.rectangle([4, small_h - 18, small_w - 4, small_h - 4],
                     fill=k["inks"][0])
        img = small.resize((width, height), Image.NEAREST)
        draw = ImageDraw.Draw(img)
    else:
        img = Image.new("RGB", (width, height), k["paper"])
        draw = ImageDraw.Draw(img)
        cx, cy, r = width // 2, height // 3, 80
        rays = 4 + index
        if style == "cut_paper":
            shadow = _style_jagged_disc(rng, cx + 12, cy + 14, r)
            draw.polygon(shadow, fill=(180, 175, 160))
            disc = _style_jagged_disc(rng, cx, cy, r)
            draw.polygon(disc, fill=k["accent"])
            _style_spark_rays(draw, cx, cy, r, rays, k["inks"][1], 5)
            draw.polygon([(36, height - 170), (width - 36, height - 170),
                          (width - 36, height - 90), (36, height - 90)],
                         fill=(255, 250, 238))
        elif style == "crosshatch":
            # The ink line boils on 2s: it changes every second
            # frame, never inside a hold.
            frame = int(float(t) * fps)
            hold = frame // 2
            jx = ((hold * 7) % 5) - 2
            jy = ((hold * 11) % 5) - 2
            for yy in range(560, 700, 14):
                draw.line([40, yy, width - 40, yy - 90],
                          fill=k["inks"][0], width=2)
            draw.ellipse([cx - r + jx, cy - r + jy, cx + r + jx,
                          cy + r + jy], outline=k["inks"][0],
                         width=k["line_weight"])
            _style_spark_rays(draw, cx + jx, cy + jy, r, rays,
                              k["accent"], k["line_weight"])
        elif style == "riso":
            angles = (0, 15, 45)
            for i, ink in enumerate(k["inks"]):
                off = k["misregistration"] * (i - 1)
                _style_halftone_disc(draw, cx + off, cy, r, angles[i],
                                     11, 3, ink)
            draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26],
                         fill=k["accent"])
            _style_spark_rays(draw, cx, cy, 26, rays, k["accent"], 4)
        elif style == "sketchbook":
            for _ in range(400):
                gx = rng.randrange(width)
                gy = rng.randrange(height)
                draw.point((gx, gy), fill=(225, 222, 212))
            draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                         outline=k["inks"][0], width=k["line_weight"])
            _style_spark_rays(draw, cx, cy, r, rays, k["accent"], 4)
        elif style == "math":
            draw.line([60, 560, width - 60, 560], fill=k["inks"][0],
                      width=3)
            draw.line([60, 140, 60, 700], fill=k["inks"][1], width=3)
            curve = []
            for x in range(60, width - 59, 6):
                y = 480 + 120 * math.sin((x - 60) / 90.0)
                curve.append((x, y))
            draw.line(curve, fill=k["inks"][0], width=3)
            px = 60 + (width - 120) * min(
                max(local_t / beat["duration"], 0.0), 1.0)
            py = 480 + 120 * math.sin((px - 60) / 90.0)
            draw.ellipse([px - 12, py - 12, px + 12, py + 12],
                         fill=k["accent"])
            draw.text((width - 120, 150), "x", fill=k["inks"][0],
                      font=font_for(36))
            draw.text((76, 660), "y", fill=k["inks"][1],
                      font=font_for(36))
        elif style == "isometric":
            top = [(cx, cy - 120), (cx + 150, cy - 40), (cx, cy + 40),
                   (cx - 150, cy - 40)]
            left = [(cx - 150, cy - 40), (cx, cy + 40), (cx, cy + 140),
                    (cx - 150, cy + 60)]
            right = [(cx + 150, cy - 40), (cx, cy + 40), (cx, cy + 140),
                     (cx + 150, cy + 60)]
            draw.polygon(top, fill=(255, 255, 255),
                         outline=k["inks"][0])
            draw.polygon(left, fill=(235, 235, 230),
                         outline=k["inks"][0])
            draw.polygon(right, fill=(215, 215, 210),
                         outline=k["inks"][0])
            draw.ellipse([cx - 40, cy - 110, cx + 40, cy - 30],
                         fill=k["accent"])
            _style_spark_rays(draw, cx, cy - 70, 40, rays, k["accent"],
                              3)
            draw.line([cx - 150, cy - 40, cx, cy + 40],
                      fill=k["accent"], width=k["line_weight"])
        else:  # pragma: no cover - catalogue is closed
            raise ValueError(f"unknown style {style!r}")
    # Shared chrome: beat chip, beat line, progress bar.
    chip = f"{style.upper()}  BEAT {index + 1}/{grammar['beat_count']} " \
        f"— {beat['id']}"
    chip_font = font_for(22)
    tw = draw.textlength(chip, font=chip_font)
    chip_fill = (30, 30, 30) if style == "math" else (245, 235, 215)
    chip_bg = k["accent"] if style != "math" else (232, 163, 61)
    draw.rounded_rectangle([36, 36, 36 + tw + 28, 36 + 42], radius=10,
                           fill=chip_bg)
    draw.text((36 + 14, 36 + 7), chip, fill=chip_fill, font=chip_font)
    caption_fill = (245, 235, 215) if style == "math" else (30, 30, 30)
    cap_font = font_for(28)
    lines = _animatic_wrap(draw, beat["text"].split(), cap_font,
                           width - 96)
    y = height - 150
    for line in lines:
        tw = draw.textlength(line, font=cap_font)
        draw.text(((width - tw) / 2, y), line, fill=caption_fill,
                  font=cap_font)
        y += 40
    bar_y = height - 56
    draw.rectangle([48, bar_y, width - 48, bar_y + 12], fill=(190, 185, 170))
    frac = min(max(float(t) / grammar["total_seconds"], 0.0), 1.0)
    draw.rectangle([48, bar_y, 48 + (width - 96) * frac, bar_y + 12],
                   fill=k["accent"])
    return np.asarray(img)


def style_piece_frame_hash(kit, grammar, t):
    """SHA-256 of one style-kit frame (the kit-change check).

    A kit change that leaves a piece pixel-identical leaves this hash
    unchanged; any visible change moves it. Same inputs always give
    the same hash because :func:`draw_style_frame` is deterministic.
    """
    import hashlib

    return hashlib.sha256(
        draw_style_frame(kit, grammar, t).tobytes()).hexdigest()


def render_style_piece(kit, grammar, out_mp4, fps=24, overwrite=False):
    """Render a style-kit piece to an MP4, locally and deterministically.

    Every frame is produced by :func:`draw_style_frame` -- the same
    function a preview caller uses -- so the exported video is exactly
    what the preview shows. Frames stream to a local ffmpeg (libx264,
    yuv420p). Before encoding, the frame at the middle of the film is
    drawn twice and compared byte for byte, proving the render path is
    deterministic. A kit or grammar plan that is not ``ok`` is rejected
    instead of rendering. Returns a JSON-serialisable report (frame
    count, output path and SHA-256). Refuses to overwrite *out_mp4*
    unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(kit, dict) or not kit.get("ok") or "kit" not in kit:
        errors = kit.get("errors") if isinstance(kit, dict) \
            else ["kit must be a dict"]
        raise ValueError("style kit not ok: " + "; ".join(errors))
    if not isinstance(grammar, dict) or not grammar.get("ok"):
        errors = grammar.get("errors") if isinstance(grammar, dict) \
            else ["grammar must be a dict"]
        raise ValueError("story grammar not ok: " + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != grammar["fps"]:
        raise ValueError("fps must match the grammar fps")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = grammar["width"], grammar["height"]
    duration = grammar["total_seconds"]
    total_frames = grammar["frames"]
    mid_t = duration / 2.0
    deterministic = draw_style_frame(
        kit, grammar, mid_t).tobytes() == draw_style_frame(
            kit, grammar, mid_t).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    background = kit["kit"]["paper"]

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            arr = draw_style_frame(kit, grammar, frame / fps)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = background
                arr[height:, :, :] = background
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration), "frames": total_frames,
            "style": kit["kit"]["style"],
            "format": grammar["format"],
            "beats": [b["id"] for b in grammar["beats"]],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Scrub-driven pieces (oil-oil/oil-motion study, MIT -- model only).
#
# oil-motion turns a continuous motion into frames and maps an input
# (scroll, pointer, drag, touch, device orientation, audio, data or
# state) onto the animation progress: the same input position always
# shows the same frame, the motion plays forwards and backwards, and
# it can stop at any position. The AI-video generation route (paid
# ZenMux / MiniMax) is excluded: the Pen draws its own frames in
# code, so every frame is a pure function of progress -- preview and
# export can never disagree. The model kept here: (1) a concept
# contract locked before any frame is drawn (subject, style, motion,
# background ownership, driver, time control, continuity); (2)
# keyframes confirmed first -- start, middle, end -- with the motion
# between them; (3) a frame QC pass that trims head/tail pauses and
# refuses duplicate or flashing frames; (4) the input mapped onto
# progress, with a static fallback when there is no input or the
# viewer asked for reduced motion.
# ---------------------------------------------------------------------------

#: The eight input drivers oil-motion maps onto animation progress.
SCRUB_DRIVERS = ("scroll", "pointer", "drag", "touch", "orientation",
                 "audio", "data", "state")

#: How time is controlled: scrub (input position is the progress),
#: segment (input triggers one played segment), auto (plays by time).
SCRUB_TIME_CONTROLS = ("scrub", "segment", "auto")

#: What a page shows when there is no input, the asset fails to load,
#: or the viewer asked for reduced motion.
_SCRUB_FALLBACKS = ("static_first_frame", "static_last_frame", "blank")

#: Palette for the exploded-view parts (top to bottom).
_SCRUB_PART_COLOURS = ((200, 90, 60), (230, 160, 60), (90, 140, 120),
                       (70, 110, 160), (150, 110, 170), (120, 120, 110))


def _scrub_nonempty_strings(value):
    """True when ``value`` is a non-empty list of non-empty strings."""
    return (isinstance(value, (list, tuple)) and len(value) > 0
            and all(isinstance(v, str) and v.strip() for v in value))


def concept_contract_plan(subject, style, motion, background_owner,
                          driver, time_control, continuity,
                          fallback="static_first_frame"):
    """Lock the concept contract for one scrub-driven animation.

    Model only (oil-oil/oil-motion study, MIT -- nothing copied):
    nothing is drawn until the contract is locked -- the subject and
    the traits that must never change (``subject["identity"]``), the
    parts that come apart in the exploded view (``subject["parts"]``,
    2..6, top to bottom), the style, the motion, who owns the
    background (``baked`` -- the scene is burned into the frames --
    or ``separate`` -- the page owns it), the input driver, the time
    control, and the continuity requirements. ``fallback`` says what
    a page shows with no input or reduced motion. Returns a plan;
    renders nothing. A missing or invalid field is refused and named.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(subject, dict):
        errors.append("subject must be a dict with name, identity, parts")
        return plan
    name = subject.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("subject name must be a non-empty string")
        return plan
    if not _scrub_nonempty_strings(subject.get("identity")):
        errors.append(
            "subject identity must be a non-empty list of traits that "
            "must not change")
        return plan
    parts = subject.get("parts")
    if not _scrub_nonempty_strings(parts) or not 2 <= len(parts) <= 6:
        errors.append("subject parts must be 2..6 non-empty part names")
        return plan
    if len({p.strip() for p in parts}) != len(parts):
        errors.append("subject parts must be unique")
        return plan
    if not isinstance(style, str) or not style.strip():
        errors.append("style must be a non-empty string")
        return plan
    if not isinstance(motion, str) or not motion.strip():
        errors.append("motion must be a non-empty string")
        return plan
    if background_owner not in ("baked", "separate"):
        errors.append("background_owner must be baked or separate")
        return plan
    if driver not in SCRUB_DRIVERS:
        errors.append("driver must be one of " + ", ".join(SCRUB_DRIVERS))
        return plan
    if time_control not in SCRUB_TIME_CONTROLS:
        errors.append("time_control must be one of "
                      + ", ".join(SCRUB_TIME_CONTROLS))
        return plan
    if not _scrub_nonempty_strings(continuity):
        errors.append(
            "continuity must be a non-empty list of things that must "
            "stay consistent across frames")
        return plan
    if fallback not in _SCRUB_FALLBACKS:
        errors.append("fallback must be one of "
                      + ", ".join(_SCRUB_FALLBACKS))
        return plan
    plan["ok"] = True
    plan["contract"] = {
        "subject": {"name": name.strip(),
                    "identity": [v.strip() for v in subject["identity"]],
                    "parts": [p.strip() for p in parts]},
        "style": style.strip(), "motion": motion.strip(),
        "background_owner": background_owner, "driver": driver,
        "time_control": time_control,
        "continuity": [v.strip() for v in continuity],
        "fallback": fallback}
    return plan


def scrub_timeline_plan(keyframes, duration, fps=24, width=540,
                        height=960):
    """Plan the scrub timeline: keyframes first, motion between them.

    Model only (oil-oil/oil-motion study, MIT -- nothing copied):
    the start, middle and end states are confirmed before any frame
    is drawn, so ``keyframes`` needs at least three entries -- the
    first at progress 0.0 and the last at 1.0, strictly increasing in
    between. Each keyframe names a ``state`` and a ``label``. The
    frame QC rules are applied here, not after rendering: two adjacent
    keyframes may not share a state (a duplicate-frame span), and the
    head/tail pauses are trimmed by forcing the endpoints to exactly
    0.0 and 1.0. Returns a plan with one segment per keyframe pair;
    renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not _scene_json_number(duration) or not 2 <= float(duration) <= 30:
        errors.append("duration must be 2..30 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    if not isinstance(keyframes, list) or len(keyframes) < 3:
        errors.append(
            "at least three keyframes are required: start, middle, end")
        return plan
    duration = float(duration)
    rows = []
    for keyframe in keyframes:
        if not isinstance(keyframe, dict):
            errors.append("each keyframe must be a dict")
            return plan
        progress = keyframe.get("progress")
        if not _scene_json_number(progress) \
                or not 0.0 <= float(progress) <= 1.0:
            errors.append("keyframe progress must be 0..1")
            return plan
        state = str(keyframe.get("state", "")).strip()
        if not state:
            errors.append("keyframe state is required")
            return plan
        label = str(keyframe.get("label", "")).strip()
        if not label:
            errors.append(f"keyframe {state} label is required")
            return plan
        rows.append({"progress": float(progress), "state": state,
                     "label": label})
    if rows[0]["progress"] != 0.0:
        errors.append("the first keyframe must be at progress 0.0")
        return plan
    if rows[-1]["progress"] != 1.0:
        errors.append("the last keyframe must be at progress 1.0")
        return plan
    for prev, cur in zip(rows, rows[1:]):
        if cur["progress"] <= prev["progress"]:
            errors.append(
                "keyframe progress must strictly increase "
                f"({prev['progress']} then {cur['progress']})")
            return plan
        if cur["state"] == prev["state"]:
            errors.append(
                "adjacent keyframes must not share a state "
                f"({cur['state']} repeats: duplicate-frame span)")
            return plan
    segments = []
    for prev, cur in zip(rows, rows[1:]):
        span = cur["progress"] - prev["progress"]
        segments.append({"from_state": prev["state"],
                         "to_state": cur["state"],
                         "from_progress": prev["progress"],
                         "to_progress": cur["progress"],
                         "duration": round(span * duration, 3),
                         "frames": int(round(span * duration * fps))})
    plan["ok"] = True
    plan["keyframes"] = rows
    plan["segments"] = segments
    plan["total_seconds"] = duration
    plan["frames"] = int(round(duration * fps))
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = height
    return plan


def _scrub_keyframe_at(timeline, progress):
    """Return (keyframe, index, local progress) for ``progress`` 0..1.

    The keyframe is the last one reached at this progress -- the
    state the piece is in while its segment plays -- so progress
    0.5 shows the 0.5 keyframe ("opening"), not the 1.0 one. The
    local progress is the position inside the segment from this
    keyframe to the next (1.0 on the last keyframe).
    """
    progress = min(max(float(progress), 0.0), 1.0)
    rows = timeline["keyframes"]
    index = 0
    for i, row in enumerate(rows):
        if row["progress"] <= progress:
            index = i
        else:
            break
    row = rows[index]
    if index == len(rows) - 1:
        return row, index, 1.0
    nxt = rows[index + 1]
    span = nxt["progress"] - row["progress"]
    local = (progress - row["progress"]) / span if span else 0.0
    return row, index, local


def draw_scrub_frame(contract, timeline, progress):
    """Draw one frame of a scrub-driven piece at ``progress`` (0..1).

    Pure and deterministic: the same contract, timeline and progress
    always produce the same RGB array, so scrubbing backwards over
    the same positions replays exactly the same frames -- the input
    position *is* the frame. The scene is an exploded view of the
    contract subject: its parts sit assembled at progress 0 and
    separate vertically as progress grows, each part labelled with
    its name and number. A scroll rail on the right carries a tick
    per keyframe and a thumb at the current progress; the bottom chip
    names the current keyframe state and label, and the progress
    percentage sits beside the thumb. Raises ``ValueError`` when
    either plan is not ``ok`` or progress is outside 0..1.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(contract, dict) or not contract.get("ok") \
            or "contract" not in contract:
        errors = contract.get("errors") if isinstance(contract, dict) \
            else ["contract must be a dict"]
        raise ValueError("concept contract not ok: " + "; ".join(errors))
    if not isinstance(timeline, dict) or not timeline.get("ok"):
        errors = timeline.get("errors") if isinstance(timeline, dict) \
            else ["timeline must be a dict"]
        raise ValueError("scrub timeline not ok: " + "; ".join(errors))
    if not _scene_json_number(progress) \
            or not 0.0 <= float(progress) <= 1.0:
        raise ValueError("progress must be 0..1")
    progress = float(progress)
    c = contract["contract"]
    parts = c["subject"]["parts"]
    width, height = timeline["width"], timeline["height"]
    paper = (250, 246, 236)
    ink = (40, 40, 44)
    cream = (250, 246, 236)
    accent = (200, 90, 60)
    keyframe, index, local = _scrub_keyframe_at(timeline, progress)
    fonts = {}

    def font_for(size, bold=False):
        size = max(1, int(round(size)))
        key = (size, bold)
        if key not in fonts:
            path = _SCENE_JSON_FONT.replace("DejaVuSans.ttf",
                                            "DejaVuSans-Bold.ttf") \
                if bold else _SCENE_JSON_FONT
            try:
                fonts[key] = ImageFont.truetype(path, size)
            except (OSError, ValueError):
                fonts[key] = ImageFont.load_default()
        return fonts[key]

    img = Image.new("RGB", (width, height), paper)
    draw = ImageDraw.Draw(img)
    # Title: subject name + driver, top left.
    draw.text((28, 26), c["subject"]["name"], font=font_for(26, True),
              fill=ink)
    draw.text((28, 58), f"{c['driver']} drives the progress",
              font=font_for(16), fill=(110, 105, 95))
    # Exploded view: parts separate vertically with progress.
    count = len(parts)
    part_h, gap0, spread = 62, 10, 58
    total_h = count * part_h + (count - 1) * (gap0 + progress * spread)
    top = 300 - total_h // 2
    for i, part in enumerate(parts):
        y0 = top + i * (part_h + gap0 + progress * spread)
        y1 = y0 + part_h
        w = 300 - i * 16
        x0 = (width - 90 - w) // 2
        x1 = x0 + w
        colour = _SCRUB_PART_COLOURS[i % len(_SCRUB_PART_COLOURS)]
        draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=colour,
                               outline=ink, width=3)
        badge = f"{i + 1:02d}"
        draw.text((x0 + 14, y0 + 18), badge, font=font_for(20, True),
                  fill=(255, 255, 255))
        # Leader line + part name, right of the part.
        draw.line([(x1 + 4, y0 + part_h // 2),
                   (x1 + 26, y0 + part_h // 2)], fill=ink, width=2)
        draw.text((x1 + 30, y0 + part_h // 2 - 10), part,
                  font=font_for(17, True), fill=ink)
    # Scroll rail: right edge, one tick per keyframe, thumb at progress.
    rail_x, rail_top, rail_bottom = width - 28, 130, 760
    draw.line([(rail_x, rail_top), (rail_x, rail_bottom)], fill=ink,
              width=4)
    for row in timeline["keyframes"]:
        ty = rail_top + row["progress"] * (rail_bottom - rail_top)
        draw.line([(rail_x - 9, ty), (rail_x + 9, ty)], fill=ink, width=3)
        draw.text((rail_x - 14, ty - 9), row["state"],
                  font=font_for(13), fill=(110, 105, 95), anchor="ra")
    thumb_y = rail_top + progress * (rail_bottom - rail_top)
    draw.ellipse([rail_x - 12, thumb_y - 12, rail_x + 12, thumb_y + 12],
                 fill=accent, outline=(255, 255, 255), width=3)
    # Progress % sits in the title zone (top right): the thumb passes
    # the tick labels and the part names, so no readout may ride it.
    draw.text((width - 28, 52), f"{round(progress * 100)}%",
              font=font_for(22, True), fill=ink, anchor="ra")
    # Bottom chip: current keyframe state + label (cream on dark --
    # never dark text on a dark chip).
    chip = [28, 830, width - 28, 920]
    draw.rounded_rectangle(chip, radius=14, fill=ink)
    state_text = f"{keyframe['state']}  ·  {keyframe['label']}"
    lines = _animatic_wrap(
        draw, state_text.split(), font_for(18, True), chip[2] - chip[0] - 32)
    y = chip[1] + 12
    for line in lines[:2]:
        draw.text((chip[0] + 16, y), line, font=font_for(18, True),
                  fill=cream)
        y += 26
    draw.text((28, 934), "same input position = same frame",
              font=font_for(14), fill=(110, 105, 95))
    return np.asarray(img)


def scrub_piece_frame_hash(contract, timeline, progress):
    """SHA-256 of one scrub frame (the contract-change check).

    A contract or timeline change that leaves the piece
    pixel-identical leaves this hash unchanged; any visible change
    moves it. Same inputs always give the same hash because
    :func:`draw_scrub_frame` is deterministic.
    """
    import hashlib

    return hashlib.sha256(
        draw_scrub_frame(contract, timeline, progress).tobytes()
        ).hexdigest()


def render_scrub_piece(contract, timeline, out_mp4, fps=24,
                       overwrite=False):
    """Render a scrub-driven piece to an MP4, locally and deterministically.

    The film sweeps the input progress from 0 to 1 over the timeline
    duration, so the exported video is the scrub played end to end.
    Every frame is produced by :func:`draw_scrub_frame` -- the same
    function a preview caller uses -- so the exported video is exactly
    what scrubbing shows. Frames stream to a local ffmpeg (libx264,
    yuv420p). Before encoding, the frame at the middle progress is
    drawn twice and compared byte for byte, proving the render path
    is deterministic. A contract or timeline plan that is not ``ok``
    is rejected instead of rendering. Returns a JSON-serialisable
    report (frame count, output path and SHA-256). Refuses to
    overwrite *out_mp4* unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(contract, dict) or not contract.get("ok") \
            or "contract" not in contract:
        errors = contract.get("errors") if isinstance(contract, dict) \
            else ["contract must be a dict"]
        raise ValueError("concept contract not ok: " + "; ".join(errors))
    if not isinstance(timeline, dict) or not timeline.get("ok"):
        errors = timeline.get("errors") if isinstance(timeline, dict) \
            else ["timeline must be a dict"]
        raise ValueError("scrub timeline not ok: " + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != timeline["fps"]:
        raise ValueError("fps must match the timeline fps")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = timeline["width"], timeline["height"]
    total_frames = timeline["frames"]
    deterministic = draw_scrub_frame(
        contract, timeline, 0.5).tobytes() == draw_scrub_frame(
            contract, timeline, 0.5).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            progress = frame / (total_frames - 1) \
                if total_frames > 1 else 0.0
            arr = draw_scrub_frame(contract, timeline, progress)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = (250, 246, 236)
                arr[height:, :, :] = (250, 246, 236)
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(timeline["total_seconds"]),
            "frames": total_frames,
            "subject": contract["contract"]["subject"]["name"],
            "driver": contract["contract"]["driver"],
            "time_control": contract["contract"]["time_control"],
            "states": [k["state"] for k in timeline["keyframes"]],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


#: Count-up graph themes (artemnovitckii/claude-animation-skills
#: ``/graph`` study, MIT -- model only): black on white, or white
#: on black. No other theme is offered, so the reel can never drift
#: into a third look halfway through.
GRAPH_THEMES = ("light", "dark")

#: Instagram safe-area fractions for a 9:16 reel: the top band holds
#: the profile bar and the bottom band the caption and action row,
#: so nothing the reel needs to be read may sit in either band. The
#: same fractions are drawn on the contact sheet.
GRAPH_SAFE_TOP_FRAC = 0.14
GRAPH_SAFE_BOTTOM_FRAC = 0.14


def _graph_format_value(value):
    """Format a count-up value the way a reel caption would.

    1,200 -> ``"1.2K"``, 100,000 -> ``"100K"``, 2,400,000 -> ``"2.4M"``;
    small values stay plain (``"42"``). Trailing ``.0`` is trimmed so
    the big number never reads ``"100.0K"``.
    """
    value = float(value)
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:g}M"
    if abs(value) >= 1_000:
        return f"{value / 1_000:g}K"
    if value == int(value):
        return str(int(value))
    return f"{value:g}"


def graph_countup_plan(points, duration, fps=24, theme="light",
                       caption="", width=540, height=960):
    """Plan a spec-driven count-up graph reel (``/graph`` model).

    Model only (artemnovitckii/claude-animation-skills study, MIT --
    nothing copied): the reel is driven by a small spec -- a list of
    ``{"label": ..., "value": ...}`` points, a target duration, a
    theme and one caption line -- and the line draws itself while
    one big number counts up with its tip, ending on the last value.
    Values must be strictly increasing: a count-up reel tells a
    growth story, so a flat or falling series is refused and named.
    The plot, the big number and the caption are all placed inside
    the Instagram safe area (top/bottom 14% kept clear); a layout
    that would push any of them into the UI bands is refused.
    Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(points, list) or not 2 <= len(points) <= 12:
        errors.append("points must be a list of 2..12 label/value rows")
        return plan
    if not _scene_json_number(duration) or not 2 <= float(duration) <= 30:
        errors.append("duration must be 2..30 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if theme not in GRAPH_THEMES:
        errors.append("theme must be light or dark")
        return plan
    if not isinstance(caption, str) or len(caption) > 80:
        errors.append("caption must be a string of at most 80 characters")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    labels = []
    values = []
    for row in points:
        if not isinstance(row, dict):
            errors.append("each point must be a dict with label and value")
            return plan
        label = row.get("label")
        if not isinstance(label, str) or not label.strip():
            errors.append("point label must be a non-empty string")
            return plan
        value = row.get("value")
        if not _scene_json_number(value):
            errors.append(f"point {label!r} value must be a number")
            return plan
        labels.append(label.strip())
        values.append(float(value))
    if len(set(labels)) != len(labels):
        errors.append("point labels must be unique")
        return plan
    if any(values[i] >= values[i + 1] for i in range(len(values) - 1)):
        errors.append(
            "point values must be strictly increasing: a count-up reel "
            "ends higher than it starts")
        return plan
    duration = float(duration)
    safe_top = round(height * GRAPH_SAFE_TOP_FRAC)
    safe_bottom = height - round(height * GRAPH_SAFE_BOTTOM_FRAC)
    plot = {"x0": 44, "x1": width - 44, "y0": safe_top + 36,
            "y1": safe_bottom - 220}
    if plot["y1"] - plot["y0"] < 120:
        errors.append(
            "canvas too short for a plot inside the safe area")
        return plan
    vmin, vmax = values[0], values[-1]
    pad = (vmax - vmin) * 0.1 or 1.0
    lo, hi = vmin - pad, vmax + pad
    count = len(points)
    rows = []
    for i, (label, value) in enumerate(zip(labels, values)):
        frac = i / (count - 1)
        x = plot["x0"] + frac * (plot["x1"] - plot["x0"])
        y = plot["y1"] - (value - lo) / (hi - lo) \
            * (plot["y1"] - plot["y0"])
        rows.append({"label": label, "value": value,
                     "formatted": _graph_format_value(value),
                     "x": x, "y": y, "t": frac * duration})
    plan["ok"] = True
    plan["points"] = rows
    plan["duration"] = duration
    plan["fps"] = fps
    plan["frames"] = int(round(duration * fps))
    plan["theme"] = theme
    plan["caption"] = caption.strip()
    plan["width"] = width
    plan["height"] = height
    plan["plot"] = plot
    plan["safe_top"] = safe_top
    plan["safe_bottom"] = safe_bottom
    plan["final_value"] = values[-1]
    plan["final_formatted"] = _graph_format_value(values[-1])
    return plan


def safe_area_contact_sheet_plan(frame_times, duration, fps=24,
                                 cols=3, width=540, height=960):
    """Plan a contact sheet that checks a reel against the safe area.

    Model only (artemnovitckii/claude-animation-skills study, MIT --
    nothing copied): every quick skill ships a contact sheet with
    Instagram's safe area marked, so the sheet is the reel's QA
    artefact, not a thumbnail gallery. ``frame_times`` are the
    sampled seconds, strictly increasing and inside the duration;
    each cell is a 180x320 thumbnail of the frame at that time with
    the top/bottom 14% UI bands marked in red and its time printed
    underneath. Returns a plan with the sheet geometry; renders
    nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(frame_times, list) or not 1 <= len(frame_times) <= 24:
        errors.append("frame_times must be a list of 1..24 sample times")
        return plan
    if not _scene_json_number(duration) or not 0 < float(duration) <= 30:
        errors.append("duration must be 0..30 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(cols, int) or isinstance(cols, bool) \
            or not 1 <= cols <= 6:
        errors.append("cols must be 1..6")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    duration = float(duration)
    times = []
    for t in frame_times:
        if not _scene_json_number(t) or not 0.0 <= float(t) <= duration:
            errors.append(
                f"sample time {t!r} must be inside 0..{duration:g} s")
            return plan
        times.append(float(t))
    if any(times[i] >= times[i + 1] for i in range(len(times) - 1)):
        errors.append("frame_times must be strictly increasing")
        return plan
    thumb_w, thumb_h, gap, margin, header = 180, 320, 8, 8, 46
    label_h = 22
    rows = (len(times) + cols - 1) // cols
    sheet_w = margin * 2 + cols * thumb_w + (cols - 1) * gap
    sheet_h = margin * 2 + header + rows * (thumb_h + label_h) \
        + (rows - 1) * gap
    cells = []
    for i, t in enumerate(times):
        r, c = divmod(i, cols)
        x = margin + c * (thumb_w + gap)
        y = margin + header + r * (thumb_h + label_h + gap)
        cells.append({"t": t, "x": x, "y": y,
                      "safe_top_y": y + round(
                          thumb_h * GRAPH_SAFE_TOP_FRAC),
                      "safe_bottom_y": y + thumb_h - round(
                          thumb_h * GRAPH_SAFE_BOTTOM_FRAC)})
    plan["ok"] = True
    plan["frame_times"] = times
    plan["duration"] = duration
    plan["fps"] = fps
    plan["cols"] = cols
    plan["rows"] = rows
    plan["thumb_w"] = thumb_w
    plan["thumb_h"] = thumb_h
    plan["sheet_w"] = sheet_w
    plan["sheet_h"] = sheet_h
    plan["cells"] = cells
    plan["safe_top_frac"] = GRAPH_SAFE_TOP_FRAC
    plan["safe_bottom_frac"] = GRAPH_SAFE_BOTTOM_FRAC
    return plan


def _graph_value_at(plan, t):
    """Interpolated value (and tip position) at time ``t``.

    The tip travels point to point at an even pace: the line is
    fully drawn at the last point exactly when ``t`` reaches the
    duration, so the count-up and the line always agree.
    """
    rows = plan["points"]
    duration = plan["duration"]
    if t <= 0:
        return rows[0]["value"], rows[0]["x"], rows[0]["y"]
    if t >= duration:
        return rows[-1]["value"], rows[-1]["x"], rows[-1]["y"]
    frac = t / duration
    seg = frac * (len(rows) - 1)
    i = min(int(seg), len(rows) - 2)
    local = seg - i
    a, b = rows[i], rows[i + 1]
    value = a["value"] + local * (b["value"] - a["value"])
    return value, a["x"] + local * (b["x"] - a["x"]), \
        a["y"] + local * (b["y"] - a["y"])


def draw_graph_frame(plan, t):
    """Draw one frame of a count-up graph reel at time ``t``.

    Pure and deterministic: the same plan and time always produce
    the same RGB array. The line draws itself from the first point
    to the tip, the big number at the bottom counts up with the tip
    (formatted as ``1.2K`` / ``100K``), and the caption sits under
    it -- plot, number and caption all inside the Instagram safe
    area, so the reel is readable under the app's own UI. Raises
    ``ValueError`` when the plan is not ``ok`` or ``t`` is outside
    0..duration.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "points" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("graph count-up plan not ok: "
                         + "; ".join(errors))
    if not _scene_json_number(t) \
            or not 0.0 <= float(t) <= plan["duration"]:
        raise ValueError("t must be inside 0..duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    plot = plan["plot"]
    if plan["theme"] == "dark":
        bg, ink, faint, grid = (12, 12, 12), (245, 245, 245), \
            (140, 140, 140), (44, 44, 44)
        accent = (96, 165, 250)
    else:
        bg, ink, faint, grid = (255, 255, 255), (18, 18, 18), \
            (120, 120, 120), (232, 232, 232)
        accent = (37, 99, 235)
    fonts = {}

    def font_for(size, bold=False):
        size = max(1, int(round(size)))
        key = (size, bold)
        if key not in fonts:
            path = _SCENE_JSON_FONT.replace("DejaVuSans.ttf",
                                            "DejaVuSans-Bold.ttf") \
                if bold else _SCENE_JSON_FONT
            try:
                fonts[key] = ImageFont.truetype(path, size)
            except (OSError, ValueError):
                fonts[key] = ImageFont.load_default()
        return fonts[key]

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    value, tip_x, tip_y = _graph_value_at(plan, t)
    rows = plan["points"]
    # Title: the story in one line, top left, inside the safe area
    # with clear air under the top UI band.
    draw.text((28, plan["safe_top"] + 20),
              f"0 to {plan['final_formatted']}",
              font=font_for(24, True), fill=ink)
    draw.text((28, plan["safe_top"] + 52), "counted up, point by point",
              font=font_for(16), fill=faint)
    # Grid: three faint lines with the value each one stands for.
    for frac, label in ((0.25, None), (0.5, None), (0.75, None)):
        gy = plot["y1"] - frac * (plot["y1"] - plot["y0"])
        draw.line([(plot["x0"], gy), (plot["x1"], gy)], fill=grid,
                  width=1)
    # Baseline.
    draw.line([(plot["x0"], plot["y1"]), (plot["x1"], plot["y1"])],
              fill=faint, width=2)
    # The line so far: full segments plus the partial one to the tip.
    drawn = [(rows[0]["x"], rows[0]["y"])]
    frac = t / plan["duration"]
    seg = frac * (len(rows) - 1)
    for i in range(1, min(int(seg), len(rows) - 1) + 1):
        drawn.append((rows[i]["x"], rows[i]["y"]))
    if (tip_x, tip_y) != drawn[-1]:
        drawn.append((tip_x, tip_y))
    if len(drawn) >= 2:
        draw.line(drawn, fill=accent, width=5, joint="curve")
    # Point dots for the points already reached.
    for i, row in enumerate(rows):
        if row["t"] <= t + 1e-9:
            draw.ellipse([row["x"] - 5, row["y"] - 5,
                          row["x"] + 5, row["y"] + 5],
                         fill=bg, outline=accent, width=3)
    # First/last labels sit above their dots, inside the plot.
    draw.text((rows[0]["x"], rows[0]["y"] - 30), rows[0]["label"],
              font=font_for(15, True), fill=faint, anchor="mm")
    draw.text((rows[-1]["x"], rows[-1]["y"] - 30),
              rows[-1]["label"], font=font_for(15, True), fill=faint,
              anchor="mm")
    # Tip: halo + solid dot + white ring, so it reads at any size.
    draw.ellipse([tip_x - 16, tip_y - 16, tip_x + 16, tip_y + 16],
                 outline=accent, width=2)
    draw.ellipse([tip_x - 9, tip_y - 9, tip_x + 9, tip_y + 9],
                 fill=accent, outline=(255, 255, 255), width=2)
    # Big number: the value at the tip, bottom left, inside the
    # safe area; the caption sits under it, never in the UI band.
    big_y = plan["safe_bottom"] - 150
    draw.text((28, big_y), _graph_format_value(value),
              font=font_for(64, True), fill=ink)
    draw.text((28, big_y + 84), plan["points"][-1]["label"]
              + "  ·  " + plan["final_formatted"] + " total",
              font=font_for(18), fill=faint)
    if plan["caption"]:
        lines = _animatic_wrap(draw, plan["caption"].split(),
                               font_for(18, True), width - 56)
        cy = big_y + 116
        for line in lines[:1]:
            draw.text((28, cy), line, font=font_for(18, True),
                      fill=ink)
    return np.asarray(img)


def graph_frame_hash(plan, t):
    """SHA-256 of one graph frame (the spec-change check).

    A spec change that leaves the reel pixel-identical leaves this
    hash unchanged; any visible change moves it. Same inputs always
    give the same hash because :func:`draw_graph_frame` is
    deterministic.
    """
    import hashlib

    return hashlib.sha256(
        draw_graph_frame(plan, t).tobytes()).hexdigest()


def _graph_contact_sheet(plan, sheet_plan):
    """Build the safe-area contact sheet image for a graph reel.

    Each sampled frame is thumbnailed into the sheet grid; the top
    and bottom 14% of every cell -- the Instagram UI bands -- are
    marked with dashed red lines and a small ``UI`` tag, and the
    sample time is printed under the cell. The sheet is the reel's
    QA artefact: any text or number crossing a red line is a failed
    frame before the reel ever ships.
    """
    from PIL import Image, ImageDraw, ImageFont

    sheet = Image.new("RGB", (sheet_plan["sheet_w"],
                              sheet_plan["sheet_h"]),
                      (255, 255, 255) if plan["theme"] == "light"
                      else (12, 12, 12))
    draw = ImageDraw.Draw(sheet)
    ink = (18, 18, 18) if plan["theme"] == "light" else (245, 245, 245)
    faint = (120, 120, 120) if plan["theme"] == "light" \
        else (140, 140, 140)
    red = (220, 60, 60)

    def font_for(size, bold=False):
        path = _SCENE_JSON_FONT.replace("DejaVuSans.ttf",
                                        "DejaVuSans-Bold.ttf") \
            if bold else _SCENE_JSON_FONT
        try:
            return ImageFont.truetype(path, max(1, int(size)))
        except (OSError, ValueError):
            return ImageFont.load_default()

    draw.text((8, 10), "contact sheet — Instagram safe area marked",
              font=font_for(18, True), fill=ink)
    draw.text((8, 32), "red bands are the app UI zones: keep text "
              "and numbers between them",
              font=font_for(13), fill=faint)
    for cell in sheet_plan["cells"]:
        frame = Image.fromarray(draw_graph_frame(plan, cell["t"]))
        thumb = frame.resize((sheet_plan["thumb_w"],
                              sheet_plan["thumb_h"]),
                             Image.LANCZOS)
        sheet.paste(thumb, (cell["x"], cell["y"]))
        # Dashed red lines at the safe-area edges of this cell.
        for edge_y in (cell["safe_top_y"], cell["safe_bottom_y"]):
            x = cell["x"]
            while x < cell["x"] + sheet_plan["thumb_w"]:
                draw.line([(x, edge_y),
                           (min(x + 8, cell["x"]
                                + sheet_plan["thumb_w"]), edge_y)],
                          fill=red, width=2)
                x += 14
        # The UI tags sit inside the bands at the right edge, clear
        # of the left-aligned title and caption: a tag on the left
        # struck through both (visual QA, contact sheet).
        draw.text((cell["x"] + sheet_plan["thumb_w"] - 24,
                   cell["y"] + 8), "UI",
                  font=font_for(11, True), fill=red)
        draw.text((cell["x"] + sheet_plan["thumb_w"] - 24,
                   cell["safe_bottom_y"] + 8), "UI",
                  font=font_for(11, True), fill=red)
        draw.text((cell["x"], cell["y"] + sheet_plan["thumb_h"] + 3),
                  f"t={cell['t']:.2f}s", font=font_for(13, True),
                  fill=ink)
    return sheet


def render_graph_countup(plan, sheet_plan, out_mp4, out_sheet, fps=24,
                         overwrite=False):
    """Render a count-up graph reel to MP4 + safe-area contact sheet.

    Every frame is produced by :func:`draw_graph_frame` -- the same
    function a preview caller uses -- so the exported video is
    exactly what the preview shows. The contact sheet is built from
    the same frames at the sheet plan's sample times, with the
    Instagram UI bands marked in red. Frames stream to a local
    ffmpeg (libx264, yuv420p). Before encoding, the frame at the
    middle time is drawn twice and compared byte for byte, proving
    the render path is deterministic. A plan that is not ``ok`` is
    rejected instead of rendering. Returns a JSON-serialisable
    report (frame count, output paths and SHA-256 of both files).
    Refuses to overwrite either output unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "points" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("graph count-up plan not ok: "
                         + "; ".join(errors))
    if not isinstance(sheet_plan, dict) or not sheet_plan.get("ok") \
            or "cells" not in sheet_plan:
        errors = sheet_plan.get("errors") if isinstance(sheet_plan, dict) \
            else ["sheet plan must be a dict"]
        raise ValueError("contact sheet plan not ok: "
                         + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != plan["fps"] or fps != sheet_plan["fps"]:
        raise ValueError("fps must match both plans")
    if sheet_plan["duration"] != plan["duration"]:
        raise ValueError("sheet plan duration must match the graph plan")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    if os.path.exists(out_sheet) and not overwrite:
        raise ValueError(
            "out_sheet exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = plan["width"], plan["height"]
    total_frames = plan["frames"]
    duration = plan["duration"]
    mid = duration / 2
    deterministic = draw_graph_frame(
        plan, mid).tobytes() == draw_graph_frame(plan, mid).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    sheet_parent = os.path.dirname(os.path.abspath(out_sheet))
    os.makedirs(sheet_parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            t = frame / fps
            arr = draw_graph_frame(plan, t)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = (255, 255, 255) \
                    if plan["theme"] == "light" else (12, 12, 12)
                arr[height:, :, :] = (255, 255, 255) \
                    if plan["theme"] == "light" else (12, 12, 12)
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    sheet = _graph_contact_sheet(plan, sheet_plan)
    sheet.save(out_sheet, "JPEG", quality=90)

    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    return {"ok": True, "out_mp4": str(out_mp4),
            "out_sheet": str(out_sheet),
            "sha256": _sha256(out_mp4),
            "sheet_sha256": _sha256(out_sheet),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration),
            "frames": total_frames,
            "final_value": plan["final_formatted"],
            "theme": plan["theme"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Math explainer reels (iart-ai/manim-skills study, MIT -- model only).
# ---------------------------------------------------------------------------

MATH_FUNCTIONS = ("x^2", "x^3", "sin", "cos", "exp", "sqrt", "log")
_MATH_SAMPLES = 240
_MATH_MAX_STEP_CHARS = 28


def _math_eval(function, x):
    """Evaluate one whitelisted closed-form function at ``x``.

    No ``eval``: the name selects a fixed callable, so a spec can
    never smuggle arbitrary code into the renderer.
    """
    import math

    if function == "x^2":
        return x * x
    if function == "x^3":
        return x ** 3
    if function == "sin":
        return math.sin(x)
    if function == "cos":
        return math.cos(x)
    if function == "exp":
        return math.exp(x)
    if function == "sqrt":
        return math.sqrt(x)
    if function == "log":
        return math.log(x)
    raise ValueError(f"unknown math function {function!r}")


def _math_smooth(p):
    """Manim's default ``smooth`` rate function: ease in and out."""
    p = min(1.0, max(0.0, float(p)))
    return p * p * (3.0 - 2.0 * p)


def _math_format(value):
    """Short axis label: 2 decimals, fewer for big magnitudes."""
    import math

    if not math.isfinite(value):
        return "?"
    magnitude = abs(value)
    if magnitude >= 100:
        return f"{value:.0f}"
    if magnitude >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}"


def _math_step_at(plan, t):
    """Index of the equation step active at time ``t``."""
    steps = plan["steps"]
    for i, step in enumerate(steps):
        if step["start"] <= t < step["end"]:
            return i
    return len(steps) - 1


def math_explainer_plan(function, x_min, x_max, equation_steps,
                        duration, fps=24, theme="light", title="",
                        width=540, height=960):
    """Plan a Manim-style math explainer reel (``manim`` skill model).

    Model only (iart-ai/manim-skills study, MIT -- nothing copied,
    no Manim/LaTeX installed): one declarative scene -- axes, a
    plotted function, a ``ValueTracker`` dot riding the curve with a
    live x/y readout, and an equation that transforms term by term.
    The timeline is Manim's grammar in Pen form: ``Create`` draws
    the curve in the first 35%, the tracker rides it until 85%,
    then the finished state holds; the equation steps tile the
    duration in order, one morph per step. The function is sampled
    240 times up front: a function undefined anywhere in the domain
    (``log`` over negatives, ``sqrt`` over negatives) is refused
    and named instead of drawing a broken curve. Returns a plan;
    renders nothing.
    """
    import math

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if function not in MATH_FUNCTIONS:
        errors.append(
            "function must be one of " + ", ".join(MATH_FUNCTIONS))
        return plan
    if not _scene_json_number(x_min) or not _scene_json_number(x_max):
        errors.append("x_min and x_max must be numbers")
        return plan
    x_min, x_max = float(x_min), float(x_max)
    if not x_min < x_max:
        errors.append("x_min must be below x_max")
        return plan
    if not 0.5 <= x_max - x_min <= 20:
        errors.append("x range must span 0.5..20")
        return plan
    if not _scene_json_number(duration) or not 2 <= float(duration) <= 30:
        errors.append("duration must be 2..30 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if theme not in GRAPH_THEMES:
        errors.append("theme must be light or dark")
        return plan
    if not isinstance(title, str) or len(title) > 60:
        errors.append("title must be a string of at most 60 characters")
        return plan
    if not isinstance(equation_steps, list) \
            or not 2 <= len(equation_steps) <= 6:
        errors.append("equation_steps must be a list of 2..6 steps")
        return plan
    for step in equation_steps:
        if not isinstance(step, str) or not step.strip():
            errors.append("each equation step must be a non-empty string")
            return plan
        if len(step.strip()) > _MATH_MAX_STEP_CHARS:
            errors.append(
                f"equation step {step.strip()!r} is over "
                f"{_MATH_MAX_STEP_CHARS} characters")
            return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    duration = float(duration)
    safe_top = round(height * GRAPH_SAFE_TOP_FRAC)
    safe_bottom = height - round(height * GRAPH_SAFE_BOTTOM_FRAC)
    plot = {"x0": 44, "x1": width - 44,
            "y0": safe_top + 116, "y1": safe_bottom - 48}
    if plot["y1"] - plot["y0"] < 120:
        errors.append(
            "canvas too short for a plot inside the safe area")
        return plan
    # Sample the curve up front; any undefined point refuses the plan.
    samples = []
    ys = []
    for i in range(_MATH_SAMPLES):
        x = x_min + (x_max - x_min) * i / (_MATH_SAMPLES - 1)
        try:
            y = float(_math_eval(function, x))
        except (ValueError, OverflowError, ZeroDivisionError):
            errors.append(
                f"{function} is undefined somewhere in "
                f"[{_math_format(x_min)}, {_math_format(x_max)}]: "
                f"no value at x={_math_format(x)}")
            return plan
        if not math.isfinite(y):
            errors.append(
                f"{function} is not finite at "
                f"x={_math_format(x)} in "
                f"[{_math_format(x_min)}, {_math_format(x_max)}]")
            return plan
        ys.append(y)
    y_lo, y_hi = min(ys), max(ys)
    if not y_hi > y_lo:
        errors.append(
            f"{function} is constant over "
            f"[{_math_format(x_min)}, {_math_format(x_max)}]")
        return plan
    pad = (y_hi - y_lo) * 0.1 or 1.0
    y_lo -= pad
    y_hi += pad

    def _px(x):
        return plot["x0"] + (x - x_min) / (x_max - x_min) \
            * (plot["x1"] - plot["x0"])

    def _py(y):
        return plot["y1"] - (y - y_lo) / (y_hi - y_lo) \
            * (plot["y1"] - plot["y0"])

    for i in range(_MATH_SAMPLES):
        x = x_min + (x_max - x_min) * i / (_MATH_SAMPLES - 1)
        samples.append({"x": round(x, 4), "y": round(ys[i], 4),
                        "px": round(_px(x), 2),
                        "py": round(_py(ys[i]), 2)})
    steps = []
    per_step = duration / len(equation_steps)
    for i, step in enumerate(equation_steps):
        steps.append({"text": step.strip(),
                      "start": round(i * per_step, 6),
                      "end": round((i + 1) * per_step, 6)})
    plan["ok"] = True
    plan["function"] = function
    plan["x_min"] = x_min
    plan["x_max"] = x_max
    plan["y_min"] = round(y_lo, 4)
    plan["y_max"] = round(y_hi, 4)
    plan["samples"] = samples
    plan["steps"] = steps
    plan["create_end"] = round(0.35 * duration, 6)
    plan["track_start"] = round(0.35 * duration, 6)
    plan["track_end"] = round(0.85 * duration, 6)
    plan["zero_x"] = round(_px(0.0), 2) if x_min <= 0 <= x_max else None
    plan["zero_y"] = round(_py(0.0), 2) if y_lo <= 0 <= y_hi else None
    plan["x_labels"] = [
        {"value": x_min, "text": _math_format(x_min), "px": _px(x_min)},
        {"value": (x_min + x_max) / 2,
         "text": _math_format((x_min + x_max) / 2),
         "px": _px((x_min + x_max) / 2)},
        {"value": x_max, "text": _math_format(x_max), "px": _px(x_max)}]
    plan["y_labels"] = [
        {"value": y_lo, "text": _math_format(y_lo), "py": _py(y_lo)},
        {"value": (y_lo + y_hi) / 2,
         "text": _math_format((y_lo + y_hi) / 2),
         "py": _py((y_lo + y_hi) / 2)},
        {"value": y_hi, "text": _math_format(y_hi), "py": _py(y_hi)}]
    plan["duration"] = duration
    plan["fps"] = fps
    plan["frames"] = int(round(duration * fps))
    plan["theme"] = theme
    plan["title"] = title.strip() or function
    plan["width"] = width
    plan["height"] = height
    plan["plot"] = plot
    plan["safe_top"] = safe_top
    plan["safe_bottom"] = safe_bottom
    return plan


def draw_math_frame(plan, t):
    """Draw one frame of a math explainer reel at time ``t``.

    Pure and deterministic: the same plan and time always produce
    the same RGB array. Axes with labelled ticks, the curve drawn
    by ``Create`` in the first 35%, then the ``ValueTracker`` dot
    riding the curve with a live ``x = ..  y = ..`` readout chip
    that flips side so it never leaves the plot, and the active
    equation step morphing in at the top with a step counter. The
    plot, the equation and the readout all sit inside the Instagram
    safe area. Raises ``ValueError`` when the plan is not ``ok`` or
    ``t`` is outside 0..duration.
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "samples" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("math explainer plan not ok: "
                         + "; ".join(errors))
    if not _scene_json_number(t) \
            or not 0.0 <= float(t) <= plan["duration"]:
        raise ValueError("t must be inside 0..duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    plot = plan["plot"]
    if plan["theme"] == "dark":
        bg, ink, faint, grid = (12, 12, 12), (245, 245, 245), \
            (140, 140, 140), (44, 44, 44)
        accent = (96, 165, 250)
    else:
        bg, ink, faint, grid = (255, 255, 255), (18, 18, 18), \
            (120, 120, 120), (232, 232, 232)
        accent = (37, 99, 235)
    fonts = {}

    def font_for(size, bold=False):
        size = max(1, int(round(size)))
        key = (size, bold)
        if key not in fonts:
            path = _SCENE_JSON_FONT.replace("DejaVuSans.ttf",
                                            "DejaVuSans-Bold.ttf") \
                if bold else _SCENE_JSON_FONT
            try:
                fonts[key] = ImageFont.truetype(path, size)
            except (OSError, ValueError):
                fonts[key] = ImageFont.load_default()
        return fonts[key]

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    # Title, then the active equation step with a step counter.
    draw.text((28, plan["safe_top"] + 20), plan["title"],
              font=font_for(24, True), fill=ink)
    step_index = _math_step_at(plan, t)
    step = plan["steps"][step_index]
    size = 30
    while size > 18:
        font = font_for(size, True)
        if draw.textlength(step["text"], font=font) \
                <= width - 56 - 70:
            break
        size -= 2
    draw.text((28, plan["safe_top"] + 56), step["text"],
              font=font_for(size, True), fill=ink)
    counter = f"{step_index + 1} / {len(plan['steps'])}"
    draw.text((width - 28, plan["safe_top"] + 62), counter,
              font=font_for(16), fill=faint, anchor="ra")
    # Gridlines with y labels, inside the plot.
    for label in plan["y_labels"]:
        gy = label["py"]
        draw.line([(plot["x0"], gy), (plot["x1"], gy)], fill=grid,
                  width=1)
        draw.text((plot["x0"] + 4, gy - 17), label["text"],
                  font=font_for(13), fill=faint)
    # Axes through zero when zero is inside the ranges.
    if plan["zero_x"] is not None:
        draw.line([(plan["zero_x"], plot["y0"]),
                   (plan["zero_x"], plot["y1"])], fill=faint, width=2)
    if plan["zero_y"] is not None:
        draw.line([(plot["x0"], plan["zero_y"]),
                   (plot["x1"], plan["zero_y"])], fill=faint, width=2)
    # X labels under the plot.
    for label in plan["x_labels"]:
        draw.text((label["px"], plot["y1"] + 8), label["text"],
                  font=font_for(13), fill=faint, anchor="ma")
    # The curve so far: Create draws it, eased, in the first 35%.
    progress = _math_smooth(t / plan["create_end"]) \
        if plan["create_end"] > 0 else 1.0
    shown = max(2, int(progress * len(plan["samples"]) + 0.999999)) \
        if progress > 0 else 0
    if shown >= 2:
        drawn = [(s["px"], s["py"])
                 for s in plan["samples"][:shown]]
        draw.line(drawn, fill=accent, width=4, joint="curve")
    # The ValueTracker dot rides the curve from 35% to 85%.
    if t >= plan["track_start"]:
        span = plan["track_end"] - plan["track_start"]
        q = _math_smooth((t - plan["track_start"]) / span) \
            if span > 0 else 1.0
        x = plan["x_min"] + q * (plan["x_max"] - plan["x_min"])
        y = _math_eval(plan["function"], x)
        px = plot["x0"] + (x - plan["x_min"]) \
            / (plan["x_max"] - plan["x_min"]) * (plot["x1"] - plot["x0"])
        py = plot["y1"] - (y - plan["y_min"]) \
            / (plan["y_max"] - plan["y_min"]) * (plot["y1"] - plot["y0"])
        draw.ellipse([px - 16, py - 16, px + 16, py + 16],
                     outline=accent, width=2)
        draw.ellipse([px - 9, py - 9, px + 9, py + 9],
                     fill=accent, outline=(255, 255, 255), width=2)
        readout = f"x = {x:.2f}  y = {y:.2f}"
        chip_font = font_for(16, True)
        tw = draw.textlength(readout, font=chip_font)
        chip_w, chip_h = int(tw) + 20, 34
        mid_x = (plot["x0"] + plot["x1"]) / 2
        chip_x = px + 18 if px < mid_x else px - 18 - chip_w
        chip_y = py - 48 if py > plot["y0"] + 60 else py + 18
        chip_x = min(max(chip_x, plot["x0"]), plot["x1"] - chip_w)
        chip_y = min(max(chip_y, plot["y0"]), plot["y1"] - chip_h)
        draw.rounded_rectangle(
            [chip_x, chip_y, chip_x + chip_w, chip_y + chip_h],
            radius=8, fill=bg, outline=accent, width=2)
        draw.text((chip_x + 10, chip_y + 8), readout,
                  font=chip_font, fill=ink)
    return np.asarray(img)


def math_frame_hash(plan, t):
    """SHA-256 of one math explainer frame (the spec-change check).

    A spec change that leaves the reel pixel-identical leaves this
    hash unchanged; any visible change moves it. Same inputs always
    give the same hash because :func:`draw_math_frame` is
    deterministic.
    """
    import hashlib

    return hashlib.sha256(
        draw_math_frame(plan, t).tobytes()).hexdigest()


def render_math_explainer(plan, out_mp4, out_png, fps=24,
                          overwrite=False):
    """Render a math explainer reel to MP4 + last-frame PNG.

    Every frame is produced by :func:`draw_math_frame` -- the same
    function a preview caller uses -- so the exported video is
    exactly what the preview shows. Frames stream to a local
    ffmpeg (libx264, yuv420p). Before encoding, the frame at the
    middle time is drawn twice and compared byte for byte, proving
    the render path is deterministic. The last frame is also saved
    as a PNG beside the MP4 -- the Manim verify loop's ``-s`` lever:
    inspect the still before trusting the encode. A plan that is
    not ``ok`` is rejected instead of rendering. Returns a
    JSON-serialisable report (frame count, output paths and SHA-256
    of both files). Refuses to overwrite either output unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np
    from PIL import Image

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "samples" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("math explainer plan not ok: "
                         + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != plan["fps"]:
        raise ValueError("fps must match the plan")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    if os.path.exists(out_png) and not overwrite:
        raise ValueError(
            "out_png exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = plan["width"], plan["height"]
    total_frames = plan["frames"]
    duration = plan["duration"]
    mid = duration / 2
    deterministic = draw_math_frame(
        plan, mid).tobytes() == draw_math_frame(plan, mid).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    png_parent = os.path.dirname(os.path.abspath(out_png))
    os.makedirs(png_parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            t = frame / fps
            arr = draw_math_frame(plan, t)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = (255, 255, 255) \
                    if plan["theme"] == "light" else (12, 12, 12)
                arr[height:, :, :] = (255, 255, 255) \
                    if plan["theme"] == "light" else (12, 12, 12)
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    last = Image.fromarray(draw_math_frame(plan, duration))
    last.save(out_png, "PNG")

    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    return {"ok": True, "out_mp4": str(out_mp4),
            "out_png": str(out_png),
            "sha256": _sha256(out_mp4),
            "png_sha256": _sha256(out_png),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration),
            "frames": total_frames,
            "function": plan["function"],
            "steps": len(plan["steps"]),
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# Taste dials (Leonxlnx/taste-skill-classics study, MIT -- model only).
TASTE_MODES = ("high-end", "minimalist", "brutalist", "gpt-taste",
               "stitch")
TASTE_PALETTES = {
    "high-end": {"bg": (250, 246, 238), "ink": (28, 25, 23),
                 "faint": (122, 113, 103), "accent": (178, 93, 58),
                 "card": (255, 255, 255), "card_ink": (28, 25, 23)},
    "minimalist": {"bg": (252, 252, 250), "ink": (17, 17, 17),
                   "faint": (140, 140, 138), "accent": (90, 90, 88),
                   "card": (244, 244, 242), "card_ink": (17, 17, 17)},
    "brutalist": {"bg": (255, 255, 255), "ink": (0, 0, 0),
                  "faint": (100, 100, 100), "accent": (220, 38, 38),
                  "card": (0, 0, 0), "card_ink": (255, 255, 255)},
    "gpt-taste": {"bg": (12, 12, 14), "ink": (245, 245, 240),
                  "faint": (150, 150, 148), "accent": (255, 200, 40),
                  "card": (30, 30, 34), "card_ink": (245, 245, 240)},
    "stitch": {"bg": (248, 248, 246), "ink": (20, 20, 20),
               "faint": (110, 110, 110), "accent": (0, 120, 120),
               "card": (255, 255, 255), "card_ink": (20, 20, 20)},
}
_TASTE_TITLE_SIZE = {"high-end": 36, "minimalist": 34, "brutalist": 40,
                     "gpt-taste": 44, "stitch": 30}
_TASTE_BANNED_BACKGROUNDS = ("purple-gradient", "dark-mesh")
_TASTE_BANNED_TYPEFACES = ("inter",)
_TASTE_TYPEFACES = ("dejavu", "liberation", "mono", "inter")
_TASTE_HEROES = ("asymmetric", "centered")
_TASTE_LAYOUTS = ("staggered", "three-equal-cards")
_TASTE_MAX_HEADLINE = 30
_TASTE_MAX_SUBLINE = 42
_TASTE_MAX_POINT = 40
_TASTE_MAX_CTA = 24


def _taste_ease(easing, p):
    """Entrance easing for a taste-dial reel.

    ``fade`` is linear, ``slide`` is Manim's smooth ease, ``spring``
    is an ease-out-back overshoot (it passes 1.0 mid-flight and
    settles back to exactly 1.0 at the end of the window).
    """
    p = min(1.0, max(0.0, float(p)))
    if easing == "spring":
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * (p - 1.0) ** 3 + c1 * (p - 1.0) ** 2
    if easing == "slide":
        return p * p * (3.0 - 2.0 * p)
    return p


def _taste_mix(a, b, f):
    """Blend colour ``a`` toward colour ``b`` by factor ``f`` (0..1)."""
    f = min(1.0, max(0.0, float(f)))
    return tuple(int(round(a[i] + (b[i] - a[i]) * f)) for i in range(3))


def _taste_font(size, bold=False, mono=False, typeface="dejavu"):
    """A taste-dial font: DejaVu by default, mono for the hard modes.

    ``liberation`` falls back to DejaVu when the Liberation files
    are absent; a missing file never raises here.
    """
    from PIL import ImageFont

    size = max(1, int(round(size)))
    base = "/usr/share/fonts/truetype/dejavu/"
    if mono:
        name = "DejaVuSansMono-Bold.ttf" if bold \
            else "DejaVuSansMono.ttf"
        path = base + name
    elif typeface == "liberation":
        path = "/usr/share/fonts/truetype/liberation/" \
            + ("LiberationSans-Bold.ttf" if bold
               else "LiberationSans-Regular.ttf")
    else:
        path = base + ("DejaVuSans-Bold.ttf" if bold
                       else "DejaVuSans.ttf")
    try:
        return ImageFont.truetype(path, size)
    except (OSError, ValueError):
        try:
            return ImageFont.truetype(_SCENE_JSON_FONT, size)
        except (OSError, ValueError):
            return ImageFont.load_default()


def taste_dials_plan(mode, variance, motion, density, headline,
                     subline, points, cta, duration, fps=24,
                     hero="asymmetric", background="flat",
                     typeface="dejavu", layout="staggered",
                     width=540, height=960):
    """Plan a dial-driven taste reel (``taste-skill-classics`` model).

    Model only (Leonxlnx/taste-skill-classics study, MIT -- nothing
    copied, no Node install): the classic taste skill's three
    1..10 dials -- DESIGN_VARIANCE (centred and clean to
    asymmetric), MOTION_INTENSITY (hover only to scroll-driven)
    and VISUAL_DENSITY (spacious to dense) -- drive a 9:16 reel
    in one of the five classic modes (high-end, minimalist,
    brutalist, gpt-taste, stitch). The dials are not decoration:
    variance sets the headline offset and the card stagger,
    motion picks the entrance easing (fade / slide / spring),
    density sets the chip count and the card spacing, and the
    reel is laid out as an AIDA structure (headline = Attention,
    subline = Interest, points = Desire, CTA = Action) tiling the
    duration in order. The anti-default discipline is enforced,
    not advised: a purple-gradient or dark-mesh hero, a centred
    hero at variance >= 5, three equal feature cards, and the
    Inter typeface are all refused with the reason named.
    Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if mode not in TASTE_MODES:
        errors.append(
            "mode must be one of " + ", ".join(TASTE_MODES))
        return plan
    for name, value in (("variance", variance), ("motion", motion),
                        ("density", density)):
        if not isinstance(value, int) or isinstance(value, bool) \
                or not 1 <= value <= 10:
            errors.append(f"{name} must be an integer 1..10")
            return plan
    if background in _TASTE_BANNED_BACKGROUNDS:
        errors.append(
            f"{background} hero is a banned AI default: "
            "use the mode's flat palette")
        return plan
    if background != "flat":
        errors.append("background must be flat")
        return plan
    if hero not in _TASTE_HEROES:
        errors.append("hero must be asymmetric or centered")
        return plan
    if hero == "centered" and variance >= 5:
        errors.append(
            "centered hero contradicts variance >= 5: "
            "high variance is asymmetric")
        return plan
    if layout not in _TASTE_LAYOUTS:
        errors.append("layout must be staggered or three-equal-cards")
        return plan
    if layout == "three-equal-cards":
        errors.append(
            "three equal feature cards is a banned AI default: "
            "cards are staggered by variance")
        return plan
    if typeface not in _TASTE_TYPEFACES:
        errors.append(
            "typeface must be one of "
            + ", ".join(_TASTE_TYPEFACES))
        return plan
    if typeface in _TASTE_BANNED_TYPEFACES:
        errors.append(
            "Inter is the banned default typeface: "
            "use dejavu, liberation or mono")
        return plan
    if not isinstance(headline, str) or not headline.strip() \
            or len(headline.strip()) > _TASTE_MAX_HEADLINE:
        errors.append(
            "headline must be a non-empty string of at most "
            f"{_TASTE_MAX_HEADLINE} characters")
        return plan
    if not isinstance(subline, str) \
            or len(subline.strip()) > _TASTE_MAX_SUBLINE:
        errors.append(
            "subline must be a string of at most "
            f"{_TASTE_MAX_SUBLINE} characters")
        return plan
    if not isinstance(points, list) or not 2 <= len(points) <= 6:
        errors.append("points must be a list of 2..6 strings")
        return plan
    for point in points:
        if not isinstance(point, str) or not point.strip() \
                or len(point.strip()) > _TASTE_MAX_POINT:
            errors.append(
                "each point must be a non-empty string of at most "
                f"{_TASTE_MAX_POINT} characters")
            return plan
    if not isinstance(cta, str) or not cta.strip() \
            or len(cta.strip()) > _TASTE_MAX_CTA:
        errors.append(
            "cta must be a non-empty string of at most "
            f"{_TASTE_MAX_CTA} characters")
        return plan
    if not _scene_json_number(duration) or not 2 <= float(duration) <= 30:
        errors.append("duration must be 2..30 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    duration = float(duration)
    palette = TASTE_PALETTES[mode]
    easing = "fade" if motion <= 3 else "slide" if motion <= 7 \
        else "spring"
    chip_count = 1 if density <= 3 else 2 if density <= 6 else 3
    chips = [mode, f"V{variance} M{motion} D{density}",
             f"{duration:g}s"][:chip_count]
    title_size = _TASTE_TITLE_SIZE[mode]
    title_x = 28 + (variance - 1) * 10
    card_gap = 26 - density
    card_h = 64 if len(points) <= 3 else 52 if len(points) <= 4 \
        else 44
    safe_top = round(height * GRAPH_SAFE_TOP_FRAC)
    safe_bottom = height - round(height * GRAPH_SAFE_BOTTOM_FRAC)
    headline_y = safe_top + 24
    subline_y = headline_y + title_size + 18
    chips_y = subline_y + 34
    cards_y0 = chips_y + 52
    cta_h = 56
    cta_y = safe_bottom - 84
    # AIDA slots tile the duration in order.
    aida = {
        "attention": {"start": 0.0, "end": round(0.25 * duration, 6)},
        "interest": {"start": round(0.25 * duration, 6),
                     "end": round(0.5 * duration, 6)},
        "desire": {"start": round(0.5 * duration, 6),
                   "end": round(0.85 * duration, 6)},
        "action": {"start": round(0.85 * duration, 6),
                   "end": duration},
    }
    cards = []
    desire_span = aida["desire"]["end"] - aida["desire"]["start"]
    for i, point in enumerate(points):
        x = 28 + ((i * 17) % 40)
        w = (width - 28 - x) - ((i * 23 + variance * 5) % 60)
        cards.append({
            "text": point.strip(),
            "x": x, "w": w, "h": card_h,
            "y": cards_y0 + i * (card_h + card_gap),
            "enter": round(aida["desire"]["start"]
                           + i * desire_span / len(points) * 0.8, 6),
        })
    if cards[-1]["y"] + card_h > cta_y - 8:
        errors.append(
            "cards do not fit between the chips and the CTA "
            "at this size")
        return plan
    plan["ok"] = True
    plan["mode"] = mode
    plan["variance"] = variance
    plan["motion"] = motion
    plan["density"] = density
    plan["easing"] = easing
    plan["palette"] = palette
    plan["chips"] = chips
    plan["title_size"] = title_size
    plan["title_x"] = title_x
    plan["card_gap"] = card_gap
    plan["card_h"] = card_h
    plan["headline"] = headline.strip()
    plan["subline"] = subline.strip()
    plan["points"] = [p.strip() for p in points]
    plan["cards"] = cards
    plan["cta"] = cta.strip()
    plan["aida"] = aida
    plan["hero"] = hero
    plan["background"] = background
    plan["typeface"] = typeface
    plan["layout"] = layout
    plan["duration"] = duration
    plan["fps"] = fps
    plan["frames"] = int(round(duration * fps))
    plan["width"] = width
    plan["height"] = height
    plan["safe_top"] = safe_top
    plan["safe_bottom"] = safe_bottom
    plan["headline_y"] = headline_y
    plan["subline_y"] = subline_y
    plan["chips_y"] = chips_y
    plan["cards_y0"] = cards_y0
    plan["cta_y"] = cta_y
    plan["cta_h"] = cta_h
    return plan


def _taste_card_size(draw, card):
    """Largest bold size (20..14) whose text fits inside the card."""
    size = 20
    while size > 14:
        font = _taste_font(size, bold=True)
        if draw.textlength(card["text"], font=font) \
                <= card["w"] - 32:
            break
        size -= 2
    return size


def draw_taste_frame(plan, t):
    """Draw one frame of a dial-driven taste reel at time ``t``.

    Pure and deterministic: the same plan and time always produce
    the same RGB array. The flat mode palette fills the canvas;
    the headline enters on the Attention slot at the variance
    offset, the subline and dial chips on Interest, the staggered
    point cards on Desire (one per beat, each sliding in with the
    motion easing), and the CTA pill on Action. Brutalist and
    stitch use the mono face and square corners; stitch also
    draws its spec border. Everything sits inside the Instagram
    safe area. Raises ``ValueError`` when the plan is not ``ok``
    or ``t`` is outside 0..duration.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "cards" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("taste dials plan not ok: "
                         + "; ".join(errors))
    if not _scene_json_number(t) \
            or not 0.0 <= float(t) <= plan["duration"]:
        raise ValueError("t must be inside 0..duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    pal = plan["palette"]
    bg, ink, faint = pal["bg"], pal["ink"], pal["faint"]
    accent, card_bg, card_ink = (pal["accent"], pal["card"],
                                 pal["card_ink"])
    mono = plan["mode"] in ("brutalist", "stitch")
    square = mono
    easing = plan["easing"]
    aida = plan["aida"]

    def progress(start, end):
        if end <= start:
            return 1.0
        return _taste_ease(easing, (t - start) / (end - start))

    def faded(colour, q):
        return _taste_mix(colour, bg, 1.0 - min(1.0, max(0.0, q)))

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    if plan["mode"] == "stitch":
        draw.rectangle([14, plan["safe_top"] - 16,
                        width - 14, plan["safe_bottom"] + 16],
                       outline=accent, width=2)
        draw.text((28, plan["safe_top"] - 12), "SPEC",
                  font=_taste_font(13, bold=True, mono=True), fill=accent)
    # Mode tag above the headline.
    draw.text((28, plan["safe_top"] + 2),
              plan["mode"].upper(),
              font=_taste_font(13, bold=True, mono=mono,
                               typeface=plan["typeface"]),
              fill=faint)
    # Headline: Attention slot, variance offset, easing entrance.
    att = aida["attention"]
    q = progress(att["start"], att["end"])
    size = plan["title_size"]
    while size > 22:
        font = _taste_font(size, bold=True, mono=mono,
                           typeface=plan["typeface"])
        if draw.textlength(plan["headline"], font=font) \
                <= width - plan["title_x"] - 28:
            break
        size -= 2
    rise = (1.0 - q) * 40 if easing != "fade" else 0.0
    draw.text((plan["title_x"], plan["headline_y"] + rise),
              plan["headline"],
              font=_taste_font(size, bold=True, mono=mono,
                               typeface=plan["typeface"]),
              fill=faded(ink, q))
    # Subline + chips: Interest slot.
    inter = aida["interest"]
    q_sub = progress(inter["start"], inter["end"])
    rise_sub = (1.0 - q_sub) * 28 if easing != "fade" else 0.0
    if plan["subline"]:
        draw.text((28, plan["subline_y"] + rise_sub), plan["subline"],
                  font=_taste_font(20, mono=mono,
                                   typeface=plan["typeface"]),
                  fill=faded(ink, q_sub))
    for i, chip in enumerate(plan["chips"]):
        chip_font = _taste_font(14, bold=True, mono=mono,
                                typeface=plan["typeface"])
        tw = draw.textlength(chip, font=chip_font)
        chip_w = int(tw) + 20
        chip_x = 28 + sum(
            int(draw.textlength(c, font=chip_font)) + 32
            for c in plan["chips"][:i])
        q_chip = progress(inter["start"] + 0.15 * i,
                          inter["start"] + 0.15 * i + 0.4)
        draw.rounded_rectangle(
            [chip_x, plan["chips_y"], chip_x + chip_w,
             plan["chips_y"] + 28],
            radius=0 if square else 14,
            outline=faded(accent, q_chip), width=2)
        draw.text((chip_x + 10, plan["chips_y"] + 6), chip,
                  font=chip_font, fill=faded(ink, q_chip))
    # Point cards: Desire slot, one per beat, staggered widths.
    for card in plan["cards"]:
        q_card = progress(card["enter"], card["enter"] + 0.5)
        rise_card = (1.0 - q_card) * 36 if easing != "fade" else 0.0
        x, y = card["x"], card["y"] + rise_card
        card_outline = _taste_mix(accent, bg,
                                  1.0 - min(1.0, q_card))
        fill_now = _taste_mix(card_bg, bg, 1.0 - min(1.0, q_card))
        text_now = _taste_mix(card_ink, fill_now,
                              1.0 - min(1.0, q_card))
        if square:
            draw.rectangle([x, y, x + card["w"], y + card["h"]],
                           fill=fill_now,
                           outline=card_outline, width=3 if
                           plan["mode"] == "brutalist" else 2)
        else:
            draw.rounded_rectangle(
                [x, y, x + card["w"], y + card["h"]], radius=10,
                fill=fill_now,
                outline=card_outline, width=2)
        draw.text((x + 16, y + card["h"] / 2 - 11), card["text"],
                  font=_taste_font(_taste_card_size(draw, card),
                                   bold=True, mono=mono,
                                   typeface=plan["typeface"]),
                  fill=text_now)
    # CTA pill: Action slot.
    act = aida["action"]
    q_cta = progress(act["start"], act["start"] + 0.5)
    rise_cta = (1.0 - q_cta) * 30 if easing != "fade" else 0.0
    cta_font = _taste_font(20, bold=True, mono=mono,
                           typeface=plan["typeface"])
    cta_w = int(draw.textlength(plan["cta"], font=cta_font)) + 48
    cta_x = (width - cta_w) // 2
    cta_text = (12, 12, 14) if plan["mode"] == "gpt-taste" \
        else (255, 255, 255)
    if square:
        draw.rectangle([cta_x, plan["cta_y"] + rise_cta,
                        cta_x + cta_w,
                        plan["cta_y"] + rise_cta + plan["cta_h"]],
                       fill=_taste_mix(accent, bg,
                                       1.0 - min(1.0, q_cta)))
    else:
        draw.rounded_rectangle(
            [cta_x, plan["cta_y"] + rise_cta, cta_x + cta_w,
             plan["cta_y"] + rise_cta + plan["cta_h"]],
            radius=28,
            fill=_taste_mix(accent, bg, 1.0 - min(1.0, q_cta)))
    draw.text((cta_x + 24, plan["cta_y"] + rise_cta + 16),
              plan["cta"],
              font=cta_font, fill=faded(cta_text, q_cta))
    return np.asarray(img)


def taste_frame_hash(plan, t):
    """SHA-256 of one taste-dial frame (the spec-change check).

    A spec change that leaves the reel pixel-identical leaves this
    hash unchanged; any visible change moves it. Same inputs always
    give the same hash because :func:`draw_taste_frame` is
    deterministic.
    """
    import hashlib

    return hashlib.sha256(
        draw_taste_frame(plan, t).tobytes()).hexdigest()


def render_taste_reel(plan, out_mp4, out_png, fps=24,
                      overwrite=False):
    """Render a dial-driven taste reel to MP4 + last-frame PNG.

    Every frame is produced by :func:`draw_taste_frame` -- the same
    function a preview caller uses -- so the exported video is
    exactly what the preview shows. Frames stream to a local
    ffmpeg (libx264, yuv420p). Before encoding, the frame at the
    middle time is drawn twice and compared byte for byte, proving
    the render path is deterministic. The last frame is also saved
    as a PNG beside the MP4 -- the Manim verify loop's ``-s`` lever:
    inspect the still before trusting the encode. A plan that is
    not ``ok`` is rejected instead of rendering. Returns a
    JSON-serialisable report (frame count, output paths and SHA-256
    of both files). Refuses to overwrite either output unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np
    from PIL import Image

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "cards" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("taste dials plan not ok: "
                         + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != plan["fps"]:
        raise ValueError("fps must match the plan")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True to replace it")
    if os.path.exists(out_png) and not overwrite:
        raise ValueError(
            "out_png exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = plan["width"], plan["height"]
    total_frames = plan["frames"]
    duration = plan["duration"]
    mid = duration / 2
    deterministic = draw_taste_frame(
        plan, mid).tobytes() == draw_taste_frame(plan, mid).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    png_parent = os.path.dirname(os.path.abspath(out_png))
    os.makedirs(png_parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            t = frame / fps
            arr = draw_taste_frame(plan, t)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = plan["palette"]["bg"]
                arr[height:, :, :] = plan["palette"]["bg"]
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    last = Image.fromarray(draw_taste_frame(plan, duration))
    last.save(out_png, "PNG")

    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    return {"ok": True, "out_mp4": str(out_mp4),
            "out_png": str(out_png),
            "sha256": _sha256(out_mp4),
            "png_sha256": _sha256(out_png),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration),
            "frames": total_frames,
            "mode": plan["mode"],
            "variance": plan["variance"],
            "motion": plan["motion"],
            "density": plan["density"],
            "easing": plan["easing"],
            "chips": len(plan["chips"]),
            "points": len(plan["points"]),
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# --- Render QC: frame-motion `pops` / `loop` / determinism, wired in ------
_QC_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_QC_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _qc_font(size, bold=False):
    """Load a DejaVu font at ``size``; fall back to Pillow's default."""
    from PIL import ImageFont
    path = _QC_FONT_BOLD if bold else _QC_FONT
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def render_qc_plan(video_path, is_loop=False, every_s=0.5,
                   pop_factor=4.0, pop_min_diff=0.02,
                   flash_max_per_second=3, freeze_tolerance=0.0002,
                   freeze_min_frames=12):
    """Plan a QC pass over a rendered MP4 (``frame-motion`` model).

    Model only (venthewise/frame-motion study, MIT -- nothing copied,
    no Playwright/Chromium install): frame-motion's ``pops``,
    ``loop`` and ``determinism`` commands become one local pass over
    an MP4 the Pen itself rendered. The pop/flash/loop-seam checks
    already live in ``film_check`` (``detect_pops``,
    ``flash_audit``, ``loop_seam``) but nothing in production called
    them -- this plan + :func:`qc_rendered_video` is the wiring that
    runs them over real frames decoded with local ffmpeg/ffprobe.
    Frozen spans are found from the frame-to-frame pixel diffs, not
    from mean luminance: on a flat-design reel the mean luminance
    barely moves (the whole taste reel spans 0.935..0.962, so a
    luminance signature calls the entire reel frozen), while a
    decoded MP4 shimmers at ~1e-4 even on a true hold -- so
    ``freeze_tolerance`` (default 0.0002) sits between encode
    shimmer and real motion. Frozen spans are reported as notes,
    not failures: a code render holds a still frame on purpose (a
    hold, a caption beat), so a run of identical frames is
    information, not a glitch. The loop seam only fails the run
    when ``is_loop`` is True: a normal reel is not expected to
    loop. Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    import os
    if not isinstance(video_path, str) or not video_path.strip():
        errors.append("video_path must be a non-empty string")
        return plan
    if not os.path.isfile(video_path):
        errors.append(f"video not found: {video_path}")
        return plan
    if not isinstance(is_loop, bool):
        errors.append("is_loop must be a bool")
        return plan
    if not _scene_json_number(every_s) or float(every_s) <= 0:
        errors.append("every_s must be a positive number")
        return plan
    if not _scene_json_number(pop_factor) or float(pop_factor) <= 1:
        errors.append("pop_factor must be > 1")
        return plan
    if not _scene_json_number(pop_min_diff) \
            or float(pop_min_diff) < 0:
        errors.append("pop_min_diff must be >= 0")
        return plan
    if not isinstance(flash_max_per_second, int) \
            or isinstance(flash_max_per_second, bool) \
            or flash_max_per_second < 0:
        errors.append("flash_max_per_second must be an integer >= 0")
        return plan
    if not _scene_json_number(freeze_tolerance) \
            or float(freeze_tolerance) < 0:
        errors.append("freeze_tolerance must be >= 0")
        return plan
    if not isinstance(freeze_min_frames, int) \
            or isinstance(freeze_min_frames, bool) \
            or freeze_min_frames < 1:
        errors.append("freeze_min_frames must be an integer >= 1")
        return plan
    plan.update({"ok": True, "video_path": video_path,
                 "is_loop": is_loop, "every_s": float(every_s),
                 "pop_factor": float(pop_factor),
                 "pop_min_diff": float(pop_min_diff),
                 "flash_max_per_second": flash_max_per_second,
                 "freeze_tolerance": float(freeze_tolerance),
                 "freeze_min_frames": freeze_min_frames})
    return plan


def qc_rendered_video(plan, out_json, out_sheet, overwrite=False):
    """QC a rendered MP4; write a JSON report + flagged contact sheet.

    Decodes the video once with local ffmpeg (rawvideo RGB24),
    streaming frame by frame so memory stays flat: per frame it
    records mean luminance (Rec. 709), saturated-red dominance and
    the mean absolute diff from the previous frame, and folds every
    decoded byte into ``frames_sha256`` -- decoding the same file
    twice gives the same fingerprint, which is the repeatability
    proof (frame-motion's ``determinism`` idea, applied to a file
    instead of a scene). Then it runs the ``film_check`` gates:
    ``detect_pops`` on the diff series, ``flash_audit`` on the
    luminance/red series (WCAG-style, 3 flashes/s) and ``loop_seam``
    on first/last frames (position + velocity). Frozen spans are
    found from the diff series itself -- a run of consecutive
    frame-to-frame diffs at or below ``freeze_tolerance`` (default
    0.0002, between encode shimmer and real motion) lasting at
    least ``freeze_min_frames`` frames -- because a mean-luminance
    signature is too coarse for flat-design reels (it calls a whole
    reel frozen). The seam uses film_check's own freeze threshold
    (0.003) instead of the pixel-exact seek-gate tolerance: a
    decoded MP4 always carries encode noise, so a seam is closed
    when the loop jump is no bigger than a freeze. The contact sheet samples one frame
    every ``every_s`` seconds (plus the last frame); a sampled frame
    that a pop, a flash or a frozen span touches gets a red border
    and a tag, so the report's numbers can be seen, not just read.
    ``ok`` is False when any pop is found, the flash audit fails,
    or (for a loop) the seam fails; frozen spans never fail the
    run -- holds are intentional in code renders. Returns the
    report dict (also written to ``out_json``). Refuses to
    overwrite either output unless ``overwrite=True``.
    """
    import hashlib
    import json
    import os
    import shutil
    import subprocess

    import numpy as np
    from PIL import Image, ImageDraw

    from film_check import (FREEZE_PROBE_THRESHOLD, _flash_times,
                            detect_pops, flash_audit, loop_seam)

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "video_path" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("render QC plan not ok: "
                         + "; ".join(errors))
    if not isinstance(out_json, str) or not out_json.strip():
        raise ValueError("out_json must be a non-empty string")
    if not isinstance(out_sheet, str) or not out_sheet.strip():
        raise ValueError("out_sheet must be a non-empty string")
    if os.path.exists(out_json) and not overwrite:
        raise ValueError(
            "out_json exists; pass overwrite=True to replace it")
    if os.path.exists(out_sheet) and not overwrite:
        raise ValueError(
            "out_sheet exists; pass overwrite=True to replace it")
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe required on PATH")
    video = plan["video_path"]
    meta = json.loads(subprocess.check_output(
        [ffprobe, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate,"
         "avg_frame_rate,nb_frames", "-of", "json", video],
        stderr=subprocess.STDOUT).decode("utf-8", "replace"))
    streams = meta.get("streams") or []
    if not streams:
        raise RuntimeError(f"ffprobe found no video stream in {video}")
    stream = streams[0]
    width = int(stream["width"])
    height = int(stream["height"])

    def _rate(value):
        try:
            num, den = str(value).split("/")
            return float(num) / float(den)
        except (ValueError, AttributeError, ZeroDivisionError):
            return 0.0

    fps = _rate(stream.get("r_frame_rate") or "")
    if fps <= 0:
        fps = _rate(stream.get("avg_frame_rate") or "")
    if fps <= 0:
        raise RuntimeError(f"ffprobe found no frame rate in {video}")
    frame_bytes = width * height * 3
    proc = subprocess.Popen(
        [ffmpeg, "-v", "error", "-i", video, "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    luminances, reds, diffs = [], [], []
    frame_hash = hashlib.sha256()
    first = second = prev = last = None
    prev_f = None
    samples = {}
    every = max(1, int(round(plan["every_s"] * fps)))
    n = 0
    try:
        while True:
            raw = proc.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(
                height, width, 3)
            f = arr.astype(np.float64) / 255.0
            luminances.append(float(np.mean(
                0.2126 * f[:, :, 0] + 0.7152 * f[:, :, 1]
                + 0.0722 * f[:, :, 2])))
            reds.append(float(np.mean(np.clip(
                f[:, :, 0] - np.maximum(f[:, :, 1], f[:, :, 2]),
                0.0, 1.0))))
            if prev_f is not None:
                diffs.append(float(np.mean(np.abs(f - prev_f))))
            frame_hash.update(raw)
            if n == 0:
                first = arr.copy()
            if n == 1:
                second = arr.copy()
            if n % every == 0:
                samples[n] = arr.copy()
            prev = last
            last = arr.copy()
            prev_f = f
            n += 1
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg decode failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        raise
    if n == 0:
        raise RuntimeError(f"no frames decoded from {video}")
    if n - 1 not in samples:
        samples[n - 1] = last.copy()
    pops = detect_pops(diffs, factor=plan["pop_factor"],
                       min_diff=plan["pop_min_diff"])
    flash = flash_audit(luminances, fps=fps, reds=reds,
                        max_per_second=plan["flash_max_per_second"])
    seam = loop_seam(first, last, prev, second,
                     tolerance=FREEZE_PROBE_THRESHOLD)
    # Frozen spans from the diff series: diffs[i] is the change into
    # frame i+1, so a run of diffs [a..b] at/below tolerance is the
    # frozen frame span [a..b+1]. (Not film_check.detect_frozen_spans:
    # that works on a per-frame signature, and mean luminance is too
    # coarse here -- it calls a whole flat-design reel frozen.)
    frozen = []
    run_start = None
    for i, d in enumerate(diffs):
        if d <= plan["freeze_tolerance"] and run_start is None:
            run_start = i
        if (d > plan["freeze_tolerance"] or i == len(diffs) - 1) \
                and run_start is not None:
            run_end = i - 1 if d > plan["freeze_tolerance"] \
                else i
            length = run_end - run_start + 2
            if length >= plan["freeze_min_frames"]:
                frozen.append((run_start, run_end + 1, length))
            run_start = None
    ok = (not pops and bool(flash["passed"])
          and (bool(seam["pass"]) if plan["is_loop"] else True))
    # Tag the sampled frames a pop, a flash or a frozen span touches.
    # Flash times come from film_check._flash_times -- the same
    # pairing flash_audit uses, so the sheet tags and the audit
    # counts can never disagree.
    flagged = {}
    for pop in pops:
        flagged.setdefault(pop["index"] + 1, set()).add("POP")
    for series in (luminances, reds):
        for t_flash in _flash_times(
                series, fps, 0.10):
            flagged.setdefault(int(round(t_flash * fps)),
                               set()).add("FLASH")
    for start, end, _length in frozen:
        for idx in range(start, end + 1):
            if idx in samples:
                flagged.setdefault(idx, set()).add("FROZEN")
    # Contact sheet: one sampled frame every `every_s`, two columns,
    # red border + tag on any flagged frame.
    thumb_w = max(135, width // 2)
    thumb_h = max(1, height * thumb_w // width)
    label_h = 30
    gap = 8
    cols = 2
    rows = (len(samples) + cols - 1) // cols
    title_h = 76
    sheet_w = cols * thumb_w + (cols + 1) * gap
    sheet_h = (title_h + rows * (thumb_h + label_h)
               + (rows + 1) * gap)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (250, 250, 248))
    draw = ImageDraw.Draw(sheet)
    verdict = "PASS" if ok else "FAIL"
    verdict_fill = (180, 30, 30) if not ok else (30, 30, 30)
    name = os.path.basename(video)
    font_title = _qc_font(20, bold=True)
    title1 = (f"QC {name} -- {n} frames @ {fps:.2f}fps -- {verdict}")
    while draw.textlength(title1, font=font_title) > sheet_w - 2 * gap \
            and len(name) > 12:
        name = name[:len(name) - 4] + "..."
        title1 = (f"QC {name} -- {n} frames @ {fps:.2f}fps -- "
                  f"{verdict}")
    draw.text((gap, 10), title1, font=font_title, fill=verdict_fill)
    draw.text((gap, 40),
              f"pops={len(pops)} flash={flash['general_flashes']} "
              f"red={flash['red_flashes']} frozen={len(frozen)}",
              font=_qc_font(18), fill=(90, 90, 90))
    for pos, idx in enumerate(sorted(samples)):
        row, col = divmod(pos, cols)
        x0 = gap + col * (thumb_w + gap)
        y0 = title_h + gap + row * (thumb_h + label_h + gap)
        thumb = Image.fromarray(samples[idx]).resize(
            (thumb_w, thumb_h), Image.LANCZOS)
        sheet.paste(thumb, (x0, y0))
        tags = sorted(flagged.get(idx, ()))
        if tags:
            draw.rectangle([x0, y0, x0 + thumb_w - 1,
                            y0 + thumb_h - 1],
                           outline=(200, 30, 30), width=4)
        label = f"t={idx / fps:.2f}s"
        if tags:
            label += "  " + ",".join(tags)
        draw.text((x0, y0 + thumb_h + 6), label,
                  font=_qc_font(18, bold=bool(tags)),
                  fill=(200, 30, 30) if tags else (90, 90, 90))

    def _sha256_file(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    json_parent = os.path.dirname(os.path.abspath(out_json))
    sheet_parent = os.path.dirname(os.path.abspath(out_sheet))
    os.makedirs(json_parent, exist_ok=True)
    os.makedirs(sheet_parent, exist_ok=True)
    sheet.save(out_sheet, "PNG")
    report = {"ok": bool(ok), "video": video,
              "video_sha256": _sha256_file(video),
              "frames": n, "fps": fps, "width": width,
              "height": height, "duration_s": round(n / fps, 6),
              "pops": pops, "flash": flash, "loop_seam": seam,
              "frozen_spans": [[s, e, l] for s, e, l in frozen],
              "mean_luminance": round(float(np.mean(luminances)), 6),
              "max_frame_diff": round(max(diffs) if diffs else 0.0, 6),
              "frames_sha256": frame_hash.hexdigest(),
              "out_json": str(out_json), "out_sheet": str(out_sheet),
              "sheet_sha256": _sha256_file(out_sheet),
              "is_loop": plan["is_loop"],
              "local_only": True, "paid_routes": False,
              "network_routes": False}
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    return report


# --- Commercial launch packs: codefilm-studio model, wired in -------------
# WoYun520/codefilm-studio (Apache-2.0, HEAD f290796b, ~78 stars,
# created 2026-12-01) renders 1080p60 commercial launch films from
# pure code with 33 style packs, a 5-step pipeline (select one pack
# -> beat-locked audio -> deterministic engine -> mandatory 16-frame
# visual QA -> serial render + dual-master mux) and a dual-master
# loudness rule (RMS ~-17.4 dB, zero clipping). Model only: no pack
# files, HTML, scripts or audio are copied -- the packs below are
# Pen-original palettes and tempos written from the idea (one pack,
# one look, progressive disclosure; placeholder copy refused; every
# cut on a bar boundary; 16 QA frames before the full render).
# Excluded: the Gemini Lyria / Suno audio tiers (API/paid) and the
# Node/Chromium CDP capture route -- the Pen stays Python + ffmpeg.
_LAUNCH_PACKS = {
    "kinetic-launch": {
        "palette": {"bg": (10, 10, 12), "ink": (238, 233, 223),
                    "accent": (255, 77, 18), "card": (28, 28, 34),
                    "card_ink": (238, 233, 223),
                    "faint": (140, 140, 150)},
        "bpm": 150, "pacing": "fast kinetic type, one beat per cut",
    },
    "parchment-editorial": {
        "palette": {"bg": (245, 235, 215), "ink": (40, 32, 24),
                    "accent": (150, 60, 30), "card": (255, 250, 240),
                    "card_ink": (40, 32, 24),
                    "faint": (120, 105, 85)},
        "bpm": 90, "pacing": "slow serif editorial, long holds",
    },
    "mono-dof": {
        "palette": {"bg": (245, 245, 245), "ink": (20, 20, 20),
                    "accent": (20, 20, 20), "card": (255, 255, 255),
                    "card_ink": (20, 20, 20),
                    "faint": (130, 130, 130)},
        "bpm": 100, "pacing": "achromatic, shallow-focus stills",
    },
    "repo-showcase": {
        "palette": {"bg": (255, 255, 255), "ink": (15, 23, 42),
                    "accent": (37, 99, 235), "card": (241, 245, 249),
                    "card_ink": (15, 23, 42),
                    "faint": (100, 116, 139)},
        "bpm": 110, "pacing": "studio-white grid panels, even cuts",
    },
    "tactile-gouache": {
        "palette": {"bg": (255, 214, 165), "ink": (60, 40, 20),
                    "accent": (220, 80, 60), "card": (255, 240, 220),
                    "card_ink": (60, 40, 20),
                    "faint": (150, 110, 80)},
        "bpm": 120, "pacing": "warm vector, squash-and-stretch",
    },
    "phosphor-crt": {
        "palette": {"bg": (8, 20, 8), "ink": (120, 255, 140),
                    "accent": (255, 200, 60), "card": (12, 32, 12),
                    "card_ink": (120, 255, 140),
                    "faint": (60, 120, 70)},
        "bpm": 132, "pacing": "retro terminal, scanline snap cuts",
    },
}
_LAUNCH_SHOT_NAMES = ["Hook", "Reveal", "Proof", "Close", "Encore",
                      "Final", "Lockup", "Tag"]
_LAUNCH_PLACEHOLDERS = ("todo", "lorem", "placeholder", "xxx",
                        "tbd", "sample text")


def _launch_copy_ok(text):
    """True when ``text`` is real copy, not a placeholder."""
    if not isinstance(text, str) or not text.strip():
        return False
    lowered = text.strip().lower()
    return not any(word in lowered for word in _LAUNCH_PLACEHOLDERS)


def launch_pack_plan(pack_id, headline, subline, points, cta,
                     duration=8.0, fps=24, width=540, height=960,
                     shots=4):
    """Plan a commercial launch piece from exactly one style pack.

    Progressive disclosure, codefilm-studio's contract: only the
    chosen pack's palette/tempo/pacing is returned -- the other
    packs are never loaded. The copy must be real: placeholder
    text (TODO / Lorem / placeholder / XXX) is refused, naming the
    field, because the studio rule is to always replace reference
    copy with the user's real product name, metrics and words.
    Shots tile the duration evenly and are named in launch order.
    Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if pack_id not in _LAUNCH_PACKS:
        errors.append(
            "unknown launch pack: " + str(pack_id) + " (packs: "
            + ", ".join(sorted(_LAUNCH_PACKS)) + ")")
        return plan
    for field, text, limit in (("headline", headline, 60),
                               ("subline", subline, 90),
                               ("cta", cta, 30)):
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{field} must be a non-empty string")
            return plan
        if len(text.strip()) > limit:
            errors.append(
                f"{field} must be <= {limit} characters")
            return plan
        if not _launch_copy_ok(text):
            errors.append(
                f"{field} is placeholder copy, not real copy: "
                f"{text.strip()!r}")
            return plan
    if not isinstance(points, (list, tuple)) \
            or not 1 <= len(points) <= 4:
        errors.append("points must be a list of 1..4 strings")
        return plan
    for point in points:
        if not isinstance(point, str) or not point.strip():
            errors.append("every point must be a non-empty string")
            return plan
        if len(point.strip()) > 40:
            errors.append("every point must be <= 40 characters")
            return plan
        if not _launch_copy_ok(point):
            errors.append(
                f"point is placeholder copy, not real copy: "
                f"{point.strip()!r}")
            return plan
    if not _scene_json_number(duration) \
            or not 3.0 <= float(duration) <= 45.0:
        errors.append("duration must be 3..45 seconds")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width < 160:
        errors.append("width must be an integer >= 160")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or height < 160:
        errors.append("height must be an integer >= 160")
        return plan
    if not isinstance(shots, int) or isinstance(shots, bool) \
            or not 2 <= shots <= 8:
        errors.append("shots must be an integer 2..8")
        return plan
    duration = float(duration)
    shot_list = []
    for i in range(shots):
        shot_list.append({
            "index": i, "name": _LAUNCH_SHOT_NAMES[i],
            "start": round(i * duration / shots, 6),
            "end": round((i + 1) * duration / shots, 6)})
    pack = _LAUNCH_PACKS[pack_id]
    plan.update({"ok": True, "pack_id": pack_id,
                 "palette": dict(pack["palette"]),
                 "bpm": pack["bpm"], "pacing": pack["pacing"],
                 "headline": headline.strip(),
                 "subline": subline.strip(),
                 "points": [p.strip() for p in points],
                 "cta": cta.strip(), "duration": duration,
                 "fps": fps, "width": width, "height": height,
                 "frames": int(round(duration * fps)),
                 "shots": shot_list,
                 "safe_top": int(round(0.14 * height)),
                 "safe_bottom": int(round(0.86 * height))})
    return plan


def dual_master_audio_plan(duration, bpm=120.0, t_start=0.0,
                           cuts=(), rms_db=-17.4, peak_dbfs=-1.0,
                           fps=24):
    """Plan the beat-locked dual-master audio for a launch piece.

    codefilm-studio's audio contract: every major cut lands on a
    real musical bar (``t_start`` + k bars, 4 beats per bar), the
    master is loudness-matched to RMS ~-17.4 dB and the peak stays
    at or below -1.0 dBFS -- zero clipping. Two masters are always
    produced: ``master`` (music + foley) and ``bgm_only`` (music
    alone), so the mix can be re-balanced without re-rendering.
    A cut off the bar grid is refused, naming the cut and the
    nearest bar time; clipping or an RMS outside -17.4 +/- 1.0 dB
    is refused the same way. Returns a plan; renders no audio.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not _scene_json_number(duration) or float(duration) <= 0:
        errors.append("duration must be a positive number")
        return plan
    if not _scene_json_number(bpm) or not 40.0 <= float(bpm) <= 240.0:
        errors.append("bpm must be 40..240")
        return plan
    if not _scene_json_number(t_start) or float(t_start) < 0 \
            or float(t_start) >= float(duration):
        errors.append("t_start must be inside 0..duration")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not _scene_json_number(rms_db) \
            or not -18.4 <= float(rms_db) <= -16.4:
        errors.append("rms_db must be -17.4 +/- 1.0 dB")
        return plan
    if not _scene_json_number(peak_dbfs) or float(peak_dbfs) > -1.0:
        errors.append(
            "peak_dbfs must be <= -1.0 dBFS (zero clipping)")
        return plan
    if not isinstance(cuts, (list, tuple)):
        errors.append("cuts must be a list of times")
        return plan
    duration = float(duration)
    bpm = float(bpm)
    t_start = float(t_start)
    bar_s = 4.0 * 60.0 / bpm
    bars = int((duration - t_start) // bar_s)
    tolerance = 1.0 / fps
    cut_list = []
    for cut in cuts:
        if not _scene_json_number(cut) \
                or not t_start <= float(cut) <= duration:
            errors.append(
                f"cut {cut!r} must be inside t_start..duration")
            return plan
        cut = float(cut)
        nearest_k = int(round((cut - t_start) / bar_s))
        nearest = t_start + nearest_k * bar_s
        if abs(cut - nearest) > tolerance:
            errors.append(
                f"cut {cut:.3f}s is off the bar grid: nearest bar "
                f"is {nearest:.3f}s (bar {bar_s:.3f}s, bpm {bpm:g})")
            return plan
        cut_list.append(round(cut, 6))
    plan.update({"ok": True, "duration": duration, "bpm": bpm,
                 "t_start": t_start, "bar_s": round(bar_s, 6),
                 "bars": bars, "cuts": cut_list,
                 "rms_db": float(rms_db),
                 "peak_dbfs": float(peak_dbfs), "fps": fps,
                 "masters": ["master", "bgm_only"]})
    return plan


def qa_sheet_gate_plan(shots, duration, fps=24, frames=16):
    """Plan the mandatory 16-frame QA sheet gate for a launch piece.

    codefilm-studio renders nothing full-size until 16 frames
    spanning every shot have been inspected on one sheet plus
    3-4 full-res hero frames. This plan computes those frame
    indices: one frame at every shot's midpoint (so every shot is
    covered), filled out to ``frames`` with evenly spread frames,
    de-duplicated and sorted. The hero frames are the first frame
    of up to 4 shots. A request with fewer frames than shots is
    refused -- a shot with no QA frame cannot pass the gate.
    Returns a plan; renders nothing.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(shots, (list, tuple)) or not shots:
        errors.append("shots must be a non-empty list")
        return plan
    windows = []
    for shot in shots:
        if isinstance(shot, dict):
            start, end = shot.get("start"), shot.get("end")
        elif isinstance(shot, (list, tuple)) and len(shot) == 2:
            start, end = shot
        else:
            errors.append("every shot must be a dict or "
                          "(start, end) pair")
            return plan
        if not _scene_json_number(start) \
                or not _scene_json_number(end) \
                or float(end) <= float(start):
            errors.append("every shot needs start < end numbers")
            return plan
        windows.append((float(start), float(end)))
    if not _scene_json_number(duration) or float(duration) <= 0:
        errors.append("duration must be a positive number")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(frames, int) or isinstance(frames, bool) \
            or not 1 <= frames <= 64:
        errors.append("frames must be an integer 1..64")
        return plan
    if frames < len(windows):
        errors.append(
            f"frames ({frames}) must cover every shot "
            f"({len(windows)} shots)")
        return plan
    duration = float(duration)
    total = int(round(duration * fps))
    if total < 1:
        errors.append("duration * fps must be at least 1 frame")
        return plan
    chosen = set()
    coverage = {}
    for i, (start, end) in enumerate(windows):
        mid = int(round((start + end) / 2.0 * fps))
        mid = min(total - 1, max(0, mid))
        chosen.add(mid)
        coverage[i] = [mid]
    step = (total - 1) / max(1, frames - 1) if frames > 1 else 0
    for k in range(frames):
        chosen.add(min(total - 1,
                       int(round(k * step))))
    while len(chosen) < frames:
        # Even spread collided with a midpoint: walk forward from
        # the sparsest gap until the sheet really has `frames`.
        gaps = sorted(chosen)
        best = None
        for a, b in zip(gaps, gaps[1:]):
            if b - a > 1 and (best is None
                             or b - a > best[1] - best[0]):
                best = (a, b)
        if best is None:
            break
        chosen.add((best[0] + best[1]) // 2)
    frame_list = sorted(chosen)[:frames] if len(chosen) > frames \
        else sorted(chosen)
    # Coverage must survive the fill: re-check every shot still
    # owns at least one frame, and record which frames belong to
    # which shot.
    coverage = {}
    for i, (start, end) in enumerate(windows):
        first = int(round(start * fps))
        last = min(total - 1, int(round(end * fps)) - 1)
        owned = [f for f in frame_list if first <= f <= last]
        if not owned:
            errors.append(
                f"shot {i} has no QA frame after the fill")
            return plan
        coverage[i] = owned
    heroes = []
    for i, (start, _end) in enumerate(windows[:4]):
        heroes.append(min(total - 1, max(0, int(round(start * fps)))))
    heroes = sorted(set(heroes))
    plan.update({"ok": True, "frames": frame_list,
                 "times": [round(f / fps, 6) for f in frame_list],
                 "hero_frames": heroes,
                 "coverage": {str(k): v
                              for k, v in coverage.items()},
                 "shots": len(windows), "duration": duration,
                 "fps": fps, "total_frames": total})
    return plan


def _launch_wrap(draw, text, font, max_w):
    """Wrap ``text`` into lines that fit ``max_w`` pixels."""
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w \
                or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_launch_pack_frame(pack_plan, audio_plan, t):
    """Draw one frame of a commercial launch piece at time ``t``.

    Pure and deterministic: the same plans and time always produce
    the same RGB array. The pack palette fills the canvas; the
    headline enters on the Hook shot, the product card slides up
    on Reveal, the proof points list on Proof, and the CTA pill
    lands on the last shot. A beat strip along the bottom marks
    every beat from the audio plan (bar starts taller, in the
    accent) with a marker at the current time, and a chip in the
    top-right names the current shot -- so the picture always
    shows where it is in the film and in the music. Raises
    ``ValueError`` when either plan is not ``ok``, ``t`` is
    outside 0..duration, or the audio plan's duration does not
    match the pack plan's (the beat grid belongs to this film).
    """
    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(pack_plan, dict) or not pack_plan.get("ok") \
            or "shots" not in pack_plan:
        errors = pack_plan.get("errors") if isinstance(pack_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("launch pack plan not ok: "
                         + "; ".join(errors))
    if not isinstance(audio_plan, dict) or not audio_plan.get("ok") \
            or "bar_s" not in audio_plan:
        errors = audio_plan.get("errors") \
            if isinstance(audio_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("dual-master audio plan not ok: "
                         + "; ".join(errors))
    if abs(float(audio_plan["duration"])
           - float(pack_plan["duration"])) > 1e-9:
        raise ValueError(
            "audio plan duration must match the pack plan duration")
    if not _scene_json_number(t) \
            or not 0.0 <= float(t) <= pack_plan["duration"]:
        raise ValueError("t must be inside 0..duration")
    t = float(t)
    width, height = pack_plan["width"], pack_plan["height"]
    pal = pack_plan["palette"]
    bg, ink, accent = pal["bg"], pal["ink"], pal["accent"]
    card_bg, card_ink = pal["card"], pal["card_ink"]
    faint = pal["faint"]
    duration = pack_plan["duration"]
    shots = pack_plan["shots"]
    shot_idx = len(shots) - 1
    for i, shot in enumerate(shots):
        if shot["start"] <= t < shot["end"] or i == len(shots) - 1:
            shot_idx = i
            break
    shot = shots[shot_idx]
    shot_len = max(1e-9, shot["end"] - shot["start"])
    in_shot = min(1.0, max(0.0, (t - shot["start"]) / shot_len))

    def progress(start, end):
        if end <= start:
            return 1.0
        return min(1.0, max(0.0, (t - start) / (end - start)))

    def faded(colour, q):
        return _taste_mix(colour, bg, 1.0 - min(1.0, max(0.0, q)))

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    safe_top = pack_plan["safe_top"]
    safe_bottom = pack_plan["safe_bottom"]
    margin = 28
    # Headline: enters during the first 0.4 s, then stays.
    head_q = progress(0.0, 0.4)
    head_font = _taste_font(44, bold=True)
    lines = _launch_wrap(draw, pack_plan["headline"], head_font,
                         width - 2 * margin)
    line_h = 52
    y = safe_top + 16
    for line in lines[:2]:
        draw.text((margin, y), line, font=head_font,
                  fill=faded(ink, head_q))
        y += line_h
    # Subline: fades in on the Reveal shot.
    sub_q = progress(shots[1]["start"], shots[1]["start"] + 0.5) \
        if len(shots) > 1 else 1.0
    sub_font = _taste_font(20)
    sub_lines = _launch_wrap(draw, pack_plan["subline"], sub_font,
                             width - 2 * margin)
    for line in sub_lines[:2]:
        draw.text((margin, y + 4), line, font=sub_font,
                  fill=faded(faint, sub_q))
        y += 26
    # Product card: slides up 24 px across the Reveal shot.
    card_y0 = 420
    card_y1 = 640
    slide = 0.0
    if len(shots) > 1:
        slide = 24.0 * (1.0 - progress(shots[1]["start"],
                                       shots[1]["end"]))
    card_top = card_y0 + slide
    card_q = 1.0 if shot_idx >= 1 else 0.0
    if card_q > 0.0:
        draw.rounded_rectangle(
            [margin, card_top, width - margin, card_y1],
            radius=18, fill=card_bg, outline=accent, width=3)
        card_font_size = 26
        card_font = _taste_font(card_font_size, bold=True)
        while card_font_size > 16 and draw.textlength(
                pack_plan["headline"], font=card_font) \
                > width - 2 * margin - 40:
            card_font_size -= 2
            card_font = _taste_font(card_font_size, bold=True)
        card_headline = pack_plan["headline"]
        while draw.textlength(card_headline, font=card_font) \
                > width - 2 * margin - 40 and len(card_headline) > 4:
            card_headline = card_headline[:-4] + "\u2026"
        draw.text((margin + 20, card_top + 24),
                  card_headline, font=card_font,
                  fill=card_ink)
        chip_font = _taste_font(18, bold=True)
        chip = pack_plan["pack_id"]
        chip_w = draw.textlength(chip, font=chip_font) + 24
        draw.rounded_rectangle(
            [margin + 20, card_top + 84,
             margin + 20 + chip_w, card_top + 84 + 34],
            radius=17, fill=accent)
        draw.text((margin + 32, card_top + 90), chip,
                  font=chip_font, fill=bg)
        # Accent bar at the card's foot, growing with the shot.
        bar_w = int((width - 2 * margin - 40)
                    * min(1.0, max(0.0, in_shot if shot_idx == 1
                                   else 1.0)))
        draw.rectangle([margin + 20, card_y1 - 28,
                        margin + 20 + bar_w, card_y1 - 18],
                       fill=accent)
    # Proof points: one line per point on the Proof shot onward.
    if shot_idx >= 2:
        point_font = _taste_font(20, bold=True)
        py = card_y1 + 24
        for point in pack_plan["points"]:
            draw.text((margin, py), "\u2022  " + point,
                      font=point_font, fill=ink)
            py += 30
    # CTA pill: fades in during the first 0.5 s of the last shot.
    last = shots[-1]
    cta_q = progress(last["start"], last["start"] + 0.5)
    cta_y = height - 108
    cta_h = 52
    if cta_q > 0.0:
        cta_font = _taste_font(22, bold=True)
        label = pack_plan["cta"]
        text_w = draw.textlength(label, font=cta_font)
        pill_w = int(text_w) + 56
        pill_x0 = (width - pill_w) // 2
        draw.rounded_rectangle(
            [pill_x0, cta_y, pill_x0 + pill_w, cta_y + cta_h],
            radius=cta_h // 2, fill=faded(accent, cta_q))
        draw.text(((width - text_w) // 2, cta_y + 13), label,
                  font=cta_font, fill=faded(bg, cta_q))
    # Shot chip, top-right: the current shot's name.
    chip_font = _taste_font(16, bold=True)
    name = shot["name"]
    name_w = draw.textlength(name, font=chip_font)
    chip_x0 = width - margin - int(name_w) - 24
    draw.rounded_rectangle(
        [chip_x0, safe_top - 8, width - margin, safe_top + 26],
        radius=17, fill=card_bg, outline=faint, width=1)
    draw.text((chip_x0 + 12, safe_top - 1), name,
              font=chip_font, fill=card_ink)
    # Beat strip: one tick per beat, bar starts taller + accent,
    # current-time marker on top.
    strip_y = height - 48
    beat_s = 60.0 / audio_plan["bpm"]
    t_start = audio_plan["t_start"]
    span = width - 2 * margin
    beat = t_start
    while beat <= duration + 1e-9:
        x = margin + (beat / duration) * span
        k = int(round((beat - t_start) / audio_plan["bar_s"]))
        is_bar = abs(beat - (t_start + k * audio_plan["bar_s"])) \
            < 1e-6
        top = strip_y if is_bar else strip_y + 6
        draw.line([x, top, x, strip_y + 14],
                  fill=accent if is_bar else faint, width=2)
        beat += beat_s
    marker_x = margin + (t / duration) * span
    draw.line([marker_x, strip_y - 6, marker_x, strip_y + 18],
              fill=ink, width=3)
    return np.asarray(img)


def launch_pack_frame_hash(pack_plan, audio_plan, t):
    """SHA-256 of one launch-pack frame (determinism proof)."""
    import hashlib
    return hashlib.sha256(
        draw_launch_pack_frame(pack_plan, audio_plan, t)
        .tobytes()).hexdigest()


def render_launch_pack_piece(pack_plan, audio_plan, qa_plan,
                             out_mp4, out_sheet, fps=24,
                             overwrite=False):
    """Render a launch-pack piece -- but only past the QA gate.

    The gate is the point: the render is refused unless the QA
    sheet plan is ``ok`` and every shot owns at least one QA
    frame, so no full-size render starts before the 16 frames
    spanning the shots exist. Frames stream to a local ffmpeg
    (libx264, yuv420p, CRF 18, +faststart) from the same
    :func:`draw_launch_pack_frame` a preview caller uses, and the
    QA sheet is drawn from that same function at the gate's frame
    times -- so the sheet IS the video, frame for frame. Hero
    frames get a gold border on the sheet. Before encoding, the
    mid-time frame is drawn twice and compared byte for byte,
    proving the render path is deterministic. Returns a
    JSON-serialisable report (frame count, paths, SHA-256 of the
    MP4 and the sheet, the QA frame list). Refuses to overwrite
    either output unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(pack_plan, dict) or not pack_plan.get("ok") \
            or "shots" not in pack_plan:
        errors = pack_plan.get("errors") \
            if isinstance(pack_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("launch pack plan not ok: "
                         + "; ".join(errors))
    if not isinstance(audio_plan, dict) or not audio_plan.get("ok") \
            or "bar_s" not in audio_plan:
        errors = audio_plan.get("errors") \
            if isinstance(audio_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("dual-master audio plan not ok: "
                         + "; ".join(errors))
    if not isinstance(qa_plan, dict) or not qa_plan.get("ok") \
            or "frames" not in qa_plan:
        errors = qa_plan.get("errors") if isinstance(qa_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("QA sheet gate plan not ok: "
                         + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != pack_plan["fps"] or fps != audio_plan["fps"] \
            or fps != qa_plan["fps"]:
        raise ValueError("fps must match all three plans")
    # The gate: every shot must own at least one QA frame.
    covered = set()
    for key in qa_plan.get("coverage", {}):
        if qa_plan["coverage"][key]:
            covered.add(int(key))
    missing = [i for i in range(len(pack_plan["shots"]))
               if i not in covered]
    if missing:
        raise ValueError(
            "QA gate blocks the render: shots without a QA frame: "
            + ", ".join(str(i) for i in missing))
    if not isinstance(out_mp4, str) or not out_mp4.strip():
        raise ValueError("out_mp4 must be a non-empty string")
    if not isinstance(out_sheet, str) or not out_sheet.strip():
        raise ValueError("out_sheet must be a non-empty string")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError("out_mp4 exists; pass overwrite=True")
    if os.path.exists(out_sheet) and not overwrite:
        raise ValueError("out_sheet exists; pass overwrite=True")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = pack_plan["width"], pack_plan["height"]
    total_frames = pack_plan["frames"]
    duration = pack_plan["duration"]
    mid = duration / 2
    deterministic = draw_launch_pack_frame(
        pack_plan, audio_plan, mid).tobytes() == \
        draw_launch_pack_frame(pack_plan, audio_plan, mid).tobytes()
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h

    parent = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(parent, exist_ok=True)
    sheet_parent = os.path.dirname(os.path.abspath(out_sheet))
    os.makedirs(sheet_parent, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", str(fps),
         "-i", "-", "-an", "-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-movflags", "+faststart", out_mp4],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            t = frame / fps
            arr = draw_launch_pack_frame(pack_plan, audio_plan, t)
            if pad_w or pad_h:
                arr = np.pad(arr, ((0, pad_h), (0, pad_w), (0, 0)),
                             mode="constant", constant_values=0)
                arr[:, width:, :] = pack_plan["palette"]["bg"]
                arr[height:, :, :] = pack_plan["palette"]["bg"]
            proc.stdin.write(arr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    # QA sheet: 4x4 grid of the gate's frames, drawn by the same
    # function as the encode; hero frames get a gold border.
    qa_frames = qa_plan["frames"]
    heroes = set(qa_plan["hero_frames"])
    thumb_w = 128
    thumb_h = max(1, height * thumb_w // width)
    label_h = 22
    gap = 6
    cols = 4
    rows = (len(qa_frames) + cols - 1) // cols
    title_h = 56
    sheet_w = cols * thumb_w + (cols + 1) * gap
    sheet_h = title_h + rows * (thumb_h + label_h) \
        + (rows + 1) * gap
    sheet = Image.new("RGB", (sheet_w, sheet_h), (250, 250, 248))
    draw = ImageDraw.Draw(sheet)
    title = (f"QA GATE PASS -- {pack_plan['pack_id']} -- "
             f"{len(qa_frames)} frames")
    draw.text((gap, 10), title, font=_qc_font(18, bold=True),
              fill=(30, 30, 30))
    draw.text((gap, 34),
              f"{pack_plan['headline']} -- {duration:.1f}s @ "
              f"{fps}fps, {audio_plan['bpm']:g} BPM, "
              f"{audio_plan['bars']} bars",
              font=_qc_font(14), fill=(90, 90, 90))
    for pos, idx in enumerate(qa_frames):
        row, col = divmod(pos, cols)
        x0 = gap + col * (thumb_w + gap)
        y0 = title_h + gap + row * (thumb_h + label_h + gap)
        arr = draw_launch_pack_frame(pack_plan, audio_plan,
                                     idx / fps)
        thumb = Image.fromarray(arr).resize(
            (thumb_w, thumb_h), Image.LANCZOS)
        sheet.paste(thumb, (x0, y0))
        border = (200, 160, 40) if idx in heroes else (180, 180, 180)
        draw.rectangle([x0, y0, x0 + thumb_w - 1,
                        y0 + thumb_h - 1], outline=border,
                       width=3 if idx in heroes else 1)
        shot_no = 0
        for i, shot in enumerate(pack_plan["shots"]):
            if shot["start"] <= idx / fps < shot["end"]:
                shot_no = i
                break
        else:
            shot_no = len(pack_plan["shots"]) - 1
        # Short label: the shot name already sits in the chip
        # inside the thumb, and the full "S0 Hook t=0.00s HERO"
        # runs past a 128 px thumb into the next column.
        label = f"S{shot_no} t={idx / fps:.2f}s"
        if idx in heroes:
            label += " HERO"
        draw.text((x0, y0 + thumb_h + 4), label,
                  font=_qc_font(13, bold=idx in heroes),
                  fill=(120, 90, 10) if idx in heroes
                  else (90, 90, 90))
    sheet.save(out_sheet, "PNG")

    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    return {"ok": True, "out_mp4": str(out_mp4),
            "out_sheet": str(out_sheet),
            "sha256": _sha256(out_mp4),
            "sheet_sha256": _sha256(out_sheet),
            "width": out_w, "height": out_h, "fps": fps,
            "duration": float(duration),
            "frames": total_frames,
            "pack_id": pack_plan["pack_id"],
            "bpm": audio_plan["bpm"],
            "bars": audio_plan["bars"],
            "cuts": audio_plan["cuts"],
            "masters": audio_plan["masters"],
            "qa_frames": qa_frames,
            "hero_frames": qa_plan["hero_frames"],
            "deterministic": bool(deterministic),
            "local_only": True, "paid_routes": False,
            "network_routes": False}

# ---------------------------------------------------------------------------
# Style batch: one content, many styles, preflight-checked
# (lumtekvn/lumreels study, MIT -- model only, no code copied).
#
# lumreels turns one piece of text into a 9:16 video in one of 100+
# styles: each style is a written description (palette, fonts, layout,
# beat-by-beat timing), a fresh scene is written per style, and a
# 16-frame preview + font check runs BEFORE the render -- missing
# glyphs, overflowing text and tiny type are flagged up front -- and
# "Pick multiple" renders one video per style from the same content.
# Excluded: the Node/HyperFrames/Chrome render route (the Pen stays
# Pillow + NumPy + ffmpeg), Kokoro/VieNeu/edge-tts voices (the Pen
# reuses reference audio only), the MCP/REST server, and the
# Vietnamese-first web UI. What the Pen takes, rebuilt from scratch:
# a batch plan (one content x 1..12 of the Pen's own style kits), a
# typography preflight that measures the real font before any frame
# is rendered, and one deterministic drawFrame per style shared by
# preview and MP4 export.
# ---------------------------------------------------------------------------

_STYLE_BATCH_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_STYLE_BATCH_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_STYLE_BATCH_HEADLINE_PX = 44
_STYLE_BATCH_LINE_PX = 30
_STYLE_BATCH_MIN_PX = 20
_STYLE_BATCH_MAX_HEADLINE_LINES = 2
_STYLE_BATCH_MAX_LINES = 3
_STYLE_BATCH_MARGIN_PX = 48
_STYLE_BATCH_CMAP = None  # lazy: fontTools cmap of the batch font


def _style_batch_font(size, bold=False):
    """Load a DejaVu font at ``size``; fall back to Pillow's default."""
    from PIL import ImageFont

    path = _STYLE_BATCH_FONT_BOLD if bold else _STYLE_BATCH_FONT
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def _style_batch_cmap():
    """Best cmap of the batch font via fontTools, or None if unavailable.

    None means the glyph check is skipped (recorded in the preflight
    report) -- a missing glyph is never silently passed as present.
    """
    global _STYLE_BATCH_CMAP
    if _STYLE_BATCH_CMAP is None:
        try:
            from fontTools.ttLib import TTFont

            _STYLE_BATCH_CMAP = TTFont(
                _STYLE_BATCH_FONT).getBestCmap()
        except Exception:
            _STYLE_BATCH_CMAP = False
    return _STYLE_BATCH_CMAP or None


def _style_batch_wrap(draw, text, font, max_width):
    """Greedy word wrap; returns a list of (line_text, width_px).

    A single word wider than ``max_width`` is returned as its own
    line (still too wide -- the caller refuses it); words are never
    split mid-word.
    """
    words = text.split()
    lines, current = [], []
    width = 0
    space_w = draw.textlength(" ", font=font)
    for word in words:
        w = draw.textlength(word, font=font)
        if current and width + space_w + w > max_width:
            lines.append((" ".join(current), width))
            current, width = [word], w
        else:
            width = width + space_w + w if current else w
            current.append(word)
    if current:
        lines.append((" ".join(current), width))
    return lines


def _style_batch_wrap_words(draw, text, font, max_width):
    """Greedy word wrap; returns lines of (word, x_offset) pairs."""
    lines, current = [], []
    x = 0
    space_w = draw.textlength(" ", font=font)
    for word in text.split():
        w = draw.textlength(word, font=font)
        wx = 0 if not current else x + space_w
        if current and wx + w > max_width:
            lines.append(current)
            current, x = [(word, 0)], int(round(w))
        else:
            current.append((word, int(round(wx))))
            x = int(round(wx + w))
    if current:
        lines.append(current)
    return lines


def style_batch_plan(content, styles, duration, fps=24, width=540,
                     height=960):
    """Plan one content rendered in many styles (a batch).

    Model only (lumtekvn/lumreels study, MIT -- nothing copied):
    the same written content -- headline, caption lines, call to
    action -- is rendered once per style, so one script becomes one
    video per style instead of one video total. ``content`` is a
    dict with ``headline`` (one non-empty line), ``lines`` (1..12
    non-empty caption lines) and optional ``cta``. ``styles`` is
    1..12 distinct style-kit names from the Pen's own catalogue
    (cut_paper, crosshatch, riso, sketchbook, math, pixel,
    isometric); each is resolved through :func:`style_kit_plan`,
    so an unknown or duplicated style is refused here, not at
    render time. ``duration`` is 3..60 s; the lines tile it evenly,
    one slot per line. Returns a plan; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(content, dict):
        errors.append("content must be a dict")
        return plan
    headline = content.get("headline", "")
    if not isinstance(headline, str) or not headline.strip():
        errors.append("content headline must be a non-empty string")
        return plan
    lines = content.get("lines")
    if not isinstance(lines, list) or not 1 <= len(lines) <= 12:
        errors.append("content lines must be a list of 1..12 lines")
        return plan
    for line in lines:
        if not isinstance(line, str) or not line.strip():
            errors.append("every content line must be non-empty")
            return plan
    cta = content.get("cta", "")
    if not isinstance(cta, str):
        errors.append("content cta must be a string")
        return plan
    headline, cta = headline.strip(), cta.strip()
    lines = [line.strip() for line in lines]
    if not isinstance(styles, (list, tuple)) \
            or not 1 <= len(styles) <= 12:
        errors.append("styles must be a list of 1..12 style names")
        return plan
    if len(set(styles)) != len(styles):
        errors.append("styles must not repeat a style")
        return plan
    kits = {}
    for style in styles:
        if not isinstance(style, str) \
                or style not in _STYLE_KIT_CATALOGUE:
            errors.append(
                "unknown style: " + str(style) + " (must be one of "
                + ", ".join(sorted(_STYLE_KIT_CATALOGUE)) + ")")
            return plan
        kit = style_kit_plan(style)
        if not kit["ok"]:
            errors.append(f"style kit {style} refused: "
                          + "; ".join(kit["errors"]))
            return plan
        kits[style] = kit["kit"]
    if not _scene_json_number(duration) or not 3 <= float(duration) <= 60:
        errors.append("duration must be 3..60 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    duration = float(duration)
    slots = []
    slot_s = duration / len(lines)
    for i, line in enumerate(lines):
        slots.append({"index": i, "line": line,
                      "start": round(i * slot_s, 6),
                      "end": round((i + 1) * slot_s, 6)})
    fingerprint = hashlib.sha256(json.dumps(
        {"headline": headline, "lines": lines, "cta": cta,
         "styles": list(styles), "duration": duration,
         "fps": fps, "width": width, "height": height},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan["ok"] = True
    plan["content"] = {"headline": headline, "lines": lines,
                       "cta": cta}
    plan["styles"] = list(styles)
    plan["kits"] = kits
    plan["slots"] = slots
    plan["duration"] = duration
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = height
    plan["frames"] = int(round(duration * fps))
    plan["fingerprint"] = fingerprint
    return plan


def text_preflight_plan(batch_plan,
                        headline_px=_STYLE_BATCH_HEADLINE_PX,
                        line_px=_STYLE_BATCH_LINE_PX,
                        min_px=_STYLE_BATCH_MIN_PX,
                        max_lines=_STYLE_BATCH_MAX_LINES):
    """Typography preflight: measure the real font before rendering.

    Model only (lumtekvn/lumreels study, MIT -- nothing copied):
    the check lumreels runs on its 16-frame preview -- missing
    glyphs, overflowing text and tiny type are flagged before a
    single frame is rendered, not found in the finished MP4. Every
    headline, caption line and call to action is wrapped with the
    real DejaVu font at the real sizes and refused when it wraps to
    more lines than its slot holds, when any wrapped line is wider
    than the safe width (frame width minus the side margins), when
    the type is below ``min_px``, or when any character is missing
    from the font's cmap (checked with fontTools when available).
    Returns a plan keyed to the batch by fingerprint; the render
    refuses a preflight made for different content. Renders nothing.
    """
    from PIL import Image, ImageDraw

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(batch_plan, dict) or not batch_plan.get("ok") \
            or "fingerprint" not in batch_plan:
        errors.append("batch plan must be an ok style_batch_plan")
        return plan
    for name, size in (("headline_px", headline_px),
                       ("line_px", line_px)):
        if not isinstance(size, int) or isinstance(size, bool) \
                or size <= 0:
            errors.append(f"{name} must be a positive integer")
            return plan
    if not isinstance(min_px, int) or isinstance(min_px, bool) \
            or min_px <= 0:
        errors.append("min_px must be a positive integer")
        return plan
    if headline_px < min_px:
        errors.append(
            f"headline type {headline_px}px is below the minimum "
            f"{min_px}px")
        return plan
    if line_px < min_px:
        errors.append(
            f"line type {line_px}px is below the minimum {min_px}px")
        return plan
    if not isinstance(max_lines, int) or isinstance(max_lines, bool) \
            or max_lines < 1:
        errors.append("max_lines must be a positive integer")
        return plan
    width, height = batch_plan["width"], batch_plan["height"]
    safe_width = width - 2 * _STYLE_BATCH_MARGIN_PX
    if safe_width <= 0:
        errors.append("frame too narrow for the text margins")
        return plan
    cmap = _style_batch_cmap()
    probe = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(probe)
    headline_font = _style_batch_font(headline_px, bold=True)
    line_font = _style_batch_font(line_px)

    def _check_text(text, font, limit_lines, label):
        """Measure one string; returns (entry, problems)."""
        wrapped = _style_batch_wrap(draw, text, font, safe_width)
        entry = {"text": text, "lines": [w[0] for w in wrapped],
                 "widths_px": [round(w[1]) for w in wrapped],
                 "max_width_px": max(round(w[1]) for w in wrapped)}
        problems = []
        if len(wrapped) > limit_lines:
            problems.append(
                f"{label} wraps to {len(wrapped)} lines "
                f"(max {limit_lines}): {text!r}")
        for line_text, w in wrapped:
            if w > safe_width:
                problems.append(
                    f"{label} overflows the safe width "
                    f"({round(w)}px > {safe_width}px): {line_text!r}")
        if cmap is not None:
            missing = sorted({ch for ch in text
                              if ord(ch) not in cmap})
            if missing:
                shown = ", ".join(
                    f"U+{ord(ch):04X} {ch!r}" for ch in missing[:4])
                problems.append(
                    f"{label} has glyphs missing from the font: "
                    f"{shown}")
                entry["missing_glyphs"] = [f"U+{ord(ch):04X}"
                                           for ch in missing]
        return entry, problems

    styles = {}
    all_problems = []
    for style in batch_plan["styles"]:
        head_entry, head_problems = _check_text(
            batch_plan["content"]["headline"], headline_font,
            _STYLE_BATCH_MAX_HEADLINE_LINES, "headline")
        line_entries, line_problems = [], []
        for slot in batch_plan["slots"]:
            entry, problems = _check_text(
                slot["line"], line_font, max_lines,
                f"line {slot['index']}")
            line_entries.append(entry)
            line_problems.extend(problems)
        cta_entry, cta_problems = None, []
        if batch_plan["content"]["cta"]:
            cta_entry, cta_problems = _check_text(
                batch_plan["content"]["cta"], line_font, 1, "cta")
        styles[style] = {"headline": head_entry,
                         "lines": line_entries, "cta": cta_entry}
        all_problems.extend(head_problems + line_problems
                            + cta_problems)
    if all_problems:
        errors.extend(all_problems)
        return plan
    plan["ok"] = True
    plan["fingerprint"] = batch_plan["fingerprint"]
    plan["styles"] = styles
    plan["headline_px"] = headline_px
    plan["line_px"] = line_px
    plan["min_px"] = min_px
    plan["max_lines"] = max_lines
    plan["safe_width_px"] = safe_width
    plan["glyph_check"] = "fontTools cmap" if cmap is not None \
        else "skipped (fontTools unavailable)"
    return plan


def _style_batch_motif(draw, img, kit, box, frame_index):
    """Draw one style kit's motif inside ``box`` (x0, y0, x1, y1).

    Pen-original motifs for the seven kits: torn disc, diagonal
    hatch (boils one pixel on alternate frames, like the kit),
    three misregistered riso inks, seeded graphite grain, maths
    grid + sine curve, true low-res pixel blocks, isometric cube.
    Deterministic: every random choice is seeded from the kit.
    """
    import math
    import random

    from PIL import Image

    x0, y0, x1, y1 = box
    inks = kit["inks"]
    accent = kit["accent"]
    texture = kit["texture"]
    seed = kit["seed"]
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if texture == "torn":
        pts = []
        for deg in range(0, 360, 12):
            rad = math.radians(deg)
            r = 95 * (0.86 + 0.14 * math.sin(3 * rad + seed))
            pts.append((cx + r * math.cos(rad),
                        cy + r * 0.8 * math.sin(rad)))
        draw.polygon(pts, fill=inks[0])
        draw.ellipse([cx - 34, cy - 34, cx + 34, cy + 34],
                     fill=accent)
    elif texture == "hatch":
        boil = frame_index % 2
        for k in range(-8, 24):
            x = x0 + k * 22 + boil
            draw.line([(x, y1), (x + (y1 - y0), y0)],
                      fill=inks[0], width=2)
        draw.rectangle([x0, y0, x1, y1], outline=accent, width=4)
    elif texture == "halftone":
        mis = kit.get("misregistration", 0)
        for i, ink in enumerate(inks[:3]):
            ox = (i - 1) * mis
            draw.ellipse([cx - 70 + ox, cy - 70, cx + 70 + ox,
                          cy + 70], outline=ink, width=10)
    elif texture == "grain":
        rng = random.Random(seed)
        for _ in range(220):
            draw.point(
                (rng.randint(x0, x1), rng.randint(y0, y1)),
                fill=inks[0])
        draw.rectangle([x0, y0, x1, y1], outline=accent, width=3)
    elif texture == "grid":
        light = tuple((3 * c + 220) // 4 for c in inks[0])
        for gx in range(x0, x1 + 1, 24):
            draw.line([(gx, y0), (gx, y1)], fill=light, width=1)
        for gy in range(y0, y1 + 1, 24):
            draw.line([(x0, gy), (x1, gy)], fill=light, width=1)
        pts = []
        for sx in range(0, 101):
            px = x0 + (x1 - x0) * sx / 100
            py = cy - 60 * math.sin(2 * math.pi * sx / 100)
            pts.append((px, py))
        draw.line(pts, fill=accent, width=4)
    elif texture == "pixel":
        scale = kit.get("pixel_scale", 4)
        small_w, small_h = max(1, (x1 - x0) // (scale * 3)), \
            max(1, (y1 - y0) // (scale * 3))
        rng = random.Random(seed)
        small = Image.new("RGB", (small_w, small_h))
        spx = small.load()
        for sy in range(small_h):
            for sx in range(small_w):
                spx[sx, sy] = rng.choice(inks)
        block = small.resize((x1 - x0, y1 - y0), Image.NEAREST)
        img.paste(block, (x0, y0))
    else:  # iso
        w, h = (x1 - x0) // 2, (y1 - y0) // 3
        top = [(cx, cy - h), (cx + w, cy - h // 2),
               (cx, cy), (cx - w, cy - h // 2)]
        draw.polygon(top, outline=inks[0], width=3)
        draw.line([(cx - w, cy - h // 2), (cx - w, cy + h // 2),
                   (cx, cy + h), (cx + w, cy + h // 2),
                   (cx + w, cy - h // 2)], fill=inks[0], width=3)
        draw.line([(cx, cy), (cx, cy + h)], fill=accent, width=3)
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=accent)


def draw_style_batch_frame(batch_plan, style_id, t):
    """Draw one frame of one style's video in the batch.

    One pure deterministic drawFrame shared by preview and MP4
    export: the same (style, t) always draws the same pixels. The
    kit's paper, inks and accent colour the frame; its motif fills
    the middle band; the headline fades in over the first half
    second; the current slot's line is drawn word by word, the
    word being spoken in the accent colour; a progress bar, the
    slot chip and (on the last slot) the call to action finish the
    frame. Text uses the same sizes the preflight measures
    (headline 44 bold, lines 30), so a preflight that passed can
    never overflow here. Returns a uint8 ``(H, W, 3)`` array.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(batch_plan, dict) or not batch_plan.get("ok") \
            or "slots" not in batch_plan:
        raise ValueError("style batch plan not ok")
    if style_id not in batch_plan.get("kits", {}):
        raise ValueError("unknown style in this batch: "
                         + str(style_id))
    duration = batch_plan["duration"]
    if not _scene_json_number(t) or not 0 <= float(t) <= duration:
        raise ValueError("t must be within the batch duration")
    t = float(t)
    kit = batch_plan["kits"][style_id]
    width, height = batch_plan["width"], batch_plan["height"]
    paper = kit["paper"]
    ink = kit["inks"][0]
    accent = kit["accent"]
    # The spoken word is marked by colour: when a kit's accent is
    # its ink (the math kit), the colour cue vanishes, so the second
    # ink takes the highlight instead.
    highlight = accent if accent != ink else (
        kit["inks"][1] if len(kit["inks"]) > 1 else accent)
    muted = tuple((c + p) // 2 for c, p in zip(ink, paper))
    img = Image.new("RGB", (width, height), paper)
    draw = ImageDraw.Draw(img)
    margin = _STYLE_BATCH_MARGIN_PX
    safe_width = width - 2 * margin
    headline_font = _style_batch_font(_STYLE_BATCH_HEADLINE_PX,
                                      bold=True)
    line_font = _style_batch_font(_STYLE_BATCH_LINE_PX)
    small_font = _style_batch_font(20)
    # Headline: fades in over the first half second.
    fade = min(1.0, t / 0.5)
    head_colour = tuple(
        int(p + (c - p) * fade) for c, p in zip(ink, paper))
    y = 150
    for line_text, _w in _style_batch_wrap(
            draw, batch_plan["content"]["headline"], headline_font,
            safe_width):
        draw.text((margin, y), line_text, font=headline_font,
                  fill=head_colour)
        y += 54
    # Motif band.
    frame_index = int(t * batch_plan["fps"])
    _style_batch_motif(draw, img, kit,
                       (margin, 330, width - margin, 580),
                       frame_index)
    # Current slot's line, word by word.
    slot = batch_plan["slots"][-1]
    for cand in batch_plan["slots"]:
        if cand["start"] <= t < cand["end"]:
            slot = cand
            break
    words = slot["line"].split()
    slot_s = slot["end"] - slot["start"]
    spoken = min(len(words) - 1,
                 int((t - slot["start"]) / slot_s * len(words))) \
        if words else -1
    wy = 620
    global_idx = 0
    for wline in _style_batch_wrap_words(draw, slot["line"],
                                         line_font, safe_width):
        for word, wx in wline:
            if global_idx < spoken:
                colour = ink
            elif global_idx == spoken:
                colour = highlight
            else:
                colour = muted
            draw.text((margin + wx, wy), word, font=line_font,
                      fill=colour)
            if global_idx == spoken:
                w = draw.textlength(word, font=line_font)
                draw.line([(margin + wx, wy + 38),
                           (margin + wx + w, wy + 38)],
                          fill=highlight, width=3)
            global_idx += 1
        wy += 40
    # Progress bar.
    draw.rectangle([margin, 800, width - margin, 808],
                   fill=muted)
    draw.rectangle([margin, 800,
                    margin + int(safe_width * t / duration), 808],
                   fill=accent)
    # Call to action on the last slot only.
    if batch_plan["content"]["cta"] \
            and slot["index"] == len(batch_plan["slots"]) - 1:
        draw.text((margin, 830), batch_plan["content"]["cta"],
                  font=_style_batch_font(_STYLE_BATCH_LINE_PX,
                                         bold=True),
                  fill=accent)
    # Slot chip.
    chip = (f"{style_id}  ·  {slot['index'] + 1}"
            f"/{len(batch_plan['slots'])}")
    draw.text((margin, 880), chip, font=small_font, fill=muted)
    return np.asarray(img, dtype=np.uint8)


def style_batch_frame_hash(batch_plan, style_id, t):
    """SHA-256 of one style-batch frame (determinism proof)."""
    import hashlib
    return hashlib.sha256(
        draw_style_batch_frame(batch_plan, style_id, t)
        .tobytes()).hexdigest()


def render_style_batch(batch_plan, preflight, out_dir, fps=24,
                       overwrite=False):
    """Render one MP4 per style -- but only past the preflight.

    The gate is the point: the render is refused unless the
    typography preflight is ``ok`` and its fingerprint matches
    this batch, so no video starts before every headline, line and
    call to action has been measured against the real font. Each
    style's MP4 streams to a local ffmpeg (libx264, yuv420p, CRF
    18, +faststart) from the same :func:`draw_style_batch_frame` a
    preview caller uses, so preview and export are frame for
    frame the same. Before encoding, the mid-time frame of each
    style is drawn twice and compared byte for byte, proving the
    render path is deterministic. Returns a JSON-serialisable
    report (one entry per video: path, SHA-256, frames,
    determinism). Refuses to overwrite an existing MP4 unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(batch_plan, dict) or not batch_plan.get("ok") \
            or "fingerprint" not in batch_plan:
        errors = batch_plan.get("errors") \
            if isinstance(batch_plan, dict) \
            else ["plan must be a dict"]
        raise ValueError("style batch plan not ok: "
                         + "; ".join(errors))
    if not isinstance(preflight, dict) or not preflight.get("ok") \
            or preflight.get("fingerprint") \
            != batch_plan["fingerprint"]:
        errors = preflight.get("errors") \
            if isinstance(preflight, dict) \
            else ["preflight must be a dict"]
        raise ValueError(
            "typography preflight not ok for this batch: "
            + "; ".join(errors))
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != batch_plan["fps"]:
        raise ValueError("fps must match the batch plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    outs = {}
    for style in batch_plan["styles"]:
        path = os.path.join(out_dir, f"style_batch_{style}.mp4")
        if os.path.exists(path) and not overwrite:
            raise ValueError(f"{path} exists; pass overwrite=True")
        outs[style] = path
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width, height = batch_plan["width"], batch_plan["height"]
    total_frames = batch_plan["frames"]
    duration = batch_plan["duration"]
    mid = duration / 2
    pad_w, pad_h = width % 2, height % 2
    out_w, out_h = width + pad_w, height + pad_h
    os.makedirs(out_dir, exist_ok=True)

    def _sha256(path):
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    videos = []
    for style in batch_plan["styles"]:
        deterministic = draw_style_batch_frame(
            batch_plan, style, mid).tobytes() == \
            draw_style_batch_frame(batch_plan, style, mid).tobytes()
        out_mp4 = outs[style]
        proc = subprocess.Popen(
            [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}",
             "-r", str(fps), "-i", "-", "-an", "-threads", "1", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-crf", "18", "-movflags",
             "+faststart", out_mp4],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for frame in range(total_frames):
                t = frame / fps
                arr = draw_style_batch_frame(batch_plan, style, t)
                if pad_w or pad_h:
                    arr = np.pad(arr, ((0, pad_h), (0, pad_w),
                                       (0, 0)), mode="constant",
                                 constant_values=0)
                    arr[:, width:, :] = \
                        batch_plan["kits"][style]["paper"]
                    arr[height:, :, :] = \
                        batch_plan["kits"][style]["paper"]
                proc.stdin.write(arr.tobytes())
            proc.stdin.close()
            stderr = proc.stderr.read().decode("utf-8", "replace")
            if proc.wait() != 0:
                raise RuntimeError(
                    f"ffmpeg failed: {stderr.strip()[-500:]}")
        except BaseException:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if os.path.exists(out_mp4):
                os.remove(out_mp4)
            raise
        videos.append({"style": style, "out_mp4": str(out_mp4),
                       "sha256": _sha256(out_mp4),
                       "frames": total_frames,
                       "deterministic": bool(deterministic)})

    return {"ok": True, "out_dir": str(out_dir), "videos": videos,
            "duration": float(duration), "fps": fps,
            "width": out_w, "height": out_h,
            "styles": list(batch_plan["styles"]),
            "preflight": {
                "glyph_check": preflight["glyph_check"],
                "safe_width_px": preflight["safe_width_px"]},
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Workprint loop (JamesDimachkie/make-the-film study, Apache-2.0 --
# model only, nothing copied). A film is built in five steps: state
# the causal arc in two sentences, prove the biggest doubt cheaply,
# build a low-resolution workprint with synced sound early and keep
# it as the baseline, inspect first frame / last frame / every join
# (already covered by film_check gates + qc_rendered_video), and
# verify the delivered master by measurement, reporting unheard
# audio honestly instead of claiming sound nobody heard.
# ---------------------------------------------------------------------------

_WORKPRINT_SCALE = 2  # Workprint is half the master resolution per side.
_WORKPRINT_AV_SYNC_TOL_S = 0.15
_WORKPRINT_DURATION_TOL_S = 0.1
_WORKPRINT_SILENT_DB = -60.0


def _workprint_number(value):
    """True for a real (non-bool) int/float."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _workprint_words(text):
    """Word count of a stripped string (0 for a non-string)."""
    if not isinstance(text, str):
        return 0
    return len(text.strip().split())


def causal_arc_plan(subject, happens, consequence, hook, duration,
                    fps=24, width=540, height=960):
    """Plan a film as a causal arc in two sentences (step 1).

    Model only (make-the-film study, Apache-2.0): the film is
    stated as ``"this happens, so that happens"`` -- ``happens``
    names what the subject does, ``consequence`` names what that
    causes, and the two must differ, or nothing changes and there
    is no film. ``subject`` must name an actor and what it does
    (at least two words); a one-word subject carries no motion
    and is refused. ``hook`` is what the viewer sees in frame
    one -- a film with no first-frame hook is refused. ``duration``
    is 3..60 s. Returns a plan; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    subject = subject.strip() if isinstance(subject, str) else ""
    if _workprint_words(subject) < 2:
        errors.append(
            "subject must name an actor and what it does "
            "(at least two words): " + repr(subject))
        return plan
    happens = happens.strip() if isinstance(happens, str) else ""
    if _workprint_words(happens) < 2:
        errors.append(
            "happens must be a clause of at least two words: "
            + repr(happens))
        return plan
    consequence = consequence.strip() \
        if isinstance(consequence, str) else ""
    if _workprint_words(consequence) < 2:
        errors.append(
            "consequence must be a clause of at least two words: "
            + repr(consequence))
        return plan
    if happens == consequence:
        errors.append(
            "happens and consequence must differ -- nothing "
            "changes, so there is no film")
        return plan
    hook = hook.strip() if isinstance(hook, str) else ""
    if not hook:
        errors.append(
            "hook must name what the viewer sees in frame one")
        return plan
    if not _workprint_number(duration) \
            or not 3 <= float(duration) <= 60:
        errors.append("duration must be 3..60 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    duration = float(duration)
    fingerprint = hashlib.sha256(json.dumps(
        {"subject": subject, "happens": happens,
         "consequence": consequence, "hook": hook,
         "duration": duration, "fps": fps, "width": width,
         "height": height},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan["ok"] = True
    plan["subject"] = subject
    plan["happens"] = happens
    plan["consequence"] = consequence
    plan["hook"] = hook
    plan["duration"] = duration
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = height
    plan["frames"] = int(round(duration * fps))
    plan["fingerprint"] = fingerprint
    return plan


def doubt_proof_plan(arc_plan, doubt, test_t, pass_criterion):
    """Name the biggest doubt and the cheap test that proves it.

    Model only (make-the-film study, Apache-2.0): before the
    rest of the film is built, the riskiest visual, contact
    point or transition is named (``doubt``), one frame time
    inside the arc is picked to inspect (``test_t``), and the
    pass criterion is written down first (``pass_criterion``) --
    what must be visible or true at that frame. Returns a plan
    keyed to the arc by fingerprint; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(arc_plan, dict) or not arc_plan.get("ok") \
            or "fingerprint" not in arc_plan:
        errors.append("arc plan must be an ok causal_arc_plan")
        return plan
    doubt = doubt.strip() if isinstance(doubt, str) else ""
    if not doubt:
        errors.append(
            "doubt must name the riskiest visual, contact point "
            "or transition")
        return plan
    if not _workprint_number(test_t) \
            or not 0 <= float(test_t) <= arc_plan["duration"]:
        errors.append(
            f"test_t must be within the arc (0.."
            f"{arc_plan['duration']} s)")
        return plan
    pass_criterion = pass_criterion.strip() \
        if isinstance(pass_criterion, str) else ""
    if not pass_criterion:
        errors.append(
            "pass_criterion must say what must be visible or "
            "true at the test frame")
        return plan
    fingerprint = hashlib.sha256(json.dumps(
        {"arc_fingerprint": arc_plan["fingerprint"], "doubt": doubt,
         "test_t": float(test_t),
         "pass_criterion": pass_criterion},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan["ok"] = True
    plan["arc_fingerprint"] = arc_plan["fingerprint"]
    plan["doubt"] = doubt
    plan["test_t"] = float(test_t)
    plan["pass_criterion"] = pass_criterion
    plan["fingerprint"] = fingerprint
    return plan


def render_workprint(arc_plan, doubt_plan, draw_frame, out_dir,
                     fps=24, audio_path=None, overwrite=False):
    """Render the low-resolution workprint (step 3) -- the baseline.

    Model only (make-the-film study, Apache-2.0): the full
    timeline runs end to end early, at half resolution per side,
    with the same synced sound the master will carry, and the
    workprint is kept as the baseline the master is judged
    against. ``draw_frame`` is a caller-supplied deterministic
    function ``draw_frame(t, width, height)`` returning a
    ``(H, W, 3)`` uint8 array -- the same function a preview
    caller uses, so preview and workprint are frame for frame
    the same. The render is refused unless the arc and doubt
    plans are ``ok`` and the doubt plan belongs to this arc.
    Before encoding, the mid-time frame is drawn twice and
    compared byte for byte, proving the render path is
    deterministic. ``audio_path``, when given, is muxed in (AAC,
    ``-shortest``) so picture and sound share one clock from
    the first cut. Returns a JSON-serialisable report.
    Refuses to overwrite an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(arc_plan, dict) or not arc_plan.get("ok") \
            or "fingerprint" not in arc_plan:
        errors = arc_plan.get("errors") \
            if isinstance(arc_plan, dict) \
            else ["arc plan must be a dict"]
        raise ValueError("causal arc plan not ok: "
                         + "; ".join(errors))
    if not isinstance(doubt_plan, dict) or not doubt_plan.get("ok") \
            or doubt_plan.get("arc_fingerprint") \
            != arc_plan["fingerprint"]:
        errors = doubt_plan.get("errors") \
            if isinstance(doubt_plan, dict) \
            else ["doubt plan must be a dict"]
        raise ValueError(
            "doubt proof plan not ok for this arc: "
            + "; ".join(errors))
    if not callable(draw_frame):
        raise ValueError("draw_frame must be callable(t, width, height)")
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != arc_plan["fps"]:
        raise ValueError("fps must match the arc plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if audio_path is not None:
        if not isinstance(audio_path, str) or not audio_path.strip():
            raise ValueError("audio_path must be a non-empty string")
        if not os.path.exists(audio_path):
            raise ValueError(f"audio not found: {audio_path}")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = arc_plan["width"] // _WORKPRINT_SCALE
    height = arc_plan["height"] // _WORKPRINT_SCALE
    width -= width % 2
    height -= height % 2
    duration = arc_plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, "workprint.mp4")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = draw_frame(t, width, height)
        arr = np.asarray(arr)
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_frame must return a uint8 array of shape "
                f"(height, width, 3), got shape {arr.shape} dtype "
                f"{arr.dtype}")
        return arr

    mid = duration / 2
    deterministic = _draw(mid).tobytes() == _draw(mid).tobytes()
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-"]
    if audio_path is not None:
        cmd += ["-i", str(audio_path), "-map", "0:v:0",
                "-map", "1:a:0", "-c:a", "aac", "-b:a", "128k",
                "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(), "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "deterministic": bool(deterministic),
            "audio_present": audio_path is not None,
            "audio_path": str(audio_path) if audio_path else None,
            "arc_fingerprint": arc_plan["fingerprint"],
            "doubt_fingerprint": doubt_plan["fingerprint"],
            "subject": arc_plan["subject"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def verify_delivery(path, expected=None, max_peak_dbfs=-1.0,
                    min_mean_db=None, target_lufs=None,
                    lufs_tolerance_lu=1.0, max_true_peak_dbtp=-1.0):
    """Verify the delivered master by measurement (step 5).

    Model only (make-the-film study, Apache-2.0): the exported
    file is verified on the final file itself -- clean decode,
    exact duration, A/V sync, loudness and peak headroom -- and
    unheard audio is reported honestly instead of claimed.
    ``expected`` is an optional dict with ``duration_s``,
    ``width``, ``height``, ``fps`` and ``expect_audio``; anything
    left out is not checked for that key. The preset checks
    (resolution, fps, codec, audio presence) reuse
    :func:`film_export.verify_output` instead of re-implementing
    them; this function adds the measurements only it can make:
    a clean full decode, the exact duration within 0.1 s, the
    video/audio stream durations within 0.15 s of each other,
    and ``volumedetect`` loudness (mean/max) with a peak-headroom
    ceiling (default -1.0 dBFS). On top of that, when an audio
    stream exists, the delivered file's loudness is measured the
    broadcast way -- FFmpeg ``ebur128`` (EBU R128, BS.1770) on
    the encoded file itself, after the AAC encode, not on the
    pre-encode mix (reel-studio / motion-pack model, MIT --
    model only) -- and the measurements are always reported
    (``integrated_lufs``, ``loudness_range_lu``,
    ``true_peak_dbtp``). The true peak is always gated against
    ``max_true_peak_dbtp`` (default -1.0 dBTP, the same safety
    ceiling as ``peak_headroom``). The integrated-loudness gate
    only applies when the caller names a ``target_lufs`` (the
    -14 LUFS master target the Pen's delivery presets aim for):
    with no target the check passes vacuously and the caller
    just reads the measurement -- a delivered file's audio is
    often a reference track, not a -14 master, so the gate must
    not fail it by default. When a target is named, the
    integrated loudness must sit within ``lufs_tolerance_lu``
    of it; a silent or unmeasurable track cannot be certified
    at the target, so ``integrated_loudness`` is False for it.
    A file with no audio stream passes both new checks
    vacuously, like ``peak_headroom`` does.
    ``audio_heard`` is True only
    when an audio stream exists and its mean volume is above
    -60 dB -- a silent track counts as unheard. Returns a
    JSON-serialisable report; ``ok`` is False (never a raise)
    when the file is missing or any named check fails.
    """
    import json
    import os
    import re
    import subprocess

    expected = dict(expected or {})
    if target_lufs is not None and (
            not _workprint_number(target_lufs)
            or not -70.0 <= float(target_lufs) <= 0.0):
        raise ValueError(
            "target_lufs must be None or a number in -70..0")
    if not _workprint_number(lufs_tolerance_lu) \
            or not 0.0 <= float(lufs_tolerance_lu) <= 10.0:
        raise ValueError(
            "lufs_tolerance_lu must be a number in 0..10")
    if not _workprint_number(max_true_peak_dbtp) \
            or not -70.0 <= float(max_true_peak_dbtp) <= 0.0:
        raise ValueError(
            "max_true_peak_dbtp must be a number in -70..0")
    measurements = {"duration_s": None, "width": None,
                    "height": None, "fps": None,
                    "video_codec": None, "has_audio": False,
                    "audio_codec": None,
                    "video_duration_s": None,
                    "audio_duration_s": None,
                    "mean_volume_db": None, "max_volume_db": None,
                    "integrated_lufs": None,
                    "loudness_range_lu": None,
                    "true_peak_dbtp": None}
    checks = {"exists": os.path.exists(str(path)) if path else False,
              "clean_decode": False, "video_codec_h264": False,
              "resolution": False, "fps": False,
              "audio_present": False, "exact_duration": False,
              "av_sync": False, "peak_headroom": False,
              "mean_loudness": False,
              "integrated_loudness": False, "true_peak": False}
    report = {"ok": False, "checks": checks,
              "measurements": measurements, "audio_heard": False,
              "local_only": True, "paid_routes": False,
              "network_routes": False}
    if not checks["exists"]:
        return report

    from film_export import ffprobe_info, verify_output

    info = ffprobe_info(path)
    measurements.update(
        {"duration_s": info["duration_s"], "width": info["width"],
         "height": info["height"], "fps": info["fps"],
         "video_codec": info["video_codec"],
         "has_audio": info["has_audio"],
         "audio_codec": info["audio_codec"]})
    preset = {"width": expected.get("width", info["width"]),
              "height": expected.get("height", info["height"]),
              "fps": expected.get("fps", info["fps"])}
    base = verify_output(path, preset=preset,
                         expect_audio=bool(
                             expected.get("expect_audio", False)),
                         min_duration_s=0.0)
    # verify_output's "duration" is only a >= 0 floor -- the exact
    # duration is measured below, so it is not merged in.
    checks["exists"] = bool(base["checks"]["exists"])
    checks["resolution"] = bool(base["checks"]["resolution"])
    checks["fps"] = bool(base["checks"]["fps"])
    checks["video_codec_h264"] = bool(base["checks"]["video_codec"])
    checks["audio_present"] = bool(base["checks"]["audio_present"])

    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    checks["clean_decode"] = decode.returncode == 0 \
        and not decode.stderr.strip()

    probe = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", "-show_format", str(path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if probe.returncode == 0:
        data = json.loads(probe.stdout.decode("utf-8"))
        fmt_dur = data.get("format", {}).get("duration")
        for stream in data.get("streams", []):
            dur = stream.get("duration") or fmt_dur
            if stream.get("codec_type") == "video" and dur:
                measurements["video_duration_s"] = float(dur)
            elif stream.get("codec_type") == "audio" and dur:
                measurements["audio_duration_s"] = float(dur)
    if "duration_s" in expected and expected["duration_s"] is not None:
        checks["exact_duration"] = \
            measurements["duration_s"] is not None and abs(
                measurements["duration_s"]
                - float(expected["duration_s"])) \
            <= _WORKPRINT_DURATION_TOL_S
    else:
        checks["exact_duration"] = True
    if measurements["has_audio"] \
            and measurements["video_duration_s"] is not None \
            and measurements["audio_duration_s"] is not None:
        checks["av_sync"] = abs(
            measurements["video_duration_s"]
            - measurements["audio_duration_s"]) \
            <= _WORKPRINT_AV_SYNC_TOL_S
    else:
        checks["av_sync"] = True

    if measurements["has_audio"]:
        loud = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(path), "-vn",
             "-af", "volumedetect", "-f", "null", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        text = loud.stderr.decode("utf-8", "replace")

        def _db(name):
            match = re.search(
                name + r":\s*(-?\d+(?:\.\d+)?|-inf)\s*dB", text)
            if not match or match.group(1) == "-inf":
                return None
            return float(match.group(1))

        measurements["mean_volume_db"] = _db("mean_volume")
        measurements["max_volume_db"] = _db("max_volume")
        if measurements["max_volume_db"] is not None:
            checks["peak_headroom"] = measurements["max_volume_db"] \
                <= float(max_peak_dbfs)
        else:
            # Silent track: no peak exists to exceed the ceiling;
            # the silence itself is reported via audio_heard=False.
            checks["peak_headroom"] = True
        # EBU R128 on the encoded file itself: integrated loudness,
        # loudness range and true peak, measured after the AAC
        # encode -- a pre-encode mix measurement would not catch
        # what the encoder did to the level.
        ebu = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(path), "-vn",
             "-af", "ebur128=peak=true", "-f", "null", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ebu_text = ebu.stderr.decode("utf-8", "replace")
        # Only the Summary block holds the final values: the
        # per-frame lines above it print running momentary /
        # integrated figures (a file that starts quiet reports
        # I: -70.0 LUFS there), and audio_v25._ebur128 does the
        # same slice. Without it the first running value wins.
        summary_at = ebu_text.rfind("Summary:")
        summary = ebu_text[summary_at:] if summary_at >= 0 else ""

        def _ebu(name, unit):
            match = re.search(
                name + r":\s*(-?inf|-?\d+(?:\.\d+)?)\s*" + unit,
                summary)
            if not match or match.group(1) == "-inf":
                return None
            return float(match.group(1))

        measurements["integrated_lufs"] = _ebu("I", "LUFS")
        measurements["loudness_range_lu"] = _ebu("LRA", "LU")
        # This FFmpeg build prints the true peak as dBFS; older
        # builds print dBTP -- accept either unit for the value.
        measurements["true_peak_dbtp"] = _ebu(
            "Peak", r"dB(?:FS|TP)")
        if measurements["integrated_lufs"] is not None:
            if target_lufs is None:
                # No target named: measure-only, the gate does
                # not apply (see the docstring).
                checks["integrated_loudness"] = True
            else:
                checks["integrated_loudness"] = abs(
                    measurements["integrated_lufs"]
                    - float(target_lufs)) \
                    <= float(lufs_tolerance_lu)
        else:
            # Silent or unmeasurable track: no integrated
            # loudness exists to sit at the target, so it cannot
            # be certified when a target is named; with no
            # target the silence itself is reported via
            # audio_heard=False.
            checks["integrated_loudness"] = target_lufs is None
        if measurements["true_peak_dbtp"] is not None:
            checks["true_peak"] = measurements["true_peak_dbtp"] \
                <= float(max_true_peak_dbtp)
        else:
            # No peak exists to exceed the ceiling (same
            # convention as peak_headroom for a silent track).
            checks["true_peak"] = True
        if min_mean_db is not None:
            checks["mean_loudness"] = \
                measurements["mean_volume_db"] is not None and \
                measurements["mean_volume_db"] >= float(min_mean_db)
        else:
            checks["mean_loudness"] = True
        report["audio_heard"] = \
            measurements["mean_volume_db"] is not None and \
            measurements["mean_volume_db"] > _WORKPRINT_SILENT_DB
    else:
        checks["peak_headroom"] = True
        checks["mean_loudness"] = True
        checks["integrated_loudness"] = True
        checks["true_peak"] = True
    report["ok"] = all(checks.values())
    return report

# ---------------------------------------------------------------------------
# UI continuity: FLIP shared-element transitions + anti-ghosting windows
# (WoYun520/continuity-craft study, MIT -- model only).
# ---------------------------------------------------------------------------

_FLIP_GHOST_OUT = (0.25, 0.35)
_FLIP_GHOST_IN = (0.45, 0.55)
_FLIP_DESKTOP_FACTOR = 2.0 / 3.0
_FLIP_DURATION_MIN_S = 0.3
_FLIP_DURATION_MAX_S = 1.2
_FLIP_CANVAS_MARGIN_PX = 8
_FLIP_GRID_GAP_PX = 16
_FLIP_PAPER = (244, 240, 232)
_FLIP_INK = (28, 28, 32)
_FLIP_MUTED = (120, 118, 112)
_FLIP_CARD = (0, 150, 136)
_FLIP_SIBLING = (198, 194, 186)
_FLIP_DIVIDER = (180, 176, 168)
_FLIP_BAR_BG = (210, 206, 198)


def flip_opacity(progress, role):
    """Opacity of an element at transition progress ``progress``.

    Model only (continuity-craft study, MIT): the anti-ghosting
    windows -- an outgoing element fades out inside 25-35% of the
    transition, an incoming element fades in past 45-55%, so the
    two never overlap as ghosts. ``role`` is "outgoing" or
    "incoming"; anything else, or a progress outside 0..1, is
    refused. Returns a float 0..1.
    """
    if not _workprint_number(progress) \
            or not 0.0 <= float(progress) <= 1.0:
        raise ValueError("progress must be a number in 0..1")
    if role == "outgoing":
        start, end = _FLIP_GHOST_OUT
        if progress <= start:
            return 1.0
        if progress >= end:
            return 0.0
        return 1.0 - (float(progress) - start) / (end - start)
    if role == "incoming":
        start, end = _FLIP_GHOST_IN
        if progress <= start:
            return 0.0
        if progress >= end:
            return 1.0
        return (float(progress) - start) / (end - start)
    raise ValueError("role must be 'outgoing' or 'incoming'")


def _flip_rect(value, name, width, height):
    """Validate a (x, y, w, h) rect inside the canvas."""
    if not isinstance(value, (tuple, list)) or len(value) != 4:
        raise ValueError(f"{name} must be a (x, y, w, h) rect")
    if any(not isinstance(v, int) or isinstance(v, bool)
           for v in value):
        raise ValueError(f"{name} must hold four integers")
    x, y, w, h = value
    if w <= 0 or h <= 0:
        raise ValueError(f"{name} must have positive size")
    if x < _FLIP_CANVAS_MARGIN_PX or y < _FLIP_CANVAS_MARGIN_PX \
            or x + w > width - _FLIP_CANVAS_MARGIN_PX \
            or y + h > height - _FLIP_CANVAS_MARGIN_PX:
        raise ValueError(
            f"{name} must sit inside the canvas with a "
            f"{_FLIP_CANVAS_MARGIN_PX} px margin")
    return (x, y, w, h)


def _flip_grid_cells(from_rect):
    """The 2x2 grid cells around ``from_rect`` (top-left cell)."""
    x, y, w, h = from_rect
    gap = _FLIP_GRID_GAP_PX
    return [(x, y, w, h), (x + w + gap, y, w, h),
            (x, y + h + gap, w, h),
            (x + w + gap, y + h + gap, w, h)]


def flip_transition_plan(from_rect, to_rect, label, device="mobile",
                         duration=None, width=540, height=480,
                         fps=24):
    """Plan a FLIP shared-element transition (First/Last/Invert/Play).

    Model only (continuity-craft study, MIT): one element moves
    from its grid cell (``from_rect``) to its hero place
    (``to_rect``) while the card's old-position ghost fades out
    inside the 25-35% window and the hero content fades in past
    45-55% -- transform and opacity only, never layout jumps.
    The sibling cards stay put: only the moving element and its
    ghost take part in the transition. ``duration``
    is the mobile duration, 0.3..1.2 s (default 0.6); on desktop
    the same transition runs at ~2/3 of the mobile duration, the
    study's desktop speed calibration. ``from_rect`` and
    ``to_rect`` must differ, or nothing moves and there is no
    transition. The plan is in one half's space (default
    540x480); the compare reel stacks two halves. Returns a
    plan; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(width, int) or isinstance(width, bool) \
            or width <= 0 or not isinstance(height, int) \
            or isinstance(height, bool) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    try:
        from_rect = _flip_rect(from_rect, "from_rect", width, height)
        to_rect = _flip_rect(to_rect, "to_rect", width, height)
    except ValueError as exc:
        errors.append(str(exc))
        return plan
    if from_rect == to_rect:
        errors.append(
            "from_rect and to_rect must differ -- nothing moves, "
            "so there is no transition")
        return plan
    label = label.strip() if isinstance(label, str) else ""
    if not label:
        errors.append("label must name the moving element")
        return plan
    if len(label) > 40:
        errors.append("label must fit in 40 characters")
        return plan
    if device not in ("mobile", "desktop"):
        errors.append("device must be 'mobile' or 'desktop'")
        return plan
    if duration is None:
        duration_mobile = 0.6
    elif _workprint_number(duration) \
            and _FLIP_DURATION_MIN_S <= float(duration) \
            <= _FLIP_DURATION_MAX_S:
        duration_mobile = float(duration)
    else:
        errors.append(
            "duration must be 0.3..1.2 s (mobile)")
        return plan
    if device == "desktop":
        duration_eff = round(
            duration_mobile * _FLIP_DESKTOP_FACTOR, 3)
    else:
        duration_eff = duration_mobile
    fingerprint = hashlib.sha256(json.dumps(
        {"from_rect": from_rect, "to_rect": to_rect,
         "label": label, "device": device,
         "duration_mobile": duration_mobile,
         "duration": duration_eff, "width": width,
         "height": height, "fps": fps,
         "ghost_out": _FLIP_GHOST_OUT,
         "ghost_in": _FLIP_GHOST_IN},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan["ok"] = True
    plan["from_rect"] = from_rect
    plan["to_rect"] = to_rect
    plan["label"] = label
    plan["device"] = device
    plan["duration_mobile"] = duration_mobile
    plan["duration"] = duration_eff
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = height
    plan["frames"] = int(round(duration_eff * fps))
    plan["ghost_out"] = _FLIP_GHOST_OUT
    plan["ghost_in"] = _FLIP_GHOST_IN
    plan["easing"] = "spring"
    plan["fingerprint"] = fingerprint
    return plan


def continuity_compare_plan(flip_plan, duration=4.0, fps=24):
    """Plan a before/after compare reel: Default AI snap vs FLIP.

    Model only (continuity-craft study, MIT): the study's Live
    Studio shows every pattern as a synced Before (``Default
    AI``) vs After (``Continuity``) compare -- the same content,
    the same clock, the difference is the motion. The top half
    teleports the card at the midpoint of the transition window
    with no easing and no ghost windows; the bottom half runs
    the FLIP with the anti-ghosting windows. The transition
    runs in the middle 60% of the duration (start 20%, end
    80%) so the viewer sees the grid state, the move, and the
    hero state. Both halves end on the same frame -- the grid
    plus the hero card -- so the compare is the motion, not a
    different end state. The 2x2 grid around the moving card must fit in
    the half and the hero rect must sit below it, or the plan
    is refused naming the clash. Returns a plan keyed to the
    flip plan by fingerprint; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(flip_plan, dict) or not flip_plan.get("ok") \
            or "fingerprint" not in flip_plan:
        errors.append("flip plan must be an ok flip_transition_plan")
        return plan
    if not _workprint_number(duration) \
            or not 2 <= float(duration) <= 8:
        errors.append("duration must be 2..8 s")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if fps != flip_plan["fps"]:
        errors.append("fps must match the flip plan")
        return plan
    duration = float(duration)
    width, half_h = flip_plan["width"], flip_plan["height"]
    cells = _flip_grid_cells(flip_plan["from_rect"])
    for cell in cells:
        try:
            _flip_rect(cell, "grid cell", width, half_h)
        except ValueError as exc:
            errors.append(str(exc))
            return plan
    grid_bottom = max(c[1] + c[3] for c in cells)
    if flip_plan["to_rect"][1] < grid_bottom + 12:
        errors.append(
            "to_rect must sit below the grid (at least 12 px "
            f"under its bottom at y={grid_bottom})")
        return plan
    start = round(0.2 * duration, 3)
    end = round(0.8 * duration, 3)
    fingerprint = hashlib.sha256(json.dumps(
        {"flip_fingerprint": flip_plan["fingerprint"],
         "duration": duration, "fps": fps,
         "start": start, "end": end},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan["ok"] = True
    plan["flip"] = flip_plan
    plan["grid"] = cells
    plan["duration"] = duration
    plan["fps"] = fps
    plan["width"] = width
    plan["height"] = half_h * 2
    plan["half_height"] = half_h
    plan["start"] = start
    plan["end"] = end
    plan["halves"] = ("snap", "flip")
    plan["labels"] = ("DEFAULT AI · SNAP", "CONTINUITY · FLIP")
    plan["frames"] = int(round(duration * fps))
    plan["fingerprint"] = fingerprint
    return plan


def _flip_lerp_rect(from_rect, to_rect, e):
    """Interpolate a rect by factor ``e`` (spring may overshoot)."""
    return tuple(int(round(f + (t - f) * e))
                 for f, t in zip(from_rect, to_rect))


def _flip_clamp_rect(rect, width, height):
    """Keep a rect inside the canvas (spring overshoot guard)."""
    x, y, w, h = rect
    x = max(_FLIP_CANVAS_MARGIN_PX,
            min(x, width - _FLIP_CANVAS_MARGIN_PX - w))
    y = max(_FLIP_CANVAS_MARGIN_PX,
            min(y, height - _FLIP_CANVAS_MARGIN_PX - h))
    return (x, y, w, h)


def draw_flip_frame(compare_plan, t):
    """Draw one frame of the compare reel.

    One pure deterministic drawFrame shared by preview and MP4
    export: the same (plan, t) always draws the same pixels.
    The top half is the snap: the card sits in its grid cell
    until the midpoint of the transition window, then teleports
    to the hero rect and its content appears at once. The bottom
    half is the FLIP: the card travels with a spring ease, its
    old-position ghost outline fades out inside 25-35% of the
    window, and the hero content fades in past 45-55%. The
    sibling cards stay visible in both halves, so both halves
    end on the same frame. A progress bar at the bottom of
    each half shows the transition. Returns a uint8
    ``(H, W, 3)`` array.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(compare_plan, dict) \
            or not compare_plan.get("ok") \
            or "flip" not in compare_plan:
        raise ValueError("compare plan not ok")
    duration = compare_plan["duration"]
    if not _scene_json_number(t) or not 0 <= float(t) <= duration:
        raise ValueError("t must be within the compare duration")
    t = float(t)
    flip = compare_plan["flip"]
    width, height = compare_plan["width"], compare_plan["height"]
    half_h = compare_plan["half_height"]
    start, end = compare_plan["start"], compare_plan["end"]
    if t <= start:
        progress = 0.0
    elif t >= end:
        progress = 1.0
    else:
        progress = (t - start) / (end - start)
    # The window edges are rounded seconds, so the raw ratio
    # lands on 0.4999999999999999 at the exact midpoint; round
    # it, or the snap teleport and the ghost windows miss their
    # boundary frames by one.
    progress = round(progress, 6)
    img = Image.new("RGB", (width, height), _FLIP_PAPER)
    draw = ImageDraw.Draw(img)
    label_font = _taste_font(20, bold=True)
    title_font = _taste_font(24, bold=True)
    small_font = _taste_font(18)
    from_rect = flip["from_rect"]
    to_rect = flip["to_rect"]
    siblings = [c for c in compare_plan["grid"]
                if c != from_rect]
    for half, oy in enumerate((0, half_h)):
        kind = compare_plan["halves"][half]
        draw.text((24, oy + 16), compare_plan["labels"][half],
                  font=label_font, fill=_FLIP_INK)
        # Sibling cards stay visible in both halves: they are
        # not part of the transition, only the moving card and
        # its ghost are.
        for cell in siblings:
            draw.rounded_rectangle(
                [cell[0], oy + cell[1],
                 cell[0] + cell[2], oy + cell[1] + cell[3]],
                radius=10, fill=_FLIP_SIBLING,
                outline=_FLIP_MUTED, width=2)
        # The FLIP's outgoing ghost: the card's old-position
        # outline, fading out inside the 25-35% window. It is
        # drawn under the card, so at progress 0 it is hidden
        # behind it and only shows once the card has left.
        if kind == "flip":
            ghost_opacity = flip_opacity(progress, "outgoing")
            if ghost_opacity > 0.0:
                ghost = _taste_mix(_FLIP_PAPER, _FLIP_CARD,
                                   ghost_opacity)
                draw.rounded_rectangle(
                    [from_rect[0], oy + from_rect[1],
                     from_rect[0] + from_rect[2],
                     oy + from_rect[1] + from_rect[3]],
                    radius=10, outline=ghost, width=3)
        # The moving card.
        if kind == "snap":
            rect = from_rect if progress < 0.5 else to_rect
            content_opacity = 1.0 if progress >= 0.5 else 0.0
        else:
            eased = _taste_ease("spring", progress)
            rect = _flip_clamp_rect(
                _flip_lerp_rect(from_rect, to_rect, eased),
                width, half_h)
            content_opacity = flip_opacity(progress, "incoming")
        draw.rounded_rectangle(
            [rect[0], oy + rect[1],
             rect[0] + rect[2], oy + rect[1] + rect[3]],
            radius=10, fill=_FLIP_CARD)
        # Hero content: the label plus two text bars, fading in
        # with the incoming ghost window (FLIP) or appearing at
        # once with the teleport (snap).
        if content_opacity > 0.0 and rect[2] >= 200:
            text_fill = _taste_mix(
                _FLIP_CARD, (255, 255, 255), content_opacity)
            bar_fill = _taste_mix(
                _FLIP_CARD, (220, 245, 242), content_opacity)
            draw.text((rect[0] + 16, oy + rect[1] + 16),
                      flip["label"], font=title_font, fill=text_fill)
            bar_w = int((rect[2] - 32) * 0.85)
            draw.rectangle(
                [rect[0] + 16, oy + rect[1] + 58,
                 rect[0] + 16 + bar_w, oy + rect[1] + 68],
                fill=bar_fill)
            draw.rectangle(
                [rect[0] + 16, oy + rect[1] + 78,
                 rect[0] + 16 + int(bar_w * 0.7),
                 oy + rect[1] + 88],
                fill=bar_fill)
        # Transition progress bar at the bottom of the half.
        bar_y = oy + half_h - 24
        draw.rectangle([24, bar_y, width - 24, bar_y + 6],
                       fill=_FLIP_BAR_BG)
        draw.rectangle(
            [24, bar_y,
             24 + int((width - 48) * progress), bar_y + 6],
            fill=_FLIP_CARD)
        # Top-right, not bottom-left: the hero card grows over
        # the bottom-left corner once it has landed.
        draw.text((width - 64, oy + 16),
                  f"{int(round(progress * 100))}%",
                  font=small_font, fill=_FLIP_MUTED)
    draw.line([(0, half_h), (width, half_h)], fill=_FLIP_DIVIDER,
              width=3)
    return np.asarray(img, dtype=np.uint8)


def flip_frame_hash(compare_plan, t):
    """SHA-256 of one compare-reel frame (determinism proof)."""
    import hashlib
    return hashlib.sha256(
        draw_flip_frame(compare_plan, t).tobytes()).hexdigest()


def render_flip_reel(compare_plan, out_dir, fps=24, overwrite=False):
    """Render the before/after compare reel as one MP4.

    Model only (continuity-craft study, MIT): the reel runs the
    same card move twice on one clock -- snap on top, FLIP below
    -- from the same deterministic drawFrame a preview caller
    uses, so preview and export are frame for frame the same.
    The render is refused unless the compare plan is ``ok`` and
    ``fps`` matches it. Before encoding, the mid-time frame is
    drawn twice and compared byte for byte, proving the render
    path is deterministic. Returns a JSON-serialisable report.
    Refuses to overwrite an existing MP4 unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(compare_plan, dict) \
            or not compare_plan.get("ok") \
            or "fingerprint" not in compare_plan \
            or "flip" not in compare_plan \
            or "duration" not in compare_plan \
            or "fps" not in compare_plan:
        errors = compare_plan.get("errors") \
            if isinstance(compare_plan, dict) \
            else ["compare plan must be a dict"]
        raise ValueError("compare plan not ok: "
                         + "; ".join(errors))
    # The stored fingerprint must match a fresh recomputation
    # from the embedded flip plan: a tampered fingerprint, or a
    # flip plan swapped after the compare was made, is refused.
    expect = continuity_compare_plan(
        compare_plan.get("flip"), duration=compare_plan["duration"],
        fps=compare_plan["fps"])
    if not expect["ok"] or expect["fingerprint"] \
            != compare_plan["fingerprint"]:
        raise ValueError(
            "compare plan fingerprint mismatch: the flip plan "
            "does not match the compare plan")
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != compare_plan["fps"]:
        raise ValueError("fps must match the compare plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = compare_plan["width"]
    height = compare_plan["height"]
    duration = compare_plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, "flip_compare.mp4")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = draw_flip_frame(compare_plan, t)
        arr = np.asarray(arr)
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_flip_frame must return a uint8 array of "
                f"shape (height, width, 3), got shape {arr.shape} "
                f"dtype {arr.dtype}")
        return arr

    mid = duration / 2
    deterministic = _draw(mid).tobytes() == _draw(mid).tobytes()
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an", "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(), "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "deterministic": bool(deterministic),
            "compare_fingerprint": compare_plan["fingerprint"],
            "flip_fingerprint":
                compare_plan["flip"]["fingerprint"],
            "halves": compare_plan["halves"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}

# Scene graph (dangminhtai/motionkit2d study, 0 stars, created
# 2026-11-29, HEAD 8564687f, licence unverified -- NO LICENSE
# file in the tree, so model only, no code copied): a rig with
# named anchors, props attached to those anchors, a Camera2D
# that follows the actor, and a HUD root that never moves with
# the camera. The Pen's take is a plan + one pure deterministic
# drawFrame shared by preview and MP4 export, with the world
# drawn in world space, the camera applied as a transform, and
# the HUD drawn last in screen space.
_SCENE_GRAPH_ANCHORS = ("feet", "head", "hand")
_SCENE_GRAPH_PROP_SHAPES = ("flag", "book", "lantern")
_SCENE_GRAPH_LANDMARK_KINDS = ("tree", "sign", "house")
_SCENE_GRAPH_HUD_CORNERS = ("tl", "tr", "bl", "br")
_SCENE_GRAPH_PAPER = (244, 240, 232)
_SCENE_GRAPH_GROUND = (222, 205, 170)
_SCENE_GRAPH_INK = (40, 36, 32)
_SCENE_GRAPH_TUNIC = (46, 120, 110)
_SCENE_GRAPH_LEGS = (74, 74, 84)
_SCENE_GRAPH_SKIN = (232, 190, 150)
_SCENE_GRAPH_LEAF = (90, 140, 90)
_SCENE_GRAPH_LEAF_DARK = (60, 120, 70)
_SCENE_GRAPH_HUD_BG = (28, 28, 32)
_SCENE_GRAPH_HUD_FG = (244, 240, 232)
_SCENE_GRAPH_BAR_BG = (200, 195, 185)
_SCENE_GRAPH_DURATION_MIN_S = 2.0
_SCENE_GRAPH_DURATION_MAX_S = 12.0
_SCENE_GRAPH_ACTOR_H_PX = 200.0


def _scene_graph_int(value):
    """True for a real int (bools are not ints here)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _scene_graph_rgb(value, name):
    """Validate an (r, g, b) colour; returns the tuple or None."""
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        return None
    if any(not _scene_graph_int(v) or not 0 <= v <= 255
           for v in value):
        return None
    return (int(value[0]), int(value[1]), int(value[2]))


def _scene_graph_xy(value):
    """Validate an (x, y) offset of two ints; returns it or None."""
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return None
    if any(not _scene_graph_int(v) for v in value):
        return None
    return (int(value[0]), int(value[1]))


def scene_graph_plan(actor, props=(), world=None, camera=None,
                     hud=(), duration=4.0, fps=24, width=540,
                     height=960):
    """Plan a scene-graph walk: rig + anchored props + camera + HUD.

    Model only (motionkit2d study, licence unverified): one
    actor walks a world at constant speed while the camera
    follows it; props hang off the rig's named anchors
    (``feet`` / ``head`` / ``hand``) and move with the body;
    the HUD is a separate screen-space root, so its chips and
    progress bar never pan or zoom with the camera. ``actor``
    is ``{"name", "start_x", "speed_px_s", "steps_per_second",
    "scale", "wave"}``; ``props`` is 0..4 ``{"name", "anchor",
    "offset", "size", "shape", "color"}``; ``world`` is
    ``{"length_px", "ground_y", "landmarks"}`` with landmarks
    ``{"x", "kind", "label"}``; ``camera`` is ``{"follow",
    "zoom", "lead_px"}``; ``hud`` is 0..3 ``{"text", "corner",
    "size"}``. Refusals name the problem: an unknown anchor,
    a zoom outside 0.5..2.0, a landmark outside the world, or
    an actor that walks past the end of the world before the
    duration is up. Returns a plan; renders nothing.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not _scene_graph_int(width) or width <= 0 \
            or not _scene_graph_int(height) or height <= 0:
        errors.append("width and height must be positive integers")
        return plan
    if not _scene_graph_int(fps) or fps <= 0:
        errors.append("fps must be a positive integer")
        return plan
    if not _scene_json_number(duration) \
            or not _SCENE_GRAPH_DURATION_MIN_S \
            <= float(duration) <= _SCENE_GRAPH_DURATION_MAX_S:
        errors.append(
            "duration must be "
            f"{_SCENE_GRAPH_DURATION_MIN_S}.."
            f"{_SCENE_GRAPH_DURATION_MAX_S} s")
        return plan
    duration = float(duration)
    # World first: the actor and landmark checks need its size.
    if not isinstance(world, dict):
        errors.append("world must be a dict")
        return plan
    length_px = world.get("length_px")
    if not _scene_graph_int(length_px) \
            or length_px < width + 400:
        errors.append(
            "world length_px must be an int >= width + 400 "
            f"({width + 400}) so the walk has somewhere to go")
        return plan
    ground_y = world.get("ground_y")
    if not _scene_graph_int(ground_y) \
            or not int(height * 0.55) <= ground_y \
            <= int(height * 0.95):
        errors.append(
            "world ground_y must sit in the lower half of the "
            "frame (55%..95% of the height)")
        return plan
    landmarks_in = world.get("landmarks", [])
    if not isinstance(landmarks_in, list) \
            or len(landmarks_in) > 8:
        errors.append("world landmarks must be a list of 0..8")
        return plan
    landmarks = []
    for i, mark in enumerate(landmarks_in):
        if not isinstance(mark, dict):
            errors.append(f"landmark {i} must be a dict")
            return plan
        lx = mark.get("x")
        if not _scene_graph_int(lx) or not 0 <= lx <= length_px:
            errors.append(
                f"landmark {i} x must be inside the world "
                f"(0..{length_px})")
            return plan
        kind = mark.get("kind")
        if kind not in _SCENE_GRAPH_LANDMARK_KINDS:
            errors.append(
                f"landmark {i} kind must be one of "
                + ", ".join(_SCENE_GRAPH_LANDMARK_KINDS))
            return plan
        label = mark.get("label", "")
        if not isinstance(label, str) or len(label) > 20:
            errors.append(
                f"landmark {i} label must be at most 20 "
                "characters")
            return plan
        if kind == "sign" and not label.strip():
            errors.append(
                f"landmark {i}: a sign needs its label text")
            return plan
        landmarks.append({"x": lx, "kind": kind, "label": label})
    world_norm = {"length_px": length_px, "ground_y": ground_y,
                  "landmarks": landmarks}
    # Actor: the walk must fit inside the world.
    if not isinstance(actor, dict):
        errors.append("actor must be a dict")
        return plan
    name = actor.get("name")
    if not isinstance(name, str) or not name.strip() \
            or len(name) > 40:
        errors.append(
            "actor name must be 1..40 characters")
        return plan
    start_x = actor.get("start_x")
    if not _scene_json_number(start_x) \
            or not 0 <= float(start_x) <= length_px:
        errors.append(
            "actor start_x must sit inside the world "
            f"(0..{length_px})")
        return plan
    speed = actor.get("speed_px_s")
    if not _scene_json_number(speed) \
            or not 0 <= float(speed) <= 400:
        errors.append("actor speed_px_s must be 0..400")
        return plan
    steps = actor.get("steps_per_second", 2.0)
    if not _scene_json_number(steps) \
            or not 0.5 <= float(steps) <= 4.0:
        errors.append("actor steps_per_second must be 0.5..4.0")
        return plan
    scale = actor.get("scale", 1.0)
    if not _scene_json_number(scale) \
            or not 0.5 <= float(scale) <= 1.5:
        errors.append("actor scale must be 0.5..1.5")
        return plan
    wave = actor.get("wave", False)
    if not isinstance(wave, bool):
        errors.append("actor wave must be true or false")
        return plan
    end_x = float(start_x) + float(speed) * duration
    if end_x > length_px:
        errors.append(
            "actor walks past the end of the world: "
            f"start_x + speed * duration = {end_x:.0f} px "
            f"but the world is only {length_px} px long "
            f"(overshoot {end_x - length_px:.0f} px)")
        return plan
    actor_norm = {"name": name.strip(),
                  "start_x": float(start_x),
                  "speed_px_s": float(speed),
                  "steps_per_second": float(steps),
                  "scale": float(scale), "wave": wave}
    # Props hang off named rig anchors; an unknown anchor is
    # refused, because a prop with nowhere to attach would
    # silently float at the origin.
    if not isinstance(props, (list, tuple)) or len(props) > 4:
        errors.append("props must be a list of 0..4")
        return plan
    props_norm = []
    for i, prop in enumerate(props):
        if not isinstance(prop, dict):
            errors.append(f"prop {i} must be a dict")
            return plan
        pname = prop.get("name")
        if not isinstance(pname, str) or not pname.strip() \
                or len(pname) > 24:
            errors.append(
                f"prop {i} name must be 1..24 characters")
            return plan
        anchor = prop.get("anchor")
        if anchor not in _SCENE_GRAPH_ANCHORS:
            errors.append(
                f"prop {i} anchor must be one of "
                + ", ".join(_SCENE_GRAPH_ANCHORS)
                + f" (got {anchor!r})")
            return plan
        offset = _scene_graph_xy(prop.get("offset", (0, 0)))
        if offset is None \
                or any(not -120 <= v <= 120 for v in offset):
            errors.append(
                f"prop {i} offset must be two ints in -120..120")
            return plan
        size = prop.get("size", 36)
        if not _scene_graph_int(size) or not 12 <= size <= 80:
            errors.append(f"prop {i} size must be 12..80 px")
            return plan
        shape = prop.get("shape")
        if shape not in _SCENE_GRAPH_PROP_SHAPES:
            errors.append(
                f"prop {i} shape must be one of "
                + ", ".join(_SCENE_GRAPH_PROP_SHAPES))
            return plan
        color = _scene_graph_rgb(prop.get("color"), f"prop {i}")
        if color is None:
            errors.append(
                f"prop {i} color must be an (r, g, b) tuple")
            return plan
        props_norm.append({"name": pname.strip(),
                           "anchor": anchor, "offset": offset,
                           "size": size, "shape": shape,
                           "color": color})
    # Camera: follow keeps the actor pinned on screen; fixed
    # leaves the world still and lets the actor walk out.
    if not isinstance(camera, dict):
        errors.append("camera must be a dict")
        return plan
    follow = camera.get("follow", "actor")
    if follow not in ("actor", "fixed"):
        errors.append("camera follow must be 'actor' or 'fixed'")
        return plan
    zoom = camera.get("zoom", 1.0)
    if not _scene_json_number(zoom) \
            or not 0.5 <= float(zoom) <= 2.0:
        errors.append("camera zoom must be 0.5..2.0")
        return plan
    lead_px = camera.get("lead_px", 0)
    if not _scene_graph_int(lead_px) or not 0 <= lead_px <= 200:
        errors.append("camera lead_px must be 0..200")
        return plan
    camera_norm = {"follow": follow, "zoom": float(zoom),
                   "lead_px": lead_px}
    # HUD: screen space, never world space -- a HUD entry
    # with a world anchor would pan with the camera, which is
    # exactly what the separate HUD root forbids.
    if not isinstance(hud, (list, tuple)) or len(hud) > 3:
        errors.append("hud must be a list of 0..3")
        return plan
    hud_norm = []
    for i, chip in enumerate(hud):
        if not isinstance(chip, dict):
            errors.append(f"hud {i} must be a dict")
            return plan
        text = chip.get("text")
        if not isinstance(text, str) or not text.strip() \
                or len(text) > 40:
            errors.append(
                f"hud {i} text must be 1..40 characters")
            return plan
        corner = chip.get("corner")
        if corner not in _SCENE_GRAPH_HUD_CORNERS:
            errors.append(
                f"hud {i} corner must be one of "
                + ", ".join(_SCENE_GRAPH_HUD_CORNERS))
            return plan
        size = chip.get("size", 18)
        if not _scene_graph_int(size) or not 14 <= size <= 28:
            errors.append(f"hud {i} size must be 14..28 px")
            return plan
        hud_norm.append({"text": text.strip(), "corner": corner,
                         "size": size})
    normalized = {"actor": actor_norm, "props": props_norm,
                  "world": world_norm, "camera": camera_norm,
                  "hud": hud_norm, "duration": duration,
                  "fps": fps, "width": width, "height": height}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "actor": actor_norm, "props": props_norm,
                 "world": world_norm, "camera": camera_norm,
                 "hud": hud_norm, "duration": duration,
                 "fps": fps, "width": width, "height": height})
    return plan


def _scene_graph_walk(plan, t):
    """(actor world x, walk phase) at time *t*.

    Reuses the engine's own walk helpers
    (``film_character.walk_position`` /
    ``walk_cycle_phase``); the one-line fallback is the same
    arithmetic, so a lone copy of this file still walks.
    """
    actor = plan["actor"]
    try:
        from film_character import (walk_cycle_phase,
                                    walk_position)
        actor_x = walk_position(t, actor["start_x"],
                                actor["speed_px_s"])
        phase = walk_cycle_phase(t, actor["steps_per_second"])
    except ImportError:
        actor_x = actor["start_x"] \
            + actor["speed_px_s"] * float(t)
        phase = (float(t) * actor["steps_per_second"]
                 / 2.0) % 1.0
    return actor_x, phase


def _scene_graph_limb(origin, angle_deg, length):
    """End point of a limb swung *angle_deg* from vertical."""
    import math
    a = math.radians(float(angle_deg))
    return (origin[0] + length * math.sin(a),
            origin[1] + length * math.cos(a))


def _scene_graph_anchor_points(plan, t, actor_screen_x):
    """Rig anchor positions in layer (screen) space at time *t*.

    The actor is a plain rig dummy -- a circle head, a tunic
    body, swinging limbs -- drawn only so the anchors can be
    checked on screen; it is not one of the owner's two
    characters. ``feet`` is the ground contact, ``head`` the
    top of the head, ``hand`` the right hand, which swings
    with the walk or, when ``wave`` is set, stays raised and
    wobbles.
    """
    import math
    ground_y = plan["world"]["ground_y"]
    scale = plan["actor"]["scale"]
    actor_h = _SCENE_GRAPH_ACTOR_H_PX * scale
    _, phase = _scene_graph_walk(plan, t)
    swing = math.sin(2.0 * math.pi * phase)
    bob = 3.0 * abs(math.cos(2.0 * math.pi * phase)) * scale
    ax = float(actor_screen_x)
    feet = (ax, float(ground_y))
    head = (ax, float(ground_y) - actor_h - bob)
    shoulder = (ax, float(ground_y) - actor_h * 0.72 - bob)
    if plan["actor"]["wave"]:
        hand_angle = -55.0 + 10.0 * math.sin(4.0 * math.pi * phase)
    else:
        hand_angle = -swing * 20.0
    hand = _scene_graph_limb(shoulder, hand_angle, 46.0 * scale)
    return {"feet": feet, "head": head, "hand": hand,
            "phase": phase, "bob": bob, "actor_h": actor_h,
            "shoulder": shoulder, "swing": swing}

def _scene_graph_knee(hip, foot, upper, lower):
    """Knee point for a two-bone leg from *hip* to *foot*.

    Law of cosines; the knee bends forward (toward the walk
    direction) on both legs, so the trailing leg's knee still
    points ahead. The reach is capped just under
    ``upper + lower`` so the triangle always closes.
    """
    import math
    dx = foot[0] - hip[0]
    dy = foot[1] - hip[1]
    dist = min(math.hypot(dx, dy), upper + lower - 0.5)
    if dist <= 0.0:
        return hip
    angle = math.atan2(dx, dy)  # from straight down
    cos_knee = max(-1.0, min(1.0, (upper * upper + dist * dist
                                    - lower * lower)
                              / (2.0 * upper * dist)))
    knee_angle = angle + math.acos(cos_knee)
    return (hip[0] + upper * math.sin(knee_angle),
            hip[1] + upper * math.cos(knee_angle))


def draw_scene_graph_frame(plan, t):
    """Draw one frame of the scene-graph walk.

    One pure deterministic drawFrame shared by preview and
    MP4 export: the same (plan, t) always draws the same
    pixels. The world layer (ground, landmarks, rig dummy,
    anchored props) is drawn in camera space -- follow mode
    pins the actor at 38% of the width minus the lead, fixed
    mode leaves the world still -- then the camera zoom is
    applied about the actor's centre, and the HUD (chips +
    progress bar + clock) is drawn last in screen space, so
    it never pans or zooms. Returns a uint8 ``(H, W, 3)``
    array.
    """
    import math

    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "actor" not in plan or "world" not in plan:
        raise ValueError("scene graph plan not ok")
    duration = plan["duration"]
    if not _scene_json_number(t) or not 0 <= float(t) <= duration:
        raise ValueError("t must be within the scene duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    ground_y = plan["world"]["ground_y"]
    actor_x, phase = _scene_graph_walk(plan, t)
    camera = plan["camera"]
    if camera["follow"] == "actor":
        actor_screen_x = int(width * 0.38) - camera["lead_px"]
    else:
        actor_screen_x = int(round(actor_x))
    anchors = _scene_graph_anchor_points(plan, t, actor_screen_x)
    scale = plan["actor"]["scale"]
    actor_h = anchors["actor_h"]
    swing = anchors["swing"]
    bob = anchors["bob"]

    # World layer, in camera space.
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rectangle([0, ground_y, width, height],
                   fill=_SCENE_GRAPH_GROUND + (255,))
    draw.line([(0, ground_y), (width, ground_y)],
              fill=_SCENE_GRAPH_INK, width=3)
    label_font = _taste_font(13)
    for mark in plan["world"]["landmarks"]:
        lx = actor_screen_x + (mark["x"] - actor_x)
        if mark["kind"] == "tree":
            draw.rectangle([lx - 5, ground_y - 60, lx + 5,
                            ground_y], fill=(120, 90, 60))
            for cx, cy, r in ((0, -82, 34), (-22, -60, 22),
                              (22, -60, 22)):
                draw.ellipse([lx + cx - r, ground_y + cy - r,
                              lx + cx + r, ground_y + cy + r],
                             fill=_SCENE_GRAPH_LEAF,
                             outline=_SCENE_GRAPH_LEAF_DARK,
                             width=2)
        elif mark["kind"] == "sign":
            draw.rectangle([lx - 2, ground_y - 64, lx + 2,
                            ground_y], fill=_SCENE_GRAPH_INK)
            draw.rectangle([lx - 34, ground_y - 96, lx + 34,
                            ground_y - 64],
                           fill=_SCENE_GRAPH_PAPER,
                           outline=_SCENE_GRAPH_INK, width=2)
            tw = draw.textlength(mark["label"], font=label_font)
            draw.text((lx - tw / 2, ground_y - 90),
                      mark["label"], font=label_font,
                      fill=_SCENE_GRAPH_INK)
        else:  # house
            draw.polygon([(lx - 55, ground_y - 70),
                          (lx, ground_y - 110),
                          (lx + 55, ground_y - 70)],
                         fill=(178, 84, 60),
                         outline=_SCENE_GRAPH_INK)
            draw.rectangle([lx - 45, ground_y - 70, lx + 45,
                            ground_y],
                           fill=_SCENE_GRAPH_PAPER,
                           outline=_SCENE_GRAPH_INK, width=2)
            draw.rectangle([lx - 10, ground_y - 34, lx + 10,
                            ground_y], fill=_SCENE_GRAPH_INK)
    # Rig dummy: two-bone legs with ground contact -- each
    # foot has a target on the ground line (or lifted
    # mid-stride) and the knee is solved, so the walker never
    # floats above the ground the way a fixed-length swing
    # would leave it dangling.
    hip = (float(actor_screen_x), ground_y - actor_h * 0.55 - bob)
    shoulder = anchors["shoulder"]
    head_r = 22.0 * scale
    head_c = (float(actor_screen_x),
              ground_y - actor_h - bob + head_r)
    leg_upper = 58.0 * scale
    leg_lower = 58.0 * scale
    for sign in (-1, 1):
        fx = hip[0] + sign * 30.0 * scale * swing
        lift = 14.0 * scale * max(0.0, sign * swing)
        foot = (fx, ground_y - lift)
        knee = _scene_graph_knee(hip, foot, leg_upper, leg_lower)
        draw.line([hip, knee, foot], fill=_SCENE_GRAPH_LEGS,
                  width=max(6, int(11 * scale)))
        draw.ellipse([foot[0] - 9 * scale, foot[1] - 5 * scale,
                      foot[0] + 11 * scale, foot[1] + 5 * scale],
                     fill=(120, 84, 50),
                     outline=_SCENE_GRAPH_INK, width=2)
    draw.line([(shoulder[0], shoulder[1] - bob), hip],
              fill=_SCENE_GRAPH_TUNIC,
              width=max(10, int(34 * scale)))
    draw.ellipse([shoulder[0] - 20 * scale,
                  shoulder[1] - 6 * scale - bob,
                  shoulder[0] + 20 * scale,
                  shoulder[1] + 26 * scale - bob],
                 fill=_SCENE_GRAPH_TUNIC,
                 outline=_SCENE_GRAPH_INK, width=2)
    for sign in (-1, 1):
        if sign == 1:
            hand = anchors["hand"]
            arm_top = (shoulder[0] + 16 * scale,
                       shoulder[1] + 8 * scale)
        else:
            hand = _scene_graph_limb(
                (shoulder[0] - 16 * scale,
                 shoulder[1] + 8 * scale),
                swing * 20.0, 46.0 * scale)
            arm_top = (shoulder[0] - 16 * scale,
                       shoulder[1] + 8 * scale)
        draw.line([arm_top, hand], fill=_SCENE_GRAPH_TUNIC,
                  width=max(6, int(10 * scale)))
        draw.ellipse([hand[0] - 6 * scale, hand[1] - 6 * scale,
                      hand[0] + 6 * scale, hand[1] + 6 * scale],
                     fill=_SCENE_GRAPH_SKIN,
                     outline=_SCENE_GRAPH_INK, width=2)
    draw.ellipse([head_c[0] - head_r, head_c[1] - head_r,
                  head_c[0] + head_r, head_c[1] + head_r],
                 fill=_SCENE_GRAPH_SKIN,
                 outline=_SCENE_GRAPH_INK, width=2)
    for ex in (-9, 9):
        exx = head_c[0] + ex * scale
        draw.ellipse([exx - 3, head_c[1] - 7,
                      exx + 3, head_c[1] - 1],
                     fill=_SCENE_GRAPH_INK)
    draw.arc([head_c[0] - 8, head_c[1] + 4,
              head_c[0] + 8, head_c[1] + 14],
             start=0, end=180, fill=_SCENE_GRAPH_INK, width=2)
    # Props, attached to their anchors: they ride the body,
    # so the flag waves from the hand and the lantern hangs
    # from the head wherever the walk takes them.
    for prop in plan["props"]:
        ax, ay = anchors[prop["anchor"]]
        px = ax + prop["offset"][0]
        py = ay + prop["offset"][1]
        size = prop["size"]
        colour = prop["color"]
        if prop["shape"] == "flag":
            draw.line([(px, py - size), (px, py)],
                      fill=_SCENE_GRAPH_INK, width=3)
            draw.polygon([(px, py - size),
                          (px + int(size * 0.7), py - size // 2),
                          (px, py - size // 3)],
                         fill=colour, outline=_SCENE_GRAPH_INK)
        elif prop["shape"] == "book":
            draw.rectangle([px - size // 2, py - size // 3,
                            px + size // 2, py + size // 3],
                           fill=colour,
                           outline=_SCENE_GRAPH_INK, width=2)
            draw.line([(px, py - size // 3), (px, py + size // 3)],
                      fill=_SCENE_GRAPH_PAPER, width=2)
        else:  # lantern
            draw.arc([px - size // 4, py - size // 2 - 6,
                      px + size // 4, py - size // 4],
                     start=180, end=360,
                     fill=_SCENE_GRAPH_INK, width=2)
            draw.ellipse([px - size // 3, py - size // 4,
                          px + size // 3, py + size // 2],
                         fill=colour,
                         outline=_SCENE_GRAPH_INK, width=2)
    # Camera zoom about the actor's centre: the world grows
    # or shrinks around the walker while the ground line and
    # the actor's feet stay where the plan put them.
    zoom = camera["zoom"]
    frame = Image.new("RGB", (width, height),
                      _SCENE_GRAPH_PAPER)
    if zoom == 1.0:
        frame.paste(layer, (0, 0), layer)
    else:
        big = layer.resize((max(1, round(width * zoom)),
                            max(1, round(height * zoom))),
                           Image.BILINEAR)
        cx = actor_screen_x
        cy = ground_y - actor_h / 2.0
        ox = int(round(cx * (1.0 - zoom)))
        oy = int(round(cy * (1.0 - zoom)))
        frame.paste(big, (ox, oy), big)
    # HUD root, screen space: chips pinned to their corners
    # and a progress bar + clock that never pan or zoom.
    hud_draw = ImageDraw.Draw(frame)
    progress = t / duration if duration else 0.0
    for chip in plan["hud"]:
        font = _taste_font(chip["size"], bold=True)
        tw = hud_draw.textlength(chip["text"], font=font)
        th = chip["size"] + 4
        if chip["corner"] == "tl":
            x0, y0 = 12, 12
        elif chip["corner"] == "tr":
            x0, y0 = width - 12 - int(tw) - 20, 12
        elif chip["corner"] == "bl":
            x0, y0 = 12, height - 12 - th - 12
        else:
            x0, y0 = (width - 12 - int(tw) - 20,
                      height - 12 - th - 12)
        hud_draw.rounded_rectangle(
            [x0, y0, x0 + int(tw) + 20, y0 + th + 12],
            radius=8, fill=_SCENE_GRAPH_HUD_BG)
        hud_draw.text((x0 + 10, y0 + 6), chip["text"],
                      font=font, fill=_SCENE_GRAPH_HUD_FG)
    bar_y = height - 28
    hud_draw.rectangle([40, bar_y, width - 40, bar_y + 6],
                       fill=_SCENE_GRAPH_BAR_BG)
    hud_draw.rectangle(
        [40, bar_y,
         40 + int((width - 80) * progress), bar_y + 6],
        fill=_SCENE_GRAPH_TUNIC)
    clock_font = _taste_font(14)
    hud_draw.text((40, bar_y - 24),
                  f"{t:.1f}s / {duration:.1f}s",
                  font=clock_font, fill=_SCENE_GRAPH_INK)
    return np.asarray(frame, dtype=np.uint8)


def scene_graph_frame_hash(plan, t):
    """SHA-256 of one scene-graph frame (determinism proof)."""
    import hashlib
    return hashlib.sha256(
        draw_scene_graph_frame(plan, t).tobytes()).hexdigest()


def render_scene_graph(plan, out_dir, fps=24, overwrite=False):
    """Render the scene-graph walk as one MP4.

    Model only (motionkit2d study, licence unverified): the
    reel runs the same deterministic drawFrame a preview
    caller uses, so preview and export are frame for frame
    the same. The render is refused unless the scene plan is
    ``ok`` and ``fps`` matches it, and unless a fresh
    recomputation from the plan's embedded inputs reproduces
    its fingerprint -- a tampered plan is refused. Before
    encoding, the mid-time frame is drawn twice and compared
    byte for byte, proving the render path is deterministic.
    Returns a JSON-serialisable report. Refuses to overwrite
    an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan \
            or "actor" not in plan or "world" not in plan \
            or "camera" not in plan or "hud" not in plan \
            or "duration" not in plan or "fps" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["scene graph plan must be a dict"]
        raise ValueError("scene graph plan not ok: "
                         + "; ".join(errors))
    # The stored fingerprint must match a fresh recomputation
    # from the embedded inputs: a plan edited after planning
    # is refused.
    expect = scene_graph_plan(
        actor=plan["actor"], props=plan["props"],
        world=plan["world"], camera=plan["camera"],
        hud=plan["hud"], duration=plan["duration"],
        fps=plan["fps"], width=plan["width"],
        height=plan["height"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "scene graph plan fingerprint mismatch: the "
            "embedded inputs do not match the plan")
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != plan["fps"]:
        raise ValueError("fps must match the scene graph plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, "scene_graph.mp4")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = draw_scene_graph_frame(plan, t)
        arr = np.asarray(arr)
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_scene_graph_frame must return a uint8 "
                f"array of shape (height, width, 3), got shape "
                f"{arr.shape} dtype {arr.dtype}")
        return arr

    mid = duration / 2
    deterministic = _draw(mid).tobytes() == _draw(mid).tobytes()
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an", "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(), "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Lower-third overlays (Ohswedd/pymotion study -- PyMotion Source
# Available License 1.0, model only: no code copied, nothing
# installed, nothing imported from the repo. PyMotion's
# LowerThird is a broadcast name/title bar that slides in,
# holds, and slides out; the Pen's version is drawn from
# scratch with Pillow on the same deterministic drawFrame
# contract as every other film_pipeline renderer, so a preview
# frame and the exported frame are pixel-identical. The bar is
# a compact name/title card anchored to the lower safe area,
# with an accent strip, a progress line along its bottom edge,
# and a slide-in / slide-down-plus-fade exit.
# ---------------------------------------------------------------------------

_LOWER_THIRD_NAME_PX = 34
_LOWER_THIRD_TITLE_PX = 24
_LOWER_THIRD_STRIP_PX = 8
_LOWER_THIRD_PAD_LEFT_PX = 28
_LOWER_THIRD_PAD_RIGHT_PX = 24
_LOWER_THIRD_BAR_H_TWO_LINES = 96
_LOWER_THIRD_BAR_H_ONE_LINE = 64
_LOWER_THIRD_PROGRESS_PX = 4
_LOWER_THIRD_BAR_RGB = (18, 24, 38)
_LOWER_THIRD_NAME_RGB = (245, 245, 240)
_LOWER_THIRD_TITLE_RGB = (200, 205, 215)


def _lower_third_hex(value, field):
    """An ``#RRGGBB`` string as an (r, g, b) tuple, else None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if len(text) != 7 or not text.startswith("#"):
        return None
    try:
        return (int(text[1:3], 16), int(text[3:5], 16),
                int(text[5:7], 16))
    except ValueError:
        return None


def _lower_third_ease_out(p):
    """Ease-out cubic: fast start, soft landing (enter slide)."""
    p = max(0.0, min(1.0, float(p)))
    return 1.0 - (1.0 - p) ** 3


def lower_third_plan(name, title=None, duration=4.0, fps=24,
                     width=540, height=960, enter_s=0.5,
                     exit_s=0.5, accent="#C9A227",
                     safe_margin=48, align="left"):
    """Plan a lower-third name/title bar.

    ``name`` is the bold line (1..40 chars), ``title`` the
    smaller line under it (0..60 chars; ``None`` or ``""`` for
    a name-only bar). The bar is compact -- its width follows
    the longest measured line -- and sits on the lower safe
    area, ``safe_margin`` px from the bottom and the side.
    The plan refuses an empty or overlong name/title, text
    that measures wider than the safe area allows (the real
    DejaVu font is measured, not guessed), an enter+exit
    longer than the duration, a bad accent colour, a bad
    safe margin, or an unknown alignment. Returns
    ``{"ok": True, "fingerprint": ...}`` with the resolved
    geometry, or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    from PIL import Image, ImageDraw

    errors = []
    plan = {"ok": False, "errors": errors}
    if not isinstance(name, str) or not name.strip() \
            or len(name) > 40:
        errors.append("name must be 1..40 characters")
        return plan
    name = name.strip()
    if title is None:
        title = ""
    if not isinstance(title, str) or len(title) > 60:
        errors.append("title must be 0..60 characters")
        return plan
    title = title.strip()
    if not _scene_json_number(duration) \
            or not 2.0 <= float(duration) <= 12.0:
        errors.append("duration must be 2.0..12.0 s")
        return plan
    duration = float(duration)
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 1 <= fps <= 60:
        errors.append("fps must be an integer 1..60")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 270 <= width <= 1080:
        errors.append("width must be an integer 270..1080")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 480 <= height <= 1920:
        errors.append("height must be an integer 480..1920")
        return plan
    if not _scene_json_number(enter_s) \
            or not 0.2 <= float(enter_s) <= 1.5:
        errors.append("enter_s must be 0.2..1.5 s")
        return plan
    enter_s = float(enter_s)
    if not _scene_json_number(exit_s) \
            or not 0.2 <= float(exit_s) <= 1.5:
        errors.append("exit_s must be 0.2..1.5 s")
        return plan
    exit_s = float(exit_s)
    if enter_s + exit_s >= duration:
        errors.append(
            f"enter_s + exit_s ({enter_s + exit_s:.2f} s) must "
            f"leave a hold inside duration {duration:.2f} s")
        return plan
    accent_rgb = _lower_third_hex(accent, "accent")
    if accent_rgb is None:
        errors.append("accent must be an #RRGGBB colour")
        return plan
    if not isinstance(safe_margin, int) \
            or isinstance(safe_margin, bool) \
            or not 24 <= safe_margin <= 120:
        errors.append("safe_margin must be an integer 24..120")
        return plan
    if align not in ("left", "right"):
        errors.append("align must be 'left' or 'right'")
        return plan
    # Measure the real font: a name that does not fit the
    # safe area is refused with the measured width named,
    # never silently clipped or shrunk.
    scratch = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    name_font = _thread_font(_LOWER_THIRD_NAME_PX, bold=True)
    title_font = _thread_font(_LOWER_THIRD_TITLE_PX)
    name_w = int(round(scratch.textlength(name, font=name_font)))
    title_w = int(round(scratch.textlength(title, font=title_font))) \
        if title else 0
    text_w = max(name_w, title_w)
    max_text_w = (width - 2 * safe_margin
                  - _LOWER_THIRD_STRIP_PX
                  - _LOWER_THIRD_PAD_LEFT_PX
                  - _LOWER_THIRD_PAD_RIGHT_PX)
    if text_w > max_text_w:
        errors.append(
            f"text measures {text_w} px wide, wider than the "
            f"{max_text_w} px the safe area allows")
        return plan
    bar_w = (text_w + _LOWER_THIRD_STRIP_PX
             + _LOWER_THIRD_PAD_LEFT_PX
             + _LOWER_THIRD_PAD_RIGHT_PX)
    bar_h = (_LOWER_THIRD_BAR_H_TWO_LINES if title
             else _LOWER_THIRD_BAR_H_ONE_LINE)
    bar_y = height - safe_margin - bar_h
    if bar_y < 0:
        errors.append(
            f"bar of {bar_h} px does not fit above the "
            f"{safe_margin} px safe margin on a {height} px canvas")
        return plan
    bar_x = (safe_margin if align == "left"
             else width - safe_margin - bar_w)
    normalized = {"name": name, "title": title,
                  "duration": duration, "fps": fps,
                  "width": width, "height": height,
                  "enter_s": enter_s, "exit_s": exit_s,
                  "accent": accent_rgb, "safe_margin": safe_margin,
                  "align": align, "bar_x": bar_x, "bar_y": bar_y,
                  "bar_w": bar_w, "bar_h": bar_h,
                  "name_w": name_w, "title_w": title_w}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "name": name, "title": title,
                 "duration": duration, "fps": fps,
                 "width": width, "height": height,
                 "enter_s": enter_s, "exit_s": exit_s,
                 "accent": accent_rgb, "safe_margin": safe_margin,
                 "align": align, "bar_x": bar_x, "bar_y": bar_y,
                 "bar_w": bar_w, "bar_h": bar_h,
                 "name_w": name_w, "title_w": title_w})
    return plan


def _lower_third_backdrop(width, height):
    """A quiet slate backdrop to stand in for footage.

    Vertical gradient, a lighter horizon band, and three
    soft circles -- deterministic, no randomness, so the
    overlay is the only thing that moves.
    """
    import numpy as np

    from PIL import Image, ImageDraw

    top = np.array([26.0, 32.0, 48.0])
    bottom = np.array([12.0, 16.0, 28.0])
    mix = np.linspace(0.0, 1.0, height)[:, None, None]
    grad = top[None, None, :] * (1.0 - mix) \
        + bottom[None, None, :] * mix
    arr = np.repeat(grad, width, axis=1)
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img)
    band_y = int(height * 0.62)
    draw.rectangle([0, band_y, width, band_y + 10],
                   fill=(38, 46, 66))
    draw.ellipse([int(width * 0.12), int(height * 0.18),
                  int(width * 0.42), int(height * 0.34)],
                 fill=(34, 42, 60))
    draw.ellipse([int(width * 0.58), int(height * 0.08),
                  int(width * 0.88), int(height * 0.24)],
                 fill=(30, 38, 56))
    draw.ellipse([int(width * 0.68), int(height * 0.38),
                  int(width * 0.94), int(height * 0.52)],
                 fill=(40, 50, 72))
    return img


def draw_lower_third_frame(plan, t):
    """Draw one frame of the lower-third overlay at time ``t``.

    Pure and deterministic: the same plan and time always
    produce the same RGB array. The bar slides in from its
    side during ``enter_s`` (ease-out cubic), holds, then
    slides down and fades during ``exit_s``; a gold progress
    line along the bar's bottom edge marks ``t / duration``.
    Raises ``ValueError`` when the plan is not ``ok`` or
    ``t`` is outside 0..duration.
    """
    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "bar_x" not in plan or "fingerprint" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["lower third plan must be a dict"]
        raise ValueError("lower third plan not ok: "
                         + "; ".join(errors))
    if not _scene_json_number(t) \
            or not 0.0 <= float(t) <= plan["duration"]:
        raise ValueError("t must be inside 0..duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    bar_x, bar_y = plan["bar_x"], plan["bar_y"]
    bar_w, bar_h = plan["bar_w"], plan["bar_h"]
    enter_s, exit_s = plan["enter_s"], plan["exit_s"]
    duration = plan["duration"]

    # Horizontal slide on enter, vertical slide + fade on exit.
    x_off = 0
    y_off = 0
    fade = 1.0
    if t < enter_s:
        travel = bar_w + plan["safe_margin"] + 8
        slide = (1.0 - _lower_third_ease_out(t / enter_s)) \
            * travel
        x_off = -int(round(slide)) if plan["align"] == "left" \
            else int(round(slide))
    elif t > duration - exit_s:
        q = (t - (duration - exit_s)) / exit_s
        y_off = int(round(q * (bar_h + plan["safe_margin"])))
        fade = max(0.0, 1.0 - q)

    base = _lower_third_backdrop(width, height).convert("RGBA")
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    bx, by = bar_x + x_off, bar_y + y_off
    draw.rectangle([bx, by, bx + bar_w, by + bar_h],
                   fill=_LOWER_THIRD_BAR_RGB + (232,))
    draw.rectangle([bx, by, bx + _LOWER_THIRD_STRIP_PX,
                    by + bar_h],
                   fill=plan["accent"] + (255,))
    text_x = bx + _LOWER_THIRD_STRIP_PX + _LOWER_THIRD_PAD_LEFT_PX
    name_font = _thread_font(_LOWER_THIRD_NAME_PX, bold=True)
    if plan["title"]:
        draw.text((text_x, by + 14), plan["name"],
                  font=name_font, fill=_LOWER_THIRD_NAME_RGB + (255,))
        title_font = _thread_font(_LOWER_THIRD_TITLE_PX)
        draw.text((text_x, by + 56), plan["title"],
                  font=title_font,
                  fill=_LOWER_THIRD_TITLE_RGB + (255,))
    else:
        draw.text((text_x, by + (bar_h - _LOWER_THIRD_NAME_PX) // 2),
                  plan["name"], font=name_font,
                  fill=_LOWER_THIRD_NAME_RGB + (255,))
    progress = max(0.0, min(1.0, t / duration))
    prog_w = int(round(bar_w * progress))
    if prog_w > 0:
        draw.rectangle([bx, by + bar_h - _LOWER_THIRD_PROGRESS_PX,
                        bx + prog_w, by + bar_h],
                       fill=plan["accent"] + (255,))
    if fade < 1.0:
        alpha = layer.split()[3].point(
            lambda v: int(v * fade))
        layer.putalpha(alpha)
    frame = Image.alpha_composite(base, layer).convert("RGB")
    return np.asarray(frame, dtype=np.uint8)


def lower_third_frame_hash(plan, t):
    """SHA-256 of one lower-third frame (determinism proof)."""
    import hashlib
    return hashlib.sha256(
        draw_lower_third_frame(plan, t).tobytes()).hexdigest()


def render_lower_third(plan, out_dir, fps=24, overwrite=False,
                       prove=False):
    """Render the lower-third overlay as one MP4.

    Model only (pymotion study, PyMotion Source Available
    License 1.0): the reel runs the same deterministic
    drawFrame a preview caller uses, so preview and export
    are frame for frame the same. The render is refused
    unless the plan is ``ok`` and ``fps`` matches it, and
    unless a fresh recomputation from the plan's embedded
    inputs reproduces its fingerprint -- a tampered plan is
    refused. Before encoding, the mid-time frame is drawn
    twice and compared byte for byte, proving the render
    path is deterministic. With ``prove=True`` the full
    pre-render determinism proof runs first (five probe
    frames in forward, backward and seeded-shuffled order
    plus a fresh cold draw, framewright check.mjs model)
    and the encode is refused unless the proof passes.
    Returns a JSON-serialisable report. Refuses to
    overwrite an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan \
            or "name" not in plan or "duration" not in plan \
            or "fps" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["lower third plan must be a dict"]
        raise ValueError("lower third plan not ok: "
                         + "; ".join(errors))
    # The stored fingerprint must match a fresh recomputation
    # from the embedded inputs: a plan edited after planning
    # is refused.
    expect = lower_third_plan(
        name=plan["name"], title=plan["title"],
        duration=plan["duration"], fps=plan["fps"],
        width=plan["width"], height=plan["height"],
        enter_s=plan["enter_s"], exit_s=plan["exit_s"],
        accent="#%02x%02x%02x" % plan["accent"],
        safe_margin=plan["safe_margin"], align=plan["align"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "lower third plan fingerprint mismatch: the "
            "embedded inputs do not match the plan")
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError("fps must be a positive integer")
    if fps != plan["fps"]:
        raise ValueError("fps must match the lower third plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, "lower_third.mp4")
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = draw_lower_third_frame(plan, t)
        arr = np.asarray(arr)
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_lower_third_frame must return a uint8 "
                f"array of shape (height, width, 3), got shape "
                f"{arr.shape} dtype {arr.dtype}")
        return arr

    mid = duration / 2
    deterministic = _draw(mid).tobytes() == _draw(mid).tobytes()
    proof = None
    if prove:
        # Full pre-render determinism proof (framewright
        # check.mjs model): probe frames at five spread
        # times in forward, backward and seeded-shuffled
        # order, plus a fresh cold draw -- the encode is
        # refused unless every probe is byte-identical in
        # every order.
        proof_plan = determinism_proof_plan(
            "draw_lower_third_frame", duration, fps)
        assert proof_plan["ok"], proof_plan["errors"]
        proof = prove_frame_determinism(
            proof_plan, _draw,
            cold_draw_frame=lambda t: np.asarray(
                draw_lower_third_frame(plan, t)))
        if not proof["ok"]:
            raise ValueError(
                "determinism proof failed before encoding: "
                + "; ".join(proof["failures"]))
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an", "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(), "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "deterministic": bool(deterministic),
            "proof": proof,
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def determinism_proof_plan(draw_name, duration, fps, probes=5,
                           seed=0):
    """Plan a pre-render determinism proof for one draw function.

    Model only (smwbev/framewright study, MIT -- no code
    copied): framewright's ``check.mjs`` proves a page is a
    pure function of time BEFORE any full render, probing
    the first, quarter, middle, three-quarter and last
    frames in forward, backward and shuffled order, each
    compared fresh. This plan is the Pen's version: the
    probe frames spread evenly from the first to the last
    frame (``probes`` must be odd, 3..9, so the middle is a
    real frame), the orders are always forward, backward
    and a seeded shuffle (``seed`` makes the shuffle
    reproducible), and the fingerprint covers every input.
    The plan refuses an empty draw name, a duration
    outside 0.5..120 s, a non-integer fps outside 1..60,
    an even or out-of-range probe count, a non-integer
    seed, or a film too short to hold the probes -- each
    refusal names the broken input. Plan only; the proof
    itself runs in :func:`prove_frame_determinism`.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors}
    if not isinstance(draw_name, str) or not draw_name.strip():
        errors.append("draw_name must be a non-empty string")
        return plan
    draw_name = draw_name.strip()
    if not _scene_json_number(duration) \
            or not 0.5 <= float(duration) <= 120.0:
        errors.append("duration must be 0.5..120.0 s")
        return plan
    duration = float(duration)
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 1 <= fps <= 60:
        errors.append("fps must be an integer 1..60")
        return plan
    if not isinstance(probes, int) or isinstance(probes, bool) \
            or probes < 3 or probes > 9 or probes % 2 == 0:
        errors.append("probes must be an odd integer 3..9")
        return plan
    if not isinstance(seed, int) or isinstance(seed, bool):
        errors.append("seed must be an integer")
        return plan
    total_frames = int(round(duration * fps))
    if total_frames < probes:
        errors.append(
            f"duration {duration} s at {fps} fps is only "
            f"{total_frames} frames, too short for {probes} "
            "probes")
        return plan
    probe_frames = [round(i * (total_frames - 1) / (probes - 1))
                    for i in range(probes)]
    if len(set(probe_frames)) != probes:
        errors.append(
            f"probe frames {probe_frames} collide; shorten "
            "the probe count or lengthen the film")
        return plan
    normalized = {"draw_name": draw_name, "duration": duration,
                  "fps": fps, "probes": probes, "seed": seed,
                  "probe_frames": probe_frames,
                  "total_frames": total_frames}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "draw_name": draw_name, "duration": duration,
                 "fps": fps, "probes": probes, "seed": seed,
                 "probe_frames": probe_frames,
                 "probe_count": probes,
                 "total_frames": total_frames,
                 "orders": ["forward", "backward", "shuffled"],
                 "local_only": True, "paid_routes": False})
    return plan


def prove_frame_determinism(plan, draw_frame,
                            cold_draw_frame=None):
    """Run the pre-render determinism proof from a plan.

    Model only (smwbev/framewright study, MIT): the probe
    frames of ``plan`` are drawn at their times in forward
    order (recording a SHA-256 per probe), then the
    G1/G2/G3 seek gates from :mod:`film_check` run over the
    same probe times (same frame twice, order independent,
    cold equals warm -- the cold gate is skipped when no
    cold draw is supplied), then a G4 shuffled-order gate
    draws the probes in the plan's seeded shuffle and
    compares each probe byte for byte against its forward
    hash. ``draw_frame`` is a callable ``t -> uint8 array``;
    ``cold_draw_frame`` is a second callable built the same
    way but never called before (a fresh page / fresh
    process in framewright's terms). Returns a
    JSON-serialisable report: ``ok`` is True only when
    every gate that ran passes and every shuffled probe
    matches its forward hash; every failure names the
    probe time and the gate that caught it. Passing proves
    repeatability, not correctness -- still look at the
    stills before calling the render good.
    """
    import hashlib
    import random

    import numpy as np

    from film_check import seek_gates

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["determinism proof plan must be a dict"]
        raise ValueError("determinism proof plan not ok: "
                         + "; ".join(errors))
    expect = determinism_proof_plan(
        plan["draw_name"], plan["duration"], plan["fps"],
        probes=plan["probes"], seed=plan["seed"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "determinism proof plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if not callable(draw_frame):
        raise ValueError("draw_frame must be callable")
    if cold_draw_frame is not None \
            and not callable(cold_draw_frame):
        raise ValueError("cold_draw_frame must be callable or None")

    probe_frames = list(plan["probe_frames"])
    fps = plan["fps"]
    times = [frame / fps for frame in probe_frames]
    failures = []
    probes = []
    expected_shape = None
    forward_hashes = {}
    for frame, t in zip(probe_frames, times):
        arr = np.asarray(draw_frame(float(t)))
        if arr.dtype != np.uint8 or arr.ndim != 3:
            failures.append(
                f"probe t={t:.4f}s (frame {frame}) returned "
                f"dtype {arr.dtype} shape {arr.shape}, not a "
                "uint8 RGB array")
            continue
        if expected_shape is None:
            expected_shape = arr.shape
        elif arr.shape != expected_shape:
            failures.append(
                f"probe t={t:.4f}s (frame {frame}) returned "
                f"shape {arr.shape}, expected {expected_shape}")
            continue
        digest = hashlib.sha256(arr.tobytes()).hexdigest()
        forward_hashes[float(t)] = digest
        probes.append({"frame": int(frame), "t": float(t),
                       "sha256": digest})
    gates = seek_gates(draw_frame, times, cold_draw_frame)
    for key in ("g1", "g2", "g3"):
        gate = gates[key]
        if gate["pass"] is False:
            failures.append(
                f"{gate['gate']} failed at "
                f"t={gate['worst_time']:.4f}s "
                f"(mean pixel diff {gate['worst_diff']:.6f})")
    # G4 -- shuffled order: the plan's seeded shuffle must
    # reproduce every forward hash byte for byte.
    order = list(times)
    random.Random(plan["seed"]).shuffle(order)
    g4_mismatches = []
    for t in order:
        if float(t) not in forward_hashes:
            # Already reported above as a bad probe; the
            # shuffled comparison cannot run for it.
            continue
        arr = np.asarray(draw_frame(float(t)))
        digest = hashlib.sha256(arr.tobytes()).hexdigest()
        if forward_hashes[float(t)] != digest:
            g4_mismatches.append(float(t))
    g4 = {"gate": "G4", "pass": not g4_mismatches,
          "worst_time": g4_mismatches[0] if g4_mismatches else None,
          "mismatches": g4_mismatches,
          "order": [float(t) for t in order]}
    if g4_mismatches:
        failures.append(
            "G4 failed: probe(s) "
            + ", ".join(f"t={t:.4f}s" for t in g4_mismatches)
            + " differ in shuffled order")
    gates = {"g1": gates["g1"], "g2": gates["g2"],
             "g3": gates["g3"], "g4": g4}
    ok = (not failures and gates["g1"]["pass"]
          and gates["g2"]["pass"]
          and gates["g3"]["pass"] is not False and g4["pass"])
    return {"ok": bool(ok), "draw_name": plan["draw_name"],
            "probes": probes, "gates": gates,
            "orders_tested": list(plan["orders"]),
            "failures": failures,
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def _render_budget_shot_frames(shot, fps):
    """Resolve one budget shot to a frame count, else an error.

    A shot is ``{"name": ..., "frames": int}`` or
    ``{"name": ..., "duration_s": float}``; ``frames`` wins
    when both are given. Returns ``(frames, None)`` or
    ``(None, error)``.
    """
    name = shot.get("name") if isinstance(shot, dict) else None
    if not isinstance(name, str) or not name.strip():
        return None, "every shot needs a non-empty name"
    name = name.strip()
    if "frames" in shot:
        frames = shot["frames"]
        if not isinstance(frames, int) or isinstance(frames, bool) \
                or frames <= 0:
            return None, (f"shot {name!r}: frames must be a "
                          "positive integer")
        return frames, None
    if "duration_s" in shot:
        seconds = shot["duration_s"]
        if not _scene_json_number(seconds) or float(seconds) <= 0:
            return None, (f"shot {name!r}: duration_s must be a "
                          "positive number")
        frames = int(round(float(seconds) * fps))
        if frames < 1:
            return None, (f"shot {name!r}: duration_s is too "
                          f"short for {fps} fps")
        return frames, None
    return None, (f"shot {name!r} needs frames or duration_s")


def render_budget_plan(shots, budget_seconds, seconds_per_frame,
                       fps=24, quality_steps=None):
    """Plan a film render against a wall-clock time budget.

    Model only (keep-warm study, awesomeguy2323/keep-warm --
    no licence declared, no code copied): the film had to
    render within 3 hours on one fanless laptop, so its
    resumable renderer adjusted samples between shots to
    fit the budget. This plan does the same for the Pen's
    code-drawn pipeline: ``shots`` is a list of
    ``{"name": ..., "frames": int}`` or
    ``{"name": ..., "duration_s": float}``; ``budget_seconds``
    is the wall-clock budget; ``seconds_per_frame`` is the
    measured cost of one frame at full quality (the Pen
    measures ~1.6 s/frame at 1080p on this VM, no GPU).
    ``quality_steps`` is an optional list of
    ``{"quality": name, "seconds_per_frame": cost}`` from
    full quality down -- the first step must match
    ``seconds_per_frame`` and each later step must be
    strictly cheaper. When the full-quality estimate exceeds
    the budget, the heaviest shot steps down one quality
    at a time until the plan fits; when even the cheapest
    step cannot fit, the plan is refused with the shortfall
    named in seconds. Returns ``{"ok": True, "fingerprint":
    ...}`` with per-shot estimates, or ``{"ok": False,
    "errors": [...]}``.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors}
    if not isinstance(shots, (list, tuple)) or not shots:
        errors.append("shots must be a non-empty list")
        return plan
    if not _scene_json_number(budget_seconds) \
            or not 0 < float(budget_seconds) <= 24 * 3600:
        errors.append("budget_seconds must be 0..86400 s")
        return plan
    budget_seconds = float(budget_seconds)
    if not _scene_json_number(seconds_per_frame) \
            or float(seconds_per_frame) <= 0:
        errors.append("seconds_per_frame must be positive")
        return plan
    seconds_per_frame = float(seconds_per_frame)
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 1 <= fps <= 60:
        errors.append("fps must be an integer 1..60")
        return plan
    if quality_steps is None:
        quality_steps = [{"quality": "full",
                          "seconds_per_frame": seconds_per_frame}]
    if not isinstance(quality_steps, (list, tuple)) \
            or not quality_steps:
        errors.append("quality_steps must be a non-empty list")
        return plan
    steps = []
    seen_qualities = set()
    prev_cost = None
    for index, step in enumerate(quality_steps):
        if not isinstance(step, dict):
            errors.append(f"quality step {index} must be an object")
            return plan
        quality = step.get("quality")
        cost = step.get("seconds_per_frame")
        if not isinstance(quality, str) or not quality.strip():
            errors.append(
                f"quality step {index} needs a non-empty quality "
                "name")
            return plan
        quality = quality.strip()
        if quality in seen_qualities:
            errors.append(f"quality {quality!r} is listed twice")
            return plan
        seen_qualities.add(quality)
        if set(step) - {"quality", "seconds_per_frame"}:
            errors.append(
                f"quality step {quality!r} has unknown fields")
            return plan
        if not _scene_json_number(cost) or float(cost) <= 0:
            errors.append(
                f"quality step {quality!r}: seconds_per_frame "
                "must be positive")
            return plan
        cost = float(cost)
        if prev_cost is not None and cost >= prev_cost:
            errors.append(
                "quality_steps must get strictly cheaper: "
                f"{quality!r} at {cost} s/frame is not cheaper "
                f"than {prev_cost} s/frame")
            return plan
        if index == 0 and cost != seconds_per_frame:
            errors.append(
                "the first quality step must match "
                f"seconds_per_frame ({seconds_per_frame} s/frame), "
                f"got {cost} s/frame")
            return plan
        prev_cost = cost
        steps.append({"quality": quality,
                      "seconds_per_frame": cost})
    resolved = []
    seen_names = set()
    for shot in shots:
        if not isinstance(shot, dict):
            errors.append("every shot must be an object")
            return plan
        if set(shot) - {"name", "frames", "duration_s"}:
            errors.append(
                f"shot {shot.get('name')!r} has unknown fields")
            return plan
        frames, err = _render_budget_shot_frames(shot, fps)
        if err is not None:
            errors.append(err)
            return plan
        name = shot["name"].strip()
        if name in seen_names:
            errors.append(f"shot {name!r} is listed twice")
            return plan
        seen_names.add(name)
        resolved.append({"name": name, "frames": frames,
                         "duration_s": round(frames / fps, 6),
                         "quality": steps[0]["quality"],
                         "seconds_per_frame": steps[0][
                             "seconds_per_frame"],
                         "estimated_seconds": round(
                             frames * steps[0]["seconds_per_frame"],
                             6)})
    total = round(sum(s["estimated_seconds"] for s in resolved), 6)
    stepped_down = []
    # Step the heaviest shot down one quality at a time
    # until the plan fits the budget.
    while total > budget_seconds:
        candidates = [s for s in resolved
                      if s["quality"] != steps[-1]["quality"]]
        if not candidates:
            cheapest = round(
                sum(s["frames"] * steps[-1]["seconds_per_frame"]
                    for s in resolved), 6)
            errors.append(
                f"budget {budget_seconds:.1f} s is "
                f"{total - budget_seconds:.1f} s short even at "
                f"the cheapest quality ({steps[-1]['quality']}, "
                f"{cheapest:.1f} s total); cut "
                f"{total - budget_seconds:.1f} s of frames or "
                "raise the budget")
            return plan
        heaviest = max(candidates,
                       key=lambda s: s["estimated_seconds"])
        level = [s["quality"] for s in steps].index(
            heaviest["quality"])
        nxt = steps[level + 1]
        heaviest["quality"] = nxt["quality"]
        heaviest["seconds_per_frame"] = nxt["seconds_per_frame"]
        heaviest["estimated_seconds"] = round(
            heaviest["frames"] * nxt["seconds_per_frame"], 6)
        stepped_down.append(heaviest["name"])
        total = round(sum(s["estimated_seconds"]
                          for s in resolved), 6)
    total_frames = sum(s["frames"] for s in resolved)
    normalized = {"shots": resolved,
                  "budget_seconds": budget_seconds,
                  "seconds_per_frame": seconds_per_frame,
                  "fps": fps, "quality_steps": steps,
                  "total_frames": total_frames,
                  "total_estimated_seconds": total,
                  "headroom_seconds": round(
                      budget_seconds - total, 6),
                  "stepped_down": stepped_down}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "shots": resolved,
                 "budget_seconds": budget_seconds,
                 "seconds_per_frame": seconds_per_frame,
                 "fps": fps, "quality_steps": steps,
                 "total_frames": total_frames,
                 "total_estimated_seconds": total,
                 "headroom_seconds": round(
                     budget_seconds - total, 6),
                 "stepped_down": stepped_down})
    return plan


def render_budget_report(plan, actuals):
    """Report measured render times against a budget plan.

    ``actuals`` maps shot names to measured wall-clock
    seconds; shots not yet rendered may be left out and
    are reported ``pending`` at their estimate, so the
    report works shot by shot like a resumable renderer.
    The plan's fingerprint is recomputed from its embedded
    inputs first -- a tampered plan is refused. Returns a
    JSON-serialisable report with per-shot estimated vs
    actual seconds, the measured total, the projected total
    (measured + pending estimates), and ``status`` ``"ok"``
    or ``"over"`` against the budget. Refuses unknown shot
    names and negative actuals.
    """
    import hashlib
    import json

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan \
            or "shots" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["render budget plan must be a dict"]
        raise ValueError("render budget plan not ok: "
                         + "; ".join(errors))
    expect = render_budget_plan(
        shots=[{"name": s["name"], "frames": s["frames"]}
               for s in plan["shots"]],
        budget_seconds=plan["budget_seconds"],
        seconds_per_frame=plan["seconds_per_frame"],
        fps=plan["fps"], quality_steps=plan["quality_steps"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "render budget plan fingerprint mismatch: the "
            "embedded inputs do not match the plan")
    if not isinstance(actuals, dict):
        raise ValueError("actuals must map shot names to seconds")
    known = {s["name"]: s for s in plan["shots"]}
    for name in actuals:
        if name not in known:
            raise ValueError(f"unknown shot in actuals: {name!r}")
    rows = []
    measured_total = 0.0
    pending_total = 0.0
    for shot in plan["shots"]:
        name = shot["name"]
        estimated = shot["estimated_seconds"]
        if name in actuals:
            actual = actuals[name]
            if not _scene_json_number(actual) \
                    or float(actual) < 0:
                raise ValueError(
                    f"actual seconds for shot {name!r} must be "
                    "a non-negative number")
            actual = float(actual)
            measured_total += actual
            rows.append({"name": name,
                         "frames": shot["frames"],
                         "quality": shot["quality"],
                         "estimated_seconds": estimated,
                         "actual_seconds": round(actual, 6),
                         "delta_seconds": round(
                             actual - estimated, 6),
                         "ratio": round(actual / estimated, 6)
                         if estimated > 0 else None,
                         "over_estimate": actual > estimated,
                         "status": "measured"})
        else:
            pending_total += estimated
            rows.append({"name": name,
                         "frames": shot["frames"],
                         "quality": shot["quality"],
                         "estimated_seconds": estimated,
                         "actual_seconds": None,
                         "delta_seconds": None,
                         "ratio": None,
                         "over_estimate": False,
                         "status": "pending"})
    measured_total = round(measured_total, 6)
    pending_total = round(pending_total, 6)
    projected = round(measured_total + pending_total, 6)
    budget = plan["budget_seconds"]
    report = {"ok": True, "fingerprint": plan["fingerprint"],
              "shots": rows,
              "measured_total_seconds": measured_total,
              "pending_estimate_seconds": pending_total,
              "projected_total_seconds": projected,
              "total_estimated_seconds":
                  plan["total_estimated_seconds"],
              "budget_seconds": budget,
              "headroom_seconds": round(budget - projected, 6),
              "over_budget": projected > budget,
              "status": "over" if projected > budget else "ok"}
    report["report_sha256"] = hashlib.sha256(json.dumps(
        report, sort_keys=True).encode("utf-8")).hexdigest()
    return report


def render_with_budget(plan, shot_name, render_fn, *args, **kwargs):
    """Time one shot's render against its budget estimate.

    Calls ``render_fn(*args, **kwargs)`` and measures the
    wall-clock seconds it took, returning
    ``{"shot": ..., "actual_seconds": ..., "estimated_seconds":
    ..., "over_estimate": ..., "result": <render_fn return>}``.
    The caller feeds ``actual_seconds`` into
    ``render_budget_report``. Refuses an unknown shot name
    or a ``render_fn`` that is not callable.
    """
    import time

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "shots" not in plan:
        errors = plan.get("errors") if isinstance(plan, dict) \
            else ["render budget plan must be a dict"]
        raise ValueError("render budget plan not ok: "
                         + "; ".join(errors))
    known = {s["name"]: s for s in plan["shots"]}
    if shot_name not in known:
        raise ValueError(f"unknown shot in budget plan: "
                         f"{shot_name!r}")
    if not callable(render_fn):
        raise ValueError("render_fn must be callable")
    shot = known[shot_name]
    started = time.perf_counter()
    result = render_fn(*args, **kwargs)
    actual = time.perf_counter() - started
    estimated = shot["estimated_seconds"]
    return {"shot": shot_name,
            "actual_seconds": round(actual, 6),
            "estimated_seconds": estimated,
            "over_estimate": actual > estimated,
            "result": result}


# Delivery presets (pymotion model, PyMotion Source
# Available License 1.0; bishpls/animation-pipeline study,
# no licence declared -- model only, no code copied):
# named platform delivery specs -- dimensions, frame
# rate, video/audio bitrate, maximum duration and the
# Pen's conservative safe zones for platform UI -- that
# a finished reel is rendered against, so one film can
# be delivered to Instagram Reels, TikTok, YouTube
# Shorts or YouTube landscape without re-grading or
# re-timing it. This complements film_export.export_preset
# (aspect presets 9:16/16:9) and verify_delivery (checks
# the finished file): the preset is the target the render
# aims at, verify_delivery is the measurement afterwards.
# Bitrates follow the pymotion presets (instagram_reel /
# tiktok 1080x1920 at 8 Mbps) and YouTube's published
# 1080p30 recommendation (8 Mbps); max durations are the
# platforms' published caps (Reels 15 min, TikTok 10 min,
# Shorts 3 min, YouTube 12 h). Safe zones are the Pen's
# own conservative margins for top captions and bottom
# captions/buttons, not a platform spec -- content that
# must never sit under platform UI stays inside them.
_DELIVERY_PRESETS = {
    "instagram_reel": {
        "width": 1080, "height": 1920, "fps": 30,
        "video_bitrate_kbps": 8000, "audio_bitrate_kbps": 128,
        "max_duration_s": 900.0, "container": "mp4",
        "vcodec": "libx264", "safe_top_px": 270,
        "safe_bottom_px": 340, "safe_side_px": 48},
    "tiktok": {
        "width": 1080, "height": 1920, "fps": 30,
        "video_bitrate_kbps": 8000, "audio_bitrate_kbps": 128,
        "max_duration_s": 600.0, "container": "mp4",
        "vcodec": "libx264", "safe_top_px": 270,
        "safe_bottom_px": 380, "safe_side_px": 48},
    "youtube_shorts": {
        "width": 1080, "height": 1920, "fps": 30,
        "video_bitrate_kbps": 8000, "audio_bitrate_kbps": 128,
        "max_duration_s": 180.0, "container": "mp4",
        "vcodec": "libx264", "safe_top_px": 200,
        "safe_bottom_px": 300, "safe_side_px": 48},
    "youtube": {
        "width": 1920, "height": 1080, "fps": 30,
        "video_bitrate_kbps": 8000, "audio_bitrate_kbps": 192,
        "max_duration_s": 43200.0, "container": "mp4",
        "vcodec": "libx264", "safe_top_px": 0,
        "safe_bottom_px": 90, "safe_side_px": 0},
}


def list_delivery_presets():
    """A copy of the named delivery-preset table.

    Returns ``{name: {width, height, fps,
    video_bitrate_kbps, audio_bitrate_kbps,
    max_duration_s, container, vcodec, safe_top_px,
    safe_bottom_px, safe_side_px}}`` for the four
    presets (``instagram_reel``, ``tiktok``,
    ``youtube_shorts``, ``youtube``). The returned
    dicts are copies: mutating them never changes the
    module table.
    """
    return {name: dict(spec)
            for name, spec in _DELIVERY_PRESETS.items()}


def delivery_preset_plan(preset, duration):
    """Plan a render against one named delivery preset.

    ``preset`` is one of ``instagram_reel``, ``tiktok``,
    ``youtube_shorts`` or ``youtube``; ``duration`` is
    the film length in seconds (1.0 up to the preset's
    ``max_duration_s``). The plan refuses an unknown
    preset (naming the known ones), a non-numeric or
    out-of-range duration (naming the preset's cap), and
    returns ``{"ok": True, "fingerprint": ...}`` with
    the resolved dimensions, fps, bitrates and safe
    zones, or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors}
    if not isinstance(preset, str) \
            or preset not in _DELIVERY_PRESETS:
        errors.append(
            "unknown delivery preset "
            f"{preset!r}; known presets: "
            + ", ".join(sorted(_DELIVERY_PRESETS)))
        return plan
    spec = _DELIVERY_PRESETS[preset]
    if not _scene_json_number(duration) \
            or not 1.0 <= float(duration) <= spec["max_duration_s"]:
        errors.append(
            f"duration must be 1.0..{spec['max_duration_s']} s "
            f"for preset {preset!r}")
        return plan
    duration = float(duration)
    normalized = {"preset": preset, "duration": duration,
                  "width": spec["width"], "height": spec["height"],
                  "fps": spec["fps"],
                  "video_bitrate_kbps": spec["video_bitrate_kbps"],
                  "audio_bitrate_kbps": spec["audio_bitrate_kbps"],
                  "max_duration_s": spec["max_duration_s"],
                  "container": spec["container"],
                  "vcodec": spec["vcodec"],
                  "safe_top_px": spec["safe_top_px"],
                  "safe_bottom_px": spec["safe_bottom_px"],
                  "safe_side_px": spec["safe_side_px"]}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint})
    plan.update(normalized)
    return plan


def delivery_approval_plan(preset, duration, artifact_hash, stages,
                           correlation_id=None):
    """Plan the human approval gate before a film may be delivered.

    Model only (owner repo ``new`` -- docs/superpowers/plans, HEAD
    e0a0cc35, no licence declared, patterns only, no code copied):
    the platform spec makes human approval mandatory before any
    posting or other side-effecting step, and every material output
    keeps provenance -- actor, time, correlation id, source refs --
    with a human final decision after the review rounds (a council
    consensus is never promoted directly to final authority). The
    Pen takes that shape for delivery: ``stages`` are the named
    approval stops for this delivery (for example ``beat_table``,
    ``look``, ``draft`` -- the cinematic-skill three stops), each
    with a ``decision`` (``approved``/``rejected``/``pending``), a
    human ``approver`` (required when approved), and an
    ``approved_hash`` that must equal ``artifact_hash`` -- an
    approval recorded against an older artifact is stale and the
    changed artifact must be approved again, never delivered on
    the strength of an approval of different content. Optional
    ``provenance`` per stage carries ``actor`` (which must match
    the approver when both are given), ``at``, ``correlation_id``
    and ``source_refs``. Returns ``{"ok": True, "verdict":
    "deliver", "fingerprint": ...}`` when every stage is
    approved and fresh, ``"wait"`` while any stage is pending or
    stale, ``"stop"`` when any stage is rejected. Malformed input
    (unknown preset, bad duration, empty stages, duplicate stage
    names, a bad decision, an approval without a human approver,
    or provenance that does not match) raises ``ValueError`` with
    the problem named. ``render_delivery`` refuses to encode
    unless handed an approval plan whose verdict is ``deliver``
    and whose fingerprint recomputes -- so a delivery can never
    leave without its approvals.
    """
    import hashlib
    import json

    def _text(value):
        return str(value or "").strip()

    preset_plan = delivery_preset_plan(preset, duration)
    if not preset_plan["ok"]:
        raise ValueError("; ".join(preset_plan["errors"]))
    artifact = _text(artifact_hash)
    if not artifact:
        raise ValueError("artifact_hash is required")
    if not isinstance(stages, (list, tuple)) or not stages:
        raise ValueError("at least one approval stage is required")
    correlation = (_text(correlation_id)
                   if correlation_id is not None else None)
    seen, rows = set(), []
    for stage in stages:
        if not isinstance(stage, dict):
            raise ValueError("each approval stage must be a dict")
        name = _text(stage.get("name"))
        if not name or name in seen:
            raise ValueError(
                "approval stage names must be unique and non-empty")
        decision = _text(stage.get("decision"))
        if decision not in ("approved", "rejected", "pending"):
            raise ValueError(
                f"stage {name} decision must be approved, "
                "rejected or pending")
        approver = _text(stage.get("approver"))
        if decision == "approved" and not approver:
            raise ValueError(
                f"stage {name} approval needs a human approver")
        approved_hash = _text(stage.get("approved_hash"))
        provenance = stage.get("provenance") or {}
        if not isinstance(provenance, dict):
            raise ValueError(
                f"stage {name} provenance must be a dict")
        actor = _text(provenance.get("actor"))
        at = _text(provenance.get("at"))
        source_refs = provenance.get("source_refs") or []
        if not isinstance(source_refs, list) or any(
                not isinstance(ref, str) or not ref.strip()
                for ref in source_refs):
            raise ValueError(
                f"stage {name} provenance source_refs must be a "
                "list of non-empty strings")
        if decision == "approved" and actor and actor != approver:
            raise ValueError(
                f"stage {name} provenance actor must match the "
                "approver")
        seen.add(name)
        rows.append({"name": name, "decision": decision,
                     "approver": approver or None,
                     "approved_hash": approved_hash or None,
                     "fresh": decision == "approved" and
                     approved_hash == artifact,
                     "provenance": {"actor": actor or None,
                                    "at": at or None,
                                    "correlation_id":
                                        _text(provenance.get(
                                            "correlation_id")) or None,
                                    "source_refs":
                                        [ref.strip()
                                         for ref in source_refs]}})
    rejected = [r["name"] for r in rows if r["decision"] == "rejected"]
    pending = [r["name"] for r in rows if r["decision"] == "pending"]
    stale = [r["name"] for r in rows
             if r["decision"] == "approved" and not r["fresh"]]
    deliver_allowed = not (rejected or pending or stale)
    verdict = ("deliver" if deliver_allowed else
               "stop" if rejected else "wait")
    normalized = {"preset": preset, "duration": float(duration),
                  "artifact_hash": artifact,
                  "correlation_id": correlation,
                  "stages": rows}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    return {"ok": deliver_allowed, "verdict": verdict,
            "fingerprint": fingerprint,
            "deliver_allowed": deliver_allowed,
            "rejected": rejected, "pending": pending,
            "stale": stale, "stages": rows,
            "preset": preset, "duration": float(duration),
            "artifact_hash": artifact,
            "correlation_id": correlation,
            "local_only": True}


def render_delivery(plan, draw_frame, out_dir,
                    filename="delivery.mp4", overwrite=False,
                    approval=None, manifest=None,
                    manifest_path=None):
    """Render one deterministic drawFrame to a delivery preset.

    ``draw_frame(t)`` is a pure function of seconds
    returning a uint8 NumPy array of shape
    ``(height, width, 3)`` at the preset's dimensions --
    the same function a preview caller uses, so preview
    and export are frame for frame the same. The render
    is refused unless the plan is ``ok`` and a fresh
    recomputation from the preset + duration reproduces
    its fingerprint, unless ``draw_frame`` is callable,
    and unless every drawn frame has the preset shape.
    When ``approval`` is given (a ``delivery_approval_plan``
    result), the render is also refused unless that
    approval's verdict is ``deliver`` and a fresh
    recomputation from its preset + duration + artifact
    hash + stages reproduces its fingerprint -- so a
    delivery can never be encoded before its human
    approvals are recorded. When ``manifest`` is given (a
    ``reel_manifest_plan`` result), the render is also
    refused unless the manifest's fingerprint recomputes,
    its preset and duration match this delivery plan, and
    its next stage is ``render`` -- so a reel can only be
    rendered after its cut, captions, scenes and music
    stages are done. On success the ``render`` stage is
    marked done with the MP4's sha256 and the updated
    manifest is returned in the report as ``manifest``
    (and saved to ``manifest_path`` when given).
    ``manifest_path`` without a manifest is refused.
    Before encoding, the mid-time
    frame is drawn twice and compared byte for byte,
    proving the render path is deterministic. Frames
    stream to a local ffmpeg (libx264, yuv420p, the
    preset's video bitrate, faststart, no audio -- the
    audio bitrate in the plan is recorded for the later
    mux step). Returns a JSON-serialisable report. Refuses
    to overwrite an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan \
            or "preset" not in plan or "duration" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["delivery preset plan must be a dict"]
        raise ValueError("delivery preset plan not ok: "
                         + "; ".join(errors))
    expect = delivery_preset_plan(plan["preset"],
                                  plan["duration"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "delivery preset plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if approval is not None:
        if not isinstance(approval, dict) or not approval.get("ok") \
                or approval.get("verdict") != "deliver" \
                or "fingerprint" not in approval:
            blocked = []
            if isinstance(approval, dict):
                blocked = (approval.get("rejected") or []) + \
                    (approval.get("pending") or []) + \
                    (approval.get("stale") or [])
            raise ValueError(
                "delivery approval does not allow delivery"
                + (f"; blocked stages: {', '.join(blocked)}"
                   if blocked else ""))
        expect_approval = delivery_approval_plan(
            approval["preset"], approval["duration"],
            approval["artifact_hash"], approval["stages"],
            approval.get("correlation_id"))
        if not expect_approval["ok"] \
                or expect_approval["fingerprint"] \
                != approval["fingerprint"]:
            raise ValueError(
                "delivery approval fingerprint mismatch: the "
                "embedded stages do not match the approval")
    if manifest_path is not None and manifest is None:
        raise ValueError(
            "manifest_path needs a manifest to save")
    if manifest is not None:
        if reel_manifest_fingerprint(manifest) \
                != manifest.get("fingerprint"):
            raise ValueError(
                "reel manifest fingerprint mismatch: the "
                "embedded stages do not match the manifest")
        if manifest.get("preset") != plan["preset"] \
                or float(manifest.get("duration", -1)) \
                != float(plan["duration"]):
            raise ValueError(
                "reel manifest preset/duration do not match "
                "the delivery plan")
        next_stage = reel_manifest_resume(manifest)
        if next_stage != "render":
            raise ValueError(
                "reel manifest is not ready to render; next "
                f"stage is {next_stage!r}")
    if not callable(draw_frame):
        raise ValueError("draw_frame must be callable")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_frame(t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_frame must return a uint8 array of shape "
                f"(height, width, 3), got shape {arr.shape} "
                f"dtype {arr.dtype}")
        return arr

    mid = duration / 2
    deterministic = _draw(mid).tobytes() == _draw(mid).tobytes()
    bitrate = plan["video_bitrate_kbps"]
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an", "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", f"{bitrate}k",
           "-maxrate", f"{bitrate * 2}k",
           "-bufsize", f"{bitrate * 2}k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    report = {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "preset": plan["preset"],
            "video_bitrate_kbps": bitrate,
            "audio_bitrate_kbps": plan["audio_bitrate_kbps"],
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "approval_verdict": approval["verdict"]
            if approval is not None else None,
            "approval_fingerprint": approval["fingerprint"]
            if approval is not None else None,
            "local_only": True, "paid_routes": False,
            "network_routes": False}
    if manifest is not None:
        updated_manifest = reel_manifest_mark_stage(
            manifest, "render", digest.hexdigest())
        report["manifest"] = updated_manifest
        if manifest_path is not None:
            save_reel_manifest(updated_manifest, manifest_path)
            report["manifest_path"] = str(manifest_path)
    return report


# --- Reel manifest: one JSON + stage key for a resumable reel ---
# Model: mahmadmanzoor/reel-studio (MIT, studied 2026-12-07) --
# one reel.json + a stage key, so a run can stop and resume
# without redoing finished stages; and projectalphatech/
# alpha-video-skill (MIT per its README + LICENSE file,
# studied 2026-12-07, HEAD 3f1a8a70) -- a reel engine is a
# fixed stage order (cut, captions, scenes, music, render,
# verify). The Pen takes both shapes: a manifest is one JSON
# file naming the reel, its delivery preset and its stages in
# that order, each stage carrying the hash of the artifact it
# produced, with a fingerprint that refuses tampering. A
# silent reel simply omits the music stage; a motion-graphics
# reel made from nothing omits cut. No code copied from
# either repo; both are workflow models only.

_REEL_MANIFEST_STAGES = ("cut", "captions", "scenes", "music",
                         "render", "verify")


def _reel_manifest_checked(manifest):
    """Validate a reel manifest and return its normalized form.

    Raises ``ValueError`` naming the problem when the
    manifest is not a dict, is not ``ok``, carries keys
    outside the plan shape, names a bad preset or a
    duration outside the preset's cap, or has a stage
    list that is empty, unknown, duplicated, out of the
    canonical order, done while an earlier stage is still
    pending, or carrying a bad status, hash or note.
    """
    allowed = {"ok", "errors", "fingerprint", "name",
               "preset", "duration", "width", "height",
               "fps", "note", "stages", "local_only"}
    if not isinstance(manifest, dict) or not manifest.get("ok"):
        raise ValueError(
            "reel manifest must be an ok plan dict")
    if set(manifest) != allowed:
        raise ValueError(
            "reel manifest carries keys outside the plan "
            "shape")
    if manifest.get("errors") != []:
        raise ValueError(
            "reel manifest errors must be empty")
    fingerprint = manifest.get("fingerprint")
    if not isinstance(fingerprint, str) or not fingerprint:
        raise ValueError("reel manifest has no fingerprint")
    name = manifest.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(
            "reel manifest name must be non-empty")
    preset = manifest.get("preset")
    if preset not in _DELIVERY_PRESETS:
        raise ValueError(
            f"unknown delivery preset {preset!r}")
    if not _scene_json_number(manifest.get("duration")):
        raise ValueError(
            "reel manifest duration must be a number")
    duration = float(manifest["duration"])
    spec = _DELIVERY_PRESETS[preset]
    if not 1.0 <= duration <= spec["max_duration_s"]:
        raise ValueError(
            f"duration must be 1.0..{spec['max_duration_s']} s "
            f"for preset {preset!r}")
    for key in ("width", "height", "fps"):
        if manifest.get(key) != spec[key]:
            raise ValueError(
                f"reel manifest {key} does not match preset "
                f"{preset!r}")
    stages = manifest.get("stages")
    if not isinstance(stages, list) or not stages:
        raise ValueError(
            "reel manifest needs at least one stage")
    seen, order, rows = set(), [], []
    seen_pending = False
    for stage in stages:
        if not isinstance(stage, dict) \
                or set(stage) != {"name", "status",
                                  "artifact_hash", "note"}:
            raise ValueError(
                "each reel manifest stage must carry exactly "
                "name, status, artifact_hash and note")
        stage_name = stage["name"]
        if stage_name not in _REEL_MANIFEST_STAGES \
                or stage_name in seen:
            raise ValueError(
                "reel manifest stage names must be known "
                "and unique")
        order.append(_REEL_MANIFEST_STAGES.index(stage_name))
        status = stage["status"]
        if status not in ("pending", "done"):
            raise ValueError(
                f"stage {stage_name} status must be pending "
                "or done")
        artifact = stage["artifact_hash"]
        if artifact is not None \
                and (not isinstance(artifact, str)
                     or not artifact.strip()):
            raise ValueError(
                f"stage {stage_name} artifact_hash must be a "
                "non-empty string or None")
        if status == "done" and artifact is None:
            raise ValueError(
                f"stage {stage_name} is done but names no "
                "artifact hash")
        if status == "pending" and artifact is not None:
            raise ValueError(
                f"stage {stage_name} is pending but already "
                "names an artifact hash")
        if status == "pending":
            seen_pending = True
        elif seen_pending:
            raise ValueError(
                f"stage {stage_name} is done while an earlier "
                "stage is still pending")
        note = stage["note"]
        if note is not None and not isinstance(note, str):
            raise ValueError(
                f"stage {stage_name} note must be a string "
                "or None")
        seen.add(stage_name)
        rows.append({"name": stage_name, "status": status,
                     "artifact_hash": artifact, "note": note})
    if order != sorted(order):
        raise ValueError(
            "reel manifest stages must follow the canonical "
            "order: " + ", ".join(_REEL_MANIFEST_STAGES))
    manifest_note = manifest.get("note")
    if manifest_note is not None \
            and not isinstance(manifest_note, str):
        raise ValueError(
            "reel manifest note must be a string or None")
    return {"name": name.strip(), "preset": preset,
            "duration": duration,
            "width": spec["width"], "height": spec["height"],
            "fps": spec["fps"], "note": manifest_note,
            "stages": rows}


def reel_manifest_plan(name, preset, duration, stages=None,
                       note=None):
    """Plan one reel as a resumable manifest.

    ``name`` is the reel title; ``preset`` and
    ``duration`` are validated exactly like
    ``delivery_preset_plan`` (unknown preset or a
    duration past the preset's cap is refused, with
    the same errors). ``stages`` defaults to the full
    canonical order -- cut, captions, scenes, music,
    render, verify -- or a subset of it in that order:
    a silent reel omits ``music``, a motion-graphics
    reel made from nothing omits ``cut``. An unknown,
    duplicated or out-of-order stage is refused with
    the problem named. Every stage starts ``pending``
    with no artifact hash. Returns ``{"ok": True,
    "fingerprint": ...}`` with the resolved dimensions
    and fps, or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors}
    if not isinstance(name, str) or not name.strip():
        errors.append("reel manifest name must be non-empty")
        return plan
    preset_plan = delivery_preset_plan(preset, duration)
    if not preset_plan["ok"]:
        errors.extend(preset_plan["errors"])
        return plan
    if stages is None:
        wanted = list(_REEL_MANIFEST_STAGES)
    elif isinstance(stages, (list, tuple)) and stages \
            and all(isinstance(s, str) for s in stages):
        wanted = list(stages)
        unknown = [s for s in wanted
                   if s not in _REEL_MANIFEST_STAGES]
        if unknown:
            errors.append(
                "unknown reel stage(s): " + ", ".join(unknown)
                + "; known stages: "
                + ", ".join(_REEL_MANIFEST_STAGES))
            return plan
        if len(set(wanted)) != len(wanted):
            errors.append("reel stages must be unique")
            return plan
        order = [_REEL_MANIFEST_STAGES.index(s) for s in wanted]
        if order != sorted(order):
            errors.append(
                "reel stages must follow the canonical order: "
                + ", ".join(_REEL_MANIFEST_STAGES))
            return plan
    else:
        errors.append(
            "stages must be a non-empty list of stage names")
        return plan
    if note is not None and not isinstance(note, str):
        errors.append("note must be a string or None")
        return plan
    normalized = {"name": name.strip(), "preset": preset,
                  "duration": float(duration),
                  "width": preset_plan["width"],
                  "height": preset_plan["height"],
                  "fps": preset_plan["fps"], "note": note,
                  "stages": [{"name": s, "status": "pending",
                              "artifact_hash": None,
                              "note": None} for s in wanted]}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint})
    plan.update(normalized)
    plan["local_only"] = True
    return plan


def reel_manifest_fingerprint(manifest):
    """Recompute a reel manifest's fingerprint.

    Raises ``ValueError`` naming the problem when the
    manifest is malformed (see
    ``_reel_manifest_checked``). Callers compare the
    returned hash with the manifest's stored
    ``fingerprint``: a mismatch means the manifest was
    edited after it was written.
    """
    import hashlib
    import json

    normalized = _reel_manifest_checked(manifest)
    return hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()


def reel_manifest_mark_stage(manifest, stage, artifact_hash,
                             note=None):
    """Mark one reel manifest stage done; return a new manifest.

    The returned manifest is a fresh dict: the input is
    never mutated, so a caller holding the old manifest
    still holds the old fingerprint. A tampered manifest
    (stored fingerprint does not recompute) is refused;
    so is an unknown stage, a stage this manifest does
    not carry, a stage that is already done, a stage
    whose earlier stages are still pending, and an empty
    artifact hash -- a done stage must name the artifact
    it produced. The new fingerprint is recomputed over
    the updated stages.
    """
    import copy
    import hashlib
    import json

    fingerprint = reel_manifest_fingerprint(manifest)
    if fingerprint != manifest["fingerprint"]:
        raise ValueError(
            "reel manifest fingerprint mismatch: the "
            "embedded stages do not match the manifest")
    if not isinstance(stage, str) \
            or stage not in _REEL_MANIFEST_STAGES:
        raise ValueError(
            f"unknown reel stage {stage!r}; known stages: "
            + ", ".join(_REEL_MANIFEST_STAGES))
    normalized = _reel_manifest_checked(manifest)
    names = [s["name"] for s in normalized["stages"]]
    if stage not in names:
        raise ValueError(
            f"stage {stage!r} is not in this manifest; "
            "stages: " + ", ".join(names))
    if not isinstance(artifact_hash, str) \
            or not artifact_hash.strip():
        raise ValueError(
            "artifact_hash must be a non-empty string")
    if note is not None and not isinstance(note, str):
        raise ValueError("note must be a string or None")
    idx = names.index(stage)
    if normalized["stages"][idx]["status"] == "done":
        raise ValueError(f"stage {stage!r} is already done")
    for earlier in normalized["stages"][:idx]:
        if earlier["status"] != "done":
            raise ValueError(
                f"stage {stage!r} cannot be marked done while "
                f"stage {earlier['name']!r} is still pending")
    updated = copy.deepcopy(normalized)
    updated["stages"][idx]["status"] = "done"
    updated["stages"][idx]["artifact_hash"] = \
        artifact_hash.strip()
    updated["stages"][idx]["note"] = note
    new_fingerprint = hashlib.sha256(json.dumps(
        updated, sort_keys=True).encode("utf-8")).hexdigest()
    return {"ok": True, "errors": [],
            "fingerprint": new_fingerprint,
            "local_only": True, **updated}


def reel_manifest_resume(manifest):
    """Return the first pending stage of a reel manifest.

    Returns the stage name a stopped run must continue
    from, or ``None`` when every stage is done. A
    tampered manifest (stored fingerprint does not
    recompute) is refused.
    """
    fingerprint = reel_manifest_fingerprint(manifest)
    if fingerprint != manifest["fingerprint"]:
        raise ValueError(
            "reel manifest fingerprint mismatch: the "
            "embedded stages do not match the manifest")
    normalized = _reel_manifest_checked(manifest)
    for stage in normalized["stages"]:
        if stage["status"] == "pending":
            return stage["name"]
    return None


def save_reel_manifest(manifest, path):
    """Save a reel manifest as canonical JSON.

    A tampered manifest is refused before anything is
    written. ``path`` must end in ``.json``; parent
    directories are created. Returns the path.
    """
    import json
    import os

    fingerprint = reel_manifest_fingerprint(manifest)
    if fingerprint != manifest["fingerprint"]:
        raise ValueError(
            "reel manifest fingerprint mismatch: the "
            "embedded stages do not match the manifest")
    if not isinstance(path, str) or not path.strip() \
            or not path.endswith(".json"):
        raise ValueError(
            "manifest path must be a .json file name")
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True,
                  ensure_ascii=False)
    return str(path)


def load_reel_manifest(path):
    """Load a reel manifest from JSON, refusing a tampered one.

    Raises ``ValueError`` when the file cannot be read or
    parsed, when it does not hold a manifest object, or
    when the stored fingerprint does not recompute from
    the file's own stages.
    """
    import json

    try:
        with open(path, encoding="utf-8") as fh:
            manifest = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"cannot load reel manifest {path!r}: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError(
            "reel manifest file must hold a JSON object")
    fingerprint = reel_manifest_fingerprint(manifest)
    if fingerprint != manifest.get("fingerprint"):
        raise ValueError(
            "reel manifest fingerprint mismatch: the file "
            "was edited after it was written")
    return manifest


# --- Synthetic rig turntable + deformation/timing verification ---
# Model: arabianguy08/3d-model-to-animation-pipeline (MIT, studied
# 2026-12-07, HEAD 6d688f19) -- Inspect -> calibrate -> animate ->
# export -> verify -> review -> package; a synthetic-rig demo, GLB
# export, and numerical certification of the persisted file
# (deformation/timing), with visual review still required. The Pen
# takes the verification model only: no code copied, no Blender
# dependency here (Blender is not installed on this VM) -- the rig
# is Pen-original, built from primitives, animated and verified in
# pure Python + Pillow + NumPy + local ffmpeg. The same plan shape
# can later be handed to blender_bridge.py when Blender exists.
# The rig is a sagittal-plane (2.5D) humanoid: one swing angle per
# bone about the lateral axis, plus a turntable rotation about Y.

_RIG_BONES = {
    # name: (parent, rest_length_m, joint_limit_deg, rest direction)
    "hips": (None, 0.0, 0, (0.0, 1.0, 0.0)),
    "spine": ("hips", 0.30, 30, (0.0, 1.0, 0.0)),
    "head": ("spine", 0.22, 40, (0.0, 1.0, 0.0)),
    "upper_arm_L": ("spine", 0.26, 120, (0.0, -1.0, 0.0)),
    "forearm_L": ("upper_arm_L", 0.24, 140, (0.0, -1.0, 0.0)),
    "upper_arm_R": ("spine", 0.26, 120, (0.0, -1.0, 0.0)),
    "forearm_R": ("upper_arm_R", 0.24, 140, (0.0, -1.0, 0.0)),
    "thigh_L": ("hips", 0.40, 60, (0.0, -1.0, 0.0)),
    "shin_L": ("thigh_L", 0.38, 120, (0.0, -1.0, 0.0)),
    "thigh_R": ("hips", 0.40, 60, (0.0, -1.0, 0.0)),
    "shin_R": ("thigh_R", 0.38, 120, (0.0, -1.0, 0.0)),
}
_RIG_BONE_ORDER = ("hips", "spine", "head", "upper_arm_L",
                   "forearm_L", "upper_arm_R", "forearm_R",
                   "thigh_L", "shin_L", "thigh_R", "shin_R")
_RIG_ACTIONS = ("wave", "idle", "walk")
_RIG_SHOULDER_Z = 0.09
_RIG_HIP_Z = 0.07


def rig_calibration_plan(bones=None, action="wave", fps=24,
                         duration=4.0, turntable_dps=45.0,
                         width=540, height=960):
    """Calibrate the Pen's synthetic rig.

    ``bones`` optionally overrides per-bone ``length_m``
    (0.05..1.00 m) and ``limit_deg`` (0..180 deg) for the
    eleven named bones; an unknown bone name, a bad length
    or a bad limit is refused with the bone named. The
    proportions (head/torso/legs fractions of total height)
    are derived from the bone lengths and reported -- a
    calibration whose head is over 40% of the height, whose
    torso is outside 10..50%, or whose legs are outside
    30..80% is refused, so a rig never silently loses its
    original proportions. ``action`` is ``wave`` (right arm
    raises and waves; not a loop), ``idle`` (breathing; a
    loop) or ``walk`` (legs alternate in place; a loop).
    ``fps`` is 12..60, ``duration`` 2.0..12.0 s,
    ``turntable_dps`` 0..180 deg/s. Returns ``{"ok": True,
    "fingerprint": ...}`` with the resolved spec, or
    ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors}
    spec = {}
    for name, (parent, length, limit, _rest) in _RIG_BONES.items():
        # Store floats only: int 30 and float 30.0 compare equal
        # in Python but serialise differently, which would break
        # the plan fingerprint on a recomputation.
        spec[name] = {"parent": parent, "length_m": float(length),
                      "limit_deg": float(limit)}
    if bones is not None:
        if not isinstance(bones, dict):
            errors.append("bones must be a dict")
            return plan
        for name, over in bones.items():
            if name not in _RIG_BONES:
                errors.append(
                    "unknown bone "
                    f"{name!r}; known bones: "
                    + ", ".join(sorted(_RIG_BONES)))
                return plan
            if not isinstance(over, dict):
                errors.append(
                    f"bone {name!r} override must be a dict")
                return plan
            if "length_m" in over:
                # The hips root carries length 0 by design; every
                # other bone is 0.05..1.00 m.
                if _RIG_BONES[name][1] == 0.0:
                    if not _scene_json_number(over["length_m"]) \
                            or float(over["length_m"]) != 0.0:
                        errors.append(
                            f"bone {name!r} is the root and its "
                            "length_m must be 0.0")
                        return plan
                elif not _scene_json_number(over["length_m"]) \
                        or not 0.05 <= float(over["length_m"]) <= 1.0:
                    errors.append(
                        f"bone {name!r} length_m must be "
                        "0.05..1.00 m")
                    return plan
                spec[name]["length_m"] = float(over["length_m"])
            if "limit_deg" in over:
                # The hips root carries limit 0 by design (no
                # joint); every other bone is 0..180 deg.
                if _RIG_BONES[name][2] == 0:
                    if not _scene_json_number(over["limit_deg"]) \
                            or float(over["limit_deg"]) != 0.0:
                        errors.append(
                            f"bone {name!r} is the root and its "
                            "limit_deg must be 0")
                        return plan
                elif not _scene_json_number(over["limit_deg"]) \
                        or not 0 < float(over["limit_deg"]) <= 180:
                    errors.append(
                        f"bone {name!r} limit_deg must be "
                        "0..180 deg")
                    return plan
                spec[name]["limit_deg"] = float(over["limit_deg"])
    total_height = (spec["spine"]["length_m"]
                    + spec["head"]["length_m"]
                    + spec["thigh_L"]["length_m"]
                    + spec["shin_L"]["length_m"])
    proportions = {
        "head": spec["head"]["length_m"] / total_height,
        "torso": spec["spine"]["length_m"] / total_height,
        "legs": (spec["thigh_L"]["length_m"]
                 + spec["shin_L"]["length_m"]) / total_height}
    if not 0.05 <= proportions["head"] <= 0.40:
        errors.append(
            "head proportion "
            f"{proportions['head']:.2f} is outside 0.05..0.40; "
            "the rig would lose its proportions")
        return plan
    if not 0.10 <= proportions["torso"] <= 0.50:
        errors.append(
            "torso proportion "
            f"{proportions['torso']:.2f} is outside 0.10..0.50")
        return plan
    if not 0.30 <= proportions["legs"] <= 0.80:
        errors.append(
            "legs proportion "
            f"{proportions['legs']:.2f} is outside 0.30..0.80")
        return plan
    if action not in _RIG_ACTIONS:
        errors.append(
            "action must be one of "
            + ", ".join(_RIG_ACTIONS))
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 12 <= fps <= 60:
        errors.append("fps must be an integer 12..60")
        return plan
    if not _scene_json_number(duration) \
            or not 2.0 <= float(duration) <= 12.0:
        errors.append("duration must be 2.0..12.0 s")
        return plan
    duration = float(duration)
    if not _scene_json_number(turntable_dps) \
            or not 0.0 <= float(turntable_dps) <= 180.0:
        errors.append("turntable_dps must be 0..180 deg/s")
        return plan
    turntable_dps = float(turntable_dps)
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 270 <= width <= 1080:
        errors.append("width must be an integer 270..1080")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 480 <= height <= 1920:
        errors.append("height must be an integer 480..1920")
        return plan
    normalized = {"bones": spec, "proportions": proportions,
                  "action": action, "fps": fps,
                  "duration": duration,
                  "turntable_dps": turntable_dps,
                  "width": width, "height": height,
                  "loop": action in ("idle", "walk"),
                  "total_height_m": total_height}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint})
    plan.update(normalized)
    return plan


def _rig_rotate_z(vec, angle_deg):
    import math

    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    x, y, z = vec
    return (x * c - y * s, x * s + y * c, z)


def rig_forward_kinematics(plan, angles):
    """Forward kinematics for a calibrated rig.

    ``angles`` maps bone names to swing degrees (missing
    bones are 0); an unknown bone name raises ValueError.
    Returns ``{bone: {"start": (x, y, z), "end": (x, y, z),
    "angle": deg}}`` in metres, rig space (x forward, y up,
    z lateral), hips at the height of the straight legs so
    the feet rest on y=0. Bone lengths are preserved by
    construction; :func:`verify_rig_deformation` checks
    that property against supplied joint data.
    """
    bones = plan["bones"]
    for name in angles:
        if name not in _RIG_BONES:
            raise ValueError(f"unknown bone {name!r}")
    hip_h = (bones["thigh_L"]["length_m"]
             + bones["shin_L"]["length_m"])
    joints = {}
    acc = {"hips": 0.0}
    ends = {"hips": (0.0, hip_h, 0.0)}
    for name in _RIG_BONE_ORDER:
        if name == "hips":
            continue
        parent, _length, _limit, rest = _RIG_BONES[name]
        length = bones[name]["length_m"]
        angle = float(angles.get(name, 0.0))
        acc[name] = acc[parent] + angle
        if parent == "hips" and name.startswith("thigh"):
            side = 1.0 if name.endswith("_L") else -1.0
            start = (ends["hips"][0], ends["hips"][1],
                     ends["hips"][2] + side * _RIG_HIP_Z)
        elif name.startswith("upper_arm"):
            side = 1.0 if name.endswith("_L") else -1.0
            start = (ends["spine"][0], ends["spine"][1],
                     ends["spine"][2] + side * _RIG_SHOULDER_Z)
        else:
            start = ends[parent]
        direction = _rig_rotate_z(rest, acc[name])
        end = (start[0] + direction[0] * length,
               start[1] + direction[1] * length,
               start[2] + direction[2] * length)
        ends[name] = end
        joints[name] = {"start": start, "end": end,
                        "angle": angle}
    joints["hips"] = {"start": ends["hips"], "end": ends["hips"],
                      "angle": 0.0}
    return joints


def rig_action_angles(plan, t):
    """The rig's pose at time ``t`` for its action.

    Pure function of (plan, t). ``wave`` raises the right
    arm forward over 0.4 s from t=0.3 s, then waves the
    forearm at 3 Hz; ``idle`` breathes (spine + head, an
    integer number of cycles over the duration, so the
    loop closes); ``walk`` alternates the legs in place
    with counter-swinging arms, also an integer number of
    cycles, so the loop closes. All angles stay inside
    their bone limits by construction.
    """
    import math

    action = plan["action"]
    duration = plan["duration"]
    angles = {name: 0.0 for name in _RIG_BONES}
    if action == "wave":
        raise_k = min(1.0, max(0.0, (t - 0.3) / 0.4))
        ease = raise_k * raise_k * (3 - 2 * raise_k)
        angles["upper_arm_R"] = 75.0 * ease
        wave_t = max(0.0, t - 0.7)
        angles["forearm_R"] = (
            55.0 + 25.0 * math.sin(2 * math.pi * 3.0 * wave_t)
        ) * ease
        angles["upper_arm_L"] = -8.0 * ease
        angles["spine"] = 2.0 * math.sin(2 * math.pi * 0.5 * t)
    elif action == "idle":
        cycles = max(1, round(duration * 0.25))
        ph = 2 * math.pi * cycles * t / duration
        angles["spine"] = 2.0 * math.sin(ph)
        angles["head"] = 3.0 * math.sin(ph + 0.6)
        angles["upper_arm_L"] = 2.0 * math.sin(ph)
        angles["upper_arm_R"] = 2.0 * math.sin(ph)
    elif action == "walk":
        cycles = max(1, round(duration * 0.9))
        ph = 2 * math.pi * cycles * t / duration
        angles["thigh_L"] = 35.0 * math.sin(ph)
        angles["thigh_R"] = -35.0 * math.sin(ph)
        angles["shin_L"] = -45.0 * max(0.0, -math.sin(ph))
        angles["shin_R"] = -45.0 * max(0.0, math.sin(ph))
        angles["upper_arm_L"] = -20.0 * math.sin(ph)
        angles["upper_arm_R"] = 20.0 * math.sin(ph)
    return angles


def verify_rig_deformation(plan, samples):
    """Numerically certify a rig animation before export.

    ``samples`` is a list of ``{"time": seconds, "angles":
    {bone: deg}}`` dicts, optionally with ``"joints":
    {bone: [x, y, z]}`` end positions (the persisted data,
    as the studied pipeline certifies the persisted GLB,
    not the animation name). Checks: every sample time
    sits on the frame grid (time * fps is an integer),
    every angle is inside its bone's limit, every supplied
    joint keeps its bone's rest length within 0.5% (a
    stretched bone is named with the stretch percent),
    both feet stay on or above the floor (y >= -0.01 m),
    and -- for loop actions -- the last sample closes the
    loop within 1.0 deg per bone. Returns a report dict
    with ``ok``, ``violations`` (each naming the bone,
    sample and value), ``worst_stretch_pct``,
    ``min_foot_y_m``, ``timing_ok`` and ``loop_ok``.
    Raises ValueError for a plan that is not ok.
    """
    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["rig calibration plan must be a dict"]
        raise ValueError("rig calibration plan not ok: "
                         + "; ".join(errors))
    bones = plan["bones"]
    fps = plan["fps"]
    violations = []
    worst_stretch = 0.0
    min_foot_y = None
    timing_ok = True
    loop_ok = True
    if not isinstance(samples, list) or len(samples) < 2:
        got = len(samples) if isinstance(samples, list) else 0
        violations.append(
            "at least 2 samples are required, got "
            f"{got}")
        return {"ok": False, "violations": violations,
                "worst_stretch_pct": 0.0, "min_foot_y_m": None,
                "samples": got, "timing_ok": False,
                "loop_ok": False,
                "fingerprint": plan["fingerprint"]}
    for i, sample in enumerate(samples):
        if not isinstance(sample, dict) \
                or "time" not in sample \
                or "angles" not in sample:
            violations.append(
                f"sample {i} must be a dict with time + angles")
            continue
        t = sample["time"]
        if not _scene_json_number(t):
            violations.append(f"sample {i} time is not a number")
            continue
        t = float(t)
        if abs(t * fps - round(t * fps)) > 1e-6:
            timing_ok = False
            violations.append(
                f"sample {i} time {t} s is off the frame grid "
                f"(fps {fps}; nearest frame "
                f"{round(t * fps) / fps:.6f} s)")
        angles = sample["angles"]
        if not isinstance(angles, dict):
            violations.append(f"sample {i} angles must be a dict")
            continue
        for name, angle in angles.items():
            if name not in _RIG_BONES:
                violations.append(
                    f"sample {i} has unknown bone {name!r}")
                continue
            if not _scene_json_number(angle):
                violations.append(
                    f"sample {i} bone {name!r} angle is not "
                    "a number")
                continue
            limit = bones[name]["limit_deg"]
            if abs(float(angle)) > limit:
                violations.append(
                    f"sample {i} bone {name!r} angle "
                    f"{float(angle):.1f} deg exceeds its "
                    f"{limit:.0f} deg limit")
        try:
            joints = rig_forward_kinematics(plan, angles)
        except ValueError as exc:
            violations.append(f"sample {i}: {exc}")
            continue
        supplied = sample.get("joints") or {}
        if not isinstance(supplied, dict):
            violations.append(f"sample {i} joints must be a dict")
            continue
        for name, end in supplied.items():
            if name not in _RIG_BONES or name == "hips":
                violations.append(
                    f"sample {i} joints has unknown bone "
                    f"{name!r}")
                continue
            try:
                ex, ey, ez = (float(v) for v in end)
            except (TypeError, ValueError):
                violations.append(
                    f"sample {i} joints[{name!r}] is not an "
                    "x/y/z triple")
                continue
            start = joints[name]["start"]
            measured = ((ex - start[0]) ** 2
                        + (ey - start[1]) ** 2
                        + (ez - start[2]) ** 2) ** 0.5
            rest = bones[name]["length_m"]
            stretch = (measured - rest) / rest * 100.0
            worst_stretch = max(worst_stretch, abs(stretch))
            if abs(stretch) > 0.5:
                violations.append(
                    f"sample {i} bone {name!r} stretched "
                    f"{stretch:+.2f}% (rest {rest:.2f} m, "
                    f"measured {measured:.3f} m)")
        for foot in ("shin_L", "shin_R"):
            # Certify the supplied (persisted) foot position when
            # the sample carries joints; otherwise the FK result.
            if foot in supplied and isinstance(
                    supplied[foot], (list, tuple)) \
                    and len(supplied[foot]) == 3:
                try:
                    foot_y = float(supplied[foot][1])
                except (TypeError, ValueError):
                    foot_y = joints[foot]["end"][1]
            else:
                foot_y = joints[foot]["end"][1]
            min_foot_y = foot_y if min_foot_y is None \
                else min(min_foot_y, foot_y)
            if foot_y < -0.01:
                violations.append(
                    f"sample {i} foot {foot} is below the floor "
                    f"(y={foot_y:.3f} m)")
    if plan["loop"] and len(samples) >= 2:
        first = samples[0].get("angles") or {}
        last = samples[-1].get("angles") or {}
        if isinstance(first, dict) and isinstance(last, dict):
            for name in _RIG_BONES:
                diff = abs(float(last.get(name, 0.0))
                           - float(first.get(name, 0.0)))
                if diff > 1.0:
                    loop_ok = False
                    violations.append(
                        "loop does not close: bone "
                        f"{name!r} differs by {diff:.1f} deg "
                        "between the first and last samples")
    return {"ok": not violations, "violations": violations,
            "worst_stretch_pct": worst_stretch,
            "min_foot_y_m": min_foot_y,
            "samples": len(samples), "timing_ok": timing_ok,
            "loop_ok": loop_ok,
            "fingerprint": plan["fingerprint"]}


def draw_turntable_frame(plan, t, w=None, h=None):
    """Draw one turntable frame of the calibrated rig.

    Pure function of (plan, t): a software-3D render of
    the synthetic rig on a turntable disc -- forward
    kinematics for the action pose, rotation about Y at
    the plan's turntable speed, pinhole projection, and a
    painter's sort so nearer limbs draw over farther ones.
    The waving forearm is drawn in gold so the acting limb
    reads at a glance. Returns a uint8 NumPy array of
    shape ``(height, width, 3)``.
    """
    import math

    import numpy as np
    from PIL import Image, ImageDraw

    width = plan["width"] if w is None else w
    height = plan["height"] if h is None else h
    img = Image.new("RGB", (width, height), (32, 36, 44))
    draw = ImageDraw.Draw(img)
    angles = rig_action_angles(plan, t)
    joints = rig_forward_kinematics(plan, angles)
    phi = math.radians(plan["turntable_dps"] * t)

    def _rot(p):
        x, y, z = p
        c, s = math.cos(phi), math.sin(phi)
        return (x * c + z * s, y, -x * s + z * c)

    cam_y = 1.05
    cam_z = 3.6
    focal = height * 1.05
    cx, cy = width / 2.0, height * 0.52

    def _proj(p):
        x, y, z = _rot(p)
        depth = cam_z - z
        return (cx + focal * x / depth,
                cy - focal * (y - cam_y) / depth, depth)

    # Turntable disc: a projected circle at y=0, gold rim.
    rim = []
    for k in range(48):
        a = 2 * math.pi * k / 48
        rim.append(_proj((0.55 * math.cos(a), 0.0,
                          0.55 * math.sin(a))))
    draw.polygon([(px, py) for px, py, _d in rim],
                 fill=(56, 62, 74))
    draw.line([(px, py) for px, py, _d in rim] + [rim[0][:2]],
              fill=(201, 162, 39), width=3)
    # Soft shadow under the rig.
    shx, shy, shd = _proj((0.0, 0.0, 0.0))
    sh_rx = focal * 0.30 / shd
    draw.ellipse([shx - sh_rx, shy - sh_rx * 0.22,
                  shx + sh_rx, shy + sh_rx * 0.22],
                 fill=(20, 22, 28))

    cream = (238, 228, 200)
    gold = (201, 162, 39)
    dark = (30, 30, 34)
    items = []  # (mean depth, kind, payload)
    for name in ("spine", "head", "upper_arm_L", "forearm_L",
                 "upper_arm_R", "forearm_R", "thigh_L", "shin_L",
                 "thigh_R", "shin_R"):
        s = _proj(joints[name]["start"])
        e = _proj(joints[name]["end"])
        items.append(((s[2] + e[2]) / 2.0, "limb",
                      (name, s, e)))
    shoulder_l = _proj(joints["upper_arm_L"]["start"])
    shoulder_r = _proj(joints["upper_arm_R"]["start"])
    items.append(((shoulder_l[2] + shoulder_r[2]) / 2.0, "bar",
                  (shoulder_l, shoulder_r)))
    hip_l = _proj(joints["thigh_L"]["start"])
    hip_r = _proj(joints["thigh_R"]["start"])
    items.append(((hip_l[2] + hip_r[2]) / 2.0, "bar",
                  (hip_l, hip_r)))
    head_c = _proj(joints["head"]["end"])
    items.append((head_c[2], "head", head_c))
    items.sort(key=lambda it: -it[0])
    for _depth, kind, payload in items:
        if kind == "limb":
            name, s, e = payload
            lw = max(4, int(round(focal * 0.045 / s[2])))
            colour = gold if name == "forearm_R" else cream
            draw.line([(s[0], s[1]), (e[0], e[1])],
                      fill=colour, width=lw)
            draw.ellipse([e[0] - lw / 2, e[1] - lw / 2,
                          e[0] + lw / 2, e[1] + lw / 2],
                         fill=gold)
        elif kind == "bar":
            a, b = payload
            bw = max(4, int(round(focal * 0.04 / a[2])))
            draw.line([(a[0], a[1]), (b[0], b[1])],
                      fill=cream, width=bw)
        else:
            px, py, depth = payload
            r = focal * 0.11 / depth
            draw.ellipse([px - r, py - r, px + r, py + r],
                         fill=cream, outline=gold, width=3)
            # Eyes only on the front hemisphere: past 90 deg of
            # turntable the face points away and the back of the
            # head shows instead.
            if math.cos(phi) > 0.0:
                # Foreshortened with the turntable: the eyes
                # close together as the face turns to profile.
                eye_dx = r * 0.38 * math.cos(phi)
                eye_dy = r * 0.10
                for sx in (-1, 1):
                    draw.ellipse(
                        [px + sx * eye_dx - 3, py - eye_dy - 3,
                         px + sx * eye_dx + 3, py - eye_dy + 3],
                        fill=dark)
    # Feet: small dark ellipses at the shin ends.
    for foot in ("shin_L", "shin_R"):
        fx, fy, fd = _proj(joints[foot]["end"])
        fr = focal * 0.05 / fd
        draw.ellipse([fx - fr, fy - fr * 0.45,
                      fx + fr, fy + fr * 0.45],
                     fill=(90, 80, 60))

    # HUD: action chip, turntable chip, progress + time.
    font = _thread_font(20, bold=True)
    small = _thread_font(18)
    chip = (f"RIG · {plan['action']} · "
            f"{len(_RIG_BONES)} bones")
    chip_w = int(draw.textlength(chip, font=font)) + 24
    draw.rounded_rectangle([16, 16, 16 + chip_w, 52],
                           radius=8, fill=(20, 22, 28))
    draw.text((28, 22), chip, font=font, fill=gold)
    spin = f"turntable {plan['turntable_dps']:.0f}°/s"
    spin_w = int(draw.textlength(spin, font=small)) + 24
    draw.rounded_rectangle(
        [width - 16 - spin_w, 16, width - 16, 52],
        radius=8, fill=(20, 22, 28))
    draw.text((width - 16 - spin_w + 12, 24), spin,
              font=small, fill=cream)
    wave_deg = angles["forearm_R"]
    draw.text((28, height - 84),
              f"wave {wave_deg:.0f}°" if plan["action"] == "wave"
              else f"t={t:.2f}s", font=small, fill=cream)
    bar_y = height - 48
    draw.rectangle([48, bar_y, width - 48, bar_y + 8],
                   fill=(56, 62, 74))
    prog = max(0.0, min(1.0, t / plan["duration"]))
    draw.rectangle([48, bar_y, 48 + (width - 96) * prog,
                    bar_y + 8], fill=gold)
    stamp = f"{t:.2f}s / {plan['duration']:.2f}s"
    draw.text((width - 48 - int(draw.textlength(stamp,
                                                font=small)),
               bar_y - 26), stamp, font=small, fill=cream)
    return np.asarray(img)


def turntable_frame_hash(plan, t, w=None, h=None):
    """SHA-256 of one turntable frame's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_turntable_frame(plan, t, w, h).tobytes()
    ).hexdigest()


def render_turntable(plan, out_dir, filename="turntable.mp4",
                     overwrite=False):
    """Render the calibrated rig on its turntable.

    Every frame's angles + joints are sampled first and
    certified by :func:`verify_rig_deformation` -- a rig
    that stretches, sinks a foot below the floor, breaks
    a joint limit, misses the frame grid or fails to close
    its loop is refused by name before any frame is
    encoded. The render is refused unless the plan is
    ``ok`` and a fresh recomputation from its inputs
    reproduces its fingerprint. Before encoding, the
    mid-time frame hash is computed twice and compared,
    proving the render path is deterministic. Frames
    stream to a local ffmpeg (libx264, yuv420p, 4 Mbps,
    faststart, no audio). Returns a JSON-serialisable
    report carrying the verification report. Refuses to
    overwrite an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["rig calibration plan must be a dict"]
        raise ValueError("rig calibration plan not ok: "
                         + "; ".join(errors))
    expect = rig_calibration_plan(
        bones={name: {"length_m": spec["length_m"],
                      "limit_deg": spec["limit_deg"]}
               for name, spec in plan["bones"].items()},
        action=plan["action"], fps=plan["fps"],
        duration=plan["duration"],
        turntable_dps=plan["turntable_dps"],
        width=plan["width"], height=plan["height"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "rig calibration plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_turntable_frame(plan, t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_turntable_frame must return a uint8 "
                f"array of shape (height, width, 3), got "
                f"shape {arr.shape} dtype {arr.dtype}")
        return arr

    # Certify the whole clip numerically before encoding. The
    # closing sample at t=duration is the loop endpoint (the
    # first frame of the next loop); without it a looping action
    # would be judged on a last frame one step short of closing.
    samples = []
    for frame in range(total_frames):
        t = frame / fps
        angles = rig_action_angles(plan, t)
        joints = rig_forward_kinematics(plan, angles)
        samples.append({
            "time": t, "angles": angles,
            "joints": {name: list(joint["end"])
                       for name, joint in joints.items()
                       if name != "hips"}})
    closing_angles = rig_action_angles(plan, duration)
    closing_joints = rig_forward_kinematics(plan, closing_angles)
    samples.append({
        "time": duration, "angles": closing_angles,
        "joints": {name: list(joint["end"])
                   for name, joint in closing_joints.items()
                   if name != "hips"}})
    verification = verify_rig_deformation(plan, samples)
    if not verification["ok"]:
        raise ValueError(
            "rig verification failed: "
            + "; ".join(verification["violations"][:3]))

    mid = duration / 2
    # The hash helper is the determinism proof, as in every
    # other renderer in this module: the same frame drawn
    # twice must hash the same, so a drifting draw is caught
    # here instead of in the encoded bytes.
    deterministic = (turntable_frame_hash(plan, mid)
                     == turntable_frame_hash(plan, mid))
    # One encoder thread: libx264's threaded lookahead /
    # rate-control decisions vary with thread scheduling on a
    # shared-CPU machine, so a multi-threaded encode of the
    # same frames can land on different bytes run to run.
    # The Pen promises same input = same bytes, so every
    # render in this module encodes single-threaded.
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an",
           "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", "4000k", "-maxrate", "8000k",
           "-bufsize", "8000k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "action": plan["action"],
            "turntable_dps": plan["turntable_dps"],
            "verification": verification,
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Reading reel (mafateeh-al-tharwa2 model, no licence declared --
# studied 2026-12-07, model only, no code copied): the owner's
# narrated-book reader ("مفاتيح الثروة") ships one word-timings JSON
# per chapter (``{"chapter", "duration", "wordCount", "words":
# [[start, end], ...]}``) and a reader studio with layered ambience
# backdrops (desert-night / forest-mist / ocean-dawn). The Pen takes
# the same shape -- chapter title + lines of words + [start, end] word
# timings + one of three ambience palettes -- and renders a 9:16
# reading reel: a title card, then the page with the sounding word
# highlighted gold while read words dim, pages turning on the timings.
# The palettes are Pen-original gradients; only the ambience names and
# the timings-file shape come from the studied repo. No book text is
# reproduced here: demo lines are the Pen's own short sentences.
# ---------------------------------------------------------------------------

_READING_AMBIENCES = {
    "desert-night": {
        "stops": [(13, 17, 38), (52, 40, 70), (128, 96, 58)],
        "glow": (255, 176, 92),
        "stars": True,
    },
    "forest-mist": {
        "stops": [(14, 30, 26), (36, 62, 50), (112, 130, 102)],
        "glow": (190, 220, 170),
        "stars": False,
    },
    "ocean-dawn": {
        "stops": [(14, 28, 46), (48, 88, 116), (226, 164, 104)],
        "glow": (255, 200, 140),
        "stars": True,
    },
}
_READING_FONT_REGULAR = \
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"
_READING_FONT_BOLD = \
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
_READING_FONT_FALLBACK = \
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_READING_FONT_FALLBACK_BOLD = \
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_READING_LINES_PER_PAGE = 4
_READING_MAX_WORDS_PER_LINE = 8
_READING_MAX_LINES = 12
_READING_TITLE_CARD_S = 1.2
_READING_TITLE_FADE_S = 0.6
_READING_PAGE_FADE_S = 0.35
_READING_CMAPS = {}


def _reading_font(size, bold=False):
    """Load the Arabic reading font; fall back to DejaVu."""
    from PIL import ImageFont

    path = _READING_FONT_BOLD if bold else _READING_FONT_REGULAR
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        fallback = _READING_FONT_FALLBACK_BOLD if bold \
            else _READING_FONT_FALLBACK
        try:
            return ImageFont.truetype(fallback, size)
        except (OSError, IOError):
            return ImageFont.load_default()


def _reading_font_for(text, size, bold=False):
    """Naskh for an Arabic line, DejaVu for a Latin one.

    The reading font has no Latin letters, so a Latin line drawn
    with it would come out as tofu boxes -- each line uses the
    font that actually holds its script.
    """
    if _reading_is_arabic(text):
        return _reading_font(size, bold=bold)
    from PIL import ImageFont

    path = _READING_FONT_FALLBACK_BOLD if bold \
        else _READING_FONT_FALLBACK
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def _reading_font_path(bold=False):
    """Path of the font :func:`_reading_font` would load."""
    import os

    path = _READING_FONT_BOLD if bold else _READING_FONT_REGULAR
    if os.path.exists(path):
        return path
    return _READING_FONT_FALLBACK_BOLD if bold \
        else _READING_FONT_FALLBACK


def _reading_font_path_for(text, bold=False):
    """Path of the font :func:`_reading_font_for` would load."""
    import os

    if _reading_is_arabic(text):
        return _reading_font_path(bold=bold)
    path = _READING_FONT_FALLBACK_BOLD if bold \
        else _READING_FONT_FALLBACK
    if os.path.exists(path):
        return path
    return _reading_font_path(bold=bold)


def _reading_cmap(path):
    """Best cmap of ``path`` via fontTools, or None if unavailable.

    None means the glyph check is skipped (recorded in the plan) --
    a missing glyph is never silently passed as present.
    """
    if path not in _READING_CMAPS:
        try:
            from fontTools.ttLib import TTFont

            _READING_CMAPS[path] = TTFont(path).getBestCmap()
        except Exception:
            _READING_CMAPS[path] = False
    return _READING_CMAPS[path] or None


def _reading_is_arabic(text):
    """True when ``text`` holds any Arabic-script character."""
    return any(0x0600 <= ord(ch) <= 0x06FF
               or 0x0750 <= ord(ch) <= 0x077F
               or 0x08A0 <= ord(ch) <= 0x08FF
               or 0xFB50 <= ord(ch) <= 0xFDFF
               or 0xFE70 <= ord(ch) <= 0xFEFF
               for ch in text)


def _reading_line_layout(draw, words, font, cx):
    """``(slots, rtl, total)`` for one line, centred on ``cx``.

    Each slot is ``(word, x_left, width)``; RTL lines flow right to
    left, LTR lines left to right. Words are laid out one by one so
    the sounding word can be coloured on its own -- spaces break
    Arabic shaping, so per-word drawing keeps every word joined
    correctly.
    """
    rtl = _reading_is_arabic(" ".join(words))
    direction = "rtl" if rtl else "ltr"
    language = "ar" if rtl else None
    widths = [draw.textlength(word, font=font, direction=direction,
                              language=language) for word in words]
    space_w = draw.textlength(" ", font=font)
    total = sum(widths) + space_w * (len(words) - 1)
    slots = []
    if rtl:
        cursor = cx + total / 2.0
        for word, w in zip(words, widths):
            slots.append((word, cursor - w, w))
            cursor -= w + space_w
    else:
        cursor = cx - total / 2.0
        for word, w in zip(words, widths):
            slots.append((word, cursor, w))
            cursor += w + space_w
    return slots, rtl, total


def _reading_position(plan, t):
    """``(active word index or None, last fully-read word index)``."""
    active = None
    last_read = -1
    for i, word in enumerate(plan["words"]):
        if word["start"] <= t < word["end"]:
            active = i
        if word["end"] <= t:
            last_read = i
    return active, last_read


def _reading_apply_alpha(layer, alpha):
    """Scale a transparent layer's alpha channel by ``alpha``."""
    if alpha >= 1.0:
        return
    if alpha <= 0.0:
        layer.putalpha(0)
        return
    band = layer.split()[3]
    layer.putalpha(band.point(lambda a: int(a * alpha)))


def reading_reel_plan(chapter, title, lines, timings, duration,
                      ambience="desert-night", fps=24, width=540,
                      height=960):
    """Plan a narrated-chapter reading reel.

    ``chapter`` is 1..99, ``title`` the chapter title (at most 80
    characters). ``lines`` is a list of 1..12 lines, each a list of
    1..8 words. ``timings`` is one ``[start, end]`` pair per word in
    reading order -- the shape of the studied reader's chapter
    timings files -- with 0 <= start < end, no overlap between
    consecutive words, and the last word ending at least 0.5 s
    before ``duration`` (2.0..600.0 s). ``ambience`` is
    ``desert-night``, ``forest-mist`` or ``ocean-dawn``. The words
    are grouped into pages of four lines; every page records its
    first/last word and its start/end times. A line wider than the
    safe width at the real font size, or a character missing from
    the reading font's cmap, is refused with the line or character
    named. Returns ``{"ok": True, "fingerprint": ...}`` with the
    resolved spec, or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    from PIL import Image, ImageDraw

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(chapter, int) or isinstance(chapter, bool) \
            or not 1 <= chapter <= 99:
        errors.append("chapter must be an integer 1..99")
        return plan
    if not isinstance(title, str) or not title.strip() \
            or len(title.strip()) > 80:
        errors.append("title must be a non-empty string of at most "
                      "80 characters")
        return plan
    title = title.strip()
    if not isinstance(lines, list) or not lines \
            or len(lines) > _READING_MAX_LINES:
        errors.append("lines must be a list of 1..12 lines")
        return plan
    clean_lines = []
    for li, line in enumerate(lines):
        if not isinstance(line, list) or not line \
                or len(line) > _READING_MAX_WORDS_PER_LINE:
            errors.append(
                f"line {li} must be a list of 1..8 words")
            return plan
        clean_line = []
        for word in line:
            if not isinstance(word, str) or not word.strip() \
                    or len(word.strip()) > 40:
                errors.append(
                    f"line {li} has a word that is not a non-empty "
                    "string of at most 40 characters")
                return plan
            clean_line.append(word.strip())
        clean_lines.append(clean_line)
    word_count = sum(len(line) for line in clean_lines)
    if word_count > 400:
        errors.append("at most 400 words per reel")
        return plan
    if not isinstance(timings, list) or len(timings) != word_count:
        errors.append(
            "timings must list one [start, end] pair per word "
            f"({word_count} words, got "
            f"{len(timings) if isinstance(timings, list) else '?'})")
        return plan
    clean_timings = []
    prev_end = 0.0
    for i, pair in enumerate(timings):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 \
                or not _scene_json_number(pair[0]) \
                or not _scene_json_number(pair[1]):
            errors.append(
                f"timings[{i}] must be a [start, end] number pair")
            return plan
        start, end = float(pair[0]), float(pair[1])
        if not 0.0 <= start < end:
            errors.append(
                f"timings[{i}] must satisfy 0 <= start < end")
            return plan
        if start < prev_end:
            errors.append(
                f"timings[{i}] starts at {start} before word "
                f"{i - 1} ends at {prev_end}; word timings must "
                "not overlap")
            return plan
        clean_timings.append([start, end])
        prev_end = end
    if not _scene_json_number(duration) \
            or not 2.0 <= float(duration) <= 600.0:
        errors.append("duration must be 2.0..600.0 s")
        return plan
    duration = float(duration)
    if duration < clean_timings[-1][1] + 0.5:
        errors.append(
            f"duration {duration} leaves less than 0.5 s after "
            f"the last word ends at {clean_timings[-1][1]}")
        return plan
    if ambience not in _READING_AMBIENCES:
        errors.append(
            "ambience must be one of "
            + ", ".join(sorted(_READING_AMBIENCES)))
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 12 <= fps <= 60:
        errors.append("fps must be an integer 12..60")
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 270 <= width <= 1080:
        errors.append("width must be an integer 270..1080")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 480 <= height <= 1920:
        errors.append("height must be an integer 480..1920")
        return plan
    # Sizes follow the frame width so a 1080p reel is the same
    # layout, larger -- never hard-coded pixels.
    line_px = max(20, round(width * 0.055))
    title_px = max(26, round(width * 0.06))
    card_px = title_px + 12
    chip_px = max(18, round(width * 0.04))
    counter_px = max(16, round(width * 0.033))
    margin = max(18, round(width * 0.067))
    # Typography preflight with the real fonts: a line wider than
    # the safe width, or a character missing from the font cmap,
    # is refused here -- not found in the finished MP4.
    scratch = Image.new("RGB", (width, height), (0, 0, 0))
    scratch_draw = ImageDraw.Draw(scratch)
    title_font = _reading_font_for(title, title_px, bold=True)
    card_font = _reading_font_for(title, card_px, bold=True)
    title_cmap = _reading_cmap(_reading_font_path_for(title, True))
    glyph_check = "ok"
    if title_cmap is None:
        glyph_check = "skipped (fontTools unavailable)"
    else:
        for ch in title:
            if ord(ch) not in title_cmap and ord(ch) != 0x20:
                errors.append(
                    f"character {ch!r} in title is missing from "
                    "the reading font cmap")
                return plan
    for li, line in enumerate(clean_lines):
        line_cmap = _reading_cmap(
            _reading_font_path_for(" ".join(line), False))
        if line_cmap is None:
            glyph_check = "skipped (fontTools unavailable)"
        else:
            for word in line:
                for ch in word:
                    if ord(ch) not in line_cmap \
                            and ord(ch) != 0x20:
                        errors.append(
                            f"character {ch!r} in line {li} is "
                            "missing from the reading font cmap")
                        return plan
    safe_width = width - 2 * margin
    title_rtl = _reading_is_arabic(title)
    title_dir = "rtl" if title_rtl else "ltr"
    title_lang = "ar" if title_rtl else None
    if scratch_draw.textlength(title, font=title_font,
                               direction=title_dir,
                               language=title_lang) > safe_width \
            or scratch_draw.textlength(title, font=card_font,
                                       direction=title_dir,
                                       language=title_lang) \
            > safe_width:
        errors.append("title is wider than the safe width")
        return plan
    for li, line in enumerate(clean_lines):
        line_font = _reading_font_for(" ".join(line), line_px)
        _slots, _rtl, total = _reading_line_layout(
            scratch_draw, line, line_font, width / 2.0)
        if total > safe_width:
            errors.append(
                f"line {li} is wider than the safe width at "
                f"{line_px} px")
            return plan
    words = []
    line_first_word = []
    n = 0
    for li, line in enumerate(clean_lines):
        line_first_word.append(n)
        for wi, word in enumerate(line):
            words.append({"line": li, "word": wi, "text": word,
                          "start": clean_timings[n][0],
                          "end": clean_timings[n][1]})
            n += 1
    pages = []
    for start_line in range(0, len(clean_lines),
                            _READING_LINES_PER_PAGE):
        page_lines = list(range(
            start_line,
            min(start_line + _READING_LINES_PER_PAGE,
                len(clean_lines))))
        first_idx = next(
            i for i, w in enumerate(words)
            if w["line"] == page_lines[0])
        last_idx = max(
            i for i, w in enumerate(words)
            if w["line"] == page_lines[-1])
        pages.append({"lines": page_lines,
                      "first_word": first_idx,
                      "last_word": last_idx,
                      "start": words[first_idx]["start"],
                      "end": words[last_idx]["end"]})
    normalized = {"chapter": chapter, "title": title,
                  "lines": clean_lines, "timings": clean_timings,
                  "duration": duration, "ambience": ambience,
                  "fps": fps, "width": width, "height": height,
                  "lines_per_page": _READING_LINES_PER_PAGE}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "glyph_check": glyph_check})
    plan.update(normalized)
    plan.update({"words": words, "pages": pages,
                 "line_first_word": line_first_word,
                 "line_px": line_px, "title_px": title_px,
                 "card_px": card_px, "chip_px": chip_px,
                 "counter_px": counter_px, "margin": margin})
    return plan


def audiobook_timings_plan(text, duration, chapter=1):
    """Estimate word timings from raw text and a narration duration.

    ``text`` is the chapter text (1..400 words); ``duration`` is
    the narration length in seconds (2.0..600.0). The estimate
    follows the shape of the owner's mafateeh-al-tharwa
    ``generate-audio-timings`` script (no licence declared --
    studied 2026-12-07, model only, no code copied): each word
    weighs ``0.75 + sqrt(letters) * 0.38`` -- longer words take
    longer -- plus 1.15 for a sentence-final word (``.`` ``!``
    ``؟``) and 0.55 for a clause-final word (``،`` ``؛`` ``:``);
    the words share the usable time in proportion to their
    weights, and each word is spoken for 76% of its slot (at
    least 0.05 s), the rest being the pause before the next
    word. One deliberate difference from the studied script: it
    trims only 0.3 s off the duration, so its last word can end
    exactly at the duration -- the Pen reserves a 0.12 s lead
    and a 0.60 s tail, so generated timings always satisfy the
    reading-reel contract (last word at least 0.5 s before the
    reel ends, no overlap). Returns ``{"ok": True,
    "fingerprint": ...}`` with ``words``, ``timings`` (one
    ``[start, end]`` pair per word, rounded to milliseconds),
    ``wordCount`` and ``method`` -- the same shape as the
    reader's chapter timings files -- or ``{"ok": False,
    "errors": [...]}``.
    """
    import hashlib
    import json
    import math
    import re

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(chapter, int) or isinstance(chapter, bool) \
            or not 1 <= chapter <= 99:
        errors.append("chapter must be an integer 1..99")
        return plan
    if not isinstance(text, str) or not text.strip():
        errors.append("text must be a non-empty string")
        return plan
    tokens = []
    for match in re.finditer(r"\S+", text):
        token = match.group(0)
        letters = sum(1 for ch in token if ch.isalnum())
        if letters:
            tokens.append(token)
    if not tokens:
        errors.append("text must contain at least one word")
        return plan
    if len(tokens) > 400:
        errors.append(
            f"text has {len(tokens)} words; at most 400 words "
            "per timings plan")
        return plan
    if not _scene_json_number(duration) \
            or not 2.0 <= float(duration) <= 600.0:
        errors.append("duration must be 2.0..600.0 s")
        return plan
    duration = float(duration)
    weights = []
    for token in tokens:
        letters = max(
            1, sum(1 for ch in token if ch.isalnum()))
        weight = 0.75 + math.sqrt(letters) * 0.38
        if token[-1] in ".!؟":
            weight += 1.15
        elif token[-1] in "،؛:":
            weight += 0.55
        weights.append(weight)
    # 0.12 s lead + 0.60 s tail: the last word always ends at
    # least 0.5 s before the duration (the reading-reel rule).
    lead_s = 0.12
    tail_s = 0.60
    usable = duration - lead_s - tail_s
    min_slot = 0.05 / 0.76
    if usable < len(tokens) * min_slot:
        errors.append(
            f"duration {duration} is too short for "
            f"{len(tokens)} words; at least "
            f"{round(lead_s + tail_s + len(tokens) * min_slot, 2)}"
            " s is needed")
        return plan
    total_weight = sum(weights) or 1.0
    timings = []
    cursor = lead_s
    for weight in weights:
        slot = usable * weight / total_weight
        start = cursor
        end = start + max(0.05, slot * 0.76)
        timings.append([round(start, 3), round(end, 3)])
        cursor += slot
    normalized = {"chapter": chapter, "words": tokens,
                  "timings": timings, "duration": duration,
                  "method": "estimated-from-text"}
    fingerprint = hashlib.sha256(json.dumps(
        normalized, sort_keys=True, ensure_ascii=False).encode(
            "utf-8")).hexdigest()
    plan.update({"ok": True, "fingerprint": fingerprint,
                 "lead_s": lead_s, "tail_s": tail_s})
    plan.update(normalized)
    plan["wordCount"] = len(tokens)
    return plan


def check_audiobook_timings(doc):
    """Validate a timings document in the reader's JSON shape.

    ``doc`` is a dict like the reader's chapter timings files:
    ``{"version": 1, "chapter": 1, "duration": 377.77,
    "wordCount": 634, "words": [[start, end], ...]}``. Checks
    the version, chapter, duration, the word count against the
    list, every pair (``0 <= start < end <= duration``), no
    overlap between consecutive words, and the reader contract
    the Pen's reading reel enforces -- the last word must end
    at least 0.5 s before the duration. Returns ``{"ok": ...,
    "errors": [...], "wordCount": n, "duration": d,
    "tail_s": ...}``; every refusal names the broken word or
    field. Honest note: the owner's shipped v1 file
    ``chapter-01.json`` fails this check -- its last word ends
    exactly at the duration (tail 0.0 s) and at least one pair
    overlaps -- so a shipped file is reported as failing, not
    waved through.
    """
    errors = []
    report = {"ok": False, "errors": errors, "wordCount": 0,
              "duration": None, "tail_s": None, "max_gap_s": None}
    if not isinstance(doc, dict):
        errors.append("timings document must be a dict")
        return report
    version = doc.get("version")
    if not isinstance(version, int) or isinstance(version, bool) \
            or version < 1:
        errors.append("version must be an integer >= 1")
        return report
    chapter = doc.get("chapter")
    if not isinstance(chapter, int) or isinstance(chapter, bool) \
            or not 1 <= chapter <= 99:
        errors.append("chapter must be an integer 1..99")
        return report
    duration = doc.get("duration")
    if not _scene_json_number(duration) or float(duration) <= 0:
        errors.append("duration must be a positive number")
        return report
    duration = float(duration)
    words = doc.get("words")
    if not isinstance(words, list) or not words:
        errors.append("words must be a non-empty list of "
                      "[start, end] pairs")
        return report
    word_count = doc.get("wordCount")
    if not isinstance(word_count, int) \
            or isinstance(word_count, bool):
        errors.append("wordCount must be an integer")
        return report
    if word_count != len(words):
        errors.append(
            f"wordCount {word_count} does not match "
            f"{len(words)} timings")
        return report
    prev_end = 0.0
    max_gap = 0.0
    for i, pair in enumerate(words):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 \
                or not _scene_json_number(pair[0]) \
                or not _scene_json_number(pair[1]):
            errors.append(
                f"words[{i}] must be a [start, end] number pair")
            return report
        start, end = float(pair[0]), float(pair[1])
        if not 0.0 <= start < end:
            errors.append(
                f"words[{i}] must satisfy 0 <= start < end")
            return report
        if end > duration:
            errors.append(
                f"words[{i}] ends at {end}, past the duration "
                f"{duration}")
            return report
        if start < prev_end:
            errors.append(
                f"words[{i}] starts at {start} before word "
                f"{i - 1} ends at {prev_end}; word timings must "
                "not overlap")
            return report
        max_gap = max(max_gap, start - prev_end)
        prev_end = end
    tail = duration - prev_end
    if tail < 0.5:
        errors.append(
            f"the last word ends at {prev_end}, leaving only "
            f"{round(tail, 3)} s before the duration {duration}; "
            "at least 0.5 s of tail is required")
        return report
    report.update({"ok": True, "wordCount": len(words),
                   "duration": duration, "tail_s": round(tail, 3),
                   "max_gap_s": round(max_gap, 3)})
    return report


def reading_reel_plan_from_text(chapter, title, text, duration,
                                ambience="desert-night", fps=24,
                                width=540, height=960,
                                words_per_line=4):
    """Build a reading-reel plan straight from raw chapter text.

    The timings are estimated by ``audiobook_timings_plan``
    (text + duration -> word timings), the words are laid out
    into lines of ``words_per_line`` (1..8), and the result is
    a normal ``reading_reel_plan`` -- so ``render_reading_reel``
    renders it unchanged. A text longer than 12 lines of
    ``words_per_line`` words is refused with the count named;
    a failing timings or reading plan is returned unchanged.
    The plan carries ``timings_fingerprint`` so the estimate
    behind it can be checked.
    """
    if not isinstance(words_per_line, int) \
            or isinstance(words_per_line, bool) \
            or not 1 <= words_per_line <= 8:
        return {"ok": False,
                "errors": ["words_per_line must be an integer "
                           "1..8"],
                "local_only": True, "paid_routes": False,
                "network_routes": False}
    timings_plan = audiobook_timings_plan(text, duration, chapter)
    if not timings_plan["ok"]:
        return timings_plan
    words = timings_plan["words"]
    timings = timings_plan["timings"]
    max_words = 12 * words_per_line
    if len(words) > max_words:
        return {"ok": False,
                "errors": [f"text has {len(words)} words; at "
                           f"most {max_words} fit in 12 lines of "
                           f"{words_per_line}"],
                "local_only": True, "paid_routes": False,
                "network_routes": False}
    lines = [words[i:i + words_per_line]
             for i in range(0, len(words), words_per_line)]
    plan = reading_reel_plan(
        chapter, title, lines, timings, duration,
        ambience=ambience, fps=fps, width=width, height=height)
    if not plan["ok"]:
        return plan
    plan["timings_fingerprint"] = timings_plan["fingerprint"]
    plan["timings_method"] = timings_plan["method"]
    return plan


def _reading_backdrop(plan, t):
    """Ambience backdrop: 3-stop gradient + stars + drifting glow.

    A pure function of ``(plan, t)``: the stars are seeded from the
    plan fingerprint (same every frame) and the glow drifts on a
    slow sine of the reel duration, so the same ``t`` always draws
    the same backdrop.
    """
    import math
    import random

    import numpy as np
    from PIL import Image, ImageDraw

    width, height = plan["width"], plan["height"]
    stops = _READING_AMBIENCES[plan["ambience"]]["stops"]
    top = np.array(stops[0], dtype=float)
    mid = np.array(stops[1], dtype=float)
    bottom = np.array(stops[2], dtype=float)
    rows = np.arange(height, dtype=float) / max(height - 1, 1)
    first = np.clip(rows / 0.45, 0.0, 1.0)
    second = np.clip((rows - 0.45) / 0.55, 0.0, 1.0)
    grad = top[None, :] * (1.0 - first)[:, None] \
        + mid[None, :] * first[:, None]
    grad = grad * (1.0 - second)[:, None] \
        + bottom[None, :] * second[:, None]
    img = Image.fromarray(
        np.repeat(grad[:, None, :].astype(np.uint8), width,
                  axis=1), "RGB").convert("RGBA")
    if _READING_AMBIENCES[plan["ambience"]]["stars"]:
        seed = int(plan["fingerprint"][:8], 16)
        rng = random.Random(seed)
        stars = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(stars)
        for _ in range(48):
            x = rng.randrange(width)
            y = rng.randrange(int(height * 0.62))
            a = rng.randrange(40, 120)
            r = 1 if rng.random() < 0.7 else 2
            draw.ellipse([x, y, x + r, y + r],
                         fill=(255, 244, 214, a))
        img.alpha_composite(stars)
    glow_rgb = _READING_AMBIENCES[plan["ambience"]]["glow"]
    glow_r = int(width * 0.42)
    yy, xx = np.mgrid[0:2 * glow_r, 0:2 * glow_r]
    dist = np.sqrt((xx - glow_r) ** 2 + (yy - glow_r) ** 2) / glow_r
    fall = np.clip(1.0 - dist, 0.0, 1.0) ** 2 * 30.0
    glow_arr = np.zeros((2 * glow_r, 2 * glow_r, 4), dtype=np.uint8)
    glow_arr[..., 0] = glow_rgb[0]
    glow_arr[..., 1] = glow_rgb[1]
    glow_arr[..., 2] = glow_rgb[2]
    glow_arr[..., 3] = fall.astype(np.uint8)
    glow = Image.fromarray(glow_arr, "RGBA")
    gx = int(width / 2.0 + width * 0.10
             * math.sin(2 * math.pi * t / plan["duration"])
             - glow_r)
    gy = int(height * 0.28 + height * 0.04
             * math.sin(math.pi * t / plan["duration"] + 1.0)
             - glow_r)
    glow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow_layer.paste(glow, (gx, gy))
    img.alpha_composite(glow_layer)
    return img


def _reading_page_layer(plan, page_index, active_word, last_read):
    """Transparent layer: the card + one page's lines.

    Words are coloured by state: the sounding word gold with a gold
    underline, read words dim, upcoming words cream. Each line uses
    the font that holds its script (Naskh for Arabic, DejaVu for
    Latin), resolved the same way the plan measured it.
    """
    from PIL import Image, ImageDraw

    width, height = plan["width"], plan["height"]
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    margin = plan["margin"]
    band_top = int(height * 0.24)
    band_bottom = int(height * 0.78)
    draw.rounded_rectangle(
        [margin - 14, band_top - 10, width - margin + 14,
         band_bottom + 10], radius=18, fill=(0, 0, 0, 70))
    page = plan["pages"][page_index]
    line_px = plan["line_px"]
    line_h = int(round(line_px * 1.8))
    lines = page["lines"]
    block_h = len(lines) * line_h
    top = band_top + (band_bottom - band_top - block_h) // 2
    for row, li in enumerate(lines):
        y = top + row * line_h
        line_words = plan["lines"][li]
        line_font = _reading_font_for(" ".join(line_words), line_px)
        slots, rtl, _total = _reading_line_layout(
            draw, line_words, line_font, width / 2.0)
        direction = "rtl" if rtl else "ltr"
        language = "ar" if rtl else None
        for j, (word, x, w) in enumerate(slots):
            gi = plan["line_first_word"][li] + j
            if gi == active_word:
                fill = (255, 198, 66, 255)
            elif gi <= last_read:
                fill = (158, 152, 138, 255)
            else:
                fill = (242, 235, 218, 255)
            draw.text((x, y), word, font=line_font, fill=fill,
                      direction=direction, language=language)
            if gi == active_word:
                draw.rectangle(
                    [x, y + line_px + 6, x + w, y + line_px + 9],
                    fill=(255, 198, 66, 255))
    return layer


def _reading_chrome_layer(plan, t, active_word, last_read,
                          page_index):
    """Transparent layer: chapter chip + title + rule + progress."""
    from PIL import Image, ImageDraw

    width, height = plan["width"], plan["height"]
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    margin = plan["margin"]
    chip_font = _reading_font(plan["chip_px"], bold=True)
    title_font = _reading_font_for(plan["title"], plan["title_px"],
                                   bold=True)
    # HUD counters are Latin ("1/14", "page 1/2") -- the Arabic
    # reading font has no Latin letters, so they use DejaVu.
    counter_font = _thread_font(plan["counter_px"])
    chip = f"الفصل {plan['chapter']}"
    chip_w = draw.textlength(chip, font=chip_font,
                             direction="rtl", language="ar")
    draw.text((width - margin - chip_w, int(height * 0.045)),
              chip, font=chip_font, fill=(255, 198, 66, 255),
              direction="rtl", language="ar")
    title_rtl = _reading_is_arabic(plan["title"])
    draw.text((width / 2.0, int(height * 0.095)), plan["title"],
              font=title_font, fill=(242, 235, 218, 255),
              anchor="ma",
              direction="rtl" if title_rtl else "ltr",
              language="ar" if title_rtl else None)
    draw.line([(margin, int(height * 0.155)),
               (width - margin, int(height * 0.155))],
              fill=(255, 198, 66, 110), width=2)
    bar_y = height - 52
    draw.rectangle([margin, bar_y, width - margin, bar_y + 4],
                   fill=(255, 255, 255, 40))
    frac = max(0.0, min(1.0, t / plan["duration"]))
    fill_w = (width - 2 * margin) * frac
    if fill_w > 0:
        draw.rectangle([margin, bar_y, margin + fill_w, bar_y + 4],
                       fill=(255, 198, 66, 255))
    current = 0
    if active_word is not None:
        current = active_word + 1
    elif last_read >= 0:
        current = last_read + 1
    counter = f"{current}/{len(plan['words'])}"
    draw.text((margin, height - 44), counter, font=counter_font,
              fill=(190, 184, 168, 255))
    page_chip = f"page {page_index + 1}/{len(plan['pages'])}"
    pw = draw.textlength(page_chip, font=counter_font)
    draw.text((width - margin - pw, height - 44), page_chip,
              font=counter_font, fill=(190, 184, 168, 255))
    return layer


def _reading_title_layer(plan):
    """Transparent layer: the big chapter title card."""
    from PIL import Image, ImageDraw

    width, height = plan["width"], plan["height"]
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    chip_font = _reading_font(plan["chip_px"], bold=True)
    card_font = _reading_font_for(plan["title"], plan["card_px"],
                                  bold=True)
    chip = f"الفصل {plan['chapter']}"
    chip_w = draw.textlength(chip, font=chip_font,
                             direction="rtl", language="ar")
    draw.text(((width - chip_w) / 2.0, int(height * 0.40)),
              chip, font=chip_font, fill=(255, 198, 66, 255),
              direction="rtl", language="ar")
    title_rtl = _reading_is_arabic(plan["title"])
    draw.text((width / 2.0, int(height * 0.46)), plan["title"],
              font=card_font, fill=(242, 235, 218, 255),
              anchor="ma",
              direction="rtl" if title_rtl else "ltr",
              language="ar" if title_rtl else None)
    draw.line([(width / 2.0 - 60, int(height * 0.56)),
               (width / 2.0 + 60, int(height * 0.56))],
              fill=(255, 198, 66, 200), width=3)
    return layer


def draw_reading_frame(plan, t):
    """One reading-reel frame: backdrop + page + chrome + title.

    The title card holds for 1.2 s and fades out over 0.6 s while
    the reading page fades in; a page turn dips out and in over
    0.35 s from its first word -- the old page fades out first,
    then the new page fades in, so the two pages never overlap
    in the same card. A pure function of ``(plan, t)`` -- the
    same ``t`` always draws the same frame.
    """
    from PIL import Image

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        raise ValueError("reading reel plan must be an ok plan")
    if not _scene_json_number(t) or not 0.0 <= float(t) \
            <= plan["duration"]:
        raise ValueError("t must be within the reel duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    frame = _reading_backdrop(plan, t)
    active, last_read = _reading_position(plan, t)
    if active is not None:
        page_index = next(
            pi for pi, page in enumerate(plan["pages"])
            if page["first_word"] <= active <= page["last_word"])
    elif last_read >= 0:
        page_index = next(
            pi for pi, page in enumerate(plan["pages"])
            if page["first_word"] <= last_read <= page["last_word"])
    else:
        page_index = 0
    if t < _READING_TITLE_CARD_S:
        title_alpha = 1.0
        page_alpha = 0.0
    elif t < _READING_TITLE_CARD_S + _READING_TITLE_FADE_S:
        p = (t - _READING_TITLE_CARD_S) / _READING_TITLE_FADE_S
        title_alpha = 1.0 - p
        page_alpha = p
    else:
        title_alpha = 0.0
        page_alpha = 1.0
    chrome = _reading_chrome_layer(plan, t, active, last_read,
                                   page_index)
    _reading_apply_alpha(chrome, page_alpha)
    frame.alpha_composite(chrome)
    page = plan["pages"][page_index]
    if page_index > 0 and page["start"] <= t < \
            page["start"] + _READING_PAGE_FADE_S:
        p = (t - page["start"]) / _READING_PAGE_FADE_S
        if p < 0.5:
            # First half: the old page fades out, the card empties.
            old_layer = _reading_page_layer(
                plan, page_index - 1, active, last_read)
            _reading_apply_alpha(
                old_layer, page_alpha * (1.0 - 2.0 * p))
            frame.alpha_composite(old_layer)
        else:
            # Second half: the new page fades in on the empty card.
            new_layer = _reading_page_layer(
                plan, page_index, active, last_read)
            _reading_apply_alpha(
                new_layer, page_alpha * (2.0 * p - 1.0))
            frame.alpha_composite(new_layer)
    else:
        layer = _reading_page_layer(
            plan, page_index, active, last_read)
        _reading_apply_alpha(layer, page_alpha)
        frame.alpha_composite(layer)
    if title_alpha > 0.0:
        title_layer = _reading_title_layer(plan)
        _reading_apply_alpha(title_layer, title_alpha)
        frame.alpha_composite(title_layer)
    return frame.convert("RGB")


def reading_frame_hash(plan, t):
    """SHA-256 of one reading-reel frame's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_reading_frame(plan, t).tobytes()).hexdigest()


def render_reading_reel(plan, out_dir, filename="reading_reel.mp4",
                        overwrite=False):
    """Render a reading reel to MP4.

    The render is refused unless the plan is ``ok`` and a fresh
    recomputation from its inputs reproduces its fingerprint.
    Before encoding, the mid-time frame hash is computed twice and
    compared, proving the render path is deterministic. Frames
    stream to a local ffmpeg (libx264, yuv420p, 4 Mbps, faststart,
    no audio). Returns a JSON-serialisable report. Refuses to
    overwrite an existing MP4 unless ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["reading reel plan must be a dict"]
        raise ValueError("reading reel plan not ok: "
                         + "; ".join(errors))
    expect = reading_reel_plan(
        chapter=plan["chapter"], title=plan["title"],
        lines=plan["lines"], timings=plan["timings"],
        duration=plan["duration"], ambience=plan["ambience"],
        fps=plan["fps"], width=plan["width"],
        height=plan["height"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "reading reel plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(f"{out_mp4} exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_reading_frame(plan, t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_reading_frame must return a uint8 "
                f"array of shape (height, width, 3), got "
                f"shape {arr.shape} dtype {arr.dtype}")
        return arr

    mid = duration / 2
    # The hash helper is the determinism proof, as in every other
    # renderer in this module: the same frame drawn twice must hash
    # the same, so a drifting draw is caught here instead of in the
    # encoded bytes.
    deterministic = (reading_frame_hash(plan, mid)
                     == reading_frame_hash(plan, mid))
    # One encoder thread: libx264's threaded lookahead /
    # rate-control decisions vary with thread scheduling on a
    # shared-CPU machine, so a multi-threaded encode of the
    # same frames can land on different bytes run to run.
    # The Pen promises same input = same bytes, so every
    # render in this module encodes single-threaded.
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(fps), "-i", "-", "-an",
           "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", "4000k", "-maxrate", "8000k",
           "-bufsize", "8000k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame in range(total_frames):
            proc.stdin.write(_draw(frame / fps).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(
                f"ffmpeg failed: {stderr.strip()[-500:]}")
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "chapter": plan["chapter"],
            "title": plan["title"],
            "ambience": plan["ambience"],
            "word_count": len(plan["words"]),
            "pages": len(plan["pages"]),
            "deterministic": bool(deterministic),
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


# ---------------------------------------------------------------------------
# Beat grid + rhythm sheet (alchaincyf/huashu-motion study, MIT --
# model only, studied 2026-12-07; the beat-grid shape also from
# the kuhnhomeuk-cell/procedural-film study, MIT). The rhythm sheet
# is written before any frame is drawn: the hook lands inside the
# first 3 seconds, the burst lands in the middle third with one
# beat of rest before it, and every shot cut lands on a beat.
# ---------------------------------------------------------------------------


def beat_grid_plan(bpm, duration_s, fps=24, beats_per_bar=4):
    """Plan the film-level beat grid: bpm -> beats -> frames.

    The single time authority for a film. ``beat_s`` is 60/bpm;
    every beat gets a time and a frame index, every bar start is
    named, and the total frame count is fixed here so a shot cut
    can be checked against the grid instead of against a clock
    that drifts. Returns ``{"ok": True, "fingerprint": ...}``
    or ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not _scene_json_number(bpm) or not 40.0 <= float(bpm) <= 240.0:
        errors.append("bpm must be a number 40..240")
        return plan
    if not _scene_json_number(duration_s) \
            or not 0.5 <= float(duration_s) <= 600.0:
        errors.append("duration_s must be a number 0.5..600.0")
        return plan
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 12 <= fps <= 60:
        errors.append("fps must be an integer 12..60")
        return plan
    if not isinstance(beats_per_bar, int) \
            or isinstance(beats_per_bar, bool) \
            or not 2 <= beats_per_bar <= 8:
        errors.append("beats_per_bar must be an integer 2..8")
        return plan
    bpm = float(bpm)
    duration_s = float(duration_s)
    beat_s = 60.0 / bpm
    beats = []
    t = 0.0
    while t < duration_s - 1e-9:
        beats.append({"beat": len(beats),
                      "t": round(t, 6),
                      "frame": int(round(t * fps)),
                      "bar_start": len(beats) % beats_per_bar == 0})
        t += beat_s
    total_frames = int(round(duration_s * fps))
    fingerprint = hashlib.sha256(json.dumps(
        {"bpm": bpm, "duration_s": duration_s, "fps": fps,
         "beats_per_bar": beats_per_bar},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "errors": [],
                 "fingerprint": fingerprint,
                 "bpm": bpm, "duration": duration_s,
                 "duration_s": duration_s, "fps": fps,
                 "beats_per_bar": beats_per_bar,
                 "beat_s": beat_s, "beats": beats,
                 "beat_count": len(beats),
                 "bar_starts": [b["t"] for b in beats
                                if b["bar_start"]],
                 "total_frames": total_frames})
    return plan


def carry_probe_plan(shots):
    """Check that something on screen carries across every cut.

    The unclejobs-ai/motion-video-skill model (MIT, studied
    2026-12-07): a cut is only clean if at least one named
    element carries over it -- the first line shrinking into
    the next scene's label, a progress bar, a HUD -- instead
    of a bare jump. Each shot may declare ``carry``: the list
    of element names that persist across the cut out of it.
    A cut whose two shots share no carry element is a bare
    jump and is refused with both shot names and the cut time
    named. A single shot has no cuts and always passes. A
    shot with no ``carry`` carries nothing. Returns
    ``{"ok": True, "errors": [], "cuts": [...]}`` or
    ``{"ok": False, "errors": [...], "jumps": [...]}``.
    """
    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False,
            "jumps": [], "cuts": []}
    if not isinstance(shots, list) or not shots:
        errors.append("shots must be a non-empty list")
        return plan
    clean = []
    for si, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append("shot " + str(si) + " must be a dict")
            return plan
        name = str(shot.get("name", "")).strip()
        if not name:
            errors.append("shot " + str(si) + " must have a name")
            return plan
        carry = shot.get("carry", [])
        if carry is None:
            carry = []
        if not isinstance(carry, list) or any(
                not isinstance(c, str) or not c.strip()
                or len(c.strip()) > 40 for c in carry):
            errors.append("shot " + repr(name) + " carry must be "
                          "a list of non-empty strings of at most "
                          "40 characters")
            return plan
        stripped = [c.strip() for c in carry]
        if len(set(stripped)) != len(stripped):
            errors.append("shot " + repr(name) + " carry has a "
                          "duplicate element")
            return plan
        start = shot.get("start")
        end = shot.get("end")
        if not _scene_json_number(start) \
                or not _scene_json_number(end):
            errors.append("shot " + repr(name) + " start/end must "
                          "be numbers")
            return plan
        clean.append({"name": name, "start": float(start),
                      "end": float(end), "carry": stripped})
    cuts = []
    jumps = []
    for si in range(1, len(clean)):
        prev = clean[si - 1]
        cur = clean[si]
        shared = [c for c in prev["carry"] if c in cur["carry"]]
        cut = {"cut_s": prev["end"], "from": prev["name"],
               "to": cur["name"], "shared": shared}
        cuts.append(cut)
        if not shared:
            jumps.append(cut)
            errors.append("bare jump at " + str(prev["end"])
                          + " s: " + repr(prev["name"]) + " -> "
                          + repr(cur["name"]) + " carries nothing "
                          "across the cut")
    plan["cuts"] = cuts
    plan["jumps"] = jumps
    if errors:
        return plan
    plan["ok"] = True
    return plan


def rhythm_sheet_plan(grid_plan, shots, hook_s, burst_s, fps=None,
                      width=540, height=960, carry_required=False):
    """Turn a beat grid into a huashu-motion rhythm sheet.

    The sheet is written before any frame is drawn: the hook must
    land on a beat inside the first 3 seconds, the burst must land
    on a beat inside the middle third of the film, the beat right
    before the burst is a rest beat (the loudest hit is preceded
    by one beat of pause), and the shots must tile the whole film
    with every cut on a beat. Each shot name must fit its own bar
    at the real font size. A shot may declare ``carry``: element
    names that persist across the cut out of it; with
    ``carry_required=True`` every cut must share at least one
    carry element or the sheet is refused as a bare jump
    (unclejobs-ai/motion-video-skill carry probe, MIT).
    Returns ``{"ok": True, "fingerprint": ...}`` or
    ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json

    from PIL import Image, ImageDraw

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(grid_plan, dict) or not grid_plan.get("ok") \
            or "fingerprint" not in grid_plan:
        errors.append("grid_plan must be an ok beat_grid_plan")
        return plan
    try:
        fresh_grid = beat_grid_plan(
            grid_plan["bpm"], grid_plan["duration_s"],
            fps=grid_plan["fps"],
            beats_per_bar=grid_plan["beats_per_bar"])
    except (ValueError, TypeError, KeyError) as exc:
        errors.append("grid_plan is not a valid beat grid: " + str(exc))
        return plan
    if not fresh_grid["ok"] \
            or fresh_grid["fingerprint"] != grid_plan["fingerprint"]:
        errors.append("grid_plan does not match a fresh beat grid")
        return plan
    duration = float(grid_plan["duration_s"])
    beat_s = float(grid_plan["beat_s"])
    beat_times = [b["t"] for b in grid_plan["beats"]]

    def _on_beat(value):
        return any(abs(value - bt) <= 1e-6 for bt in beat_times) \
            or abs(value - duration) <= 1e-9

    def _beat_index(value):
        for b in grid_plan["beats"]:
            if abs(value - b["t"]) <= 1e-6:
                return b["beat"]
        return None

    if fps is None:
        fps = grid_plan["fps"]
    if not isinstance(fps, int) or isinstance(fps, bool) \
            or not 12 <= fps <= 60:
        errors.append("fps must be an integer 12..60")
        return plan
    if fps != grid_plan["fps"]:
        errors.append("fps must match the beat grid fps "
                      + str(grid_plan["fps"]))
        return plan
    if not isinstance(width, int) or isinstance(width, bool) \
            or not 270 <= width <= 1080:
        errors.append("width must be an integer 270..1080")
        return plan
    if not isinstance(height, int) or isinstance(height, bool) \
            or not 480 <= height <= 1920:
        errors.append("height must be an integer 480..1920")
        return plan
    if not _scene_json_number(hook_s) \
            or not 0.0 < float(hook_s) <= 3.0:
        errors.append("hook_s must be a number 0..3.0, inside the "
                      "first 3 seconds")
        return plan
    hook_s = float(hook_s)
    if not _on_beat(hook_s):
        errors.append("hook_s " + str(hook_s)
                      + " is not on a beat of the grid")
        return plan
    third = duration / 3.0
    if not _scene_json_number(burst_s) \
            or not third <= float(burst_s) <= 2.0 * third:
        errors.append("burst_s must be a number inside the middle "
                      "third " + str(round(third, 3)) + ".."
                      + str(round(2.0 * third, 3)) + " s")
        return plan
    burst_s = float(burst_s)
    if not _on_beat(burst_s):
        errors.append("burst_s " + str(burst_s)
                      + " is not on a beat of the grid")
        return plan
    burst_beat = _beat_index(burst_s)
    if burst_beat is None or burst_beat < 1:
        errors.append("burst_s needs a beat before it for the rest")
        return plan
    rest_beat_s = round(burst_s - beat_s, 6)
    if not isinstance(shots, list) or not shots:
        errors.append("shots must be a non-empty list")
        return plan
    clean_shots = []
    for si, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append("shot " + str(si) + " must be a dict")
            return plan
        name = str(shot.get("name", "")).strip()
        if not name or len(name) > 40:
            errors.append("shot " + str(si) + " name must be a "
                          "non-empty string of at most 40 characters")
            return plan
        start = shot.get("start")
        end = shot.get("end")
        if not _scene_json_number(start) \
                or not _scene_json_number(end):
            errors.append("shot " + str(si) + " start/end must be "
                          "numbers")
            return plan
        start = float(start)
        end = float(end)
        if not 0.0 <= start < end <= duration:
            errors.append("shot " + str(si) + " must lie inside "
                          "0.." + str(duration) + " s")
            return plan
        if not _on_beat(start) or not _on_beat(end):
            off = start if not _on_beat(start) else end
            nearest = min(beat_times + [duration],
                          key=lambda bt: abs(bt - off))
            errors.append("shot " + str(si) + " cut at "
                          + str(off) + " s is off the beat grid by "
                          + str(round(abs(off - nearest), 3))
                          + " s (nearest beat "
                          + str(nearest) + " s)")
            return plan
        carry = shot.get("carry", [])
        if carry is None:
            carry = []
        if not isinstance(carry, list) or any(
                not isinstance(c, str) or not c.strip()
                or len(c.strip()) > 40 for c in carry):
            errors.append("shot " + str(si) + " carry must be a "
                          "list of non-empty strings of at most "
                          "40 characters")
            return plan
        carry = [c.strip() for c in carry]
        if len(set(carry)) != len(carry):
            errors.append("shot " + str(si) + " carry has a "
                          "duplicate element")
            return plan
        clean_shots.append({"name": name, "start": start,
                            "end": end, "carry": carry})
    if abs(clean_shots[0]["start"]) > 1e-9:
        errors.append("first shot must start at 0.0 s")
        return plan
    if abs(clean_shots[-1]["end"] - duration) > 1e-9:
        errors.append("last shot must end at " + str(duration) + " s")
        return plan
    for si in range(1, len(clean_shots)):
        if abs(clean_shots[si]["start"]
               - clean_shots[si - 1]["end"]) > 1e-9:
            errors.append("shot " + str(si) + " starts at "
                          + str(clean_shots[si]["start"])
                          + " s but the previous shot ends at "
                          + str(clean_shots[si - 1]["end"]) + " s")
            return plan
    if carry_required:
        probe = carry_probe_plan(clean_shots)
        if not probe["ok"]:
            errors.extend(probe["errors"])
            return plan
    # Typography preflight with the real font, shared with the
    # frame draw: a shot name wider than its own bar is refused
    # here, not clipped in the finished MP4.
    margin = max(18, round(width * 0.067))
    span = width - 2 * margin
    chip_px = max(16, round(width * 0.035))
    scratch = Image.new("RGB", (width, height), (0, 0, 0))
    scratch_draw = ImageDraw.Draw(scratch)
    for shot in clean_shots:
        bar_w = (shot["end"] - shot["start"]) / duration * span
        font = _reading_font_for(shot["name"], chip_px, bold=True)
        rtl = _reading_is_arabic(shot["name"])
        if scratch_draw.textlength(
                shot["name"], font=font,
                direction="rtl" if rtl else "ltr",
                language="ar" if rtl else None) > bar_w - 20:
            errors.append("shot " + repr(shot["name"])
                          + " name is wider than its bar ("
                          + str(round(bar_w, 1)) + " px)")
            return plan
    fingerprint = hashlib.sha256(json.dumps(
        {"grid": grid_plan["fingerprint"], "shots": clean_shots,
         "hook_s": hook_s, "burst_s": burst_s, "fps": fps,
         "width": width, "height": height},
        sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "errors": [],
                 "fingerprint": fingerprint,
                 "grid_fingerprint": grid_plan["fingerprint"],
                 "bpm": grid_plan["bpm"], "duration": duration,
                 "duration_s": duration, "fps": fps,
                 "beats_per_bar": grid_plan["beats_per_bar"],
                 "beat_s": beat_s, "beats": grid_plan["beats"],
                 "beat_count": grid_plan["beat_count"],
                 "bar_starts": grid_plan["bar_starts"],
                 "total_frames": grid_plan["total_frames"],
                 "shots": clean_shots,
                 "shot_count": len(clean_shots),
                 "carry_required": bool(carry_required),
                 "hook_s": hook_s,
                 "hook_beat": _beat_index(hook_s),
                 "burst_s": burst_s, "burst_beat": burst_beat,
                 "rest_beat_s": rest_beat_s,
                 "rest_beat": burst_beat - 1,
                 "width": width, "height": height})
    return plan


def draw_rhythm_frame(plan, t):
    """One rhythm-sheet frame: beat grid, hook, rest, burst, shots.

    A navy blueprint sheet: the beat grid runs across the middle
    with bar starts taller and gold, the hook zone covers the
    first 3 seconds in gold, the rest beat is a hollow circle one
    beat before the burst diamond, and the shots sit below as
    bars with their names. The playhead rides the grid and the
    active shot is outlined in gold. A pure function of
    ``(plan, t)`` -- the same ``t`` always draws the same frame.
    """
    from PIL import Image, ImageDraw

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        raise ValueError("rhythm sheet plan must be an ok plan")
    if not _scene_json_number(t) or not 0.0 <= float(t) \
            <= plan["duration"]:
        raise ValueError("t must be within the reel duration")
    t = float(t)
    width, height = plan["width"], plan["height"]
    duration = plan["duration"]
    frame = Image.new("RGBA", (width, height), (8, 14, 30, 255))
    draw = ImageDraw.Draw(frame, "RGBA")
    margin = max(18, round(width * 0.067))
    span = width - 2 * margin
    title_px = max(20, round(width * 0.045))
    chip_px = max(16, round(width * 0.035))
    gold = (255, 176, 92)
    white = (235, 235, 225)
    dim = (120, 120, 130)
    navy_card = (20, 32, 60)
    navy_active = (40, 54, 90)

    def _x(seconds):
        return margin + seconds / duration * span

    title_font = _reading_font_for("RHYTHM SHEET", title_px,
                                   bold=True)
    draw.text((margin, margin), "RHYTHM SHEET",
              font=title_font, fill=white)
    meta = str(int(plan["bpm"])) + " BPM - " \
        + str(plan["duration"]) + "s - " \
        + str(plan["beat_count"]) + " beats"
    meta_font = _reading_font_for(meta, chip_px, bold=True)
    draw.text((margin, margin + title_px + 10), meta,
              font=meta_font, fill=dim)
    band_y0 = round(height * 0.30)
    band_y1 = round(height * 0.52)
    cy = (band_y0 + band_y1) // 2
    draw.rounded_rectangle([margin, band_y0,
                            width - margin, band_y1],
                           radius=12, fill=(16, 26, 48, 255))
    # Hook zone: the first 3 seconds, a gold wash. PIL's
    # ImageDraw does not alpha-blend on an RGBA image, so the
    # wash goes on its own layer and is composited in -- drawn
    # straight on the frame it lands opaque and swallows the
    # grid, the hook diamond and its label.
    wash = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    wash_draw = ImageDraw.Draw(wash)
    wash_draw.rectangle([_x(0.0), band_y0, _x(3.0), band_y1],
                        fill=gold + (38,))
    frame = Image.alpha_composite(frame, wash)
    draw = ImageDraw.Draw(frame, "RGBA")
    hook_font = _reading_font_for("HOOK", chip_px, bold=True)
    draw.text((margin, band_y0 - chip_px - 16), "HOOK",
              font=hook_font, fill=gold)
    # Beat ticks: bar starts taller and gold, the rest plain.
    for beat in plan["beats"]:
        bx = _x(beat["t"])
        if beat["bar_start"]:
            draw.line([(bx, cy - 52), (bx, cy + 52)],
                      fill=gold, width=3)
        else:
            draw.line([(bx, cy - 28), (bx, cy + 28)],
                      fill=(200, 200, 210), width=2)
    # Bar numbers under the bar starts, clamped inside the band.
    bar_font = _reading_font_for("1", chip_px)
    for bi, bar_t in enumerate(plan["bar_starts"]):
        label = str(bi + 1)
        lw = draw.textlength(label, font=bar_font)
        lx = min(max(_x(bar_t) - lw / 2, margin + 4),
                 width - margin - lw - 4)
        draw.text((lx, cy + 62), label,
                  font=bar_font, fill=dim)
    # Rest beat: hollow circle one beat before the burst.
    rest_x = _x(plan["rest_beat_s"])
    draw.ellipse([rest_x - 11, cy - 11, rest_x + 11, cy + 11],
                 outline=gold, width=3)
    rest_font = _reading_font_for("REST", chip_px, bold=True)
    rest_label = "REST 1 beat"
    rest_w = draw.textlength(rest_label, font=rest_font)
    draw.text((rest_x - rest_w / 2, band_y0 - chip_px - 16),
              rest_label, font=rest_font, fill=gold)
    # Burst: a gold diamond on its beat.
    burst_x = _x(plan["burst_s"])
    draw.polygon([(burst_x, cy - 16), (burst_x + 16, cy),
                  (burst_x, cy + 16), (burst_x - 16, cy)],
                 fill=gold)
    burst_font = _reading_font_for("BURST", chip_px, bold=True)
    burst_label = "BURST"
    burst_w = draw.textlength(burst_label, font=burst_font)
    draw.text((burst_x - burst_w / 2, band_y1 + 10),
              burst_label, font=burst_font, fill=gold)
    # Hook diamond on its beat.
    hook_x = _x(plan["hook_s"])
    draw.polygon([(hook_x, cy - 12), (hook_x + 12, cy),
                  (hook_x, cy + 12), (hook_x - 12, cy)],
                 outline=gold, width=3)
    # Shot bars below the grid.
    row_y = band_y1 + 56
    row_h = 44
    row_gap = 14
    for si, shot in enumerate(plan["shots"]):
        y0 = row_y + si * (row_h + row_gap)
        active = shot["start"] <= t < shot["end"] \
            or (t >= plan["duration"] and si == len(plan["shots"]) - 1)
        fill = navy_active if active else navy_card
        outline = gold if active else dim
        draw.rounded_rectangle([_x(shot["start"]), y0,
                                _x(shot["end"]), y0 + row_h],
                               radius=8, fill=fill,
                               outline=outline,
                               width=3 if active else 1)
        name_font = _reading_font_for(shot["name"], chip_px,
                                      bold=True)
        rtl = _reading_is_arabic(shot["name"])
        draw.text((_x(shot["start"]) + 10, y0 + 10),
                  shot["name"], font=name_font, fill=white)
        span_label = str(shot["start"]) + "-" \
            + str(shot["end"]) + "s"
        span_font = _reading_font_for(span_label, chip_px - 2)
        span_w = draw.textlength(span_label, font=span_font)
        if _x(shot["end"]) - _x(shot["start"]) - 20 - span_w > 60:
            draw.text((_x(shot["end"]) - span_w - 10, y0 + 12),
                      span_label, font=span_font, fill=dim)
    # Playhead rides the grid and the shot bars.
    play_x = _x(t)
    draw.line([(play_x, band_y0 - 8),
               (play_x, row_y + len(plan["shots"]) * (row_h + row_gap))],
              fill=gold, width=3)
    draw.polygon([(play_x - 8, band_y0 - 8),
                  (play_x + 8, band_y0 - 8),
                  (play_x, band_y0 + 4)], fill=gold)
    # Clock readout + progress bar.
    beat_now = sum(1 for b in plan["beats"] if b["t"] <= t)
    bar_now = (beat_now - 1) // plan["beats_per_bar"] + 1 \
        if beat_now else 1
    clock = "t=" + str(round(t, 2)) + "s / " \
        + str(plan["duration"]) + "s - beat " \
        + str(beat_now) + "/" + str(plan["beat_count"]) \
        + " - bar " + str(bar_now)
    clock_font = _reading_font_for(clock, chip_px)
    draw.text((margin, height - 150), clock,
              font=clock_font, fill=white)
    bar_y = height - 90
    draw.rectangle([margin, bar_y, width - margin, bar_y + 8],
                   fill=(90, 95, 110))
    fill_w = span * (t / duration)
    if fill_w > 0:
        draw.rectangle([margin, bar_y,
                        margin + fill_w, bar_y + 8], fill=gold)
    return frame.convert("RGB")


def rhythm_frame_hash(plan, t):
    """SHA-256 of one rhythm-sheet frame's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_rhythm_frame(plan, t).tobytes()).hexdigest()


def render_rhythm_reel(plan, out_dir,
                       filename="rhythm_sheet.mp4",
                       overwrite=False, probe=False, carry=False):
    """Render a rhythm-sheet reel to MP4.

    The render is refused unless the plan is ``ok`` and a fresh
    recomputation from its inputs reproduces its fingerprint.
    Before encoding, the mid-time frame hash is computed twice
    and compared, proving the render path is deterministic.
    With ``probe=True`` the kadr beat-frame probe runs first:
    one frame per beat is drawn into a contact sheet and the
    encode is refused if any beat draws solid or frozen.
    With ``carry=True`` the motion-video-skill carry probe
    runs first: the encode is refused if any cut carries
    nothing across it (a bare jump).
    Frames stream to a local ffmpeg (libx264, yuv420p, 4 Mbps,
    faststart, no audio). Returns a JSON-serialisable report.
    Refuses to overwrite an existing MP4 unless
    ``overwrite=True``.
    """
    import hashlib
    import os
    import shutil
    import subprocess

    import numpy as np

    if not isinstance(plan, dict) or not plan.get("ok") \
            or "fingerprint" not in plan:
        errors = plan.get("errors") \
            if isinstance(plan, dict) \
            else ["rhythm sheet plan must be a dict"]
        raise ValueError("rhythm sheet plan not ok: "
                         + "; ".join(errors))
    expect_grid = beat_grid_plan(
        plan["bpm"], plan["duration_s"], fps=plan["fps"],
        beats_per_bar=plan["beats_per_bar"])
    if not expect_grid["ok"] \
            or expect_grid["fingerprint"] \
            != plan["grid_fingerprint"]:
        raise ValueError(
            "rhythm sheet plan grid fingerprint mismatch: "
            "the embedded beat grid does not match the plan")
    expect = rhythm_sheet_plan(
        expect_grid, shots=plan["shots"], hook_s=plan["hook_s"],
        burst_s=plan["burst_s"], fps=plan["fps"],
        width=plan["width"], height=plan["height"])
    if not expect["ok"] or expect["fingerprint"] \
            != plan["fingerprint"]:
        raise ValueError(
            "rhythm sheet plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if expect["shots"] != plan["shots"]:
        raise ValueError(
            "rhythm sheet plan shots mismatch: "
            "the embedded shot list does not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".mp4"):
        raise ValueError(
            "filename must be a plain .mp4 file name")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")

    width = plan["width"]
    height = plan["height"]
    fps = plan["fps"]
    duration = plan["duration"]
    total_frames = int(round(duration * fps))
    out_mp4 = os.path.join(out_dir, filename)
    if os.path.exists(out_mp4) and not overwrite:
        raise ValueError(str(out_mp4) + " exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)

    def _draw(t):
        arr = np.asarray(draw_rhythm_frame(plan, t))
        if arr.shape != (height, width, 3) \
                or arr.dtype != np.uint8:
            raise ValueError(
                "draw_rhythm_frame must return a uint8 "
                "array of shape (" + str(height) + ", " + str(width)
                + ", 3), got shape " + str(arr.shape)
                + " dtype " + str(arr.dtype))
        return arr

    mid = duration / 2
    # The hash helper is the determinism proof, as in every other
    # renderer in this module: the same frame drawn twice must hash
    # the same, so a drifting draw is caught here instead of in the
    # encoded bytes.
    deterministic = (rhythm_frame_hash(plan, mid)
                     == rhythm_frame_hash(plan, mid))
    # kadr model (MIT, studied 2026-12-07): one frame per beat
    # is checked before the full render. With probe=True the
    # beat-probe contact sheet is drawn first and the encode is
    # refused if any beat draws solid or frozen -- the film must
    # be moving where the music says it should.
    probe_report = None
    if probe:
        probe_plan = beat_probe_plan(plan)
        if not probe_plan["ok"]:
            raise ValueError("beat probe plan not ok: "
                             + "; ".join(probe_plan["errors"]))
        probe_report = render_beat_probe_sheet(
            probe_plan, plan, out_dir,
            filename="beat_probe_sheet.png", overwrite=overwrite)
    # unclejobs-ai/motion-video-skill model (MIT, studied
    # 2026-12-07): something on screen must carry across
    # every cut instead of a bare jump. With carry=True the
    # carry probe runs first and the encode is refused if
    # any cut carries nothing across it.
    carry_report = None
    if carry:
        carry_report = carry_probe_plan(plan["shots"])
        if not carry_report["ok"]:
            raise ValueError("carry probe not ok: "
                             + "; ".join(carry_report["errors"]))
    # One encoder thread: libx264's threaded lookahead /
    # rate-control decisions vary with thread scheduling on a
    # shared-CPU machine, so a multi-threaded encode of the
    # same frames can land on different bytes run to run.
    # The Pen promises same input = same bytes, so every
    # render in this module encodes single-threaded.
    cmd = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", str(width) + "x" + str(height),
           "-r", str(fps), "-i", "-", "-an",
           "-threads", "1",
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-b:v", "4000k", "-maxrate", "8000k",
           "-bufsize", "8000k",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        for frame_i in range(total_frames):
            t = frame_i / fps
            proc.stdin.write(_draw(t).tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read()
        if proc.wait() != 0:
            raise RuntimeError(
                "ffmpeg failed: " + stderr.decode(
                    "utf-8", "replace").strip()[-500:])
    except BaseException:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if os.path.exists(out_mp4):
            os.remove(out_mp4)
        raise

    digest = hashlib.sha256()
    with open(out_mp4, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_mp4": str(out_mp4),
            "sha256": digest.hexdigest(),
            "bytes": os.path.getsize(out_mp4),
            "frames": total_frames,
            "duration": float(duration), "fps": fps,
            "width": width, "height": height,
            "bpm": plan["bpm"],
            "beat_count": plan["beat_count"],
            "bar_starts": plan["bar_starts"],
            "shot_count": plan["shot_count"],
            "hook_s": plan["hook_s"],
            "hook_beat": plan["hook_beat"],
            "burst_s": plan["burst_s"],
            "burst_beat": plan["burst_beat"],
            "rest_beat_s": plan["rest_beat_s"],
            "deterministic": bool(deterministic),
            "probe": probe_report,
            "carry": carry_report,
            "fingerprint": plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}


def beat_probe_plan(sheet_plan, cols=4, thumb_w=270, thumb_h=480):
    """Plan the kadr beat-frame probe: one frame per beat.

    The probe list is one entry per beat of the sheet's beat
    grid (beat index, time, frame index, bar start), plus the
    contact-sheet geometry: thumbnails tile left to right,
    top to bottom, each with a label strip underneath. The
    sheet plan is recomputed from its inputs first, so a
    tampered fingerprint cannot smuggle in a stale probe list.
    Returns ``{"ok": True, "fingerprint": ...}`` or
    ``{"ok": False, "errors": [...]}``.
    """
    import hashlib
    import json
    import math

    errors = []
    plan = {"ok": False, "errors": errors, "local_only": True,
            "paid_routes": False, "network_routes": False}
    if not isinstance(sheet_plan, dict) or not sheet_plan.get("ok") \
            or "fingerprint" not in sheet_plan:
        errors.append("sheet_plan must be an ok rhythm_sheet_plan")
        return plan
    try:
        expect_grid = beat_grid_plan(
            sheet_plan["bpm"], sheet_plan["duration_s"],
            fps=sheet_plan["fps"],
            beats_per_bar=sheet_plan["beats_per_bar"])
    except (ValueError, TypeError, KeyError) as exc:
        errors.append("sheet_plan is not a valid beat grid: "
                      + str(exc))
        return plan
    if not expect_grid["ok"] \
            or expect_grid["fingerprint"] \
            != sheet_plan["grid_fingerprint"]:
        errors.append("sheet_plan grid fingerprint mismatch")
        return plan
    try:
        expect = rhythm_sheet_plan(
            expect_grid, shots=sheet_plan["shots"],
            hook_s=sheet_plan["hook_s"], burst_s=sheet_plan["burst_s"],
            fps=sheet_plan["fps"], width=sheet_plan["width"],
            height=sheet_plan["height"])
    except (ValueError, TypeError, KeyError) as exc:
        errors.append("sheet_plan is not a valid rhythm sheet: "
                      + str(exc))
        return plan
    if not expect["ok"] \
            or expect["fingerprint"] != sheet_plan["fingerprint"]:
        errors.append("sheet_plan fingerprint mismatch")
        return plan
    if not isinstance(cols, int) or isinstance(cols, bool) \
            or not 1 <= cols <= 8:
        errors.append("cols must be an integer 1..8")
        return plan
    if not isinstance(thumb_w, int) or isinstance(thumb_w, bool) \
            or not 90 <= thumb_w <= 540:
        errors.append("thumb_w must be an integer 90..540")
        return plan
    if not isinstance(thumb_h, int) or isinstance(thumb_h, bool) \
            or not 160 <= thumb_h <= 960:
        errors.append("thumb_h must be an integer 160..960")
        return plan
    probes = [{"beat": b["beat"], "t": b["t"], "frame": b["frame"],
               "bar_start": bool(b["bar_start"])}
              for b in expect_grid["beats"]]
    label_h = 28
    rows = int(math.ceil(len(probes) / cols)) if probes else 0
    sheet_w = cols * thumb_w
    sheet_h = rows * (thumb_h + label_h)
    fingerprint = hashlib.sha256(json.dumps(
        {"sheet_fingerprint": sheet_plan["fingerprint"],
         "cols": cols, "thumb_w": thumb_w, "thumb_h": thumb_h},
        sort_keys=True).encode("utf-8")).hexdigest()
    plan.update({"ok": True, "errors": [],
                 "fingerprint": fingerprint,
                 "sheet_fingerprint": sheet_plan["fingerprint"],
                 "cols": cols, "thumb_w": thumb_w,
                 "thumb_h": thumb_h, "label_h": label_h,
                 "rows": rows, "sheet_width": sheet_w,
                 "sheet_height": sheet_h, "probes": probes,
                 "probe_count": len(probes),
                 "bpm": sheet_plan["bpm"],
                 "duration_s": sheet_plan["duration_s"],
                 "fps": sheet_plan["fps"]})
    return plan


def draw_beat_probe_sheet(probe_plan, sheet_plan, draw=None):
    """Draw one probe frame per beat into a contact sheet.

    Each probe frame is drawn with ``draw`` (default
    :func:`draw_rhythm_frame`) at its beat time, shrunk to a
    thumbnail, and checked before it is tiled: a solid frame
    (zero pixel spread) or a frame identical to the previous
    probe's is refused -- a blank or frozen beat means the
    film is not moving where the music says it should.
    Thumbnails tile left to right, top to bottom, each with a
    ``B<beat> <t>s`` label; bar starts get a gold ``BAR`` tag.
    Returns the sheet as a PIL RGB image. Raises ValueError
    naming the beat on a failed probe.
    """
    import hashlib

    import numpy as np
    from PIL import Image, ImageDraw

    if not isinstance(probe_plan, dict) or not probe_plan.get("ok") \
            or "fingerprint" not in probe_plan:
        raise ValueError("beat probe plan must be an ok plan")
    if not isinstance(sheet_plan, dict) or not sheet_plan.get("ok") \
            or "fingerprint" not in sheet_plan:
        raise ValueError("rhythm sheet plan must be an ok plan")
    if probe_plan["sheet_fingerprint"] != sheet_plan["fingerprint"]:
        raise ValueError(
            "beat probe plan does not match the rhythm sheet plan")
    if draw is None:
        draw = draw_rhythm_frame
    if not callable(draw):
        raise ValueError("draw must be a callable taking (plan, t)")
    cols = probe_plan["cols"]
    thumb_w = probe_plan["thumb_w"]
    thumb_h = probe_plan["thumb_h"]
    label_h = probe_plan["label_h"]
    width = sheet_plan["width"]
    height = sheet_plan["height"]
    sheet = Image.new("RGB", (probe_plan["sheet_width"],
                              probe_plan["sheet_height"]),
                      (8, 14, 30))
    sheet_draw = ImageDraw.Draw(sheet)
    gold = (255, 176, 92)
    white = (235, 235, 225)
    label_font = _reading_font_for("B0 0.00s", 16, bold=True)
    bar_font = _reading_font_for("BAR", 14, bold=True)
    prev_hash = None
    for index, probe in enumerate(probe_plan["probes"]):
        frame = draw(sheet_plan, probe["t"])
        if not isinstance(frame, Image.Image) \
                or frame.size != (width, height):
            raise ValueError(
                "probe frame for beat " + str(probe["beat"])
                + " must be a " + str(width) + "x" + str(height)
                + " image")
        rgb = frame.convert("RGB")
        arr = np.asarray(rgb)
        # Per-channel spread: a solid colour has a different
        # value in each channel, so the whole-array std is
        # non-zero even for a blank frame -- only a channel
        # that never varies anywhere counts as solid.
        if float(arr.std(axis=(0, 1)).max()) == 0.0:
            raise ValueError(
                "probe frame for beat " + str(probe["beat"])
                + " at " + str(probe["t"]) + "s is solid: "
                "the film draws nothing on that beat")
        frame_hash = hashlib.sha256(arr.tobytes()).hexdigest()
        if prev_hash is not None and frame_hash == prev_hash:
            raise ValueError(
                "probe frame for beat " + str(probe["beat"])
                + " at " + str(probe["t"]) + "s is identical to "
                "the previous beat: the film is frozen there")
        prev_hash = frame_hash
        thumb = rgb.resize((thumb_w, thumb_h), Image.LANCZOS)
        col = index % cols
        row = index // cols
        x0 = col * thumb_w
        y0 = row * (thumb_h + label_h)
        sheet.paste(thumb, (x0, y0))
        label = "B" + str(probe["beat"]) + " " \
            + ("%.2f" % probe["t"]) + "s"
        sheet_draw.text((x0 + 8, y0 + thumb_h + 5),
                        label, font=label_font, fill=white)
        if probe["bar_start"]:
            bar_w = sheet_draw.textlength("BAR", font=bar_font)
            sheet_draw.text((x0 + thumb_w - bar_w - 8,
                             y0 + thumb_h + 6),
                            "BAR", font=bar_font, fill=gold)
    return sheet


def beat_probe_sheet_hash(probe_plan, sheet_plan, draw=None):
    """SHA-256 of a beat-probe contact sheet's raw pixels."""
    import hashlib

    return hashlib.sha256(
        draw_beat_probe_sheet(probe_plan, sheet_plan,
                              draw=draw).tobytes()).hexdigest()


def render_beat_probe_sheet(probe_plan, sheet_plan, out_dir,
                            filename="beat_probe_sheet.png",
                            draw=None, overwrite=False):
    """Write the beat-probe contact sheet to PNG.

    The probe plan is recomputed from the sheet plan first, so
    a tampered fingerprint cannot smuggle in a stale probe
    list. Each probe frame is drawn (and checked solid/frozen
    by :func:`draw_beat_probe_sheet`) and its hash recorded in
    the report, so the sheet can be re-verified later without
    re-rendering the film. The sheet itself is proved
    deterministic first: :func:`beat_probe_sheet_hash` must
    reproduce the drawn sheet from a fresh cold re-draw, and the
    report carries that hash as ``sheet_sha256``. Returns a
    JSON-serialisable report.
    Refuses to overwrite an existing PNG unless
    ``overwrite=True``.
    """
    import hashlib
    import os

    if not isinstance(probe_plan, dict) or not probe_plan.get("ok") \
            or "fingerprint" not in probe_plan:
        errors = probe_plan.get("errors") \
            if isinstance(probe_plan, dict) \
            else ["beat probe plan must be a dict"]
        raise ValueError("beat probe plan not ok: "
                         + "; ".join(errors))
    expect = beat_probe_plan(sheet_plan, cols=probe_plan["cols"],
                             thumb_w=probe_plan["thumb_w"],
                             thumb_h=probe_plan["thumb_h"])
    if not expect["ok"] or expect["fingerprint"] \
            != probe_plan["fingerprint"]:
        raise ValueError(
            "beat probe plan fingerprint mismatch: "
            "the embedded inputs do not match the plan")
    if not isinstance(out_dir, str) or not out_dir.strip():
        raise ValueError("out_dir must be a non-empty string")
    if not isinstance(filename, str) or not filename.strip() \
            or os.path.basename(filename) != filename \
            or not filename.endswith(".png"):
        raise ValueError("filename must be a plain .png file name")
    out_png = os.path.join(out_dir, filename)
    if os.path.exists(out_png) and not overwrite:
        raise ValueError(str(out_png) + " exists; pass overwrite=True")
    os.makedirs(out_dir, exist_ok=True)
    sheet = draw_beat_probe_sheet(probe_plan, sheet_plan, draw=draw)
    # Determinism proof (audit 2026-12-07): the sheet-hash helper
    # must reproduce the drawn sheet from a fresh cold re-draw.
    # Wiring the helper here is what keeps it from going dead.
    sheet_hash = beat_probe_sheet_hash(probe_plan, sheet_plan,
                                       draw=draw)
    if sheet_hash != hashlib.sha256(sheet.tobytes()).hexdigest():
        raise ValueError(
            "beat probe sheet is not deterministic: "
            "a fresh re-draw hashes differently from the drawn sheet")
    sheet.save(out_png)
    if draw is None:
        draw = draw_rhythm_frame
    probes = []
    for probe in probe_plan["probes"]:
        frame = draw(sheet_plan, probe["t"])
        probes.append({"beat": probe["beat"], "t": probe["t"],
                       "frame": probe["frame"],
                       "bar_start": probe["bar_start"],
                       "hash": hashlib.sha256(
                           frame.convert("RGB").tobytes()
                           ).hexdigest()})
    digest = hashlib.sha256()
    with open(out_png, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return {"ok": True, "out_png": str(out_png),
            "sha256": digest.hexdigest(),
            "sheet_sha256": sheet_hash,
            "bytes": os.path.getsize(out_png),
            "probes": probes, "probe_count": len(probes),
            "sheet_width": probe_plan["sheet_width"],
            "sheet_height": probe_plan["sheet_height"],
            "cols": probe_plan["cols"], "rows": probe_plan["rows"],
            "fingerprint": probe_plan["fingerprint"],
            "local_only": True, "paid_routes": False,
            "network_routes": False}
