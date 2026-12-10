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
``frozen_frames``     a run of >= 12 identical frames (dead picture).
``caption_safe``      a text layer leaves the 9:16 safe box (900x1400).
``subtitle_zone``     a subtitle/caption layer outside the 80-95% band.
``caption_band``      an overlay intrudes into the caption band.
``subject_too_small`` the subject is under 60% of the frame width.
``subject_unit_too_small``
                      the subject's smallest unit is under 20 px.
``three_question``    a shot fails the what / doing / understand test.
``readability_trap``  a known visual-readability trap (swing ropes,
                      period flags, recognisable props …).
``cinema_camera_move``  a cinema shot with no camera move, an unknown
                      move kind, or an orbit outside 10-40 degrees.
``cinema_parallax``   camera moves but fewer than two depth layers —
                      no parallax, the shot reads as a slideshow.
``cinema_text_in_frame`` on-screen text leaves the frame at the
                      start, middle or end probe (orbit drift).
``cinema_one_idea``   two or more elements revealed at the same time.
``cinema_light``      no key light, or no rim/fill to shape the shot.
``cinema_light_haze`` no haze/mist for the subject to sit in.
``cinema_grain``      finish grain above 0.05 (very little grain).
``cinema_bloom``      flat/uniform glow instead of a thin bright edge.
``cinema_label_square`` a callout label not square to the camera.
``cinema_duration``   duration outside the shot kind's range
                      (widget 3 s, cinematic 4-6 s, slow reveal 8 s).
``promo_post``        a promo post plan breaking the field-study
                      copywriting rules (title length, one ask, one
                      easy gate keyword, hashtags at the end, no
                      link/price in the body, no long text without
                      an image, no verbatim repost).
``studio_review``     a Studio review blocker: a note decided
                      fix/re-render, a failed 20-point contact-sheet
                      check, a fresh-context point below 3/5, a vh
                      failure (frozen frame, flash, subtitle too
                      short, wrong colour tag), or a mix outside
                      -16 to -14 LUFS.
``critic``            an independent-critic score below 8/10 on one
                      of the 8 criteria (readability, collision,
                      label alignment, text contrast, safe zones,
                      edge cuts, seam continuity, motion alive).
``render_oracle``     a rendered frame fails one of the 9 render-oracle
                      invariants (framing, camera clearance, wall
                      clipping, hero occlusion, exposure median,
                      black level, blown highlights, NaN/Inf freedom,
                      convergence).
``kinetic_words``     a lyric word does not do what it says, or a
                      freeze holds less than a full second.
``arabic_copy``       an Arabic lyric line breaks the copy rules
                      (tatweel in the source, pre-shaped glyphs,
                      letter-spacing on Arabic, mixed digits,
                      partial tashkeel, bidi controls, Western
                      punctuation next to Arabic, a repeated word,
                      or a line that leaves before it can be read).
``enhanced_lrc``      a word-timed LRC import breaks the karaoke
                      rules (even-split word times, a word shorter
                      than 0.10 s, overlapping or zero-length words,
                      or a final word with no end time).
``shot_frame_contract`` a shot's ``frame(t)`` breaks its contract:
                      a probe frame is not a uint8 RGB array, is not
                      the shot's declared geometry, or draws a
                      different picture for the same ``t`` on a
                      second call, in another order, from a cold
                      draw, or in the seeded shuffle.

The cinema rules are a port of the cinema skill's house rules
(2026-12-08): the skill itself is Blender + Higgsfield, neither of
which runs on this VM, so only its portable core is ported —
``cinema_shot_plan`` (the Step-3 shot brief) and
``cinema_house_check``. No Blender or Higgsfield dependency is added;
everything is code-only, 9:16 + 16:9, at the local demo scale.

The input is a :class:`film_pipeline.Storyboard` plus optional
:class:`Layer` overlays. ``check_storyboard`` returns findings sorted
by start time; ``check_report`` wraps them with pass/fail counts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# Single source of truth for the caption safe box (audit 2026-12-07):
# the geometry lives in film_typography; film_check re-exports it so
# the QA check and the renderer can never drift apart again.
from film_typography import (SAFE_BOX_W, SAFE_BOX_H, caption_safe_box,
                             live_lyrics_check)

__all__ = [
    "Finding",
    "Layer",
    "check_report",
    "check_storyboard",
    "contrast_ratio",
    "estimate_text_width",
    "RULES",
    # v2: measurement / verification follow-ups.
    "detect_frozen_spans",
    "caption_safe_box",
    "subtitle_zone",
    "caption_band_top",
    "three_question_test",
    "audio_presence_correlation",
    "check_audio_presence",
    "freeze_probe",
    "freeze_probe_pair",
    "seek_gate_g1",
    "seek_gate_g2",
    "seek_gate_g3",
    "seek_gates",
    "detect_pops",
    "loop_seam",
    "LOOP_KINDS",
    "LOOP_SEAM_FACTOR",
    "loop_plan",
    "loopcheck",
    "SEEK_GATE_TOLERANCE",
    "reaction_window",
    "check_reaction",
    "list_readability_traps",
    "check_readability_traps",
    "check_film_gate",
    "FROZEN_FRAMES_FAIL",
    "FREEZE_PROBE_THRESHOLD",
    "FREEZE_PROBE_GAP_S",
    "SAFE_BOX_W",
    "SAFE_BOX_H",
    "SAFE_CLEAR_TOP",
    "SAFE_CLEAR_BOTTOM",
    "SAFE_CLEAR_RIGHT",
    "SUBTITLE_ZONE_TOP",
    "SUBTITLE_ZONE_BOTTOM",
    "SUBJECT_MIN_WIDTH_FRACTION",
    "SUBJECT_MIN_UNIT_PX",
    "REACTION_FRAMES_BEFORE",
    "AUDIO_PRESENT_MIN_CORR",
    "AUDIO_MISSING_MAX_CORR",
    "CAPTION_BAND_ROLES",
    "READABILITY_TRAPS",
    "FILM_GATE_FAST_MOTION_RED",
    "FILM_GATE_FAST_MOTION_YELLOW",
    "FILM_GATE_EMPTY_SECONDS_RED",
    "FILM_GATE_BLUE_PURPLE_RED",
    # cinema port (2026-12-08).
    "cinema_shot_plan",
    "cinema_brief_text",
    "cinema_house_check",
    "cinema_check_report",
    "CINEMA_CAMERA_KINDS",
    "CINEMA_ORBIT_MIN_DEG",
    "CINEMA_ORBIT_MAX_DEG",
    "CINEMA_GRAIN_MAX",
    "CINEMA_DURATION_RANGES",
    "CINEMA_REVEAL_ACTIONS",
    # studio review loop (2026-12-08).
    "studio_review_plan",
    "studio_review_check",
    "studio_review_report",
    "studio_review_text",
    "studio_review_review_md",
    "studio_review_fresh_level",
    "STUDIO_REVIEW_CONTACT_SHEET",
    "STUDIO_REVIEW_FRESH_POINTS",
    "STUDIO_REVIEW_VH_CATALOGUE",
    "STUDIO_REVIEW_PASS",
    "STUDIO_REVIEW_MAX",
    # independent critic (motion-film-skill model, 2026-12-08).
    "critic_plan",
    "critic_check",
    "critic_report",
    "critic_text",
    "CRITIC_CRITERIA",
    "CRITIC_SHIP_SCORE",
    # render oracle (jolteon --strict model, 2026-12-08).
    "render_oracle_plan",
    "render_oracle_check",
    "render_oracle_report",
    "render_oracle_text",
    "render_oracle_telemetry",
    "RENDER_ORACLE_INVARIANTS",
    "RENDER_ORACLE_MIN_HERO_IN_FRAME",
    "RENDER_ORACLE_MIN_CLEARANCE_M",
    "RENDER_ORACLE_MIN_HERO_VISIBLE",
    "RENDER_ORACLE_Y_P50_MIN",
    "RENDER_ORACLE_Y_P50_MAX",
    "RENDER_ORACLE_BLACK_MAX_PCT",
    "RENDER_ORACLE_BLOWN_MAX_PCT",
    "RENDER_ORACLE_MAX_SAMPLE_VARIANCE",
    # Audit 2026-12-09: live public functions that were missing from
    # __all__ -- `from film_check import *` silently dropped them.
    "beat_frame_plan",
    "cue_mark_audit",
    "explainer_rubric_check",
    "explainer_rubric_level",
    "explainer_rubric_plan",
    "explainer_rubric_report",
    "explainer_rubric_text",
    "flash_audit",
    "karaoke_active",
    "karaoke_cues",
    "rerender_plan",
    "shutter_subframe_plan",
    "what_if_stills_check",
    # three-check-in contract (cth9191/animate model, 2026-12-09).
    "checkin_plan",
    "checkin_check",
    "checkin_report",
    "checkin_text",
    "CHECKIN_GATES",
    "CHECKIN_DECISIONS",
    "CHECKIN_MIN_LOOK_FRAMES",
    # film publish gate (kanvis-video model, 2026-12-09).
    "film_publish_gate_plan",
    "film_publish_gate_check",
    "film_publish_gate_report",
    "film_publish_gate_text",
    "film_publish_gate_coverage",
    "FILM_PUBLISH_GATE_GUARANTEES",
    "FILM_PUBLISH_FPS",
    "FILM_PUBLISH_CONTAINERS",
    "FILM_PUBLISH_LUFS_MIN",
    "FILM_PUBLISH_LUFS_MAX",
    "FILM_PUBLISH_ASPECTS",
    "FILM_PUBLISH_MIN_SHORT_SIDE",
    "FILM_PUBLISH_BLOCKED_LICENCES",
    # motif review gate (WeftCut model, 2026-12-09).
    "motif_review_plan",
    "motif_review_check",
    "motif_review_report",
    "motif_review_text",
    "motif_review_coverage",
    "MOTIF_REVIEW_GUARANTEES",
    "MOTIF_KINDS",
    # ship delivery gate (Orkas-VideoStudio model, 2026-12-09).
    "ship_gate_plan",
    "ship_gate_check",
    "ship_gate_report",
    "ship_gate_text",
    "ship_gate_coverage",
    "SHIP_GATE_GUARANTEES",
    "SHIP_NARRATION_MIN_COVERAGE",
    # export check gate (script2film model, 2026-12-09).
    "export_check_plan",
    "export_check_check",
    "export_check_report",
    "export_check_text",
    "export_check_coverage",
    "EXPORT_CHECK_GUARANTEES",
    "EXPORT_AV_MAX_DRIFT_S",
    "EXPORT_TRUE_PEAK_MAX_DBTP",
    "EXPORT_OPENING_HOLD_MAX_S",
    "EXPORT_GENERATED_MAX_SHARE",
    "EXPORT_PREVIOUS_SIMILARITY_MAX",
    # two-view agreement gate (video2rig model, 2026-12-09).
    "two_view_agreement_plan",
    "two_view_agreement_check",
    "two_view_agreement_report",
    "two_view_agreement_text",
    "two_view_agreement_coverage",
    "TWO_VIEW_AGREEMENT_GUARANTEES",
    "TWO_VIEW_WARN_DEG",
    "TWO_VIEW_MAX_DEG",
    "TWO_VIEW_RMS_MAX_DEG",
    # style-kit review gate (drawn-by-code model, 2026-12-09).
    "style_kit_review_plan",
    "style_kit_review_check",
    "style_kit_review_report",
    "style_kit_review_text",
    "style_kit_review_coverage",
    "STYLE_KIT_REVIEW_GUARANTEES",
    "STYLE_KIT_COLOUR_TOL",
    # determinism contract gate (franken_manim model, 2026-12-09).
    "determinism_plan",
    "determinism_check",
    "determinism_report",
    "determinism_text",
    "determinism_coverage",
    "DETERMINISM_GUARANTEES",
    "DETERMINISM_FRAME_HASH_ALGO",
    # segment-duration sync gate (explainer-video model, 2026-12-09).
    "segment_sync_plan",
    "segment_sync_check",
    "segment_sync_report",
    "segment_sync_text",
    "segment_sync_coverage",
    "SEGMENT_SYNC_GUARANTEES",
    "SEGMENT_SYNC_TOTAL_TOL_S",
    "SEGMENT_SYNC_SEGMENT_TOL_S",
    "SEGMENT_SYNC_SEGMENT_WARN_S",
    # two-gate approval gate (ai-explainer-videos model, 2026-12-09).
    "two_gate_approval_plan",
    "two_gate_approval_check",
    "two_gate_approval_report",
    "two_gate_approval_text",
    "two_gate_approval_coverage",
    "TWO_GATE_APPROVAL_GUARANTEES",
    "TWO_GATE_PREVIEW_HEIGHT",
    "TWO_GATE_FINAL_HEIGHTS",
    "TWO_GATE_VERDICTS",
    # seek(t) contract gate (frame-motion model, 2026-12-09).
    "seek_t_contract_plan",
    "seek_t_contract_check",
    "seek_t_contract_report",
    "seek_t_contract_text",
    "seek_t_contract_coverage",
    "SEEK_T_GUARANTEES",
    "SEEK_T_POP_TOL",
    "SEEK_T_POP_WARN",
    "SEEK_T_SEAM_VEL_TOL",
    "SEEK_T_FORBIDDEN_SOURCES",
    # cartoon timing gate (animeStudio model, 2026-12-09).
    "cartoon_timing_plan",
    "cartoon_timing_check",
    "cartoon_timing_report",
    "cartoon_timing_text",
    "cartoon_timing_coverage",
    "CARTOON_TIMING_GUARANTEES",
    "CARTOON_TIMING_GRIDS",
    "CARTOON_TIMING_GRID_STEPS",
    "CARTOON_TIMING_EASES",
    "CARTOON_TIMING_ANTICIPATION_DIST",
    "CARTOON_TIMING_STILL_HOLD_WARN_S",
    # lip-sync gate (Keshin2D model, 2026-12-09).
    "lip_sync_plan",
    "lip_sync_check",
    "lip_sync_report",
    "lip_sync_text",
    "lip_sync_coverage",
    "LIP_SYNC_GUARANTEES",
    "LIP_SYNC_VISEMES",
    "LIP_SYNC_VOWEL_VISEME",
    "LIP_SYNC_ARABIC_VOWEL",
    "LIP_SYNC_BOUNDARY_TOL_S",
    "LIP_SYNC_HOLD_WARN_S",
    "LIP_SYNC_MAX_HOLD_S",
    "LIP_SYNC_BLINK_MIN_S",
    "LIP_SYNC_BLINK_MAX_S",
    "LIP_SYNC_BLINK_GAP_S",
    # expression-sheet gate (PachiPakuGen model, 2026-12-09).
    "expression_sheet_plan",
    "expression_sheet_check",
    "expression_sheet_report",
    "expression_sheet_text",
    "expression_sheet_coverage",
    "EXPRESSION_SHEET_GUARANTEES",
    "EXPRESSION_SHEET_NAMES",
    "EXPRESSION_SHEET_VOWEL_BOXES",
    "EXPRESSION_SHEET_ALIGN_TOL",
    "EXPRESSION_SHEET_ALIGN_WARN",
    "EXPRESSION_SHEET_DISTINCT_TOL",
    "EXPRESSION_SHEET_EDGE_WARN",
    "EXPRESSION_SHEET_EYE_CLOSED_MAX",
    "EXPRESSION_SHEET_EYE_OPEN_MIN",
    "EXPRESSION_SHEET_MOUTH_CLOSED_MAX",
    # avatar-package gate (PuruPuruPNGTuber model, 2026-12-10).
    "avatar_package_plan",
    "avatar_package_check",
    "avatar_package_report",
    "avatar_package_text",
    "avatar_package_coverage",
    "AVATAR_PACKAGE_GUARANTEES",
    "AVATAR_PACKAGE_EXPRESSIONS",
    "AVATAR_PACKAGE_FORMAT",
    "AVATAR_PACKAGE_VERSIONS",
    "AVATAR_PACKAGE_LANDMARKS",
    # viseme-track gate (OpenFaceFX model, 2026-12-10).
    "viseme_track_plan",
    "viseme_track_check",
    "viseme_track_report",
    "viseme_track_text",
    "viseme_track_coverage",
    "VISEME_TRACK_GUARANTEES",
    "VISEME_TRACK_VISEMES",
    "VISEME_TRACK_FPS",
    "VISEME_TRACK_MAX_SLOPE",
    "VISEME_TRACK_SLOPE_WARN",
    "VISEME_TRACK_RDP_TOL",
    "VISEME_TRACK_RDP_WARN",
    "VISEME_TRACK_SPAN_TOL_S",
    "VISEME_TRACK_UNUSED_MAX",
    # project-bible gate (universal-ai-film model, 2026-12-10).
    "project_bible_plan",
    "project_bible_check",
    "project_bible_report",
    "project_bible_text",
    "project_bible_coverage",
    "PROJECT_BIBLE_GUARANTEES",
    "PROJECT_BIBLE_STAGES",
    "PROJECT_BIBLE_APPROVAL_STAGES",
    "PROJECT_BIBLE_STAGE_STATUSES",
    "PROJECT_BIBLE_ANCHOR_MIN",
    # audio-health gate (soundcraft model, 2026-12-10).
    "audio_health_plan",
    "audio_health_check",
    "audio_health_report",
    "audio_health_text",
    "audio_health_coverage",
    "AUDIO_HEALTH_GUARANTEES",
    "AUDIO_HEALTH_LUFS",
    "AUDIO_HEALTH_TRUE_PEAK_MAX_DB",
    "AUDIO_HEALTH_SAMPLE_RATES",
    "AUDIO_HEALTH_DC_OFFSET_MAX",
    "AUDIO_HEALTH_SILENCE_WARN_S",
    "AUDIO_HEALTH_SILENCE_MAX_S",
    "AUDIO_HEALTH_BALANCE_MAX_DB",
    "AUDIO_HEALTH_BOUNCE_LUFS_TOL",
    # word-alignment gate (sherpa-onnx model, 2026-12-10).
    "word_alignment_plan",
    "word_alignment_check",
    "word_alignment_report",
    "word_alignment_text",
    "word_alignment_coverage",
    "WORD_ALIGNMENT_GUARANTEES",
    "WORD_ALIGNMENT_SAMPLE_RATES",
    "WORD_ALIGNMENT_CONF_MEAN_MIN",
    "WORD_ALIGNMENT_CONF_READY",
    "WORD_ALIGNMENT_CONF_TOKEN_WARN",
    "WORD_ALIGNMENT_GAP_WARN_S",
    "WORD_ALIGNMENT_GAP_MAX_S",
    "WORD_ALIGNMENT_WORD_MIN_S",
    "WORD_ALIGNMENT_WORD_MAX_S",
    "WORD_ALIGNMENT_EDGE_WARN_S",
    "WORD_ALIGNMENT_SPAN_MIN",
    "WORD_ALIGNMENT_END_TOL_S",
    # loudnorm-job gate (ffmpeg-normalize model, 2026-12-10).
    "loudnorm_job_plan",
    "loudnorm_job_check",
    "loudnorm_job_report",
    "loudnorm_job_text",
    "loudnorm_job_coverage",
    "LOUDNORM_JOB_GUARANTEES",
    "LOUDNORM_JOB_MODES",
    "LOUDNORM_JOB_STATUSES",
    "LOUDNORM_JOB_SAMPLE_RATES",
    "LOUDNORM_JOB_TARGET_LUFS",
    "LOUDNORM_JOB_PUBLISH_LUFS",
    "LOUDNORM_JOB_TRUE_PEAK_MAX_DB",
    "LOUDNORM_JOB_LRA",
    "LOUDNORM_JOB_SKIP_TOL_LU",
    "LOUDNORM_JOB_OUTPUT_TOL_LU",
    "LOUDNORM_JOB_OUTPUT_WARN_LU",
    "LOUDNORM_JOB_GAIN_TOL_DB",
    "LOUDNORM_JOB_GAIN_WARN_DB",
    "LOUDNORM_JOB_PEAK_TOL_DB",
    # tiled-upscale gate (Real-ESRGAN model, 2026-12-10).
    "tiled_upscale_plan",
    "tiled_upscale_check",
    "tiled_upscale_report",
    "tiled_upscale_text",
    "tiled_upscale_coverage",
    "TILED_UPSCALE_GUARANTEES",
    "TILED_UPSCALE_STATUSES",
    "TILED_UPSCALE_SCALE_MAX",
    "TILED_UPSCALE_TILE_MIN",
    "TILED_UPSCALE_PAD_WARN",
    "TILED_UPSCALE_PRE_PAD_MAX",
    "TILED_UPSCALE_SEAM_WARN",
    "TILED_UPSCALE_SEAM_MAX",
    "TILED_UPSCALE_LARGE_SOURCE",
    "TILED_UPSCALE_TILE_OUT_WARN",
    # palette gate (color-analysis-tool model, 2026-12-10).
    "palette_plan",
    "palette_check",
    "palette_report",
    "palette_text",
    "palette_coverage",
    "palette_oklab",
    "PALETTE_GUARANTEES",
    "PALETTE_ROLES",
    "PALETTE_MIN_COLORS",
    "PALETTE_MAX_COLORS",
    "PALETTE_SHARE_TOL",
    "PALETTE_DISTINCT_MIN",
    "PALETTE_DISTINCT_WARN",
    "PALETTE_TEXT_CONTRAST_MIN",
    "PALETTE_ACCENT_CONTRAST_MIN",
    "PALETTE_SPREAD_MIN",
    "PALETTE_SPREAD_WARN",
    "PALETTE_MEASURED_WARN",
    "PALETTE_MEASURED_MAX",
    # panorama stitch gate (stitching model, 2026-12-10).
    "stitch_plan",
    "stitch_check",
    "stitch_report",
    "stitch_text",
    "stitch_coverage",
    "stitch_coverage_fraction",
    "STITCH_GUARANTEES",
    "STITCH_STATUSES",
    "STITCH_MIN_SOURCES",
    "STITCH_OVERLAP_MIN",
    "STITCH_OVERLAP_WARN",
    "STITCH_REPROJ_WARN_PX",
    "STITCH_REPROJ_MAX_PX",
    "STITCH_SEAM_DIFF_WARN",
    "STITCH_SEAM_DIFF_MAX",
    "STITCH_BLEND_MIN_PX",
    "STITCH_BLEND_WARN_PX",
    "STITCH_COVERAGE_MIN",
    # SVG export gate (svgo model, 2026-12-10).
    "svg_export_plan",
    "svg_export_check",
    "svg_export_report",
    "svg_export_text",
    "svg_export_coverage",
    "svg_export_savings_fraction",
    "SVG_EXPORT_GUARANTEES",
    "SVG_EXPORT_STATUSES",
    "SVG_EXPORT_SAFE_PLUGINS",
    "SVG_EXPORT_RISKY_PLUGINS",
    "SVG_EXPORT_SAVINGS_WARN",
    "SVG_EXPORT_RENDER_DIFF_WARN",
    "SVG_EXPORT_RENDER_DIFF_MAX",
    "SVG_EXPORT_ELEMENT_DROP_WARN",
    # texture atlas gate (PyTexturePacker model, 2026-12-10).
    "texture_atlas_pack",
    "texture_atlas_occupancy",
    "texture_atlas_plan",
    "texture_atlas_check",
    "texture_atlas_report",
    "texture_atlas_text",
    "texture_atlas_coverage",
    "TEXTURE_ATLAS_GUARANTEES",
    "TEXTURE_ATLAS_STATUSES",
    "TEXTURE_ATLAS_MAX_SIDE",
    "TEXTURE_ATLAS_MAX_PADDING",
    "TEXTURE_ATLAS_MIN_SPRITES",
    "TEXTURE_ATLAS_OCCUPANCY_WARN",
    "TEXTURE_ATLAS_OCCUPANCY_MIN",
    # ARAP deform gate (as-rigid-as-possible model, 2026-12-10).
    "arap_grid_mesh",
    "arap_deform",
    "arap_plan",
    "arap_check",
    "arap_report",
    "arap_text",
    "arap_coverage",
    "ARAP_GUARANTEES",
    "ARAP_STATUSES",
    "ARAP_MIN_VERTICES",
    "ARAP_MIN_HANDLES",
    "ARAP_HANDLE_TOL",
    "ARAP_STRAIN_WARN",
    "ARAP_STRAIN_MAX",
    "ARAP_MEAN_STRAIN_WARN",
    "ARAP_MEAN_STRAIN_MAX",
    "ARAP_AREA_WARN",
    "ARAP_AREA_MAX",
    # shape morph gate (flubber model, 2026-12-10).
    "morph_resample",
    "morph_shapes",
    "morph_plan",
    "morph_check",
    "shot_sheet_check",
    "shot_sheet_coverage",
    "shot_sheet_plan",
    "shot_sheet_report",
    "shot_sheet_schedule",
    "shot_sheet_text",
    "sprite_manifest_check",
    "sprite_manifest_compile",
    "sprite_manifest_coverage",
    "sprite_manifest_plan",
    "sprite_manifest_report",
    "sprite_manifest_text",
    "SPRITE_MANIFEST_GUARANTEES",
    "SPRITE_MANIFEST_STATUSES",
    # Arabic font QA gate (fontspector/fontbakery/shaperglot
    # model, 2026-12-10).
    "font_qa_probe",
    "font_qa_required",
    "font_qa_plan",
    "font_qa_check",
    "font_qa_report",
    "font_qa_text",
    "font_qa_coverage",
    "FONT_QA_GUARANTEES",
    "FONT_QA_STATUSES",
    "FONT_QA_SHAPING_FEATURES",
    "FONT_QA_MARK_FEATURES",
    "FONT_QA_UPEM_COMMON",
    # Caption QA gate (caption-qa/subtitle-validator model,
    # 2026-12-10).
    "caption_qa_parse",
    "caption_qa_plan",
    "caption_qa_check",
    "caption_qa_report",
    "caption_qa_text",
    "caption_qa_coverage",
    "CAPTION_QA_GUARANTEES",
    "CAPTION_QA_STATUSES",
    "CAPTION_QA_FORMATS",
    "CAPTION_QA_CPS_WARN",
    "CAPTION_QA_CPS_MAX",
    "CAPTION_QA_LINE_MAX",
    # Arabic spelling margin gate (tinyfix-ar model,
    # 2026-12-10).
    "arabic_spell_distance",
    "arabic_spell_candidates",
    "arabic_spell_fix",
    "arabic_spell_plan",
    "arabic_spell_check",
    "arabic_spell_report",
    "arabic_spell_text",
    "arabic_spell_coverage",
    "ARABIC_SPELL_GUARANTEES",
    "ARABIC_SPELL_STATUSES",
    "ARABIC_SPELL_MARGIN",
    "ARABIC_SPELL_MAX_COST",
    "ARABIC_SPELL_CHANGED_MAX",
    # Grade-to-LUT gate (scenario-video-color-grade model,
    # 2026-12-10).
    "grade_lut_pixel",
    "grade_lut_compile",
    "grade_lut_parse",
    "grade_lut_apply",
    "grade_lut_measure",
    "grade_lut_plan",
    "grade_lut_check",
    "grade_lut_report",
    "grade_lut_text",
    "grade_lut_coverage",
    "GRADE_LUT_GUARANTEES",
    "GRADE_LUT_STATUSES",
    "GRADE_LUT_SIZES",
    "GRADE_LUT_DEFAULT_SIZE",
    "GRADE_LUT_CLIP_MAX",
    # Auto-grade gate (fullgrade model, 2026-12-10).
    "auto_grade_measure",
    "auto_grade_correct",
    "auto_grade_plan",
    "auto_grade_check",
    "auto_grade_report",
    "auto_grade_text",
    "auto_grade_coverage",
    "AUTO_GRADE_GUARANTEES",
    "AUTO_GRADE_STATUSES",
    "AUTO_GRADE_MIN_SAMPLES",
    "AUTO_GRADE_CAST_MAX",
    # Word-caption gate (lattifai-captions model, 2026-12-10).
    "word_caption_compile",
    "word_caption_parse_vtt",
    "word_caption_plan",
    "word_caption_check",
    "word_caption_report",
    "word_caption_text",
    "word_caption_coverage",
    "WORD_CAPTION_GUARANTEES",
    "WORD_CAPTION_STATUSES",
    "WORD_CAPTION_MIN_WORDS",
    "WORD_CAPTION_DRIFT_MAX_S",
    "morph_report",
    "morph_text",
    "morph_coverage",
    "MORPH_GUARANTEES",
    "MORPH_STATUSES",
    "MORPH_MIN_POINTS",
    "MORPH_MIN_FRAMES",
    "MORPH_ENDPOINT_TOL",
    "MORPH_ENDPOINT_WARN",
    "MORPH_AREA_MIN",
    "MORPH_AREA_WARN",
    "MORPH_STEP_WARN",
    "MORPH_STEP_MAX",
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
    "frozen_frames": ("error", "run of >= 12 identical frames"),
    "caption_safe": ("warning", "text outside the 9:16 safe box"),
    "subtitle_zone": ("warning", "subtitle outside the 80-95% band"),
    "caption_band": ("warning", "overlay intrudes into the caption band"),
    "subject_too_small": ("warning", "subject under 60% of frame width"),
    "subject_unit_too_small": ("warning", "subject unit under 20 px"),
    "three_question": ("warning", "shot fails the what/doing/understand test"),
    "readability_trap": ("warning", "known visual-readability trap"),
    # Cinema house rules (port of the cinema skill, 2026-12-08).
    "cinema_camera_move": ("error", "no camera move / bad move kind / orbit out of 10-40 deg"),
    "cinema_parallax": ("warning", "fewer than two depth layers — no parallax"),
    "cinema_text_in_frame": ("error", "on-screen text leaves the frame at a probe time"),
    "cinema_one_idea": ("warning", "elements revealed all at once"),
    "cinema_light": ("error", "no key light"),
    "cinema_light_haze": ("warning", "no haze/mist for the subject to sit in"),
    "cinema_grain": ("warning", "finish grain above 0.05"),
    "cinema_bloom": ("warning", "flat/uniform glow instead of a thin edge"),
    "cinema_label_square": ("warning", "callout label not square to camera"),
    "cinema_duration": ("warning", "duration outside the shot kind's range"),
    # Studio review loop (OpenVideoHarness model, 2026-12-08).
    "studio_review": ("error", "studio review blocker: note, checklist, "
                      "fresh-context point, vh failure or mix"),
}

SAFE_MARGIN = 0.05          # 5% of frame width/height
MIN_SHOT_SECONDS = 0.5     # a shot shorter than this is too fast
DEAD_TIME_SECONDS = 3.0     # a static shot longer than this is dead time
MIN_CONTRAST = 4.5          # WCAG AA for normal text
READ_CHARS_PER_SECOND = 15.0
CHAR_WIDTH_FACTOR = 0.6     # average glyph width as a fraction of font size

# --- v2 measurement numbers (from the studied film skills) --------------
FROZEN_FRAMES_FAIL = 12      # frozen span >= 12 frames = fail
FREEZE_PROBE_THRESHOLD = 0.003  # mean pixel diff (0..1) at/below = frozen
FREEZE_PROBE_GAP_S = 0.8     # freeze-probe compares frames 0.8 s apart
SEEK_GATE_TOLERANCE = 0.0    # seek-gate mean pixel diff: 0 = pixel-exact
SAFE_CLEAR_TOP = 120.0       # px clear at the top (1080x1920 ref)
SAFE_CLEAR_BOTTOM = 320.0    # px clear at the bottom
SAFE_CLEAR_RIGHT = 120.0     # px clear at the right
SUBTITLE_ZONE_TOP = 0.80     # subtitle zone: 80-95% of frame height
SUBTITLE_ZONE_BOTTOM = 0.95
SUBJECT_MIN_WIDTH_FRACTION = 0.60   # subject >= 60% of frame width
SUBJECT_MIN_UNIT_PX = 20.0   # subject's smallest unit >= 20 px
REACTION_FRAMES_BEFORE = 3   # reactions land 0-3 frames BEFORE their word
AUDIO_PRESENT_MIN_CORR = 0.7   # render/source correlation: present
AUDIO_MISSING_MAX_CORR = 0.2   # ... at/below: missing
# Overlay roles that must stay out of the caption band.
CAPTION_BAND_ROLES = ("panel", "overlay", "lower-third", "big-word",
                      "opener", "journey", "title-card", "end-card")
# Film-gate numbers: fast-motion frames red/yellow, empty mid-film
# frames, blue-purple share of the frame.
FILM_GATE_FAST_MOTION_RED = 0.035
FILM_GATE_FAST_MOTION_YELLOW = 0.06
FILM_GATE_EMPTY_SECONDS_RED = 0.3
FILM_GATE_BLUE_PURPLE_RED = 0.30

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
    role: str = ""              # "subtitle"/"caption"/"subject"/overlay
                                # role (see CAPTION_BAND_ROLES); "" = plain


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


def _check_shot(board, shot, start_s, end_s, layers,
                shot_tests=None, frozen_signatures=None, fps=30) -> list:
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

    # readability traps: patterns in description/notes without their fix.
    findings.extend(check_readability_traps(shot, start_s, end_s))

    # frozen_frames: runs of >= 12 identical frames in this shot.
    if frozen_signatures and shot.shot_id in frozen_signatures:
        for f0, f1, length in detect_frozen_spans(
                frozen_signatures[shot.shot_id]):
            findings.append(Finding(
                "frozen_frames", "error",
                start_s + f0 / float(fps), start_s + (f1 + 1) / float(fps),
                shot.shot_id,
                f"{length} identical frames (frames {f0}-{f1}) — dead picture",
                "Cut the frozen stretch or add motion so the picture "
                "changes every frame.",
            ))

    # three_question: what is it / what is it doing / what does the
    # viewer understand — from the caller's per-shot answers.
    if shot_tests and shot.shot_id in shot_tests:
        test = shot_tests[shot.shot_id]
        if isinstance(test, dict):
            subject = test.get("subject")
            action = test.get("action")
            understanding = test.get("understanding")
        else:
            subject, action, understanding = test
        result = three_question_test(subject, action, understanding)
        for failure in result["failures"]:
            findings.append(Finding(
                "three_question", "warning", start_s, end_s, shot.shot_id,
                failure,
                "Name the subject in one everyday word, give it the "
                "subtitle's verb, and state what the viewer learns.",
            ))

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
        # caption_band: overlay components must stay out of the caption
        # band (the bottom-clearance zone subtitles live in).
        if getattr(layer, "role", "") in CAPTION_BAND_ROLES:
            band_top = caption_band_top(height)
            if layer.y + layer.h > band_top:
                findings.append(Finding(
                    "caption_band", "warning", start_s, end_s, layer.layer_id,
                    f"overlay reaches y={layer.y + layer.h:.0f}, inside the "
                    f"caption band (top y={band_top:.0f})",
                    "Lift the overlay above the caption band, or make it "
                    "a subtitle.",
                ))
        # subject size: >= 60% of frame width, smallest unit >= 20 px.
        if getattr(layer, "role", "") == "subject":
            if layer.w < SUBJECT_MIN_WIDTH_FRACTION * width:
                findings.append(Finding(
                    "subject_too_small", "warning", start_s, end_s,
                    layer.layer_id,
                    f"subject is {layer.w:.0f}px wide, under 60% of the "
                    f"{width:.0f}px frame",
                    "Size the subject first — it must fill at least 60% "
                    "of the frame width.",
                ))
            if min(layer.w, layer.h) < SUBJECT_MIN_UNIT_PX:
                findings.append(Finding(
                    "subject_unit_too_small", "warning", start_s, end_s,
                    layer.layer_id,
                    f"subject's smallest unit is "
                    f"{min(layer.w, layer.h):.0f}px, under the 20px minimum",
                    "Enlarge the subject until its smallest readable unit "
                    "is at least 20px.",
                ))
        if layer.kind != "text":
            continue
        # caption_safe: 9:16 safe box (portrait frames only).
        if height > width:
            bx, by, bw, bh = caption_safe_box(width, height)
            if (layer.x < bx or layer.y < by
                    or layer.x + layer.w > bx + bw
                    or layer.y + layer.h > by + bh):
                findings.append(Finding(
                    "caption_safe", "warning", start_s, end_s, layer.layer_id,
                    f"text leaves the 9:16 safe box "
                    f"({bx:.0f},{by:.0f} {bw:.0f}x{bh:.0f})",
                    "Keep text inside the 900x1400 safe centre "
                    "(top ~120px, bottom ~320px, right ~120px clear).",
                ))
        # subtitle_zone: subtitle/caption layers live in 80-95% height.
        if getattr(layer, "role", "") in ("subtitle", "caption"):
            z0, z1 = subtitle_zone(height)
            if layer.y < z0 or layer.y + layer.h > z1:
                findings.append(Finding(
                    "subtitle_zone", "warning", start_s, end_s, layer.layer_id,
                    f"subtitle spans y={layer.y:.0f}-{layer.y + layer.h:.0f}, "
                    f"outside the subtitle zone y={z0:.0f}-{z1:.0f} "
                    f"(80-95% of frame height)",
                    "Move the subtitle into the 80-95% vertical band and "
                    "keep everything else above it.",
                ))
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


# ------------------------------------------------------------------ v2
# Measurement / verification follow-ups from the studied film skills.
# All own implementation from the published numbers/rules; no code
# copied from the studied repos.

def detect_frozen_spans(signatures, tolerance=0.0,
                        min_frames=FROZEN_FRAMES_FAIL):
    """Runs of (near-)identical frames in a per-frame signature list.

    ``signatures`` is one number (or hashable) per frame, e.g. the
    frame's mean brightness. A run counts consecutive frames whose
    signature differs from the previous frame's by at most
    ``tolerance``. Returns ``[(start_frame, end_frame, length), ...]``
    for runs of at least ``min_frames`` frames (default 12 = fail).
    """
    spans = []
    n = len(signatures)
    if n == 0:
        return spans
    run_start = 0
    for i in range(1, n + 1):
        same = False
        if i < n:
            a, b = signatures[i - 1], signatures[i]
            try:
                same = abs(float(a) - float(b)) <= float(tolerance)
            except (TypeError, ValueError):
                same = a == b
        if not same:
            length = i - run_start
            if length >= min_frames:
                spans.append((run_start, i - 1, length))
            run_start = i
    return spans


def subtitle_zone(height):
    """Subtitle zone: vertical 80-95% of the frame height.

    Returns ``(y_top, y_bottom)`` in frame pixels.
    """
    return (SUBTITLE_ZONE_TOP * float(height),
            SUBTITLE_ZONE_BOTTOM * float(height))


def caption_band_top(height):
    """Top edge of the caption band (bottom-clearance zone), in px.

    The band runs from here to the bottom of the frame; overlays
    must stay above it. At 1920 px tall the band top is y=1600
    (bottom 320 px clear).
    """
    return float(height) - SAFE_CLEAR_BOTTOM * (float(height) / 1920.0)


# --- three-question shot test -------------------------------------------
GENERIC_SUBJECTS = {
    "dots", "lines", "something", "stuff", "things", "a thing",
    "shapes", "marks", "some dots", "a few lines", "some lines",
    "a few dots", "some shapes",
}
NO_ACTION = {
    "nothing", "none", "static", "nothing happens", "sits there",
    "just sits there", "is there",
}


def three_question_test(subject, action, understanding):
    """The three-question test, per shot, subtitles + small print hidden.

    Q1 what IS this (one everyday word — "some dots"/"a few lines"
    FAILS unless it is a named calibrated instrument)?
    Q2 what is it DOING (one verb = the subtitle's verb)?
    Q3 what does the viewer therefore understand (one sentence,
    different from the last shot)?
    Returns ``{q1_what, q2_doing, q3_understand, passed, failures}``.
    """
    failures = []
    s = (subject or "").strip()
    q1 = bool(s) and s.lower() not in GENERIC_SUBJECTS
    if not q1:
        failures.append(
            "what-is-it: no named everyday subject "
            f"(got {subject!r}) — 'some dots' / 'a few lines' fails")
    a = (action or "").strip()
    q2 = bool(a) and a.lower() not in NO_ACTION
    if not q2:
        failures.append(
            "what-is-it-doing: no verb for what the subject does "
            f"(got {action!r})")
    u = (understanding or "").strip()
    q3 = bool(u) and u.lower() != s.lower()
    if not q3:
        failures.append(
            "what-does-the-viewer-understand: no sentence of its own "
            f"(got {understanding!r})")
    return {"q1_what": q1, "q2_doing": q2, "q3_understand": q3,
            "passed": not failures, "failures": failures}


# --- render-and-correlate audio-presence check --------------------------
def audio_presence_correlation(rendered, source, sr=8000, max_lag_s=1.0):
    """Correlate rendered audio against its source (mono, 8 kHz).

    Best lag within +/-``max_lag_s`` (default 1.0 s — the original
    presence-check window; pass 6.0 for the karaoke-studio alignment
    window via ``beat_sync.align_waveforms``). Returns
    ``{correlation, lag_s, gain}``; ~0.9 = present, ~0.0 = missing.
    ``gain`` is the least-squares gain of the rendered track against
    the source at the best lag. The correlation core lives in
    ``beat_sync.align_waveforms`` (single implementation); this stays
    the presence-check front end with its 3-key contract.
    """
    from beat_sync import align_waveforms

    res = align_waveforms(source, rendered, sr, max_lag_s=max_lag_s)
    return {"correlation": res["correlation"], "lag_s": res["lag_s"],
            "gain": res["gain"]}


def check_audio_presence(rendered, source, sr=8000):
    """Verdict on whether the rendered audio carries the source.

    ``present`` when correlation >= 0.7, ``missing`` when <= 0.2,
    otherwise ``weak``. Returns the correlation dict plus
    ``verdict`` and ``present``.
    """
    res = audio_presence_correlation(rendered, source, sr=sr)
    corr = res["correlation"]
    if corr >= AUDIO_PRESENT_MIN_CORR:
        verdict = "present"
    elif corr <= AUDIO_MISSING_MAX_CORR:
        verdict = "missing"
    else:
        verdict = "weak"
    return {**res, "verdict": verdict, "present": verdict == "present"}


# --- freeze probe --------------------------------------------------------
def freeze_probe(frame_a, frame_b, threshold=FREEZE_PROBE_THRESHOLD):
    """Two frames: frozen when their mean pixel diff is <= threshold.

    Frames are array-likes in [0, 1] (uint8 0..255 is scaled down).
    Returns ``{frozen, mean_diff}``.
    """
    a = np.asarray(frame_a, dtype=np.float64)
    b = np.asarray(frame_b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"freeze_probe: shape mismatch {a.shape} vs {b.shape}")
    if a.size and float(np.max(np.abs(a))) > 1.0:
        a = a / 255.0
    if b.size and float(np.max(np.abs(b))) > 1.0:
        b = b / 255.0
    diff = float(np.mean(np.abs(a - b))) if a.size else 0.0
    return {"frozen": diff <= threshold, "mean_diff": round(diff, 6)}


def freeze_probe_pair(frames, fps, t, gap_s=FREEZE_PROBE_GAP_S):
    """Freeze-probe at time ``t``: frames ``t`` and ``t + 0.8 s``.

    ``frames`` is a list of frame arrays (index = frame number).
    Returns the probe dict plus ``t``, ``frame_a`` and ``frame_b``.
    """
    i = int(round(float(t) * fps))
    j = int(round((float(t) + gap_s) * fps))
    if i < 0 or j >= len(frames):
        raise ValueError(
            f"freeze_probe_pair: frames {i}/{j} out of range "
            f"(have {len(frames)} frames)")
    res = freeze_probe(frames[i], frames[j])
    return {"t": float(t), "frame_a": i, "frame_b": j, **res}


# --- seek gates (motion-stack G1/G2/G3) ----------------------------------
# Determinism contract for a frame renderer: every frame is a pure
# function of time, so the same time rendered twice, in any order, or
# from a cold start must give the same pixels. *render_frame* is a
# callable ``t -> frame array``; frames are compared with
# :func:`freeze_probe` (mean pixel diff in [0, 1]).
def seek_gate_g1(render_frame, times, tolerance=SEEK_GATE_TOLERANCE):
    """G1 — same frame twice: render each time twice, pixels must match.

    Returns ``{gate, pass, worst_time, worst_diff, diffs}``.
    """
    diffs = {}
    worst_t, worst = None, 0.0
    for t in times:
        d = freeze_probe(render_frame(float(t)),
                         render_frame(float(t)))["mean_diff"]
        diffs[float(t)] = d
        if d > worst:
            worst, worst_t = d, float(t)
    return {"gate": "G1", "pass": worst <= float(tolerance),
            "worst_time": worst_t, "worst_diff": worst, "diffs": diffs}


def seek_gate_g2(render_frame, times, tolerance=SEEK_GATE_TOLERANCE):
    """G2 — order independent: forward order vs reverse order match.

    Renders every time once forward and once in reverse order, then
    compares the two renders of each time. Returns the G1-shaped dict.
    """
    fwd = [render_frame(float(t)) for t in times]
    rev = [render_frame(float(t)) for t in reversed(list(times))]
    diffs = {}
    worst_t, worst = None, 0.0
    for t, a, b in zip(times, fwd, reversed(rev)):
        d = freeze_probe(a, b)["mean_diff"]
        diffs[float(t)] = d
        if d > worst:
            worst, worst_t = d, float(t)
    return {"gate": "G2", "pass": worst <= float(tolerance),
            "worst_time": worst_t, "worst_diff": worst, "diffs": diffs}


def seek_gate_g3(render_frame, cold_render_frame, times,
                 tolerance=SEEK_GATE_TOLERANCE):
    """G3 — cold equals warm: a fresh renderer must match the warm one.

    *cold_render_frame* is a second callable built the same way as
    *render_frame* but never called before (fresh page / fresh process).
    Pass ``None`` to skip the gate (``pass`` is then ``None``).
    Returns the G1-shaped dict.
    """
    if cold_render_frame is None:
        return {"gate": "G3", "pass": None,
                "note": "no cold renderer supplied",
                "worst_time": None, "worst_diff": 0.0, "diffs": {}}
    diffs = {}
    worst_t, worst = None, 0.0
    for t in times:
        d = freeze_probe(render_frame(float(t)),
                         cold_render_frame(float(t)))["mean_diff"]
        diffs[float(t)] = d
        if d > worst:
            worst, worst_t = d, float(t)
    return {"gate": "G3", "pass": worst <= float(tolerance),
            "worst_time": worst_t, "worst_diff": worst, "diffs": diffs}


def seek_gates(render_frame, times, cold_render_frame=None,
               tolerance=SEEK_GATE_TOLERANCE):
    """Run the G1/G2/G3 determinism gates on a frame renderer.

    Returns ``{g1, g2, g3, ok}`` — ``ok`` is True only when every
    gate that ran passes (a skipped G3 does not fail the run).
    Passing proves repeatability, not correctness: still look at the
    stills (contact sheet) before calling the render good.
    """
    g1 = seek_gate_g1(render_frame, times, tolerance)
    g2 = seek_gate_g2(render_frame, times, tolerance)
    g3 = seek_gate_g3(render_frame, cold_render_frame, times, tolerance)
    ok = bool(g1["pass"]) and bool(g2["pass"]) and g3["pass"] is not False
    return {"g1": g1, "g2": g2, "g3": g3, "ok": ok}



# --- pops / loop seam (frame-motion model, from scratch) ------------------
def detect_pops(frame_diffs, factor=4.0, min_diff=0.02, window=5):
    """Flag frame-diff spikes: a pop/flash the eye catches as a glitch.

    *frame_diffs* is the mean pixel diff between consecutive frames.
    Index ``i`` (the transition into frame ``i+1``) is a pop when its
    diff exceeds *factor* times the median of its neighbours within
    *window* (excluding itself) and is at least *min_diff* — so a hard
    cut on a beat still flags (caller tags on/off-beat), while steady
    fast motion does not. Returns ``[{index, diff, neighbour_median,
    ratio}]``; bad inputs raise ValueError.
    """
    diffs=[float(d) for d in frame_diffs]
    if factor<=1 or min_diff<0 or window<1:
        raise ValueError("factor>1, min_diff>=0, window>=1 required")
    if any(d<0 for d in diffs):
        raise ValueError("frame diffs must be >= 0")
    out=[]
    for i,d in enumerate(diffs):
        neigh=[diffs[j] for j in range(max(0,i-window),min(len(diffs),i+window+1)) if j!=i]
        if not neigh or d<min_diff:
            continue
        med=float(np.median(neigh))
        if d>factor*med:
            out.append({"index":i,"diff":d,"neighbour_median":med,
                        "ratio":(d/med if med>0 else float("inf"))})
    return out


def loop_seam(first_frame, last_frame, prev_frame=None, next_frame=None,
              tolerance=SEEK_GATE_TOLERANCE):
    """Loop seam check: position (last vs first) and velocity match.

    Position diff is ``freeze_probe(last, first)``; when *prev_frame*
    (frame before last) and *next_frame* (frame after first, i.e. the
    loop's second frame) are given, velocity diff compares the step
    into the seam with the step out of it. Returns ``{pass,
    position_diff, velocity_diff}`` (velocity None when not supplied).
    """
    pos=freeze_probe(last_frame, first_frame)["mean_diff"]
    vel=None
    if prev_frame is not None and next_frame is not None:
        step_in=freeze_probe(prev_frame, last_frame)["mean_diff"]
        step_out=freeze_probe(first_frame, next_frame)["mean_diff"]
        vel=abs(step_in-step_out)
    ok=pos<=float(tolerance) and (vel is None or vel<=float(tolerance))
    return {"pass":bool(ok),"position_diff":pos,"velocity_diff":vel}


# --- two loop kinds + loopcheck (motion-launch-videos model, from scratch) -
# A looping reel closes in one of two ways. A *hold* loop ends on a still
# copy of frame 0 (the lockup): loopcheck requires every pixel of the
# seam to match and the tail to be still. A *cycle* loop never stops
# (spinning ring, breathing mascot, scrolling landscape): every periodic
# motion runs a whole number of cycles, so each period must divide the
# loop length in frames evenly, and loopcheck requires the seam to be
# as smooth as any other instant (seam diff within LOOP_SEAM_FACTOR
# times the largest step between consecutive frames).
LOOP_KINDS = ("hold", "cycle")
LOOP_SEAM_FACTOR = 1.0  # a cycle seam may be at most 1x the roughest step


def loop_plan(kind, duration_s, fps=30, periods_frames=(),
              hold_frames=1, seam_factor=LOOP_SEAM_FACTOR):
    """Plan a looping film: which kind of loop it is and how it closes.

    ``kind`` is ``"hold"`` or ``"cycle"``. ``duration_s`` and ``fps``
    fix the loop length in frames (at least 2). For a cycle loop,
    ``periods_frames`` lists each periodic motion's period in frames
    and every period must divide the loop length evenly (a whole
    number of cycles per loop). For a hold loop, ``hold_frames`` is
    how many frames at the end are the still lockup (each equal to
    frame 0). ``seam_factor`` (>= 1.0) relaxes the cycle seam rule:
    the seam may be at most that many times the roughest ordinary
    step. Returns a JSON-able plan dict; bad inputs raise
    ValueError.
    """
    if kind not in LOOP_KINDS:
        raise ValueError(f"loop kind must be one of {LOOP_KINDS}")
    duration_s = float(duration_s)
    fps = float(fps)
    if duration_s <= 0 or fps <= 0:
        raise ValueError("duration_s and fps must be positive")
    frames = int(round(duration_s * fps))
    if frames < 2:
        raise ValueError("loop must be at least 2 frames")
    seam_factor = float(seam_factor)
    if seam_factor < 1.0:
        raise ValueError("seam_factor must be >= 1.0")
    periods = [int(p) for p in periods_frames]
    if kind == "cycle":
        for p in periods:
            if p < 1:
                raise ValueError("periods_frames must be positive")
            if frames % p:
                raise ValueError(
                    f"period {p} does not divide loop length {frames}: "
                    "a cycle motion must run a whole number of cycles")
    else:
        if periods:
            raise ValueError("periods_frames is for cycle loops only")
    hold_frames = int(hold_frames)
    if kind == "hold":
        if hold_frames < 1 or hold_frames > frames:
            raise ValueError("hold_frames must be within 1..frames")
    return {"kind": kind, "duration_s": duration_s, "fps": fps,
            "frames": frames, "periods_frames": periods,
            "hold_frames": hold_frames if kind == "hold" else 0,
            "seam_factor": seam_factor}


def loopcheck(frames, plan):
    """Check a rendered loop against its plan (the ``loopcheck`` gate).

    ``frames`` is the loop's frames in order (frame 0 first, the last
    frame is the one before the wrap back to frame 0); its length must
    equal ``plan["frames"]``. For a hold loop the last frame must match
    frame 0 pixel-exactly, the step into the last frame must be zero
    (the film ends still), and the last ``hold_frames`` frames must
    all equal frame 0. For a cycle loop the seam diff (last -> first)
    and the velocity jump (|step in - step out|) must each stay within
    ``seam_factor`` times the largest step between consecutive frames
    (or be zero when the film is otherwise still) — the seam must be
    as smooth as any other instant. Returns
    ``{"pass", "kind", "frames", "seam_diff", "median_step",
    "max_step", "position_diff", "velocity_diff", "hold_tail_ok",
    "failures"}``; a frame-count mismatch raises ValueError.
    """
    frames = list(frames)
    n = len(frames)
    if n < 2:
        raise ValueError("loopcheck needs at least 2 frames")
    if n != int(plan["frames"]):
        raise ValueError(
            f"loopcheck got {n} frames, plan says {plan['frames']}")
    kind = plan["kind"]
    if kind == "cycle":
        for p in plan["periods_frames"]:
            if n % int(p):
                raise ValueError(
                    f"period {p} does not divide loop length {n}")
    steps = [freeze_probe(frames[i], frames[i + 1])["mean_diff"]
             for i in range(n - 1)]
    seam = freeze_probe(frames[-1], frames[0])["mean_diff"]
    median_step = float(np.median(steps))
    max_step = float(max(steps))
    failures = []
    position_diff = None
    velocity_diff = None
    hold_tail_ok = None
    if kind == "hold":
        position_diff = seam
        velocity_diff = steps[-1]
        tail = frames[-int(plan["hold_frames"]):]
        hold_tail_ok = all(
            freeze_probe(t, frames[0])["mean_diff"] == 0.0 for t in tail)
        if position_diff != 0.0:
            failures.append(
                f"hold seam not pixel-exact: last vs first diff "
                f"{position_diff}")
        if velocity_diff != 0.0:
            failures.append(
                f"hold loop still moving into the last frame: "
                f"step {velocity_diff}")
        if not hold_tail_ok:
            failures.append(
                f"hold tail of {plan['hold_frames']} frames is not "
                "a still copy of frame 0")
    else:
        limit = max_step * float(plan["seam_factor"])
        velocity_diff = abs(steps[-1] - steps[0])
        if seam > limit:
            failures.append(
                f"cycle seam {seam} rougher than {limit} "
                f"(roughest step {max_step} x {plan['seam_factor']})")
        if velocity_diff > limit:
            failures.append(
                f"cycle velocity jumps at the seam: {velocity_diff} "
                f"over limit {limit}")
    return {"pass": not failures, "kind": kind, "frames": n,
            "seam_diff": seam, "median_step": round(median_step, 6),
            "max_step": round(max_step, 6),
            "position_diff": position_diff,
            "velocity_diff": velocity_diff,
            "hold_tail_ok": hold_tail_ok, "failures": failures}


# --- word-timed reaction window ------------------------------------------
def reaction_window(word_time_s, fps=30,
                    frames_before=REACTION_FRAMES_BEFORE):
    """Window a visual reaction must land in: 0-3 frames BEFORE its word.

    Returns ``(window_start_s, word_time_s)``.
    """
    return (float(word_time_s) - frames_before / float(fps),
            float(word_time_s))


def check_reaction(reaction_time_s, word_time_s, fps=30):
    """Is a reaction 0-3 frames before its word?

    Returns ``{on_time, offset_frames}`` where ``offset_frames`` is
    how many frames before the word the reaction lands (negative =
    after the word).
    """
    offset = (float(word_time_s) - float(reaction_time_s)) * float(fps)
    offset_frames = round(offset, 3)
    return {"on_time": 0.0 <= offset_frames <= REACTION_FRAMES_BEFORE,
            "offset_frames": offset_frames}


# --- readability traps ----------------------------------------------------
# Traps the verifier caught, as machine-checkable pattern/requirement
# pairs: when a shot's description/notes mention the pattern but not
# the requirement, the trap is flagged.
READABILITY_TRAPS = (
    {"id": "swing-two-ropes", "pattern": "swing", "requires": "two ropes",
     "message": "a swing needs TWO ropes to a wide plank or it reads "
                "as a hanging",
     "fix": "Draw two ropes from the seat to a wide plank."},
    {"id": "flag-period", "pattern": "flag", "requires": "period",
     "message": "flags must be period-correct",
     "fix": "Check the flag against the scene's period before drawing it."},
    {"id": "prop-recognisable", "pattern": "prop", "requires": "recognis",
     "message": "a foreground prop must be recognisable or gone",
     "fix": "Make the prop readable at final size, or remove it."},
    {"id": "golden-rim-inner", "pattern": "golden rim", "requires": "inner",
     "message": "golden rim is inner only, never an offset outer copy",
     "fix": "Keep the rim inside the silhouette; delete any offset "
            "outer copy."},
    {"id": "balcony-rails-legs", "pattern": "balcony", "requires": "legs",
     "message": "balcony rails at chest height cut through characters "
                "— raise the lens so rails cross legs",
     "fix": "Put the camera ~2.5 m up so the rails cross the "
            "characters' legs."},
    {"id": "painted-sign-unlit", "pattern": "sign", "requires": "unlit",
     "message": "painted signs lit by side sun go grey-blue — use "
                "unlit material",
     "fix": "Draw the sign with unlit material so it keeps its colour."},
)


def list_readability_traps():
    """The readability-trap checklist (copies, safe to hand out)."""
    return [dict(t) for t in READABILITY_TRAPS]


def check_readability_traps(shot, start_s, end_s):
    """Flag readability traps mentioned in a shot without their fix."""
    text = " ".join([getattr(shot, "description", "") or "",
                     getattr(shot, "notes", "") or ""]).lower()
    findings = []
    for trap in READABILITY_TRAPS:
        if trap["pattern"] in text and trap["requires"] not in text:
            findings.append(Finding(
                "readability_trap", "warning", start_s, end_s, shot.shot_id,
                f"{trap['id']}: {trap['message']}",
                trap["fix"],
            ))
    return findings


# --- film gate ------------------------------------------------------------
def check_film_gate(fast_motion_fraction, empty_seconds,
                    blue_purple_fraction):
    """Film-gate numbers: fast-motion frames, empty frames, blue-purple.

    Returns ``[{metric, value, level, message}]`` with level "red",
    "yellow" or "ok": fast-motion frames >= 6% red / >= 3.5% yellow;
    empty mid-film frames >= 0.3 s red; blue-purple frames >= 30% red.
    """
    out = []
    fm = float(fast_motion_fraction)
    if fm >= FILM_GATE_FAST_MOTION_YELLOW:
        level, msg = "red", "too many fast-motion frames"
    elif fm >= FILM_GATE_FAST_MOTION_RED:
        level, msg = "yellow", "fast-motion frames above the yellow line"
    else:
        level, msg = "ok", "fast-motion frames within limits"
    out.append({"metric": "fast_motion_frames", "value": round(fm, 4),
                "level": level, "message": msg})
    es = float(empty_seconds)
    out.append({"metric": "empty_frames_s", "value": round(es, 3),
                "level": "red" if es >= FILM_GATE_EMPTY_SECONDS_RED else "ok",
                "message": ("empty mid-film frames >= 0.3 s"
                            if es >= FILM_GATE_EMPTY_SECONDS_RED
                            else "no long empty stretch")})
    bp = float(blue_purple_fraction)
    out.append({"metric": "blue_purple_frames", "value": round(bp, 4),
                "level": "red" if bp >= FILM_GATE_BLUE_PURPLE_RED else "ok",
                "message": ("blue-purple frames >= 30% (AI-slop look)"
                            if bp >= FILM_GATE_BLUE_PURPLE_RED
                            else "blue-purple share within limits")})
    return out


# --- What If storyboard self-check (kelano86/what-if-animation, MIT) ---
# Model + numbers only, no code copied. The source's step 5: look at
# the storyboard, open every still at full size, fix anything that
# fails. Points 1, 2, 5, 9 and 10 are checkable from the board data;
# points 3, 4, 6, 7, 8 and 11 need human eyes on the stills, so they
# come back as an explicit manual checklist, never silently skipped.
WHAT_IF_STILLS_MANUAL = (
    "3. Light from a source: every shot has a visible practical or "
    "sunlight, and the subject sits in or against a pool of it; "
    "mid-tones are dark, nothing is evenly lit.",
    "4. The character pops: the face is the brightest, sharpest "
    "thing in its area; the rim light is on the lit side; no dark "
    "limb on a dark wall.",
    "6. The world is full: wides show 20 or more designed objects; "
    "no empty wall, no floating furniture; everything that stands "
    "has legs and a contact shadow.",
    "7. Perspective holds: objects sit on their surfaces, at the "
    "right scale for the character, toward the room's vanishing "
    "point.",
    "8. Acting matches the line: the expression and pose say the "
    "line without the voice; the hand that moves is the near one.",
    "11. Ours: nothing resembles a famous character, a channel's "
    "hero or a brand.",
)


def _what_if_cam(shot, key, default=None):
    cam = getattr(shot, "camera", None) or {}
    return cam.get(key, default)


def what_if_stills_check(board):
    """The 11-point What If storyboard self-check, on board data.

    ``board`` is a :class:`film_pipeline.Storyboard` whose shots carry
    ``camera`` size/angle/set/costume/foreground/title_card (as built
    by :func:`pen_director.what_if_episode_plan`). Returns
    ``{"passed", "checks", "manual"}``: ``checks`` are
    ``{"point", "level", "message", "hint", "shot_id"}`` for the five
    data-checkable points (1 one read, 2 sizes change, 5 depth,
    9 continuity, 10 only title/readouts as text); ``manual`` lists
    the six points that need eyes on the stills. ``passed`` is True
    when no check is an error.
    """
    shots = list(getattr(board, "shots", ()))
    checks = []

    def _add(point, level, message, hint, shot_id=""):
        checks.append({"point": point, "level": level, "message": message,
                       "hint": hint, "shot_id": shot_id})

    for shot in shots:
        desc = (getattr(shot, "description", "") or "").strip()
        if not desc:
            _add(1, "error", "shot %s has no description: one read in "
                 "a second is impossible" % shot.shot_id,
                 "Write the subject and the action in one short line.",
                 shot.shot_id)
        elif len(desc.split()) > 15:
            _add(1, "warning", "shot %s description is %d words: the "
                 "subject and action should read in a second"
                 % (shot.shot_id, len(desc.split())),
                 "Shorten the description to subject + action.",
                 shot.shot_id)
    missing = [s for s in shots
               if _what_if_cam(s, "size") is None
               or _what_if_cam(s, "angle") is None]
    if shots and missing:
        _add(2, "warning", "%d of %d shots record no size/angle: "
             "sizes-change cannot be verified"
             % (len(missing), len(shots)),
             "Record size (wide/macro/medium/close-up) and angle "
             "(eye/high/low) on every shot.", missing[0].shot_id)
    for a, b in zip(shots, shots[1:]):
        size_a = _what_if_cam(a, "size")
        if size_a is not None \
                and (size_a, _what_if_cam(a, "angle")) == \
                (_what_if_cam(b, "size"), _what_if_cam(b, "angle")):
            _add(2, "error", "neighbouring shots %s and %s share size "
                 "%s and angle %s" % (a.shot_id, b.shot_id, size_a,
                                     _what_if_cam(a, "angle")),
                 "Change the shot size, not the motion: wide, then a "
                 "macro insert, then a medium, then a close-up.",
                 a.shot_id)
    if shots:
        sizes = {_what_if_cam(s, "size") for s in shots} - {None}
        angles = {_what_if_cam(s, "angle") for s in shots} - {None}
        if len(sizes) < 3:
            _add(2, "warning", "board uses only %d shot size(s): the "
                 "board needs wides, inserts, mediums and close-ups"
                 % len(sizes),
                 "Vary the shot sizes across the board.", "")
        if not ({"high", "low"} & angles):
            _add(2, "warning", "board has no high or low angle",
                 "Add at least one high or low angle shot.", "")
        fg = [s for s in shots
              if _what_if_cam(s, "foreground")
              or "foreground" in (getattr(s, "notes", "") or "")]
        if fg and len(fg) * 3 < len(shots):
            _add(5, "warning", "only %d of %d shots carry a blurred "
                 "dark foreground (target about a third)"
                 % (len(fg), len(shots)),
                 "Add a blurred dark foreground to about a third of "
                 "the shots.", "")
        elif not fg:
            _add(5, "warning", "no shot carries a blurred dark "
                 "foreground",
                 "Put a blurred dark foreground in about a third of "
                 "the shots.", "")
        by_set = {}
        for shot in shots:
            set_name = _what_if_cam(shot, "set")
            if set_name:
                by_set.setdefault(set_name, []).append(shot)
        for set_name, group in by_set.items():
            costumes = {_what_if_cam(s, "costume") for s in group} \
                - {None}
            if len(costumes) > 1:
                _add(9, "error", "set %r changes costume across shots: "
                     "%s" % (set_name, ", ".join(sorted(costumes))),
                     "One rig, one costume per set: the same function "
                     "draws the character in every shot.", group[0].shot_id)
        for shot in shots:
            notes = getattr(shot, "notes", "") or ""
            if "text:" in notes and not _what_if_cam(shot, "title_card"):
                _add(10, "error", "shot %s carries on-screen text "
                     "outside the title card" % shot.shot_id,
                     "Only the title card and small UI readouts may "
                     "carry text; no speech bubbles, no captions of "
                     "the voice.", shot.shot_id)
    passed = not any(c["level"] == "error" for c in checks)
    return {"passed": passed, "checks": checks,
            "manual": list(WHAT_IF_STILLS_MANUAL)}


# --- explainer quality rubric (explainer-video model, from scratch) -------
# bobobo2026/explainer-video, MIT (core/quality-rubric.md): nine scored
# dimensions, 0-5 each; 2 is pass, 3 is reference level, and any dimension
# below 2 does not ship. The source's self-review must be written out
# with specifics, so a failing dimension carries a note naming what to
# fix. Model + numbers only; no code or text copied from the source.

EXPLAINER_RUBRIC_PASS = 2
EXPLAINER_RUBRIC_REFERENCE = 3
EXPLAINER_RUBRIC_MAX = 5
EXPLAINER_RUBRIC_LOUDNESS = (-16.0, -14.0)  # LUFS pass band
EXPLAINER_RUBRIC_TRUE_PEAK_MAX_DB = -1.5

EXPLAINER_RUBRIC_DIMENSIONS = (
    ("facts", "Facts",
     "every number sourced",
     "sources + as-of dates; uncertain things unsaid"),
    ("metaphor", "Metaphor / material",
     "one object-metaphor or real material per shot",
     "metaphor with an action; real screenshots with hand-drawn callouts"),
    ("cueing", "Cueing",
     "main elements land on keywords",
     "every noun/verb has an appearance moment; heard = seen"),
    ("motion", "Continuous motion",
     "one small motion per shot",
     "two or more simultaneous motions (float + count + light flow)"),
    ("character", "Character",
     "a character is present",
     "expression and lip-sync change with the story"),
    ("accents", "Accents",
     "2-4 stamps per segment",
     "on the argument's landing word, with a dull thud"),
    ("layout", "Layout",
     "no crushing; whitespace >= 30%",
     "clear hierarchy; subtitle highlight colour matches the picture "
     "accent"),
    ("subtitles", "Subtitles",
     "synced with the voice",
     "word-by-word light-up, keywords yellow, natural line breaks"),
    ("sound", "Sound",
     "natural voice + music ducked under it",
     "real or high-quality voice, SFX and picture on the same clock; "
     "-16 to -14 LUFS, true peak <= -1.5 dB at reference level"),
)

_EXPLAINER_RUBRIC_KEYS = tuple(k for k, _, _, _ in
                               EXPLAINER_RUBRIC_DIMENSIONS)
_EXPLAINER_RUBRIC_TITLES = {k: t for k, t, _, _ in
                            EXPLAINER_RUBRIC_DIMENSIONS}


def explainer_rubric_level(score):
    """Level name for a rubric score: 0 absent, 1 partial, 2 pass,
    3 reference, 4-5 above reference."""
    if score <= 0:
        return "absent"
    if score == 1:
        return "partial"
    if score == EXPLAINER_RUBRIC_PASS:
        return "pass"
    if score == EXPLAINER_RUBRIC_REFERENCE:
        return "reference"
    return "above reference"


def explainer_rubric_plan(scores, notes=None, loudness_lufs=None,
                          true_peak_db=None):
    """Build a validated 9-dimension explainer rubric plan.

    ``scores`` maps every dimension key to an int 0-5 (no extras, no
    missing keys, bools rejected). ``notes`` maps dimension keys to
    the written self-review for that dimension; any dimension scored
    below 2 MUST carry a non-empty note naming what to fix, or the
    plan raises ValueError. ``loudness_lufs`` / ``true_peak_db``
    record the measured mix when known (numbers only); the check
    judges them against the -16 to -14 LUFS band and the -1.5 dB
    true-peak ceiling. Returns a ``living-pen-explainer-rubric/1``
    plan dict; it never guesses a score.
    """
    if not isinstance(scores, dict):
        raise ValueError("scores must be a dict of dimension -> int")
    extra = sorted(set(scores) - set(_EXPLAINER_RUBRIC_KEYS))
    if extra:
        raise ValueError("unknown rubric dimensions: %s"
                         % ", ".join(extra))
    missing = [k for k in _EXPLAINER_RUBRIC_KEYS if k not in scores]
    if missing:
        raise ValueError("missing rubric dimensions: %s"
                         % ", ".join(missing))
    clean_scores = {}
    for key in _EXPLAINER_RUBRIC_KEYS:
        value = scores[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("rubric score for %r must be an int 0-%d"
                             % (key, EXPLAINER_RUBRIC_MAX))
        if not 0 <= value <= EXPLAINER_RUBRIC_MAX:
            raise ValueError("rubric score for %r must be 0-%d, got %d"
                             % (key, EXPLAINER_RUBRIC_MAX, value))
        clean_scores[key] = value
    clean_notes = {}
    for key, note in (notes or {}).items():
        if key not in _EXPLAINER_RUBRIC_KEYS:
            raise ValueError("unknown rubric dimension in notes: %r" % key)
        if not isinstance(note, str) or not note.strip():
            raise ValueError("rubric note for %r must be a non-empty "
                             "string" % key)
        clean_notes[key] = note.strip()
    for key, value in clean_scores.items():
        if value < EXPLAINER_RUBRIC_PASS and key not in clean_notes:
            raise ValueError(
                "rubric dimension %r scored %d/5 (below pass %d): the "
                "self-review must name what to fix" % (
                    key, value, EXPLAINER_RUBRIC_PASS))
    for label, value in (("loudness_lufs", loudness_lufs),
                         ("true_peak_db", true_peak_db)):
        if value is not None and (isinstance(value, bool)
                                  or not isinstance(value, (int, float))):
            raise ValueError("%s must be a number when given" % label)
    return {
        "kind": "living-pen-explainer-rubric/1",
        "scores": clean_scores,
        "notes": clean_notes,
        "loudness_lufs": (None if loudness_lufs is None
                          else float(loudness_lufs)),
        "true_peak_db": (None if true_peak_db is None
                         else float(true_peak_db)),
    }


def explainer_rubric_check(plan):
    """Gate an explainer rubric plan: the film ships only when every
    dimension scores >= 2 and the measured mix (when given) sits in
    the -16 to -14 LUFS band with true peak <= -1.5 dB. Returns
    ``{"ships", "scores", "levels", "blockers", "loudness_ok",
    "true_peak_ok"}``; ``blockers`` are ``{"dimension", "title",
    "score", "level", "message", "hint"}`` dicts, one per failing
    dimension plus one per failed mix measurement."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "living-pen-explainer-rubric/1":
        raise ValueError("not an explainer_rubric_plan dict")
    scores = plan["scores"]
    notes = plan.get("notes", {})
    levels = {k: explainer_rubric_level(v) for k, v in scores.items()}
    blockers = []
    for key in _EXPLAINER_RUBRIC_KEYS:
        value = scores[key]
        if value >= EXPLAINER_RUBRIC_PASS:
            continue
        title = _EXPLAINER_RUBRIC_TITLES[key]
        blockers.append({
            "dimension": key,
            "title": title,
            "score": value,
            "level": levels[key],
            "message": "%s scored %d/5 (%s): does not ship — %s"
                       % (title, value, levels[key],
                          notes.get(key, "")),
            "hint": "Raise %s to at least %d/5: %s"
                    % (title, EXPLAINER_RUBRIC_PASS,
                       dict((k, p) for k, _, p, _ in
                            EXPLAINER_RUBRIC_DIMENSIONS)[key]),
        })
    loudness = plan.get("loudness_lufs")
    loudness_ok = None
    if loudness is not None:
        low, high = EXPLAINER_RUBRIC_LOUDNESS
        loudness_ok = low <= loudness <= high
        if not loudness_ok:
            blockers.append({
                "dimension": "sound",
                "title": "Sound",
                "score": scores["sound"],
                "level": levels["sound"],
                "message": "mix loudness %.1f LUFS is outside the "
                           "%g to %g LUFS pass band" % (loudness, low, high),
                "hint": "Re-mix to -16 to -14 LUFS (target -14) and "
                        "re-measure with ebur128, not mean volume.",
            })
    true_peak = plan.get("true_peak_db")
    true_peak_ok = None
    if true_peak is not None:
        true_peak_ok = true_peak <= EXPLAINER_RUBRIC_TRUE_PEAK_MAX_DB
        if not true_peak_ok:
            blockers.append({
                "dimension": "sound",
                "title": "Sound",
                "score": scores["sound"],
                "level": levels["sound"],
                "message": "true peak %.1f dB exceeds the %.1f dB "
                           "ceiling" % (true_peak,
                                        EXPLAINER_RUBRIC_TRUE_PEAK_MAX_DB),
                "hint": "Bring the true peak to -1.5 dB or lower "
                        "before delivery.",
            })
    return {
        "ships": not blockers,
        "scores": dict(scores),
        "levels": levels,
        "blockers": blockers,
        "loudness_ok": loudness_ok,
        "true_peak_ok": true_peak_ok,
    }


def explainer_rubric_text(plan):
    """One-line-per-dimension text report for a rubric plan."""
    result = explainer_rubric_check(plan)
    lines = ["Explainer rubric (9 dimensions, pass >= %d/5, "
             "reference %d/5):"
             % (EXPLAINER_RUBRIC_PASS, EXPLAINER_RUBRIC_REFERENCE)]
    for key in _EXPLAINER_RUBRIC_KEYS:
        title = _EXPLAINER_RUBRIC_TITLES[key]
        lines.append("  %s: %d/5 %s" % (title, result["scores"][key],
                                        result["levels"][key]))
    loudness = plan.get("loudness_lufs")
    if loudness is not None:
        lines.append("  mix: %.1f LUFS (%s)"
                     % (loudness, "in band" if result["loudness_ok"]
                        else "OUT OF BAND"))
    true_peak = plan.get("true_peak_db")
    if true_peak is not None:
        lines.append("  true peak: %.1f dB (%s)"
                     % (true_peak, "ok" if result["true_peak_ok"]
                        else "TOO HOT"))
    lines.append("SHIPS" if result["ships"] else
                 "DOES NOT SHIP — %d blocker(s)"
                 % len(result["blockers"]))
    return "\n".join(lines)


def explainer_rubric_report(plan):
    """Full rubric report: the check dict plus the text rendering."""
    result = explainer_rubric_check(plan)
    result["text"] = explainer_rubric_text(plan)
    return result


# --- independent critic (motion-film-skill model, MIT) --------------------
# tonyprots/motion-film-skill (MIT for its own code and documents): a
# critic that is not the author walks every object on screen (does it
# read, does anything run into it, is its label aligned), then scores
# 8 criteria with evidence from contact sheets, phone-size frames and
# 9:16 safe zones; the film ships only when every score is >= 8; the
# 3 worst problems get fixed and the round repeats. The Pen's 8
# criteria below are the Pen's own wording of that reviewer's checks
# — the model supplies the gate, not the wording. Nothing here copies
# the repo's code.
CRITIC_SHIP_SCORE = 8    # every criterion must score >= 8/10 to ship
CRITIC_MAX_SCORE = 10
CRITIC_FIX_COUNT = 3     # the 3 worst problems get fixed each round

# (key, title, what the critic looks for)
CRITIC_CRITERIA = (
    ("readability", "Every object reads",
     "each object on screen is readable at a glance"),
    ("collision", "Nothing collides",
     "no object runs into another object"),
    ("label_alignment", "Labels aligned",
     "every label is aligned to the object it names"),
    ("text_contrast", "Text contrast",
     "on-screen text clears the contrast lint"),
    ("safe_zones", "Safe zones",
     "everything sits inside the 9:16 safe zones on a phone-size frame"),
    ("edge_cuts", "No edge cuts",
     "nothing is cut off at a frame edge"),
    ("seam_continuity", "Clean seams",
     "seams across cuts are continuous, no jump"),
    ("motion_alive", "Motion alive",
     "no stretch where the frame stops changing"),
)
_CRITIC_KEYS = tuple(k for k, _, _ in CRITIC_CRITERIA)
_CRITIC_TITLES = {k: t for k, t, _ in CRITIC_CRITERIA}


def _critic_finding(line, key, score, evidence):
    title = _CRITIC_TITLES[key]
    ev = evidence or "no evidence recorded"
    return {"file": "critic", "line": line, "kind": "critic-below-ship",
            "severity": "error", "where": key,
            "amount_units": float(CRITIC_SHIP_SCORE - score),
            "message": ("critic:%d: error(critic-below-ship): %s scored "
                        "%.1f/10 (< %d to ship): %s"
                        % (line, title, score, CRITIC_SHIP_SCORE, ev)),
            "ways": ("fix %s to >= %d/10 before shipping"
                     % (title.lower(), CRITIC_SHIP_SCORE),
                     "re-score %s from the contact sheet / phone frame "
                     "after the fix round" % title.lower())}


def critic_plan(scores, evidence=None, round_no=1):
    """Plan an independent-critic round: 8 scores + evidence.

    ``scores`` maps every one of the 8 :data:`CRITIC_CRITERIA` keys to
    a 0-10 number; ``evidence`` maps a criterion key to the short
    evidence string behind its score (contact sheet, phone-size
    frame, 9:16 safe zone). Missing, unknown or out-of-range scores
    raise ValueError, as does a non-positive round number — a critic
    round is only meaningful when every criterion is scored.
    """
    if not isinstance(scores, dict):
        raise ValueError("critic scores must be a dict")
    missing = [k for k in _CRITIC_KEYS if k not in scores]
    if missing:
        raise ValueError("critic scores missing: %s" % ", ".join(missing))
    unknown = [k for k in scores if k not in _CRITIC_KEYS]
    if unknown:
        raise ValueError("critic scores unknown: %s" % ", ".join(unknown))
    clean = {}
    for key in _CRITIC_KEYS:
        value = scores[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("critic score %r must be a number" % key)
        value = float(value)
        if not math.isfinite(value) or not (0.0 <= value <= CRITIC_MAX_SCORE):
            raise ValueError("critic score %r must be 0..10" % key)
        clean[key] = round(value, 1)
    ev = {}
    if evidence is not None:
        if not isinstance(evidence, dict):
            raise ValueError("critic evidence must be a dict")
        for key, text in evidence.items():
            if key not in _CRITIC_KEYS:
                raise ValueError("critic evidence unknown: %r" % key)
            ev[key] = str(text)
    if (not isinstance(round_no, int) or isinstance(round_no, bool)
            or round_no < 1):
        raise ValueError("critic round_no must be a positive integer")
    return {"kind": "critic", "scores": clean,
            "evidence": {k: ev.get(k, "") for k in _CRITIC_KEYS},
            "round_no": round_no}


def critic_check(plan):
    """Check a critic plan; the film ships only when every score >= 8.

    Every criterion below :data:`CRITIC_SHIP_SCORE` is an error
    finding (the finding never chooses the fix — it names the
    criterion, the score, and the evidence). Returns the check dict
    with ``ok``, ``errors``, ``worst3`` (the 3 lowest scores, worst
    first — the problems the next fix round takes first) and ``ship``.
    """
    if not isinstance(plan, dict) or plan.get("kind") != "critic":
        raise ValueError("not a critic_plan dict")
    findings = []
    for i, key in enumerate(_CRITIC_KEYS, 1):
        score = float(plan["scores"][key])
        if score < CRITIC_SHIP_SCORE:
            findings.append(_critic_finding(
                i, key, score, plan["evidence"].get(key, "")))
    ranked = sorted(_CRITIC_KEYS,
                    key=lambda k: (float(plan["scores"][k]),
                                   _CRITIC_KEYS.index(k)))
    worst3 = ranked[:CRITIC_FIX_COUNT]
    errors = len(findings)
    return {"ok": errors == 0, "findings": findings, "errors": errors,
            "warnings": 0, "worst3": worst3,
            "min_score": min(float(plan["scores"][k])
                             for k in _CRITIC_KEYS),
            "ship": errors == 0, "round_no": plan["round_no"]}


def critic_report(plan):
    """Full critic report: the check dict plus the text rendering."""
    result = critic_check(plan)
    result["text"] = critic_text(plan)
    result["scores"] = dict(plan["scores"])
    return result


def critic_text(plan):
    """One-paragraph human summary of a critic round."""
    result = critic_check(plan)
    worst = ", ".join("%s %.1f/10" % (k, float(plan["scores"][k]))
                      for k in result["worst3"])
    verdict = "SHIPS" if result["ship"] else "DOES NOT SHIP"
    return ("Critic round %d: 8 criteria, worst 3 are %s; "
            "min %.1f/10 — %s"
            % (plan["round_no"], worst, result["min_score"], verdict))


# --- render oracle (jolteon --strict model, MIT) -------------------------
# wrong-nebula/jolteon (MIT): a headless 3D renderer whose --strict mode
# runs a 9-invariant mathematical oracle over the rendered frame and
# refuses to fly blind — framing, camera clearance, wall clipping,
# hero occlusion naming the exact occluder, exposure (median Y, black
# %, blown %), NaN/Inf freedom and convergence — reported as one compact
# telemetry line. The Pen's oracle below is the Pen's own wording of
# those 9 invariants, measured over the Pen's own rendered frames and
# checked against the Pen's own thresholds — the model supplies the
# gate, not the numbers. Nothing here copies the repo's code.
RENDER_ORACLE_MIN_HERO_IN_FRAME = 0.99   # hero essentially fully in frame
RENDER_ORACLE_MIN_CLEARANCE_M = 0.05      # camera never closer than 5 cm
RENDER_ORACLE_MIN_HERO_VISIBLE = 0.95     # hero at least 95% visible
RENDER_ORACLE_Y_P50_MIN = 0.10            # median luminance band
RENDER_ORACLE_Y_P50_MAX = 0.85
RENDER_ORACLE_BLACK_MAX_PCT = 5.0         # % of pixels near black
RENDER_ORACLE_BLOWN_MAX_PCT = 5.0         # % of pixels blown to white
RENDER_ORACLE_MAX_SAMPLE_VARIANCE = 0.002  # render converged below this

# (key, title, what the oracle measures)
RENDER_ORACLE_INVARIANTS = (
    ("framing", "Framing",
     "the hero is fully inside the frame"),
    ("camera_clearance", "Camera clearance",
     "the camera never sits inside the subject or the set"),
    ("wall_clipping", "Wall clipping",
     "no geometry crosses the near plane or sits behind the camera"),
    ("hero_occlusion", "Hero occlusion",
     "the hero is visible; a blocker is named when it is not"),
    ("exposure_p50", "Exposure median",
     "median luminance sits inside the working band"),
    ("exposure_black", "Black level",
     "only a small share of pixels is crushed to black"),
    ("exposure_blown", "Blown highlights",
     "only a small share of pixels is blown to white"),
    ("nan_free", "NaN/Inf freedom",
     "no NaN or Inf pixel in the rendered frame"),
    ("convergence", "Convergence",
     "the render settled: sample variance below the line"),
)
_RENDER_ORACLE_KEYS = tuple(k for k, _, _ in RENDER_ORACLE_INVARIANTS)
_RENDER_ORACLE_TITLES = {k: t for k, t, _ in RENDER_ORACLE_INVARIANTS}

# measurement key -> (kind, low, high); kind "fraction" is 0..1,
# "percent" is 0..100, "count" a non-negative integer, "metres"/"var"
# non-negative floats. ``occluder`` is a string, optional.
_RENDER_ORACLE_MEASURES = {
    "hero_in_frame": ("fraction", 0.0, 1.0),
    "min_clearance_m": ("metres", 0.0, None),
    "clipped_faces": ("count", 0, None),
    "hero_visible": ("fraction", 0.0, 1.0),
    "y_p50": ("fraction", 0.0, 1.0),
    "black_pct": ("percent", 0.0, 100.0),
    "blown_pct": ("percent", 0.0, 100.0),
    "nan_pixels": ("count", 0, None),
    "inf_pixels": ("count", 0, None),
    "sample_variance": ("var", 0.0, None),
}
_RENDER_ORACLE_INVARIANT_MEASURES = {
    "framing": ("hero_in_frame",),
    "camera_clearance": ("min_clearance_m",),
    "wall_clipping": ("clipped_faces",),
    "hero_occlusion": ("hero_visible",),
    "exposure_p50": ("y_p50",),
    "exposure_black": ("black_pct",),
    "exposure_blown": ("blown_pct",),
    "nan_free": ("nan_pixels", "inf_pixels"),
    "convergence": ("sample_variance",),
}


def _render_oracle_passes(key, m):
    """True when invariant ``key`` passes on measurements ``m``."""
    if key == "framing":
        return m["hero_in_frame"] >= RENDER_ORACLE_MIN_HERO_IN_FRAME
    if key == "camera_clearance":
        return m["min_clearance_m"] >= RENDER_ORACLE_MIN_CLEARANCE_M
    if key == "wall_clipping":
        return m["clipped_faces"] == 0
    if key == "hero_occlusion":
        return m["hero_visible"] >= RENDER_ORACLE_MIN_HERO_VISIBLE
    if key == "exposure_p50":
        return (RENDER_ORACLE_Y_P50_MIN <= m["y_p50"]
                <= RENDER_ORACLE_Y_P50_MAX)
    if key == "exposure_black":
        return m["black_pct"] <= RENDER_ORACLE_BLACK_MAX_PCT
    if key == "exposure_blown":
        return m["blown_pct"] <= RENDER_ORACLE_BLOWN_MAX_PCT
    if key == "nan_free":
        return m["nan_pixels"] == 0 and m["inf_pixels"] == 0
    if key == "convergence":
        return m["sample_variance"] <= RENDER_ORACLE_MAX_SAMPLE_VARIANCE
    raise ValueError("unknown render-oracle invariant: %r" % key)


def _render_oracle_measured(key, m):
    """The measured value(s) behind an invariant, for the message."""
    if key == "framing":
        return "hero in frame %.2f (need >= %.2f)" % (
            m["hero_in_frame"], RENDER_ORACLE_MIN_HERO_IN_FRAME)
    if key == "camera_clearance":
        return "min clearance %.3f m (need >= %.2f m)" % (
            m["min_clearance_m"], RENDER_ORACLE_MIN_CLEARANCE_M)
    if key == "wall_clipping":
        return "%d clipped face(s) (need 0)" % m["clipped_faces"]
    if key == "hero_occlusion":
        text = "hero visible %.2f (need >= %.2f)" % (
            m["hero_visible"], RENDER_ORACLE_MIN_HERO_VISIBLE)
        if m.get("occluder"):
            text += ", blocked by %s" % m["occluder"]
        return text
    if key == "exposure_p50":
        return "median Y %.2f (need %.2f-%.2f)" % (
            m["y_p50"], RENDER_ORACLE_Y_P50_MIN, RENDER_ORACLE_Y_P50_MAX)
    if key == "exposure_black":
        return "black %.1f%% (need <= %.1f%%)" % (
            m["black_pct"], RENDER_ORACLE_BLACK_MAX_PCT)
    if key == "exposure_blown":
        return "blown %.1f%% (need <= %.1f%%)" % (
            m["blown_pct"], RENDER_ORACLE_BLOWN_MAX_PCT)
    if key == "nan_free":
        return "%d NaN + %d Inf pixel(s) (need 0)" % (
            m["nan_pixels"], m["inf_pixels"])
    if key == "convergence":
        return "sample variance %.4f (need <= %.3f)" % (
            m["sample_variance"], RENDER_ORACLE_MAX_SAMPLE_VARIANCE)
    raise ValueError("unknown render-oracle invariant: %r" % key)


def _render_oracle_finding(line, key, m):
    title = _RENDER_ORACLE_TITLES[key]
    return {"file": "render_oracle", "line": line,
            "kind": "render-oracle-failed",
            "severity": "error", "where": key,
            "amount_units": 1.0,
            "message": ("oracle:%d: error(render-oracle-failed): %s "
                        "failed — %s"
                        % (line, title,
                           _render_oracle_measured(key, m))),
            "ways": ("fix %s before shipping (re-render the frame "
                     "and re-run the oracle)" % title.lower(),
                     "check the oracle telemetry line for the exact "
                     "measured value")}


def render_oracle_plan(measurements, frame=""):
    """Plan a render-oracle run over one rendered frame's measurements.

    ``measurements`` maps every one of the 10 measure keys to a
    number (``occluder`` is an optional string naming the object
    blocking the hero). Missing, unknown or out-of-range measures
    raise ValueError — an oracle run is only meaningful when every
    invariant has a real measurement behind it.
    """
    if not isinstance(measurements, dict):
        raise ValueError("render-oracle measurements must be a dict")
    missing = [k for k in _RENDER_ORACLE_MEASURES
               if k not in measurements]
    if missing:
        raise ValueError("render-oracle measurements missing: %s"
                         % ", ".join(missing))
    unknown = [k for k in measurements
               if k not in _RENDER_ORACLE_MEASURES
               and k != "occluder"]
    if unknown:
        raise ValueError("render-oracle measurements unknown: %s"
                         % ", ".join(unknown))
    clean = {}
    for key, (kind, low, high) in _RENDER_ORACLE_MEASURES.items():
        value = measurements[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("render-oracle measure %r must be a number"
                             % key)
        value = float(value)
        if not math.isfinite(value):
            raise ValueError("render-oracle measure %r must be finite"
                             % key)
        if kind == "count" and value != int(value):
            raise ValueError("render-oracle measure %r must be an integer"
                             % key)
        if value < low or (high is not None and value > high):
            raise ValueError(
                "render-oracle measure %r must be %s..%s"
                % (key, low, "inf" if high is None else high))
        clean[key] = int(value) if kind == "count" else value
    occluder = measurements.get("occluder", "")
    if not isinstance(occluder, str):
        raise ValueError("render-oracle occluder must be a string")
    if not isinstance(frame, str):
        raise ValueError("render-oracle frame must be a string")
    return {"kind": "render_oracle", "measurements": clean,
            "occluder": occluder, "frame": frame}


def render_oracle_telemetry(plan, ok=None):
    """One compact telemetry line for an oracle run (jolteon style).

    ``ok`` overrides the verdict when the caller already knows it
    (avoids a re-check); otherwise the plan is checked.
    """
    if not isinstance(plan, dict) or plan.get("kind") != "render_oracle":
        raise ValueError("not a render_oracle_plan dict")
    m = plan["measurements"]
    occl = "%.2f" % m["hero_visible"]
    if plan.get("occluder"):
        occl += " (%s)" % plan["occluder"]
    if ok is None:
        ok = render_oracle_check(plan)["ok"]
    verdict = "PASS" if ok else "FAIL"
    return ("oracle %s: frame=%.2f clear=%.2fm clip=%d occl=%s "
            "Y50=%.2f blk=%.1f%% blow=%.1f%% nan=%d inf=%d "
            "var=%.4f — %s"
            % (plan["frame"] or "frame", m["hero_in_frame"],
               m["min_clearance_m"], m["clipped_faces"], occl,
               m["y_p50"], m["black_pct"], m["blown_pct"],
               m["nan_pixels"], m["inf_pixels"],
               m["sample_variance"], verdict))


def render_oracle_check(plan):
    """Check an oracle plan; the frame ships only when all 9 pass.

    Every failing invariant is an error finding (the finding never
    chooses the fix — it names the invariant, the measured value and
    the threshold). Returns the check dict with ``ok``, ``errors``,
    ``failed`` (the failing invariant keys, in invariant order),
    ``telemetry`` (the one-line compact report) and ``ship``.
    """
    if not isinstance(plan, dict) or plan.get("kind") != "render_oracle":
        raise ValueError("not a render_oracle_plan dict")
    m = dict(plan["measurements"])
    m["occluder"] = plan.get("occluder", "")
    findings = []
    failed = []
    for i, key in enumerate(_RENDER_ORACLE_KEYS, 1):
        if not _render_oracle_passes(key, m):
            failed.append(key)
            findings.append(_render_oracle_finding(i, key, m))
    errors = len(findings)
    return {"ok": errors == 0, "findings": findings, "errors": errors,
            "warnings": 0, "failed": failed,
            "telemetry": render_oracle_telemetry(plan, ok=errors == 0),
            "ship": errors == 0}


def render_oracle_report(plan):
    """Full oracle report: the check dict plus the text rendering."""
    result = render_oracle_check(plan)
    result["telemetry"] = render_oracle_telemetry(plan)
    result["text"] = render_oracle_text(plan)
    result["measurements"] = dict(plan["measurements"])
    result["frame"] = plan["frame"]
    return result


def render_oracle_text(plan):
    """One-paragraph human summary of an oracle run."""
    result = render_oracle_check(plan)
    passed = len(_RENDER_ORACLE_KEYS) - result["errors"]
    if result["failed"]:
        failed = ", ".join(
            "%s (%s)" % (k, _render_oracle_measured(
                k, dict(plan["measurements"],
                        occluder=plan.get("occluder", ""))))
            for k in result["failed"])
        detail = "failed: " + failed
    else:
        detail = "all 9 invariants pass"
    verdict = "SHIPS" if result["ship"] else "DOES NOT SHIP"
    return ("Render oracle %s: %d/9 invariants pass, %s — %s"
            % (plan["frame"] or "frame", passed, detail, verdict))


# --- studio review loop (OpenVideoHarness model, from scratch) -----------
# ZLHad/OpenVideoHarness (MIT): the director reviews in a visual Studio —
# look, point at a second or a shot, say what to change, decide on cards;
# notes gather, then send together, and the words are copied into the
# project's REVIEW.md. The self-check is a contact sheet against a
# 20-point checklist, sound measured, a fresh-context reviewer scoring
# 8 points; ``bin/vh check`` catches frozen frames, flashes, subtitles
# too short to read and wrong colour tags, and names a way out of each.
# The Pen's own checklist / fresh points below are the Pen's instrument,
# built from its own house rules — the model supplies the loop, not the
# wording. Nothing here copies the repo's code.
STUDIO_REVIEW_PASS = 3       # fresh-context point pass threshold (0-5)
STUDIO_REVIEW_MAX = 5
STUDIO_REVIEW_NOTE_SEVERITIES = ("blocker", "major", "minor")
STUDIO_REVIEW_DECISIONS = ("fix", "approve", "re-render")
STUDIO_REVIEW_CHECKLIST_RESULTS = ("pass", "fail", "na")

STUDIO_REVIEW_CONTACT_SHEET = (
    ("subject_in_frame", "Subject in frame",
     "the subject is fully inside the frame on every sheet"),
    ("safe_margins", "Safe margins",
     "no text or face inside the 5% action-safe margin"),
    ("subject_big_enough", "Subject big enough",
     "the subject fills at least 60% of the frame width"),
    ("no_cropped_text", "No cropped text",
     "no text is cut off at a frame edge"),
    ("text_readable", "Text readable",
     "on-screen text is readable at a glance (contrast, size)"),
    ("subtitle_long_enough", "Subtitles long enough",
     "every subtitle stays up long enough to read "
     "(15 chars/s, minimum 0.5 s)"),
    ("hook_text_visible", "Hook text visible",
     "the opening text or title is on screen in the first second"),
    ("no_text_clash", "No text clash",
     "no two text layers overlap or fight on one frame"),
    ("nothing_frozen", "Nothing frozen",
     "no shot sits still with no motion"),
    ("no_flash", "No flash",
     "no hard luminance flash or strobe cut"),
    ("motion_continuous", "Motion continuous",
     "something moves in every shot; nothing ever stands still"),
    ("mix_in_band", "Mix in band",
     "the measured mix sits in -16 to -14 LUFS, "
     "true peak at or below -1.5 dB"),
    ("words_audible", "Words audible",
     "the voice and words stay audible over the music"),
    ("one_idea_per_shot", "One idea per shot",
     "each shot reveals one idea at a time"),
    ("hook_first_3s", "Hook in 3 s",
     "the hook lands in the first 3 seconds"),
    ("message_clear", "Message clear",
     "a stranger gets the message without any context"),
    ("ending_lands", "Ending lands",
     "the end frame or call to action is clear and held"),
    ("light_consistent", "Light consistent",
     "light direction and warmth match across cuts"),
    ("character_consistent", "Character consistent",
     "the two characters look the same in every shot"),
    ("palette_consistent", "Palette consistent",
     "colours stay inside the approved palette"),
)

STUDIO_REVIEW_FRESH_POINTS = (
    ("first_impression", "First impression",
     "the opening grabs in 3 seconds"),
    ("message_clear", "Message clear",
     "understands the message without any context"),
    ("pacing", "Pacing",
     "never drags, never rushes"),
    ("text_readable", "Text readable",
     "all text readable at a glance"),
    ("sound_clean", "Sound clean",
     "voice clear, music ducked, no clipping"),
    ("motion_alive", "Motion alive",
     "the picture always moves"),
    ("ending_memorable", "Ending memorable",
     "the ending sticks after the film ends"),
    ("would_share", "Would share",
     "would send this to a friend"),
)

# The ``vh check`` failure catalogue: failure kind -> (title, what it
# is, the way out). Frozen frames and flashes are measured by
# detect_frozen_spans / flash_audit; subtitles too short to read use
# the Pen's reading rule (15 chars/s, minimum 0.5 s); a wrong colour
# tag is any colour outside the plan's approved palette.
STUDIO_REVIEW_VH_CATALOGUE = {
    "frozen_frame": (
        "Frozen frame",
        "a run of identical frames — dead picture",
        "Re-render that span with motion, or cut it."),
    "flash": (
        "Flash",
        "a hard luminance jump between frames",
        "Soften the cut with a crossfade or lower the peak frame."),
    "subtitle_too_short": (
        "Subtitle too short",
        "a subtitle on screen less than its reading time",
        "Extend it to at least 0.5 s + 1 s per 15 characters."),
    "wrong_colour_tag": (
        "Wrong colour tag",
        "a colour tag outside the approved palette",
        "Re-tag it to the nearest approved palette colour."),
}

_STUDIO_CHECKLIST_KEYS = tuple(
    k for k, _, _ in STUDIO_REVIEW_CONTACT_SHEET)
_STUDIO_CHECKLIST_TITLES = {k: t for k, t, _ in
                            STUDIO_REVIEW_CONTACT_SHEET}
_STUDIO_FRESH_KEYS = tuple(
    k for k, _, _ in STUDIO_REVIEW_FRESH_POINTS)
_STUDIO_FRESH_TITLES = {k: t for k, t, _ in
                        STUDIO_REVIEW_FRESH_POINTS}


def studio_review_fresh_level(score):
    """Level name for a fresh-context score: 0-2 below pass, 3 pass,
    4 reference, 5 above reference."""
    if score < STUDIO_REVIEW_PASS:
        return "below pass"
    if score == STUDIO_REVIEW_PASS:
        return "pass"
    if score == 4:
        return "reference"
    return "above reference"


def _studio_review_time(value, duration, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a number of seconds" % what)
    value = float(value)
    if not 0.0 <= value <= duration:
        raise ValueError("%s %.3f s is outside the film (0-%.3f s)"
                         % (what, value, duration))
    return value


def _studio_review_note(note, duration):
    """Validate one point-at-a-second note dict."""
    if not isinstance(note, dict):
        raise ValueError("review notes must be dicts")
    for key in ("time_s", "text", "severity", "decision"):
        if key not in note:
            raise ValueError("review note is missing %r" % key)
    extra = sorted(set(note) - {"time_s", "shot", "text", "severity",
                                "decision"})
    if extra:
        raise ValueError("unknown review note keys: %s"
                         % ", ".join(extra))
    time_s = _studio_review_time(note["time_s"], duration, "note time_s")
    text = note["text"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("review note text must be a non-empty string")
    severity = note["severity"]
    if severity not in STUDIO_REVIEW_NOTE_SEVERITIES:
        raise ValueError("review note severity must be one of %s, got %r"
                         % (", ".join(STUDIO_REVIEW_NOTE_SEVERITIES),
                            severity))
    decision = note["decision"]
    if decision not in STUDIO_REVIEW_DECISIONS:
        raise ValueError("review note decision must be one of %s, got %r"
                         % (", ".join(STUDIO_REVIEW_DECISIONS), decision))
    if severity == "blocker" and decision == "approve":
        raise ValueError(
            "a blocker note at %.1f s cannot be approved away — "
            "decide 'fix' or 're-render'" % time_s)
    shot = note.get("shot", "")
    if not isinstance(shot, str):
        raise ValueError("review note shot must be a string")
    return {"time_s": time_s, "shot": shot, "text": text.strip(),
            "severity": severity, "decision": decision}


def _studio_review_colour(value, what):
    if not isinstance(value, str):
        raise ValueError("%s must be a #RRGGBB string" % what)
    try:
        _parse_hex(value)
    except (ValueError, TypeError):
        raise ValueError("%s must be a #RRGGBB string, got %r"
                         % (what, value))
    return value.strip().lower()


def studio_review_plan(duration_s, notes=(), checklist=None,
                       checklist_notes=None, fresh_scores=None,
                       fresh_notes=None, frozen_spans=(), flashes=(),
                       subtitles=(), colour_tags=(), palette=(),
                       loudness_lufs=None, true_peak_db=None):
    """Build a validated studio review plan.

    ``duration_s`` is the film length in seconds. ``notes`` are
    point-at-a-second notes: dicts with ``time_s`` (0..duration),
    ``text`` (what to change), ``severity`` (blocker/major/minor)
    and ``decision`` (fix/approve/re-render, decided on cards and
    sent together); a blocker note may not be approved away.
    ``checklist`` maps every one of the 20 contact-sheet keys to
    pass/fail/na — no extras, no missing keys, nothing guessed; a
    failed check must carry a fix in ``checklist_notes``.
    ``fresh_scores`` maps every one of the 8 fresh-context points to
    an int 0-5; a point below 3 must carry a note in ``fresh_notes``.
    ``frozen_spans`` are (start, end) seconds of dead picture,
    ``flashes`` are times of hard luminance jumps, ``subtitles`` are
    dicts with ``text``/``start_s``/``end_s``, ``colour_tags`` are
    dicts with ``tag``/``colour`` checked against ``palette`` — the
    ``vh check`` failure catalogue, each failure naming its way out.
    ``loudness_lufs`` / ``true_peak_db`` record the measured mix.
    Returns a ``living-pen-studio-review/1`` plan dict.
    """
    if isinstance(duration_s, bool) \
            or not isinstance(duration_s, (int, float)) \
            or duration_s <= 0:
        raise ValueError("duration_s must be a positive number of "
                         "seconds")
    duration = float(duration_s)
    clean_notes = [_studio_review_note(n, duration) for n in notes]
    if checklist is None:
        raise ValueError("checklist is required: all 20 contact-sheet "
                         "checks must be answered")
    if not isinstance(checklist, dict):
        raise ValueError("checklist must be a dict of check -> "
                         "pass/fail/na")
    extra = sorted(set(checklist) - set(_STUDIO_CHECKLIST_KEYS))
    if extra:
        raise ValueError("unknown contact-sheet checks: %s"
                         % ", ".join(extra))
    missing = [k for k in _STUDIO_CHECKLIST_KEYS if k not in checklist]
    if missing:
        raise ValueError("missing contact-sheet checks: %s"
                         % ", ".join(missing))
    clean_checklist = {}
    for key in _STUDIO_CHECKLIST_KEYS:
        value = checklist[key]
        if value not in STUDIO_REVIEW_CHECKLIST_RESULTS:
            raise ValueError("contact-sheet check %r must be pass/fail/"
                             "na, got %r" % (key, value))
        clean_checklist[key] = value
    clean_checklist_notes = {}
    for key, note in (checklist_notes or {}).items():
        if key not in _STUDIO_CHECKLIST_KEYS:
            raise ValueError("unknown contact-sheet check in notes: %r"
                             % key)
        if not isinstance(note, str) or not note.strip():
            raise ValueError("contact-sheet note for %r must be a "
                             "non-empty string" % key)
        clean_checklist_notes[key] = note.strip()
    for key, value in clean_checklist.items():
        if value == "fail" and key not in clean_checklist_notes:
            raise ValueError(
                "contact-sheet check %r failed: the review must name "
                "what to fix" % key)
    if fresh_scores is None:
        raise ValueError("fresh_scores is required: all 8 fresh-context "
                         "points must be scored")
    if not isinstance(fresh_scores, dict):
        raise ValueError("fresh_scores must be a dict of point -> int")
    extra = sorted(set(fresh_scores) - set(_STUDIO_FRESH_KEYS))
    if extra:
        raise ValueError("unknown fresh-context points: %s"
                         % ", ".join(extra))
    missing = [k for k in _STUDIO_FRESH_KEYS if k not in fresh_scores]
    if missing:
        raise ValueError("missing fresh-context points: %s"
                         % ", ".join(missing))
    clean_fresh = {}
    for key in _STUDIO_FRESH_KEYS:
        value = fresh_scores[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("fresh-context score for %r must be an "
                             "int 0-%d" % (key, STUDIO_REVIEW_MAX))
        if not 0 <= value <= STUDIO_REVIEW_MAX:
            raise ValueError("fresh-context score for %r must be 0-%d, "
                             "got %d" % (key, STUDIO_REVIEW_MAX, value))
        clean_fresh[key] = value
    clean_fresh_notes = {}
    for key, note in (fresh_notes or {}).items():
        if key not in _STUDIO_FRESH_KEYS:
            raise ValueError("unknown fresh-context point in notes: %r"
                             % key)
        if not isinstance(note, str) or not note.strip():
            raise ValueError("fresh-context note for %r must be a "
                             "non-empty string" % key)
        clean_fresh_notes[key] = note.strip()
    for key, value in clean_fresh.items():
        if value < STUDIO_REVIEW_PASS and key not in clean_fresh_notes:
            raise ValueError(
                "fresh-context point %r scored %d/5 (below pass %d): "
                "the review must name what to fix"
                % (key, value, STUDIO_REVIEW_PASS))
    clean_spans = []
    for span in frozen_spans:
        if not isinstance(span, (tuple, list)) or len(span) != 2:
            raise ValueError("frozen spans must be (start, end) pairs")
        start = _studio_review_time(span[0], duration, "frozen start")
        end = _studio_review_time(span[1], duration, "frozen end")
        if end <= start:
            raise ValueError("frozen span end %.3f must be after start "
                             "%.3f" % (end, start))
        clean_spans.append((start, end))
    clean_flashes = [_studio_review_time(t, duration, "flash time")
                     for t in flashes]
    clean_subtitles = []
    for sub in subtitles:
        if not isinstance(sub, dict):
            raise ValueError("subtitles must be dicts")
        for key in ("text", "start_s", "end_s"):
            if key not in sub:
                raise ValueError("subtitle is missing %r" % key)
        text = sub["text"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("subtitle text must be a non-empty string")
        start = _studio_review_time(sub["start_s"], duration,
                                    "subtitle start_s")
        end = _studio_review_time(sub["end_s"], duration,
                                  "subtitle end_s")
        if end <= start:
            raise ValueError("subtitle end %.3f must be after start "
                             "%.3f" % (end, start))
        clean_subtitles.append({"text": text.strip(), "start_s": start,
                                "end_s": end})
    clean_palette = [_studio_review_colour(c, "palette colour")
                     for c in palette]
    clean_tags = []
    for tag in colour_tags:
        if not isinstance(tag, dict):
            raise ValueError("colour tags must be dicts")
        for key in ("tag", "colour"):
            if key not in tag:
                raise ValueError("colour tag is missing %r" % key)
        if not isinstance(tag["tag"], str) or not tag["tag"].strip():
            raise ValueError("colour tag name must be a non-empty "
                             "string")
        clean_tags.append({"tag": tag["tag"].strip(),
                           "colour": _studio_review_colour(
                               tag["colour"], "colour tag colour")})
    for label, value in (("loudness_lufs", loudness_lufs),
                         ("true_peak_db", true_peak_db)):
        if value is not None and (isinstance(value, bool)
                                  or not isinstance(value, (int, float))):
            raise ValueError("%s must be a number when given" % label)
    return {
        "kind": "living-pen-studio-review/1",
        "duration_s": duration,
        "notes": clean_notes,
        "checklist": clean_checklist,
        "checklist_notes": clean_checklist_notes,
        "fresh_scores": clean_fresh,
        "fresh_notes": clean_fresh_notes,
        "frozen_spans": clean_spans,
        "flashes": clean_flashes,
        "subtitles": clean_subtitles,
        "colour_tags": clean_tags,
        "palette": clean_palette,
        "loudness_lufs": (None if loudness_lufs is None
                          else float(loudness_lufs)),
        "true_peak_db": (None if true_peak_db is None
                         else float(true_peak_db)),
    }


def studio_review_check(plan):
    """Gate a studio review plan.

    The film ships only when nothing blocks it: no note decided
    fix/re-render, no failed contact-sheet check, every fresh-context
    point at least 3/5, no ``vh check`` failure (frozen frame, flash,
    subtitle too short to read, colour tag outside the palette) and
    the measured mix (when given) in -16 to -14 LUFS with true peak
    at or below -1.5 dB. The verdict is ``ship``, ``fix`` or
    ``re-render`` — re-render when any note decision is re-render or
    any frozen frame was found. Returns ``{"ships", "verdict",
    "blockers", "decisions", "checklist", "fresh", "vh_failures",
    "loudness_ok", "true_peak_ok", "notes"}``; ``blockers`` are
    ``{"kind", "title", "time_s", "message", "hint"}`` dicts.
    """
    if not isinstance(plan, dict) \
            or plan.get("kind") != "living-pen-studio-review/1":
        raise ValueError("not a studio_review_plan dict")
    duration = plan["duration_s"]
    blockers = []

    def add(kind, title, time_s, message, hint):
        blockers.append({"kind": kind, "title": title,
                         "time_s": float(time_s), "message": message,
                         "hint": hint})

    notes = plan["notes"]
    decisions = {"fix": 0, "approve": 0, "re-render": 0}
    for note in notes:
        decisions[note["decision"]] += 1
        if note["decision"] == "approve":
            continue
        add("note", "Review note", note["time_s"],
            "%.1f s [%s] %s — decided %s"
            % (note["time_s"], note["severity"], note["text"],
               note["decision"]),
            "Apply the note, then re-review that second.")
    checklist = plan["checklist"]
    checklist_notes = plan.get("checklist_notes", {})
    for key in _STUDIO_CHECKLIST_KEYS:
        if checklist[key] != "fail":
            continue
        add("checklist", _STUDIO_CHECKLIST_TITLES[key], 0.0,
            "contact sheet: %s failed — %s"
            % (_STUDIO_CHECKLIST_TITLES[key],
               checklist_notes.get(key, "")),
            "Fix it: %s" % checklist_notes.get(key, ""))
    fresh = plan["fresh_scores"]
    fresh_notes = plan.get("fresh_notes", {})
    fresh_levels = {k: studio_review_fresh_level(v)
                    for k, v in fresh.items()}
    for key in _STUDIO_FRESH_KEYS:
        if fresh[key] >= STUDIO_REVIEW_PASS:
            continue
        add("fresh", _STUDIO_FRESH_TITLES[key], 0.0,
            "fresh context: %s scored %d/5 (%s) — %s"
            % (_STUDIO_FRESH_TITLES[key], fresh[key],
               fresh_levels[key], fresh_notes.get(key, "")),
            "Raise %s to at least %d/5: %s"
            % (_STUDIO_FRESH_TITLES[key], STUDIO_REVIEW_PASS,
               fresh_notes.get(key, "")))
    vh_failures = []
    for start, end in plan["frozen_spans"]:
        title, what, fix = STUDIO_REVIEW_VH_CATALOGUE["frozen_frame"]
        failure = {"kind": "frozen_frame", "title": title,
                   "time_s": start,
                   "message": "frozen %.1f-%.1f s: %s"
                              % (start, end, what),
                   "hint": fix}
        vh_failures.append(failure)
        blockers.append({"kind": "vh", "title": title, "time_s": start,
                         "message": failure["message"], "hint": fix})
    for time_s in plan["flashes"]:
        title, what, fix = STUDIO_REVIEW_VH_CATALOGUE["flash"]
        failure = {"kind": "flash", "title": title, "time_s": time_s,
                   "message": "flash at %.1f s: %s" % (time_s, what),
                   "hint": fix}
        vh_failures.append(failure)
        blockers.append({"kind": "vh", "title": title, "time_s": time_s,
                         "message": failure["message"], "hint": fix})
    for sub in plan["subtitles"]:
        shown = sub["end_s"] - sub["start_s"]
        needed = max(MIN_SHOT_SECONDS,
                     len(sub["text"]) / READ_CHARS_PER_SECOND)
        if shown >= needed:
            continue
        title, what, fix = \
            STUDIO_REVIEW_VH_CATALOGUE["subtitle_too_short"]
        failure = {"kind": "subtitle_too_short", "title": title,
                   "time_s": sub["start_s"],
                   "message": "subtitle %r on screen %.2f s, needs "
                              "%.2f s: %s"
                              % (sub["text"], shown, needed, what),
                   "hint": fix}
        vh_failures.append(failure)
        blockers.append({"kind": "vh", "title": title,
                         "time_s": sub["start_s"],
                         "message": failure["message"], "hint": fix})
    palette = set(plan["palette"])
    for tag in plan["colour_tags"]:
        if tag["colour"] in palette:
            continue
        title, what, fix = \
            STUDIO_REVIEW_VH_CATALOGUE["wrong_colour_tag"]
        failure = {"kind": "wrong_colour_tag", "title": title,
                   "time_s": 0.0,
                   "message": "colour tag %r is %s: %s"
                              % (tag["tag"], tag["colour"], what),
                   "hint": fix}
        vh_failures.append(failure)
        blockers.append({"kind": "vh", "title": title, "time_s": 0.0,
                         "message": failure["message"], "hint": fix})
    loudness = plan.get("loudness_lufs")
    loudness_ok = None
    if loudness is not None:
        low, high = EXPLAINER_RUBRIC_LOUDNESS
        loudness_ok = low <= loudness <= high
        if not loudness_ok:
            add("sound", "Sound", 0.0,
                "mix loudness %.1f LUFS is outside the %g to %g LUFS "
                "pass band" % (loudness, low, high),
                "Re-mix to -16 to -14 LUFS (target -14) and re-measure "
                "with ebur128, not mean volume.")
    true_peak = plan.get("true_peak_db")
    true_peak_ok = None
    if true_peak is not None:
        true_peak_ok = true_peak <= EXPLAINER_RUBRIC_TRUE_PEAK_MAX_DB
        if not true_peak_ok:
            add("sound", "Sound", 0.0,
                "true peak %.1f dB exceeds the %.1f dB ceiling"
                % (true_peak, EXPLAINER_RUBRIC_TRUE_PEAK_MAX_DB),
                "Bring the true peak to -1.5 dB or lower before "
                "delivery.")
    if decisions["re-render"] > 0 \
            or any(f["kind"] == "frozen_frame" for f in vh_failures):
        verdict = "re-render"
    elif blockers:
        verdict = "fix"
    else:
        verdict = "ship"
    return {
        "ships": verdict == "ship",
        "verdict": verdict,
        "blockers": blockers,
        "decisions": decisions,
        "checklist": dict(checklist),
        "fresh": {k: {"score": fresh[k], "level": fresh_levels[k]}
                  for k in _STUDIO_FRESH_KEYS},
        "vh_failures": vh_failures,
        "loudness_ok": loudness_ok,
        "true_peak_ok": true_peak_ok,
        "notes": list(notes),
        "duration_s": duration,
    }


def studio_review_text(plan):
    """One-paragraph text summary of a studio review plan."""
    result = studio_review_check(plan)
    passed = sum(1 for v in result["checklist"].values() if v == "pass")
    failed = sum(1 for v in result["checklist"].values() if v == "fail")
    fresh_avg = (sum(p["score"] for p in result["fresh"].values())
                 / len(result["fresh"]))
    lines = ["Studio review (20-point contact sheet, 8-point fresh "
             "context): verdict %s"
             % result["verdict"].upper()]
    lines.append("  contact sheet: %d/20 pass, %d failed"
                 % (passed, failed))
    lines.append("  fresh context: %.1f/5 average (pass >= %d)"
                 % (fresh_avg, STUDIO_REVIEW_PASS))
    lines.append("  notes: %d fix, %d approve, %d re-render"
                 % (result["decisions"]["fix"],
                    result["decisions"]["approve"],
                    result["decisions"]["re-render"]))
    lines.append("  machine check: %d failure(s)"
                 % len(result["vh_failures"]))
    lines.append("SHIPS" if result["ships"] else
                 "%s — %d blocker(s)"
                 % (result["verdict"].upper(), len(result["blockers"])))
    return "\n".join(lines)


def studio_review_review_md(plan):
    """The project's REVIEW.md: the batched review in one document —
    verdict, contact sheet, fresh-context scores, point-at-a-second
    notes, machine-check failures with their way out, and the batched
    decisions. This is the file the Studio loop copies the words
    into."""
    result = studio_review_check(plan)
    lines = ["# REVIEW", ""]
    lines.append("Verdict: **%s**" % result["verdict"].upper())
    lines.append("")
    lines.append("## Contact sheet (20-point checklist)")
    lines.append("")
    lines.append("| Check | Result | Fix |")
    lines.append("| --- | --- | --- |")
    for key in _STUDIO_CHECKLIST_KEYS:
        value = result["checklist"][key]
        note = plan.get("checklist_notes", {}).get(key, "")
        lines.append("| %s | %s | %s |"
                     % (_STUDIO_CHECKLIST_TITLES[key], value, note))
    lines.append("")
    lines.append("## Fresh-context review (8 points, pass >= %d/5)"
                 % STUDIO_REVIEW_PASS)
    lines.append("")
    lines.append("| Point | Score | Level | Fix |")
    lines.append("| --- | --- | --- | --- |")
    for key in _STUDIO_FRESH_KEYS:
        point = result["fresh"][key]
        note = plan.get("fresh_notes", {}).get(key, "")
        lines.append("| %s | %d/5 | %s | %s |"
                     % (_STUDIO_FRESH_TITLES[key], point["score"],
                        point["level"], note))
    lines.append("")
    lines.append("## Notes (point at a second)")
    lines.append("")
    if result["notes"]:
        lines.append("| Time | Shot | Severity | Decision | Note |")
        lines.append("| --- | --- | --- | --- | --- |")
        for note in result["notes"]:
            lines.append("| %.1f s | %s | %s | %s | %s |"
                         % (note["time_s"], note["shot"] or "-",
                            note["severity"], note["decision"],
                            note["text"]))
    else:
        lines.append("No notes.")
    lines.append("")
    lines.append("## Machine check (vh catalogue)")
    lines.append("")
    if result["vh_failures"]:
        for failure in result["vh_failures"]:
            lines.append("- %s: %s — %s"
                         % (failure["title"], failure["message"],
                            failure["hint"]))
    else:
        lines.append("No machine-check failures.")
    lines.append("")
    lines.append("## Decisions (batched)")
    lines.append("")
    lines.append("- fix: %d" % result["decisions"]["fix"])
    lines.append("- approve: %d" % result["decisions"]["approve"])
    lines.append("- re-render: %d" % result["decisions"]["re-render"])
    lines.append("")
    return "\n".join(lines)


def studio_review_report(plan):
    """Full studio review report: the check dict plus the text summary
    and the REVIEW.md document."""
    result = studio_review_check(plan)
    result["text"] = studio_review_text(plan)
    result["review_md"] = studio_review_review_md(plan)
    return result


# --- three-check-in contract (cth9191/animate model, 2026-12-09) --------
# Approve cheap things before animating: a piece ships only when
# three gates pass in order -- story, then look, then storyboard.
# The story gate certifies a numbered beat table whose facts all
# come from an approved list; the look gate certifies 2+ full-size
# style frames, each thumbs-upped; the storyboard gate certifies
# one key frame per beat, each naming its sound and its
# transition. An approval is a claim: the check re-derives every
# finding from the stored beats, facts, frames and keyframes, so a
# hand-edited plan cannot pass.
CHECKIN_GATES = ("story", "look", "storyboard")
CHECKIN_DECISIONS = ("pending", "approved", "rejected",
                     "changes_requested")
CHECKIN_MIN_LOOK_FRAMES = 2


def _checkin_normalise_beats(beats):
    rows = []
    for i, raw in enumerate(beats or ()):
        if isinstance(raw, dict):
            rows.append({
                "beat": int(raw.get("beat", i + 1)),
                "title": str(raw.get("title", "")),
                "facts": [str(f) for f in raw.get("facts", ())]})
        else:
            rows.append({"beat": i + 1, "title": str(raw),
                         "facts": []})
    return rows


def _checkin_normalise_frames(look_frames):
    rows = []
    for raw in look_frames or ():
        if isinstance(raw, dict):
            rows.append({"frame": str(raw.get("frame", "")),
                         "approved": bool(raw.get("approved", False))})
        else:
            rows.append({"frame": str(raw), "approved": False})
    return rows


def _checkin_normalise_keyframes(keyframes):
    rows = []
    for raw in keyframes or ():
        if isinstance(raw, dict):
            rows.append({
                "beat": int(raw.get("beat", 0)),
                "sound": str(raw.get("sound", "")),
                "transition": str(raw.get("transition", ""))})
    return rows


def _checkin_findings(beats, approved_facts, look_frames, keyframes,
                      decisions):
    """All check-in findings, re-derived from the stored inputs."""
    findings = []

    def add(gate, code, message, hint, severity="error"):
        findings.append({"gate": gate, "code": code,
                         "message": message, "hint": hint,
                         "severity": severity})

    for gate in decisions:
        if gate not in CHECKIN_GATES:
            add(gate, "checkin-unknown-gate",
                "unknown check-in gate %r (gates are %s)"
                % (gate, ", ".join(CHECKIN_GATES)),
                "drop the gate or rename it to story, look or "
                "storyboard")
    for gate, decision in decisions.items():
        if gate not in CHECKIN_GATES:
            continue
        if decision not in CHECKIN_DECISIONS:
            add(gate, "checkin-bad-decision",
                "gate %s has decision %r (pending, approved, "
                "rejected or changes_requested)"
                % (gate, decision),
                "set the gate to one of the four decisions")
    approved = {g for g, d in decisions.items()
                if d == "approved" and g in CHECKIN_GATES}
    for i, gate in enumerate(CHECKIN_GATES):
        decision = decisions.get(gate, "pending")
        if decision == "pending":
            add(gate, "checkin-not-approved",
                "gate %s is still pending — approve it before "
                "animating" % gate,
                "run the %s check and record its decision" % gate)
        elif decision in ("rejected", "changes_requested"):
            add(gate, "checkin-gate-blocked",
                "gate %s is %s — the piece cannot ship until it "
                "is re-approved" % (gate, decision.replace("_", " ")),
                "fix what the %s check asked for and re-approve "
                "the gate" % gate)
        if decision == "approved":
            for earlier in CHECKIN_GATES[:i]:
                if earlier not in approved:
                    add(gate, "checkin-order",
                        "gate %s is approved while the earlier gate "
                        "%s is not approved — approve cheap things "
                        "in order" % (gate, earlier),
                        "approve %s first, then re-approve %s"
                        % (earlier, gate))
    if decisions.get("story") == "approved":
        if not beats:
            add("story", "checkin-missing-evidence",
                "story gate approved with no beat table",
                "write the numbered beat table before approving "
                "the story gate")
        else:
            numbers = [b["beat"] for b in beats]
            if sorted(numbers) != list(range(1, len(numbers) + 1)):
                add("story", "checkin-beat-gap",
                    "beat numbers %s are not 1..%d in order"
                    % (numbers, len(numbers)),
                    "number the beats 1, 2, 3 … with no gap")
            for beat in beats:
                if not beat["title"].strip():
                    add("story", "checkin-beat-no-title",
                        "beat %d has no title" % beat["beat"],
                        "give every beat a one-line title")
                for fact in beat["facts"]:
                    if fact not in approved_facts:
                        add("story", "checkin-unapproved-fact",
                            "beat %d cites %r, which is not in the "
                            "approved facts" % (beat["beat"], fact),
                            "check the fact against a source and add "
                            "it to the approved list, or cut it")
    if decisions.get("look") == "approved":
        if not look_frames:
            add("look", "checkin-missing-evidence",
                "look gate approved with no style frames",
                "draw the style frames before approving the look "
                "gate")
        else:
            if len(look_frames) < CHECKIN_MIN_LOOK_FRAMES:
                add("look", "checkin-too-few-frames",
                    "look gate approved with %d style frame(s) — "
                    "at least %d" % (len(look_frames),
                                     CHECKIN_MIN_LOOK_FRAMES),
                    "draw %d full-size style frames and get a "
                    "thumbs-up on each"
                    % CHECKIN_MIN_LOOK_FRAMES)
            for frame in look_frames:
                if not frame["approved"]:
                    add("look", "checkin-frame-unapproved",
                        "style frame %r has no thumbs-up"
                        % frame["frame"],
                        "get a thumbs-up on the frame or redraw it")
    if decisions.get("storyboard") == "approved":
        if not keyframes:
            add("storyboard", "checkin-missing-evidence",
                "storyboard gate approved with no key frames",
                "draw one key frame per beat before approving "
                "the storyboard gate")
        else:
            known = {b["beat"] for b in beats}
            keyed = set()
            for frame in keyframes:
                if frame["beat"] not in known:
                    add("storyboard", "checkin-keyframe-unknown-beat",
                        "key frame names beat %d, which has no beat "
                        "in the story table" % frame["beat"],
                        "point the key frame at a real beat")
                else:
                    keyed.add(frame["beat"])
                if not frame["sound"].strip():
                    add("storyboard", "checkin-keyframe-no-sound",
                        "key frame for beat %d names no sound"
                        % frame["beat"],
                        "name the sound that plays on this key "
                        "frame")
                if not frame["transition"].strip():
                    add("storyboard", "checkin-keyframe-no-transition",
                        "key frame for beat %d names no transition"
                        % frame["beat"],
                        "name the transition out of this key frame")
            for beat in beats:
                if beat["beat"] not in keyed:
                    add("storyboard", "checkin-keyframe-missing",
                        "beat %d has no key frame"
                        % beat["beat"],
                        "draw one key frame for every beat")
    return findings


def checkin_plan(beats, approved_facts=(), look_frames=(),
                 keyframes=(), decisions=None):
    """Plan the three-check-in contract for one piece.

    ``beats`` is a list of dicts {"beat": int, "title": str,
    "facts": [str, ...]} or plain title strings (numbered in
    order). ``approved_facts`` lists every name, date and number
    allowed on screen. ``look_frames`` is a list of dicts
    {"frame": str, "approved": bool} or plain frame names.
    ``keyframes`` is a list of dicts {"beat": int, "sound": str,
    "transition": str}. ``decisions`` maps each gate ("story",
    "look", "storyboard") to pending / approved / rejected /
    changes_requested; missing gates default to pending. The plan
    derives the per-gate evidence and the findings. Errors block
    shipping.
    """
    beats = _checkin_normalise_beats(beats)
    facts = [str(f) for f in (approved_facts or ())]
    frames = _checkin_normalise_frames(look_frames)
    keys = _checkin_normalise_keyframes(keyframes)
    dec = {g: "pending" for g in CHECKIN_GATES}
    for gate, decision in (decisions or {}).items():
        dec[str(gate)] = str(decision)
    findings = _checkin_findings(beats, facts, frames, keys, dec)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"kind": "checkin", "beats": beats,
            "approved_facts": facts, "look_frames": frames,
            "keyframes": keys, "decisions": dec,
            "gates": [{"gate": g, "decision": dec.get(g, "pending"),
                       "approved": dec.get(g) == "approved"}
                      for g in CHECKIN_GATES],
            "findings": findings,
            "errors": errors, "warnings": warnings,
            "ok": errors == 0}


def checkin_check(plan):
    """Validate a :func:`checkin_plan` dict; findings are re-derived
    from the stored beats, facts, frames, keyframes and decisions,
    never trusted from the plan's own findings list."""
    if not isinstance(plan, dict) or plan.get("kind") != "checkin":
        raise ValueError("not a checkin_plan dict")
    beats = _checkin_normalise_beats(plan.get("beats", ()))
    facts = [str(f) for f in plan.get("approved_facts", ())]
    frames = _checkin_normalise_frames(plan.get("look_frames", ()))
    keys = _checkin_normalise_keyframes(plan.get("keyframes", ()))
    dec = {str(g): str(d)
           for g, d in (plan.get("decisions") or {}).items()}
    for gate in CHECKIN_GATES:
        dec.setdefault(gate, "pending")
    findings = _checkin_findings(beats, facts, frames, keys, dec)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors, "warnings": warnings,
            "findings": findings,
            "gates": len(CHECKIN_GATES),
            "approved_gates": sum(1 for g in CHECKIN_GATES
                                  if dec.get(g) == "approved"),
            "beats": len(beats), "frames": len(frames),
            "keyframes": len(keys)}


def checkin_report(plan):
    """Gate result + per-code counts for one check-in plan."""
    result = checkin_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = checkin_text(plan)
    return result


def checkin_text(plan):
    """One-line summary + one line per finding."""
    result = checkin_check(plan)
    lines = ["check-in: %d/%d gates approved, %d beat(s), %d "
             "frame(s), %d key frame(s), %d error(s), %d warning(s) "
             "— %s"
             % (result["approved_gates"], result["gates"],
                result["beats"], result["frames"],
                result["keyframes"], result["errors"],
                result["warnings"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("%s [%s] %s"
                     % (f["gate"], f["code"], f["message"]))
    return "\n".join(lines)


# --- film publish gate (kanvis-video model, 2026-12-09) ------------------
# kanvis-video's publish gate: quality-check.mjs auto-checks
# (resolution, FPS, duration, audio tracks, licence status) plus a
# human visual review; `publish_ready` is true only when the auto
# checks pass AND the visual review passed. The Pen's gate checks
# the declared master, never re-decodes the media file — FFprobe /
# full-decode verification stays outside this gate.
FILM_PUBLISH_FPS = frozenset((24, 25, 30, 60))
FILM_PUBLISH_CONTAINERS = frozenset(("mp4",))
FILM_PUBLISH_LUFS_MIN = -16.0
FILM_PUBLISH_LUFS_MAX = -14.0
FILM_PUBLISH_ASPECTS = ((9, 16), (16, 9))
FILM_PUBLISH_MIN_SHORT_SIDE = 720
FILM_PUBLISH_BLOCKED_LICENCES = frozenset((
    "", "unknown", "unlicensed", "none", "copyleft",
    "gpl", "gpl-2.0", "gpl-3.0", "agpl", "agpl-3.0"))
FILM_PUBLISH_GATE_GUARANTEES = (
    ("format", "the master declares its container, resolution, "
     "fps and duration, inside the platform's limits"),
    ("audio", "the audio tracks are present and named, and "
     "loudness is declared inside -16..-14 LUFS"),
    ("licence", "every asset names a licence/source; nothing "
     "unlicensed or copyleft-embedded ships"),
    ("captions", "spoken words have captions timed inside the "
     "film"),
    ("visual", "a human looked at the final render and approved "
     "it — auto checks alone never publish"),
    ("review", "every blocked finding from the other gates is "
     "resolved or explicitly waived with a reason"),
)


def _film_publish_gate_num(value, default=None):
    """A float, or *default* when the value is missing or not a number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _film_publish_gate_findings(film):
    """Findings for a normalised publish-gate film dict (shared by
    the plan and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    title = film.get("title", "")
    if not isinstance(title, str) or not title.strip():
        add("publish-no-title", "error", "film has no title",
            "name the film in 'title'", "format")
    duration = _film_publish_gate_num(film.get("duration_s"), 0.0) or 0.0
    if duration <= 0:
        add("publish-bad-duration", "error",
            "duration_s is %s, not a positive number" % (duration,),
            "give the film its rendered duration in seconds", "format")
    width = _film_publish_gate_num(film.get("width"))
    height = _film_publish_gate_num(film.get("height"))
    if width is None or height is None or width <= 0 or height <= 0:
        add("publish-no-resolution", "error",
            "master has no width/height",
            "declare the master resolution in 'width'/'height'",
            "format")
    else:
        ratio = width / height
        ok_aspect = any(
            abs(ratio - (w / h)) < 0.01
            for w, h in FILM_PUBLISH_ASPECTS)
        if not ok_aspect:
            add("publish-bad-aspect", "error",
                "master is %dx%d, neither 9:16 nor 16:9"
                % (int(width), int(height)),
                "render a 9:16 vertical or a 16:9 master", "format")
        if min(width, height) < FILM_PUBLISH_MIN_SHORT_SIDE:
            add("publish-below-hd", "warning",
                "master short side is %d px, below %d p HD"
                % (int(min(width, height)),
                   FILM_PUBLISH_MIN_SHORT_SIDE),
                "render at least %d p on the short side"
                % FILM_PUBLISH_MIN_SHORT_SIDE, "format")
    fps = _film_publish_gate_num(film.get("fps"))
    if fps is None:
        add("publish-no-fps", "error", "master declares no fps",
            "declare the master frame rate in 'fps'", "format")
    elif fps not in FILM_PUBLISH_FPS:
        add("publish-bad-fps", "error",
            "fps is %s, not one of 24/25/30/60" % (fps,),
            "render at 24, 25, 30 or 60 fps", "format")
    container = str(film.get("container", "") or "").lower()
    if container not in FILM_PUBLISH_CONTAINERS:
        add("publish-bad-container", "error",
            "container %r is not mp4" % (film.get("container"),),
            "export the master as mp4", "format")
    tracks = film.get("audio_tracks", []) or []
    if not tracks:
        add("publish-no-audio", "error", "film has no audio tracks",
            "declare at least one audio track (voiceover/music/sfx)",
            "audio")
    for ti, track in enumerate(tracks):
        track = track if isinstance(track, dict) else {}
        kind = track.get("kind") or "track %d" % ti
        if not track.get("kind"):
            add("publish-audio-no-kind", "warning",
                "audio track %d names no kind" % ti,
                "name each track voiceover, music or sfx", "audio")
        loudness = _film_publish_gate_num(track.get("loudness_lufs"))
        if loudness is None:
            add("publish-audio-no-loudness", "error",
                "audio track %r declares no loudness" % (kind,),
                "measure the track loudness in LUFS", "audio")
        elif loudness < FILM_PUBLISH_LUFS_MIN \
                or loudness > FILM_PUBLISH_LUFS_MAX:
            add("publish-loudness-outside", "warning",
                "audio track %r is %.1f LUFS, outside -16..-14"
                % (kind, loudness),
                "mix the track to -16..-14 LUFS; platforms "
                "normalise anyway", "audio")
    for asset in film.get("assets", []) or []:
        asset = asset if isinstance(asset, dict) else {}
        name = asset.get("name") or "asset"
        licence = str(asset.get("licence", "") or "").strip().lower()
        if not licence:
            add("publish-asset-no-licence", "error",
                "asset %r names no licence" % (name,),
                "declare every asset's licence in 'licence'",
                "licence")
        elif licence in FILM_PUBLISH_BLOCKED_LICENCES:
            add("publish-asset-blocked-licence", "error",
                "asset %r is %r — unlicensed or copyleft, must not "
                "ship" % (name, asset.get("licence")),
                "use a licensed asset or the reference's own audio "
                "with its source named", "licence")
        if str(asset.get("kind", "") or "") == "reference-audio" \
                and not str(asset.get("source", "") or "").strip():
            add("publish-asset-no-source", "error",
                "reference-audio asset %r names no source"
                % (name,),
                "name the reference (creator/handle) in 'source'",
                "licence")
    if film.get("has_words"):
        captions = film.get("captions", []) or []
        if not captions:
            add("publish-words-no-captions", "error",
                "film has spoken words but no captions",
                "add captions timed to the spoken words",
                "captions")
        for cap in captions:
            cap = cap if isinstance(cap, dict) else {}
            cstart = _film_publish_gate_num(cap.get("start_s"))
            cend = _film_publish_gate_num(cap.get("end_s"))
            if cstart is None or cend is None or cend <= cstart \
                    or cstart < 0 \
                    or (duration > 0 and cend > duration):
                add("publish-caption-outside", "error",
                    "caption %s-%s s sits outside the %.2f s film"
                    % (cap.get("start_s"), cap.get("end_s"), duration),
                    "keep every caption inside 0..duration_s",
                    "captions")
    review = film.get("visual_review")
    publish = bool(film.get("publish", False))
    visual_approved = False
    if review is None:
        if publish:
            add("publish-visual-missing", "error",
                "publish requested with no human visual review",
                "a human must look at the final render and approve "
                "it before publishing", "visual")
        else:
            add("publish-visual-pending", "warning",
                "no human visual review yet — auto checks alone "
                "never publish",
                "look at the final render and approve it before "
                "publishing", "visual")
    else:
        review = review if isinstance(review, dict) else {}
        visual_approved = bool(review.get("approved", False))
        if not visual_approved:
            add("publish-visual-not-approved", "error",
                "human visual review did not approve the render",
                "fix what the reviewer flagged and re-review",
                "visual")
        elif not str(review.get("reviewer", "") or "").strip():
            add("publish-visual-no-reviewer", "warning",
                "visual review approved but names no reviewer",
                "record who approved the render", "visual")
    waivers = film.get("waivers", []) or []
    waived = set()
    for w in waivers:
        w = w if isinstance(w, dict) else {}
        code = w.get("code")
        if not code:
            add("publish-waiver-no-code", "error",
                "a waiver names no finding code",
                "waive by the finding's code", "review")
            continue
        if not str(w.get("reason", "") or "").strip():
            add("publish-waiver-no-reason", "error",
                "waiver for %r gives no reason" % (code,),
                "every waiver needs a reason", "review")
        else:
            waived.add(code)
    other_codes = set()
    for other in film.get("other_gate_findings", []) or []:
        other = other if isinstance(other, dict) else {}
        if other.get("severity") == "error" and other.get("code"):
            other_codes.add(other["code"])
    for code in sorted(other_codes):
        if code not in waived:
            add("publish-unresolved-finding", "error",
                "other gate blocked %r and it is not waived" % (code,),
                "fix the finding or waive it with a reason",
                "review")
    for code in sorted(waived):
        if code not in other_codes:
            add("publish-waiver-unknown-code", "warning",
                "waiver for %r matches no blocked finding" % (code,),
                "waive only codes the other gates actually raised",
                "review")
    return findings


def _film_publish_gate_normalise(film):
    """Normalise a raw film dict into the plan's stored shape;
    findings are computed from this shape, never from the raw dict,
    so the check can re-derive them."""
    if not isinstance(film, dict):
        raise ValueError("film must be a dict")
    tracks = []
    for t in film.get("audio_tracks", []) or []:
        t = t if isinstance(t, dict) else {}
        tracks.append({
            "kind": t.get("kind"),
            "loudness_lufs": _film_publish_gate_num(
                t.get("loudness_lufs"))})
    assets = []
    for a in film.get("assets", []) or []:
        a = a if isinstance(a, dict) else {}
        assets.append({
            "name": a.get("name"),
            "kind": a.get("kind"),
            "licence": a.get("licence"),
            "source": a.get("source")})
    captions = []
    for c in film.get("captions", []) or []:
        c = c if isinstance(c, dict) else {}
        captions.append({
            "start_s": _film_publish_gate_num(c.get("start_s")),
            "end_s": _film_publish_gate_num(c.get("end_s"))})
    review = film.get("visual_review")
    if isinstance(review, dict):
        review = {"approved": bool(review.get("approved", False)),
                  "reviewer": review.get("reviewer"),
                  "notes": review.get("notes")}
    else:
        review = None
    others = []
    for o in film.get("other_gate_findings", []) or []:
        o = o if isinstance(o, dict) else {}
        others.append({"code": o.get("code"),
                       "severity": o.get("severity")})
    waivers = []
    for w in film.get("waivers", []) or []:
        w = w if isinstance(w, dict) else {}
        waivers.append({"code": w.get("code"),
                        "reason": w.get("reason")})
    return {
        "title": str(film.get("title", "")),
        "duration_s": _film_publish_gate_num(
            film.get("duration_s"), 0.0) or 0.0,
        "width": _film_publish_gate_num(film.get("width")),
        "height": _film_publish_gate_num(film.get("height")),
        "fps": _film_publish_gate_num(film.get("fps")),
        "container": film.get("container"),
        "audio_tracks": tracks,
        "assets": assets,
        "has_words": bool(film.get("has_words", False)),
        "captions": captions,
        "visual_review": review,
        "other_gate_findings": others,
        "waivers": waivers,
        "publish": bool(film.get("publish", False))}


def film_publish_gate_plan(film, publish=None):
    """Plan the publish gate for a rendered film (kanvis-video
    model: auto checks + human visual review).

    ``film`` is a dict: {"title", "duration_s", "width", "height",
    "fps" (24/25/30/60), "container" ("mp4"), "audio_tracks":
    [{"kind": voiceover/music/sfx, "loudness_lufs"}],
    "assets": [{"name", "kind", "licence", "source"}],
    "has_words": bool, "captions": [{"start_s", "end_s"}],
    "visual_review": {"approved": bool, "reviewer", "notes"},
    "other_gate_findings": [{"code", "severity"}], "waivers":
    [{"code", "reason"}], "publish": bool}. ``publish`` here
    overrides the film's own flag. Errors block publishing;
    warnings do not. ``publish_ready`` is true only when there are
    no errors AND a human approved the final render — auto checks
    alone never publish.
    """
    normalised = _film_publish_gate_normalise(film)
    if publish is not None:
        normalised["publish"] = bool(publish)
    findings = _film_publish_gate_findings(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    review = normalised["visual_review"]
    visual_approved = bool(review and review.get("approved", False))
    normalised.update({
        "kind": "film_publish_gate", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0,
        "publish_ready": errors == 0 and visual_approved})
    return normalised


def film_publish_gate_check(plan):
    """Validate a :func:`film_publish_gate_plan` dict; findings are
    re-derived from the stored film, never trusted from the plan's
    own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "film_publish_gate":
        raise ValueError("not a film_publish_gate_plan dict")
    findings = _film_publish_gate_findings(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    review = plan.get("visual_review")
    visual_approved = bool(review and review.get("approved", False))
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "publish_ready": errors == 0 and visual_approved,
            "coverage": film_publish_gate_coverage()}


def film_publish_gate_report(plan):
    """Gate result + per-code counts for one publish-gate plan."""
    result = film_publish_gate_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = film_publish_gate_text(plan)
    return result


def film_publish_gate_text(plan):
    """One-line summary + one line per finding."""
    result = film_publish_gate_check(plan)
    lines = ["publish gate: %d error(s), %d warning(s), "
             "publish_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["publish_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def film_publish_gate_coverage():
    """The six publish-gate guarantees, all enforced by this gate,
    plus the honest pipeline coverage behind them: the gate checks
    the declared master, audio, licences, captions, visual review
    and waivers; it does not re-decode the media file (FFprobe /
    full-decode stays outside), and platform limits are declared,
    not fetched live."""
    return {"total": len(FILM_PUBLISH_GATE_GUARANTEES),
            "enforced": len(FILM_PUBLISH_GATE_GUARANTEES),
            "guarantees": [g[0] for g in FILM_PUBLISH_GATE_GUARANTEES],
            "pipeline": [
                {"stage": "format", "status": "covered",
                 "note": "container, resolution, fps, duration and "
                 "aspect are gated from the declared master"},
                {"stage": "audio", "status": "covered",
                 "note": "tracks present and named; loudness "
                 "declared inside -16..-14 LUFS"},
                {"stage": "licence", "status": "covered",
                 "note": "every asset names a licence; unlicensed "
                 "and copyleft assets block publishing"},
                {"stage": "captions", "status": "covered",
                 "note": "spoken words need captions inside the "
                 "film"},
                {"stage": "visual", "status": "covered",
                 "note": "a human must approve the final render; "
                 "auto checks alone never publish"},
                {"stage": "review", "status": "covered",
                 "note": "other gates' errors need a fix or a "
                 "reasoned waiver"},
                {"stage": "decode", "status": "new",
                 "note": "the gate trusts the declared master; "
                 "FFprobe/full-decode verification is not in the "
                 "Pen yet"},
                {"stage": "platform_limits", "status": "new",
                 "note": "platform caps are declared, not fetched "
                 "live"}]}

# --- motif review gate (WeftCut model, 2026-12-09) -------------------------
# A Motif is a code-written animated overlay (lower third, countdown,
# text FX, clipping set) rendered deterministically frame by frame;
# agent edits land in a reviewable timeline diff (Changes tab,
# Approve all / Revert all, diff-marked time ranges); Tacks are
# time-pinned questions the agent leaves for a human call, which
# follow the content and flag themselves outdated when it changes.
# This gate is the model + the contract only; no WeftCut code is
# copied (MIT).
MOTIF_KINDS = (
    "lower_third", "countdown", "text_fx", "headline", "stamp",
    "paper", "sticker", "custom")

MOTIF_REVIEW_GUARANTEES = (
    ("motifs", "every overlay is a declared motif with a known "
     "kind, a span inside the film, and a deterministic render"),
    ("custom", "a custom motif ships only with a written recipe"),
    ("diff", "agent edits start from a restore checkpoint and "
     "every change is listed with kind, span and detail"),
    ("decision", "the timeline diff is approved or reverted "
     "before shipping; an approval names its reviewer"),
    ("tacks", "no open or outdated tack ships; every time-pinned "
     "question is resolved"),
    ("review", "a human approved the motif render and the diff; "
     "auto checks alone never ship"),
)


def _motif_review_num(value, default=None):
    """A float, or *default* when the value is missing or not a number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _motif_review_findings(film):
    """Findings for a normalised motif-review film dict (shared by
    the plan and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    duration = _motif_review_num(film.get("duration_s"), 0.0) or 0.0
    if duration <= 0:
        add("motif-bad-duration", "error",
            "duration_s is %s, not a positive number" % (duration,),
            "give the film its rendered duration in seconds",
            "motifs")
    ship = bool(film.get("ship", False))
    seen_names = set()
    for motif in film.get("motifs", []) or []:
        motif = motif if isinstance(motif, dict) else {}
        name = motif.get("name") or "motif"
        kind = str(motif.get("kind", "") or "")
        if kind not in MOTIF_KINDS:
            add("motif-unknown-kind", "error",
                "motif %r has kind %r, not one of %s"
                % (name, motif.get("kind"), ", ".join(MOTIF_KINDS)),
                "use a built-in motif kind or 'custom' with a "
                "recipe", "motifs")
        if name in seen_names:
            add("motif-duplicate-name", "error",
                "motif name %r is used twice" % (name,),
                "give every motif its own name", "motifs")
        seen_names.add(name)
        start = _motif_review_num(motif.get("start_s"))
        end = _motif_review_num(motif.get("end_s"))
        if start is None or end is None or end <= start:
            add("motif-bad-span", "error",
                "motif %r spans %s-%s s, not a positive span"
                % (name, motif.get("start_s"), motif.get("end_s")),
                "give the motif a start before its end", "motifs")
        elif duration > 0 and (start < 0 or end > duration):
            add("motif-outside-film", "error",
                "motif %r spans %.2f-%.2f s, outside the %.2f s film"
                % (name, start, end, duration),
                "keep every motif inside 0..duration_s", "motifs")
        if motif.get("deterministic") is not True:
            add("motif-not-deterministic", "error",
                "motif %r is not deterministic — the same frame "
                "must always render the same pixels" % (name,),
                "render the motif from code, frame by frame, with "
                "no wall-clock or random input", "motifs")
        if kind == "custom" and not str(
                motif.get("recipe", "") or "").strip():
            add("motif-custom-no-recipe", "error",
                "custom motif %r has no recipe" % (name,),
                "write the authoring recipe for the custom motif",
                "custom")
    diff = film.get("diff")
    if diff is not None:
        diff = diff if isinstance(diff, dict) else {}
        if not diff.get("checkpoint"):
            add("motif-diff-no-checkpoint", "error",
                "agent edits have no restore checkpoint",
                "take a one-click-restore checkpoint before the "
                "agent edits the timeline", "diff")
        for change in diff.get("changes", []) or []:
            change = change if isinstance(change, dict) else {}
            ckind = str(change.get("kind", "") or "")
            if ckind not in ("added", "removed", "modified"):
                add("motif-diff-unknown-kind", "error",
                    "change %r has kind %r, not added/removed/"
                    "modified" % (change.get("detail"),
                                  change.get("kind")),
                    "mark every change added, removed or modified",
                    "diff")
            cstart = _motif_review_num(change.get("start_s"))
            cend = _motif_review_num(change.get("end_s"))
            if cstart is None or cend is None or cend <= cstart:
                add("motif-diff-bad-span", "error",
                    "change %r spans %s-%s s, not a positive span"
                    % (change.get("detail"), change.get("start_s"),
                       change.get("end_s")),
                    "give the change a start before its end", "diff")
            elif duration > 0 and (cstart < 0 or cend > duration):
                add("motif-diff-outside", "error",
                    "change %r spans %.2f-%.2f s, outside the %.2f s "
                    "film" % (change.get("detail"), cstart, cend,
                              duration),
                    "keep every change inside 0..duration_s", "diff")
            if not str(change.get("detail", "") or "").strip():
                add("motif-diff-no-detail", "error",
                    "a change names no detail",
                    "say what the change did, before and after",
                    "diff")
        decision = diff.get("decision")
        if decision is None:
            if ship:
                add("motif-diff-undecided", "error",
                    "shipping requested with the timeline diff "
                    "neither approved nor reverted",
                    "approve all or revert all before shipping",
                    "decision")
            else:
                add("motif-diff-pending", "warning",
                    "the timeline diff is neither approved nor "
                    "reverted yet",
                    "approve all or revert all before shipping",
                    "decision")
        elif decision == "approved":
            if not str(diff.get("reviewer", "") or "").strip():
                add("motif-diff-no-reviewer", "warning",
                    "the diff was approved but names no reviewer",
                    "record who approved the diff", "decision")
        elif decision == "reverted":
            pass
        else:
            add("motif-diff-bad-decision", "error",
                "diff decision %r is not approved/reverted"
                % (decision,),
                "decide the diff: approve all or revert all",
                "decision")
    for tack in film.get("tacks", []) or []:
        tack = tack if isinstance(tack, dict) else {}
        text = tack.get("text") or "tack"
        status = str(tack.get("status", "") or "")
        if tack.get("outdated"):
            add("motif-tack-outdated", "error",
                "tack %r is outdated — the content under it changed"
                % (text,),
                "re-answer the tack against the new content",
                "tacks")
        elif status == "open":
            add("motif-tack-open", "error",
                "tack %r is still open — the agent waits on a "
                "human call" % (text,),
                "answer the tack or resolve it before shipping",
                "tacks")
        elif status == "answered":
            add("motif-tack-unresolved", "warning",
                "tack %r is answered but not resolved" % (text,),
                "confirm the agent acted on the answer and resolve "
                "the tack", "tacks")
        elif status == "resolved":
            pass
        else:
            add("motif-tack-unknown-status", "error",
                "tack %r has status %r, not open/answered/resolved"
                % (text, tack.get("status")),
                "mark the tack open, answered or resolved", "tacks")
        tstart = _motif_review_num(tack.get("start_s"))
        tend = _motif_review_num(tack.get("end_s"))
        if tstart is None or tend is None or tend <= tstart:
            add("motif-tack-bad-span", "error",
                "tack %r spans %s-%s s, not a positive span"
                % (text, tack.get("start_s"), tack.get("end_s")),
                "pin the tack to the stretch of time it covers",
                "tacks")
        elif duration > 0 and (tstart < 0 or tend > duration):
            add("motif-tack-outside", "error",
                "tack %r spans %.2f-%.2f s, outside the %.2f s film"
                % (text, tstart, tend, duration),
                "keep every tack inside 0..duration_s", "tacks")
    review = film.get("review")
    review_approved = False
    if review is None:
        if ship:
            add("motif-review-missing", "error",
                "shipping requested with no human review of the "
                "motifs and the diff",
                "a human must look at the motif render and the diff "
                "and approve them before shipping", "review")
        else:
            add("motif-review-pending", "warning",
                "no human review yet — auto checks alone never ship",
                "look at the motif render and the diff and approve "
                "them before shipping", "review")
    else:
        review = review if isinstance(review, dict) else {}
        review_approved = bool(review.get("approved", False))
        if not review_approved:
            add("motif-review-not-approved", "error",
                "human review did not approve the motifs and the "
                "diff",
                "fix what the reviewer flagged and re-review",
                "review")
        elif not str(review.get("reviewer", "") or "").strip():
            add("motif-review-no-reviewer", "warning",
                "review approved but names no reviewer",
                "record who approved the motifs and the diff",
                "review")
    return findings


def _motif_review_normalise(film):
    """Normalise a raw film dict into the plan's stored shape;
    findings are computed from this shape, never from the raw dict,
    so the check can re-derive them."""
    if not isinstance(film, dict):
        raise ValueError("film must be a dict")
    motifs = []
    for m in film.get("motifs", []) or []:
        m = m if isinstance(m, dict) else {}
        motifs.append({
            "name": m.get("name"),
            "kind": m.get("kind"),
            "start_s": _motif_review_num(m.get("start_s")),
            "end_s": _motif_review_num(m.get("end_s")),
            "deterministic": m.get("deterministic"),
            "recipe": m.get("recipe")})
    diff = film.get("diff")
    if isinstance(diff, dict):
        changes = []
        for c in diff.get("changes", []) or []:
            c = c if isinstance(c, dict) else {}
            changes.append({
                "kind": c.get("kind"),
                "start_s": _motif_review_num(c.get("start_s")),
                "end_s": _motif_review_num(c.get("end_s")),
                "detail": c.get("detail")})
        diff = {"checkpoint": bool(diff.get("checkpoint", False)),
                "changes": changes,
                "decision": diff.get("decision"),
                "reviewer": diff.get("reviewer")}
    else:
        diff = None
    tacks = []
    for t in film.get("tacks", []) or []:
        t = t if isinstance(t, dict) else {}
        tacks.append({
            "text": t.get("text"),
            "start_s": _motif_review_num(t.get("start_s")),
            "end_s": _motif_review_num(t.get("end_s")),
            "status": t.get("status"),
            "outdated": bool(t.get("outdated", False))})
    review = film.get("review")
    if isinstance(review, dict):
        review = {"approved": bool(review.get("approved", False)),
                  "reviewer": review.get("reviewer"),
                  "notes": review.get("notes")}
    else:
        review = None
    return {
        "duration_s": _motif_review_num(
            film.get("duration_s"), 0.0) or 0.0,
        "motifs": motifs,
        "diff": diff,
        "tacks": tacks,
        "review": review,
        "ship": bool(film.get("ship", False))}


def motif_review_plan(film, ship=None):
    """Plan the motif review gate for a film with code-written
    overlays and agent edits (WeftCut model: Motifs + timeline
    diff + Tacks).

    ``film`` is a dict: {"duration_s", "motifs": [{"name", "kind":
    lower_third/countdown/text_fx/headline/stamp/paper/sticker/
    custom, "start_s", "end_s", "deterministic": bool, "recipe"
    (custom only)}], "diff": {"checkpoint": bool, "changes":
    [{"kind": added/removed/modified, "start_s", "end_s",
    "detail"}], "decision": approved/reverted/None, "reviewer"},
    "tacks": [{"text", "start_s", "end_s", "status": open/
    answered/resolved, "outdated": bool}], "review": {"approved":
    bool, "reviewer", "notes"}, "ship": bool}. ``ship`` here
    overrides the film's own flag. Errors block shipping;
    warnings do not. ``ship_ready`` is true only when there are
    no errors AND a human approved the motif render and the diff
    — auto checks alone never ship.
    """
    normalised = _motif_review_normalise(film)
    if ship is not None:
        normalised["ship"] = bool(ship)
    findings = _motif_review_findings(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    review = normalised["review"]
    review_approved = bool(review and review.get("approved", False))
    normalised.update({
        "kind": "motif_review", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0,
        "ship_ready": errors == 0 and review_approved})
    return normalised


def motif_review_check(plan):
    """Validate a :func:`motif_review_plan` dict; findings are
    re-derived from the stored film, never trusted from the plan's
    own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "motif_review":
        raise ValueError("not a motif_review_plan dict")
    findings = _motif_review_findings(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    review = plan.get("review")
    review_approved = bool(review and review.get("approved", False))
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "ship_ready": errors == 0 and review_approved,
            "coverage": motif_review_coverage()}


def motif_review_report(plan):
    """Gate result + per-code counts for one motif-review plan."""
    result = motif_review_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = motif_review_text(plan)
    return result


def motif_review_text(plan):
    """One-line summary + one line per finding."""
    result = motif_review_check(plan)
    lines = ["motif review: %d error(s), %d warning(s), "
             "ship_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["ship_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def motif_review_coverage():
    """The six motif-review guarantees, all enforced by this gate,
    plus the honest pipeline coverage behind them: the gate checks
    the declared motifs, the diff, the tacks and the human review;
    it does not re-render frames to prove pixel-identical output
    (frame re-render stays outside), and a restore checkpoint is
    declared, not exercised."""
    return {"total": len(MOTIF_REVIEW_GUARANTEES),
            "enforced": len(MOTIF_REVIEW_GUARANTEES),
            "guarantees": [g[0] for g in MOTIF_REVIEW_GUARANTEES],
            "pipeline": [
                {"stage": "motifs", "status": "covered",
                 "note": "every overlay is a declared motif with a "
                 "known kind, a span inside the film and a "
                 "deterministic render"},
                {"stage": "custom", "status": "covered",
                 "note": "a custom motif ships only with a written "
                 "recipe"},
                {"stage": "diff", "status": "covered",
                 "note": "agent edits start from a restore "
                 "checkpoint and every change names kind, span and "
                 "detail"},
                {"stage": "decision", "status": "covered",
                 "note": "the diff is approved or reverted before "
                 "shipping; an approval names its reviewer"},
                {"stage": "tacks", "status": "covered",
                 "note": "no open or outdated tack ships; every "
                 "time-pinned question is resolved"},
                {"stage": "review", "status": "covered",
                 "note": "a human must approve the motif render "
                 "and the diff; auto checks alone never ship"},
                {"stage": "render", "status": "new",
                 "note": "the gate trusts declared determinism; "
                 "re-rendering frames to prove the same frame "
                 "always yields the same pixels is not in the Pen "
                 "yet"},
                {"stage": "checkpoint_restore", "status": "new",
                 "note": "the checkpoint is declared, not "
                 "exercised — restoring from it is not verified "
                 "by this gate"}]}


# --- ship delivery gate (Orkas-VideoStudio model, 2026-12-09) -----------
# Orkas' `ship`: measure the final file (duration, canvas, audio,
# loudness, narration coverage), return frames from the actual MP4,
# and make every delivery an immutable version — a render made
# before the latest change is rejected as stale, earlier deliveries
# are never overwritten, visual review stays not_checked until a
# human looks at the frames, and a remaining finding can be
# accepted only with its exact code + reason.

SHIP_GATE_GUARANTEES = (
    ("measured", "the delivered file is measured from the actual "
     "MP4: duration, canvas, fps and audio match the declaration"),
    ("loudness", "measured loudness sits inside -16..-14 LUFS"),
    ("narration", "every narration cue is covered and the measured "
     "narration coverage is at least 0.95"),
    ("frames", "frames are returned from the actual MP4 and a "
     "human looked at them before shipping"),
    ("versions", "the delivery is a new immutable version built "
     "after the latest change; earlier deliveries are never "
     "overwritten"),
    ("accepted", "a remaining finding is accepted only with its "
     "exact code and a reason; every other error still blocks"),
)

SHIP_NARRATION_MIN_COVERAGE = 0.95


def _ship_gate_num(value, default=None):
    """A float, or *default* when the value is missing or not a number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _ship_gate_raw_findings(delivery):
    """Raw findings before acceptance is applied, plus whether the
    visual review approved the frames (acceptance waives by exact
    code, so the raw list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    ship = bool(delivery.get("ship", False))
    file_ = delivery.get("file")
    file_ = file_ if isinstance(file_, dict) else {}
    if not str(file_.get("path", "") or "").strip():
        add("ship-no-file", "error",
            "no delivered file path is declared",
            "name the MP4 this delivery ships", "measured")
    declared = file_.get("declared")
    declared = declared if isinstance(declared, dict) else {}
    measured = file_.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    if not measured:
        add("ship-no-measurement", "error",
            "no measurement of the delivered file — duration, "
            "canvas, fps and audio are unmeasured",
            "measure the actual MP4 (ffprobe) before shipping",
            "measured")
    else:
        for field, label in (("duration_s", "duration"),
                             ("width", "width"),
                             ("height", "height"),
                             ("fps", "fps")):
            dec = _ship_gate_num(declared.get(field))
            mea = _ship_gate_num(measured.get(field))
            if dec is None or mea is None:
                continue
            if field == "duration_s":
                mismatch = abs(dec - mea) > 0.05
            else:
                mismatch = dec != mea
            if mismatch:
                add("ship-declared-mismatch", "error",
                    "declared %s %s does not match measured %s"
                    % (label, declared.get(field),
                       measured.get(field)),
                    "re-measure the file or fix the declaration",
                    "measured")
        if measured.get("has_audio") is not True:
            add("ship-no-audio", "error",
                "the measured file has no audio track",
                "render the mix into the delivered MP4", "measured")
        else:
            loudness = _ship_gate_num(measured.get("loudness_lufs"))
            if loudness is None:
                add("ship-loudness-missing", "error",
                    "audio is present but no loudness was measured",
                    "measure loudness (LUFS) on the delivered file",
                    "loudness")
            elif loudness < FILM_PUBLISH_LUFS_MIN \
                    or loudness > FILM_PUBLISH_LUFS_MAX:
                add("ship-loudness-out-of-range", "error",
                    "measured loudness %.1f LUFS is outside "
                    "-16..-14 LUFS" % (loudness,),
                    "normalise the mix to -16..-14 LUFS",
                    "loudness")
    narration = delivery.get("narration")
    narration = narration if isinstance(narration, dict) else {}
    for cue in narration.get("cues", []) or []:
        cue = cue if isinstance(cue, dict) else {}
        if cue.get("covered") is not True:
            add("ship-narration-uncovered", "error",
                "narration cue %r is not covered in the delivered "
                "file" % (cue.get("text") or "cue",),
                "voice the cue or drop it from the narration",
                "narration")
    coverage = _ship_gate_num(measured.get("narration_coverage"))
    if coverage is not None \
            and coverage < SHIP_NARRATION_MIN_COVERAGE:
        add("ship-narration-coverage-low", "error",
            "measured narration coverage %.2f is below %.2f"
            % (coverage, SHIP_NARRATION_MIN_COVERAGE),
            "cover the missing narration before shipping",
            "narration")
    frames = delivery.get("frames")
    frames = frames if isinstance(frames, dict) else {}
    if frames.get("returned") is not True:
        add("ship-frames-not-returned", "error",
            "no frames were returned from the actual MP4",
            "pull frames from the delivered file for review",
            "frames")
    review = frames.get("review")
    visual_approved = False
    if review is None:
        if ship:
            add("ship-visual-not-checked", "error",
                "shipping requested with no visual review of the "
                "frames from the actual MP4",
                "look at the frames from the delivered file and "
                "approve them before shipping", "frames")
        else:
            add("ship-visual-pending", "warning",
                "no visual review yet — the review stays "
                "not_checked until a human looks at the frames",
                "look at the frames from the delivered file",
                "frames")
    else:
        review = review if isinstance(review, dict) else {}
        status = str(review.get("status", "") or "")
        if status == "approved":
            visual_approved = True
            if not str(review.get("reviewer", "") or "").strip():
                add("ship-visual-no-reviewer", "warning",
                    "visual review approved but names no reviewer",
                    "record who looked at the frames", "frames")
        elif status == "not_checked":
            if ship:
                add("ship-visual-not-checked", "error",
                    "shipping requested while the visual review is "
                    "still not_checked",
                    "look at the frames from the delivered file "
                    "and approve them before shipping", "frames")
            else:
                add("ship-visual-pending", "warning",
                    "visual review is not_checked — nobody looked "
                    "at the frames yet",
                    "look at the frames from the delivered file",
                    "frames")
        elif status == "rejected":
            add("ship-visual-rejected", "error",
                "visual review rejected the frames from the "
                "actual MP4",
                "fix what the reviewer flagged and re-review",
                "frames")
        else:
            add("ship-visual-unknown-status", "error",
                "visual review status %r is not approved/"
                "not_checked/rejected" % (review.get("status"),),
                "mark the visual review approved, not_checked or "
                "rejected", "frames")
    version = delivery.get("version")
    version = version if isinstance(version, dict) else {}
    render = _ship_gate_num(version.get("render_version"))
    latest = _ship_gate_num(version.get("latest_change_version"))
    if render is not None and latest is not None \
            and render < latest:
        add("ship-stale-render", "error",
            "render version %s predates the latest change "
            "version %s — the delivered file is stale"
            % (version.get("render_version"),
               version.get("latest_change_version")),
            "re-render after the latest change before shipping",
            "versions")
    number = _ship_gate_num(version.get("number"))
    previous = _ship_gate_num(version.get("previous"))
    if number is not None and previous is not None \
            and number <= previous:
        add("ship-version-not-increased", "error",
            "delivery version %s does not exceed previous "
            "version %s — every delivery is a new immutable "
            "version" % (version.get("number"),
                         version.get("previous")),
            "bump the delivery version above the previous one",
            "versions")
    if version.get("overwrites_previous") is True:
        add("ship-overwrites-previous", "error",
            "this delivery overwrites an earlier delivery",
            "deliver as a new immutable version instead",
            "versions")
    return findings, visual_approved


def _ship_gate_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the visual-review requirement itself
    — ``ship_ready`` still needs an approved review."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("ship-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("ship-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "delivery" % (code,),
                "accept only a finding this gate actually raised, "
                "with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _ship_gate_evaluate(delivery):
    """Final findings, waived codes and visual approval for a
    delivery dict (shared by the plan and the check, so the check
    re-derives them instead of trusting the plan's own list)."""
    raw, visual_approved = _ship_gate_raw_findings(delivery)
    accepted = delivery.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _ship_gate_apply_accepted(raw, accepted)
    return final, waived, visual_approved


def _ship_gate_findings(delivery):
    """Final findings for a delivery dict (plan/check shape)."""
    return _ship_gate_evaluate(delivery)[0]


def _ship_gate_normalise(delivery):
    """Normalise a raw delivery dict into the plan's stored shape;
    findings are computed from this shape, never from the raw dict,
    so the check can re-derive them."""
    if not isinstance(delivery, dict):
        raise ValueError("delivery must be a dict")
    file_ = delivery.get("file")
    file_ = file_ if isinstance(file_, dict) else {}
    declared = file_.get("declared")
    declared = declared if isinstance(declared, dict) else {}
    measured = file_.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    declared_n = {f: _ship_gate_num(declared.get(f))
                  for f in ("duration_s", "width", "height", "fps")}
    measured_n = {f: _ship_gate_num(measured.get(f))
                  for f in ("duration_s", "width", "height", "fps")}
    measured_n["has_audio"] = measured.get("has_audio")
    measured_n["loudness_lufs"] = _ship_gate_num(
        measured.get("loudness_lufs"))
    measured_n["narration_coverage"] = _ship_gate_num(
        measured.get("narration_coverage"))
    narration = delivery.get("narration")
    narration = narration if isinstance(narration, dict) else {}
    cues = []
    for c in narration.get("cues", []) or []:
        c = c if isinstance(c, dict) else {}
        cues.append({"text": c.get("text"),
                     "start_s": _ship_gate_num(c.get("start_s")),
                     "end_s": _ship_gate_num(c.get("end_s")),
                     "covered": c.get("covered")})
    frames = delivery.get("frames")
    frames = frames if isinstance(frames, dict) else {}
    review = frames.get("review")
    if isinstance(review, dict):
        review = {"status": review.get("status"),
                  "reviewer": review.get("reviewer")}
    else:
        review = None
    version = delivery.get("version")
    version = version if isinstance(version, dict) else {}
    accepted = []
    for a in delivery.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "file": {"path": file_.get("path"),
                 "container": file_.get("container"),
                 "declared": declared_n,
                 "measured": measured_n},
        "narration": {"cues": cues},
        "frames": {"returned": frames.get("returned"),
                   "review": review},
        "version": {
            "number": version.get("number"),
            "previous": version.get("previous"),
            "render_version": version.get("render_version"),
            "latest_change_version": version.get(
                "latest_change_version"),
            "overwrites_previous": bool(
                version.get("overwrites_previous", False))},
        "accepted": accepted,
        "ship": bool(delivery.get("ship", False))}


def ship_gate_plan(delivery, ship=None):
    """Plan the ship delivery gate for a rendered film
    (Orkas-VideoStudio model: ``ship`` measures the final file,
    returns frames from the actual MP4, and versions deliveries).

    ``delivery`` is a dict: {"file": {"path", "container",
    "declared": {"duration_s", "width", "height", "fps"},
    "measured": {"duration_s", "width", "height", "fps",
    "has_audio": bool, "loudness_lufs", "narration_coverage"}},
    "narration": {"cues": [{"text", "start_s", "end_s",
    "covered": bool}]}, "frames": {"returned": bool, "review":
    {"status": approved/not_checked/rejected, "reviewer"}},
    "version": {"number", "previous", "render_version",
    "latest_change_version", "overwrites_previous": bool},
    "accepted": [{"code", "reason"}], "ship": bool}. ``ship``
    here overrides the delivery's own flag. Errors block
    shipping; warnings do not. A finding is waived only when an
    acceptance names its exact code with a reason; ``ship_ready``
    is true only when there are no errors AND a human approved
    the frames from the actual MP4 — auto checks alone never ship.
    """
    normalised = _ship_gate_normalise(delivery)
    if ship is not None:
        normalised["ship"] = bool(ship)
    findings, waived, visual_approved = _ship_gate_evaluate(
        normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "ship_gate", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "ship_ready": errors == 0 and visual_approved})
    return normalised


def ship_gate_check(plan):
    """Validate a :func:`ship_gate_plan` dict; findings are
    re-derived from the stored delivery, never trusted from the
    plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "ship_gate":
        raise ValueError("not a ship_gate_plan dict")
    findings, waived, visual_approved = _ship_gate_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "ship_ready": errors == 0 and visual_approved,
            "coverage": ship_gate_coverage()}


def ship_gate_report(plan):
    """Gate result + per-code counts for one ship-gate plan."""
    result = ship_gate_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = ship_gate_text(plan)
    return result


def ship_gate_text(plan):
    """One-line summary + one line per finding."""
    result = ship_gate_check(plan)
    lines = ["ship gate: %d error(s), %d warning(s), "
             "ship_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["ship_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def ship_gate_coverage():
    """The six ship-delivery guarantees, all enforced by this gate,
    plus the honest pipeline coverage behind them: the gate checks
    the declared measurements, loudness, narration, frames,
    versions and acceptances; it does not run ffprobe itself
    (measurements are declared, not re-measured) and it does not
    re-extract frames from the MP4 (frames are declared
    returned)."""
    return {"total": len(SHIP_GATE_GUARANTEES),
            "enforced": len(SHIP_GATE_GUARANTEES),
            "guarantees": [g[0] for g in SHIP_GATE_GUARANTEES],
            "pipeline": [
                {"stage": "measured", "status": "covered",
                 "note": "the delivered file is measured from "
                 "the actual MP4: duration, canvas, fps and "
                 "audio match the declaration"},
                {"stage": "loudness", "status": "covered",
                 "note": "measured loudness sits inside "
                 "-16..-14 LUFS"},
                {"stage": "narration", "status": "covered",
                 "note": "every narration cue is covered and "
                 "the measured narration coverage is at least "
                 "0.95"},
                {"stage": "frames", "status": "covered",
                 "note": "frames are returned from the actual "
                 "MP4 and a human looked at them before "
                 "shipping"},
                {"stage": "versions", "status": "covered",
                 "note": "the delivery is a new immutable "
                 "version built after the latest change; "
                 "earlier deliveries are never overwritten"},
                {"stage": "accepted", "status": "covered",
                 "note": "a remaining finding is accepted only "
                 "with its exact code and a reason; every other "
                 "error still blocks"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared measurements; "
                 "running ffprobe on the MP4 is not in the Pen "
                 "yet"},
                {"stage": "frame_extract", "status": "new",
                 "note": "frames are declared returned from the "
                 "actual MP4; extracting them is not verified "
                 "by this gate"}]}


# --- export check gate (script2film model, 2026-12-09) -------------------
# script2film's F6 check: every export is checked before it may be
# uploaded — audio and video the same length, no black frames
# inside, loudness and peak in range, every SFX really in the mix,
# the film newer than its inputs (a stale film stops the upload),
# the SHA-256 recorded beside the film matching the file, and for
# explainers the first and last frame of every beat in one check
# sheet the agent must read before reporting done, saying what it
# cannot confirm instead of guessing. Taste issues are listed and
# never fail the film (an opening holding one picture too long, too
# many generated shots, an episode too close to the three before
# it); their thresholds come from measuring published films.

EXPORT_CHECK_GUARANTEES = (
    ("lengths", "measured audio and video durations agree within "
     "0.10 s"),
    ("frames", "no black frames inside the film (measured)"),
    ("loudness", "measured loudness sits inside -16..-14 LUFS and "
     "true peak is at most -1 dBTP"),
    ("sfx", "every declared SFX is really in the measured mix"),
    ("fresh", "the film file is newer than every input it was "
     "built from — a stale film stops the upload"),
    ("checksum", "the SHA-256 recorded beside the film matches "
     "the file's actual SHA-256"),
    ("beats", "the per-beat check sheet holds the first and last "
     "frame of every beat, was read before reporting done, and "
     "anything unconfirmed is reported as unconfirmed, never "
     "guessed"),
    ("taste", "taste issues are listed and never fail the film: "
     "an opening holding one picture over 5 s, a generated-shot "
     "share over 0.5, a similarity over 0.8 to the previous "
     "episodes"),
)

EXPORT_AV_MAX_DRIFT_S = 0.10
EXPORT_TRUE_PEAK_MAX_DBTP = -1.0
EXPORT_OPENING_HOLD_MAX_S = 5.0
EXPORT_GENERATED_MAX_SHARE = 0.5
EXPORT_PREVIOUS_SIMILARITY_MAX = 0.8


def _export_check_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _export_check_raw_findings(export):
    """Raw findings before acceptance is applied, plus whether the
    beat sheet was approved by a human (acceptance waives by exact
    code, so the raw list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    upload = bool(export.get("upload", False))
    file_ = export.get("file")
    file_ = file_ if isinstance(file_, dict) else {}
    if not str(file_.get("path", "") or "").strip():
        add("export-no-file", "error",
            "no exported file path is declared",
            "name the MP4 this export checks", "lengths")
    measured = file_.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    if not measured:
        add("export-no-measurement", "error",
            "no measurement of the exported file — durations, "
            "black frames, loudness, peak, SFX, checksum and "
            "freshness are unmeasured",
            "measure the actual MP4 (ffprobe + frame scan) "
            "before uploading", "lengths")
    else:
        audio_s = _export_check_num(
            measured.get("audio_duration_s"))
        video_s = _export_check_num(
            measured.get("video_duration_s"))
        if audio_s is None or video_s is None:
            add("export-av-length-missing", "error",
                "audio or video duration was not measured",
                "measure both durations on the exported file",
                "lengths")
        elif abs(audio_s - video_s) > EXPORT_AV_MAX_DRIFT_S:
            add("export-av-length-mismatch", "error",
                "audio %.2f s and video %.2f s differ by more "
                "than %.2f s" % (audio_s, video_s,
                                EXPORT_AV_MAX_DRIFT_S),
                "re-render so audio and video end together",
                "lengths")
        black = _export_check_num(
            measured.get("black_frames_interior"))
        if black is None:
            add("export-black-frames-missing", "error",
                "interior black frames were not counted",
                "scan the exported file for black frames",
                "frames")
        elif black > 0:
            add("export-black-frames", "error",
                "%d black frame(s) inside the film"
                % (int(black),),
                "cut the black frames out of the export",
                "frames")
        loudness = _export_check_num(measured.get("loudness_lufs"))
        if loudness is None:
            add("export-loudness-missing", "error",
                "audio is present but no loudness was measured",
                "measure loudness (LUFS) on the exported file",
                "loudness")
        elif loudness < FILM_PUBLISH_LUFS_MIN \
                or loudness > FILM_PUBLISH_LUFS_MAX:
            add("export-loudness-out-of-range", "error",
                "measured loudness %.1f LUFS is outside "
                "-16..-14 LUFS" % (loudness,),
                "normalise the mix to -16..-14 LUFS",
                "loudness")
        peak = _export_check_num(measured.get("true_peak_dbtp"))
        if peak is None:
            add("export-true-peak-missing", "error",
                "true peak was not measured",
                "measure true peak (dBTP) on the exported file",
                "loudness")
        elif peak > EXPORT_TRUE_PEAK_MAX_DBTP:
            add("export-true-peak-high", "error",
                "measured true peak %.1f dBTP is above %.1f dBTP"
                % (peak, EXPORT_TRUE_PEAK_MAX_DBTP),
                "pull the master down so true peak stays at or "
                "below -1 dBTP", "loudness")
        declared_sfx = measured.get("sfx_declared")
        declared_sfx = declared_sfx \
            if isinstance(declared_sfx, list) else []
        present_sfx = measured.get("sfx_present")
        present_sfx = present_sfx \
            if isinstance(present_sfx, list) else []
        for name in declared_sfx:
            if name not in present_sfx:
                add("export-sfx-missing", "error",
                    "declared SFX %r is not in the measured mix"
                    % (name,),
                    "mix the SFX in or drop it from the "
                    "declaration", "sfx")
        film_mtime = _export_check_num(measured.get("mtime"))
        inputs = measured.get("inputs")
        inputs = inputs if isinstance(inputs, list) else []
        if film_mtime is None:
            add("export-freshness-unknown", "error",
                "the film's modification time was not recorded",
                "record the exported file's mtime", "fresh")
        else:
            newest = None
            newest_path = None
            for inp in inputs:
                inp = inp if isinstance(inp, dict) else {}
                mtime = _export_check_num(inp.get("mtime"))
                if mtime is not None and (newest is None
                                          or mtime > newest):
                    newest = mtime
                    newest_path = inp.get("path")
            if newest is not None and newest > film_mtime:
                add("export-stale-film", "error",
                    "the film (mtime %.0f) predates its input %r "
                    "(mtime %.0f) — the export is stale"
                    % (film_mtime, newest_path, newest),
                    "re-render after the latest input change",
                    "fresh")
        sha = measured.get("sha256")
        recorded = measured.get("recorded_sha256")
        if not sha or not recorded:
            add("export-checksum-missing", "error",
                "no SHA-256 recorded beside the film, or none "
                "measured from the file",
                "hash the exported file and record its SHA-256 "
                "beside it", "checksum")
        elif str(sha) != str(recorded):
            add("export-checksum-mismatch", "error",
                "recorded SHA-256 %s does not match the file's "
                "%s — a different file would be uploaded"
                % (str(recorded)[:12], str(sha)[:12]),
                "re-hash the exported file and record the true "
                "SHA-256", "checksum")
    for beat in export.get("beats", []) or []:
        beat = beat if isinstance(beat, dict) else {}
        name = beat.get("id") or "beat"
        if beat.get("first_frame") is not True:
            add("export-beat-missing-frame", "error",
                "beat %r has no first frame in the check sheet"
                % (name,),
                "put the beat's first frame in the check sheet",
                "beats")
        if beat.get("last_frame") is not True:
            add("export-beat-missing-frame", "error",
                "beat %r has no last frame in the check sheet"
                % (name,),
                "put the beat's last frame in the check sheet",
                "beats")
    sheet = export.get("sheet")
    sheet = sheet if isinstance(sheet, dict) else {}
    sheet_approved = False
    if not sheet:
        if upload:
            add("export-sheet-missing", "error",
                "upload requested with no per-beat check sheet",
                "build the first+last-frame sheet for every "
                "beat before uploading", "beats")
        else:
            add("export-sheet-pending", "warning",
                "no per-beat check sheet yet — the sheet stays "
                "pending until it is built and read",
                "build the first+last-frame sheet for every "
                "beat", "beats")
    else:
        if sheet.get("read") is not True:
            if upload:
                add("export-sheet-not-read", "error",
                    "upload requested before the check sheet "
                    "was read",
                    "read the first+last frames of every beat "
                    "before uploading", "beats")
            else:
                add("export-sheet-pending", "warning",
                    "the check sheet was built but not read yet",
                    "read the first+last frames of every beat",
                    "beats")
        review = sheet.get("review")
        if review is None:
            if upload:
                add("export-sheet-not-approved", "error",
                    "upload requested with no human approval of "
                    "the check sheet",
                    "have a human approve the beat sheet before "
                    "uploading", "beats")
            else:
                add("export-sheet-pending", "warning",
                    "no human approval of the check sheet yet",
                    "have a human approve the beat sheet",
                    "beats")
        else:
            review = review if isinstance(review, dict) else {}
            status = str(review.get("status", "") or "")
            if status == "approved":
                sheet_approved = True
                if not str(review.get("reviewer", "") or ""
                           ).strip():
                    add("export-sheet-no-reviewer", "warning",
                        "beat sheet approved but names no "
                        "reviewer",
                        "record who read the check sheet",
                        "beats")
            elif status == "rejected":
                add("export-sheet-rejected", "error",
                    "the beat sheet was rejected by a human "
                    "reviewer",
                    "fix what the reviewer flagged and rebuild "
                    "the sheet", "beats")
            else:
                if upload:
                    add("export-sheet-not-approved", "error",
                        "upload requested with no human approval "
                        "of the check sheet",
                        "have a human approve the beat sheet "
                        "before uploading", "beats")
                else:
                    add("export-sheet-pending", "warning",
                        "no human approval of the check sheet "
                        "yet",
                        "have a human approve the beat sheet",
                        "beats")
    taste = export.get("taste")
    taste = taste if isinstance(taste, dict) else {}
    hold = _export_check_num(taste.get("opening_hold_s"))
    if hold is not None and hold > EXPORT_OPENING_HOLD_MAX_S:
        add("export-taste-opening-hold", "warning",
            "the opening holds one picture for %.1f s (over "
            "%.1f s) — a taste issue, the film still ships"
            % (hold, EXPORT_OPENING_HOLD_MAX_S),
            "cut the opening sooner, or leave it — taste "
            "never blocks", "taste")
    share = _export_check_num(taste.get("generated_share"))
    if share is not None and share > EXPORT_GENERATED_MAX_SHARE:
        add("export-taste-generated-share", "warning",
            "generated shots are %.0f%% of the film (over "
            "%.0f%%) — a taste issue, the film still ships"
            % (share * 100.0, EXPORT_GENERATED_MAX_SHARE * 100.0),
            "swap in more code-drawn shots, or leave it — "
            "taste never blocks", "taste")
    similar = _export_check_num(taste.get("previous_similarity"))
    if similar is not None \
            and similar > EXPORT_PREVIOUS_SIMILARITY_MAX:
        add("export-taste-too-close", "warning",
            "this episode is %.2f similar to the previous ones "
            "(over %.2f) — a taste issue, the film still ships"
            % (similar, EXPORT_PREVIOUS_SIMILARITY_MAX),
            "vary the shots, or leave it — taste never "
            "blocks", "taste")
    return findings, sheet_approved


def _export_check_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the beat-sheet approval itself —
    ``export_ready`` still needs an approved sheet review."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("export-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("export-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "export" % (code,),
                "accept only a finding this gate actually raised, "
                "with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _export_check_evaluate(export):
    """Final findings, waived codes and sheet approval for an
    export dict (shared by the plan and the check, so the check
    re-derives them instead of trusting the plan's own list)."""
    raw, sheet_approved = _export_check_raw_findings(export)
    accepted = export.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _export_check_apply_accepted(raw, accepted)
    return final, waived, sheet_approved


def _export_check_findings(export):
    """Final findings for an export dict (plan/check shape)."""
    return _export_check_evaluate(export)[0]


def _export_check_normalise(export):
    """Normalise a raw export dict into the plan's stored shape;
    findings are computed from this shape, never from the raw dict,
    so the check can re-derive them."""
    if not isinstance(export, dict):
        raise ValueError("export must be a dict")
    file_ = export.get("file")
    file_ = file_ if isinstance(file_, dict) else {}
    measured = file_.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    inputs = []
    for inp in measured.get("inputs", []) or []:
        inp = inp if isinstance(inp, dict) else {}
        inputs.append({"path": inp.get("path"),
                       "mtime": _export_check_num(
                           inp.get("mtime"))})
    beats = []
    for b in export.get("beats", []) or []:
        b = b if isinstance(b, dict) else {}
        beats.append({"id": b.get("id"),
                      "start_s": _export_check_num(
                          b.get("start_s")),
                      "end_s": _export_check_num(b.get("end_s")),
                      "first_frame": b.get("first_frame"),
                      "last_frame": b.get("last_frame")})
    sheet = export.get("sheet")
    sheet = sheet if isinstance(sheet, dict) else {}
    review = sheet.get("review")
    if isinstance(review, dict):
        review = {"status": review.get("status"),
                  "reviewer": review.get("reviewer")}
    else:
        review = None
    taste = export.get("taste")
    taste = taste if isinstance(taste, dict) else {}
    accepted = []
    for a in export.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "file": {"path": file_.get("path"),
                 "container": file_.get("container"),
                 "measured": {
                     "duration_s": _export_check_num(
                         measured.get("duration_s")),
                     "audio_duration_s": _export_check_num(
                         measured.get("audio_duration_s")),
                     "video_duration_s": _export_check_num(
                         measured.get("video_duration_s")),
                     "black_frames_interior": _export_check_num(
                         measured.get("black_frames_interior")),
                     "black_frames_total": _export_check_num(
                         measured.get("black_frames_total")),
                     "loudness_lufs": _export_check_num(
                         measured.get("loudness_lufs")),
                     "true_peak_dbtp": _export_check_num(
                         measured.get("true_peak_dbtp")),
                     "sfx_declared": list(
                         measured.get("sfx_declared") or [])
                     if isinstance(
                         measured.get("sfx_declared"), list)
                     else [],
                     "sfx_present": list(
                         measured.get("sfx_present") or [])
                     if isinstance(
                         measured.get("sfx_present"), list)
                     else [],
                     "sha256": measured.get("sha256"),
                     "recorded_sha256": measured.get(
                         "recorded_sha256"),
                     "mtime": _export_check_num(
                         measured.get("mtime")),
                     "inputs": inputs}},
        "beats": beats,
        "sheet": {"read": sheet.get("read"),
                  "unconfirmed": list(sheet.get("unconfirmed")
                                      or [])
                  if isinstance(sheet.get("unconfirmed"), list)
                  else [],
                  "review": review},
        "taste": {
            "opening_hold_s": _export_check_num(
                taste.get("opening_hold_s")),
            "generated_share": _export_check_num(
                taste.get("generated_share")),
            "previous_similarity": _export_check_num(
                taste.get("previous_similarity"))},
        "accepted": accepted,
        "upload": bool(export.get("upload", False))}


def export_check_plan(export, upload=None):
    """Plan the export check gate for a rendered film
    (script2film model: F6 checks every export before it may be
    uploaded, and the per-beat check sheet carries the first and
    last frame of every beat).

    ``export`` is a dict: {"file": {"path", "container",
    "measured": {"duration_s", "audio_duration_s",
    "video_duration_s", "black_frames_interior",
    "black_frames_total", "loudness_lufs", "true_peak_dbtp",
    "sfx_declared": [names], "sfx_present": [names],
    "sha256", "recorded_sha256", "mtime",
    "inputs": [{"path", "mtime"}]}}, "beats": [{"id",
    "start_s", "end_s", "first_frame": bool,
    "last_frame": bool}], "sheet": {"read": bool,
    "unconfirmed": [notes], "review": {"status":
    approved/not_checked/rejected, "reviewer"}}, "taste":
    {"opening_hold_s", "generated_share",
    "previous_similarity"}, "accepted": [{"code", "reason"}],
    "upload": bool}. ``upload`` here overrides the export's own
    flag. Errors block uploading; warnings do not — taste issues
    are warnings by design and never fail the film. A finding is
    waived only when an acceptance names its exact code with a
    reason; ``export_ready`` is true only when there are no errors
    AND a human approved the beat sheet — auto checks alone never
    upload.
    """
    normalised = _export_check_normalise(export)
    if upload is not None:
        normalised["upload"] = bool(upload)
    findings, waived, sheet_approved = _export_check_evaluate(
        normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "export_check", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "export_ready": errors == 0 and sheet_approved})
    return normalised


def export_check_check(plan):
    """Validate an :func:`export_check_plan` dict; findings are
    re-derived from the stored export, never trusted from the
    plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "export_check":
        raise ValueError("not a export_check_plan dict")
    findings, waived, sheet_approved = _export_check_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "export_ready": errors == 0 and sheet_approved,
            "coverage": export_check_coverage()}


def export_check_report(plan):
    """Gate result + per-code counts for one export-check plan."""
    result = export_check_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = export_check_text(plan)
    return result


def export_check_text(plan):
    """One-line summary + one line per finding."""
    result = export_check_check(plan)
    lines = ["export check: %d error(s), %d warning(s), "
             "export_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["export_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def export_check_coverage():
    """The eight export-check guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the gate
    checks the measured lengths, black frames, loudness, SFX, the
    film's freshness against its inputs, the recorded SHA-256 and
    the per-beat sheet; taste is listed and never blocks. It does
    not run ffprobe or scan frames itself (measurements are
    declared, not re-measured) and it does not extract the sheet's
    frames from the MP4 (frames are declared present)."""
    return {"total": len(EXPORT_CHECK_GUARANTEES),
            "enforced": len(EXPORT_CHECK_GUARANTEES),
            "guarantees": [g[0] for g in EXPORT_CHECK_GUARANTEES],
            "pipeline": [
                {"stage": "lengths", "status": "covered",
                 "note": "measured audio and video durations "
                 "agree within 0.10 s"},
                {"stage": "frames", "status": "covered",
                 "note": "no black frames inside the film "
                 "(measured interior count is 0)"},
                {"stage": "loudness", "status": "covered",
                 "note": "measured loudness sits inside "
                 "-16..-14 LUFS and true peak is at most "
                 "-1 dBTP"},
                {"stage": "sfx", "status": "covered",
                 "note": "every declared SFX is really in the "
                 "measured mix"},
                {"stage": "fresh", "status": "covered",
                 "note": "the film file is newer than every "
                 "input it was built from"},
                {"stage": "checksum", "status": "covered",
                 "note": "the SHA-256 recorded beside the film "
                 "matches the file's actual SHA-256"},
                {"stage": "beats", "status": "covered",
                 "note": "the per-beat sheet holds the first "
                 "and last frame of every beat, was read before "
                 "reporting done, and a human approved it; "
                 "unconfirmed items are listed, never guessed"},
                {"stage": "taste", "status": "covered",
                 "note": "taste issues are listed as warnings "
                 "and never fail the film"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared measurements; "
                 "running ffprobe and scanning frames on the "
                 "MP4 is not in the Pen yet"},
                {"stage": "frame_extract", "status": "new",
                 "note": "sheet frames are declared present; "
                 "extracting them from the actual MP4 is not "
                 "verified by this gate"}]}


# --- two-view agreement gate (video2rig model, 2026-12-09) -----------
# video2rig's `check`: before a fitted motion is accepted, the
# generator must have drawn the same motion in both views (front |
# side) — `check` says in seconds whether the two views agree and
# a FAIL means generate the clip again; `review` makes a film of
# the video next to the fit through the same camera and from a
# three-quarter view. The Pen renders its character motion from
# code, so the same idea gates a motion's two camera readings:
# the per-bone joint angles read from the front view must agree
# with the ones read from the side view, the whole-clip fit must
# sit inside the trained-reader benchmark (~3 deg; the old point
# tracker managed only ~21 deg), the worst bone is named, a
# failed take is regenerated, and a human approved the review
# film. AGPL-3.0 source (RECORD ONLY, DO-NOT-EMBED): model +
# contract only, no code copied; the motion source there is a
# paid AI video model and the reader training needs an NVIDIA
# RTX 30+ GPU, both outside the Pen's local-free rule.

TWO_VIEW_AGREEMENT_GUARANTEES = (
    ("views", "both views are present with the same frame count "
     "and the same bone set"),
    ("agreement", "every bone's worst per-frame disagreement "
     "between the two views is at most 10 deg (warns above "
     "5 deg)"),
    ("fit", "the whole-clip RMS disagreement over all bones and "
     "frames is at most 3 deg"),
    ("worst-bone", "the worst bone is named with its worst "
     "disagreement, never just a number"),
    ("regenerate", "a motion that failed the check is accepted "
     "only after it was regenerated — a failed take never ships "
     "as-is"),
    ("review", "the review film (video next to the fit, plus a "
     "three-quarter view) exists and a human approved it"),
)

TWO_VIEW_WARN_DEG = 5.0
TWO_VIEW_MAX_DEG = 10.0
TWO_VIEW_RMS_MAX_DEG = 3.0


def _two_view_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _two_view_series(view, bone):
    """The per-frame angle list for *bone* in *view*, or None when
    the view, the bone or a value in the series is missing."""
    if not isinstance(view, dict):
        return None
    bones = view.get("bones")
    if not isinstance(bones, dict):
        return None
    series = bones.get(bone)
    if not isinstance(series, list):
        return None
    nums = [_two_view_num(v) for v in series]
    if any(v is None for v in nums):
        return None
    return nums


def _two_view_raw_findings(motion):
    """Raw findings before acceptance is applied, plus whether the
    review film was approved by a human, the worst bone with its
    worst disagreement, the whole-clip RMS disagreement and the
    frame count (acceptance waives by exact code, so the raw list
    decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    motion = motion if isinstance(motion, dict) else {}
    review_approved = False
    worst_bone = None
    worst_deg = None
    rms_deg = None
    frames = None
    take = motion.get("motion")
    take = take if isinstance(take, dict) else {}
    if not str(take.get("name", "") or "").strip():
        add("two-view-no-motion", "error",
            "no motion name is declared",
            "name the motion this check reads", "views")
    views = take.get("views")
    views = views if isinstance(views, dict) else {}
    front = views.get("front")
    side = views.get("side")
    front = front if isinstance(front, dict) else None
    side = side if isinstance(side, dict) else None
    # A view with neither a frame count nor any bone is missing,
    # not empty: the normaliser always builds both view dicts, so
    # a missing view arrives as an empty one.
    if front is not None and front.get("frames") is None \
            and not front.get("bones"):
        front = None
    if side is not None and side.get("frames") is None \
            and not side.get("bones"):
        side = None
    if front is None:
        add("two-view-missing-view", "error",
            "the front view reading is missing",
            "read the motion from the front camera too",
            "views")
    if side is None:
        add("two-view-missing-view", "error",
            "the side view reading is missing",
            "read the motion from the side camera too",
            "views")
    if front is not None and side is not None:
        front_frames = _two_view_num(front.get("frames"))
        side_frames = _two_view_num(side.get("frames"))
        if front_frames is None or side_frames is None:
            add("two-view-frame-mismatch", "error",
                "a view does not declare its frame count",
                "record the frame count of each view reading",
                "views")
        elif front_frames != side_frames:
            add("two-view-frame-mismatch", "error",
                "front has %d frames but side has %d"
                % (int(front_frames), int(side_frames)),
                "read both views over the same frames",
                "views")
        front_bones = front.get("bones")
        front_bones = front_bones \
            if isinstance(front_bones, dict) else {}
        side_bones = side.get("bones")
        side_bones = side_bones \
            if isinstance(side_bones, dict) else {}
        only = sorted(set(front_bones) ^ set(side_bones))
        if only:
            add("two-view-bone-mismatch", "error",
                "bones %s are not in both views"
                % (", ".join(only),),
                "read the same bone set from both cameras",
                "views")
        common = sorted(set(front_bones) & set(side_bones))
        if not common:
            add("two-view-no-bones", "error",
                "no bone is read in both views",
                "read at least one bone from both cameras",
                "views")
        squared = []
        count = 0
        for bone in common:
            front_series = _two_view_series(front, bone)
            side_series = _two_view_series(side, bone)
            if front_series is None or side_series is None:
                add("two-view-bone-unreadable", "error",
                    "bone %r has no numeric angle series in a "
                    "view" % (bone,),
                    "record one angle per frame for every bone",
                    "views")
                continue
            n = min(len(front_series), len(side_series))
            if n == 0:
                add("two-view-bone-unreadable", "error",
                    "bone %r has an empty angle series"
                    % (bone,),
                    "record one angle per frame for every bone",
                    "views")
                continue
            diffs = [abs(front_series[i] - side_series[i])
                     for i in range(n)]
            worst = max(diffs)
            squared.extend(d * d for d in diffs)
            count += len(diffs)
            if worst_deg is None or worst > worst_deg:
                worst_deg = worst
                worst_bone = bone
            if worst > TWO_VIEW_MAX_DEG:
                add("two-view-bone-disagreement", "error",
                    "bone %r disagrees by %.1f deg between the "
                    "views (max %.1f deg)"
                    % (bone, worst, TWO_VIEW_MAX_DEG),
                    "re-render the motion so both views draw "
                    "the same joint angles", "agreement")
            elif worst > TWO_VIEW_WARN_DEG:
                add("two-view-bone-warning", "warning",
                    "bone %r disagrees by %.1f deg between the "
                    "views (warn above %.1f deg)"
                    % (bone, worst, TWO_VIEW_WARN_DEG),
                    "watch this bone — it is close to the "
                    "agreement limit", "agreement")
        if count:
            rms_deg = (sum(squared) / count) ** 0.5
            if rms_deg > TWO_VIEW_RMS_MAX_DEG:
                add("two-view-rms-high", "error",
                    "whole-clip RMS disagreement is %.1f deg "
                    "(max %.1f deg)"
                    % (rms_deg, TWO_VIEW_RMS_MAX_DEG),
                    "re-render the motion — the two views do "
                    "not fit the same rig", "fit")
        frames = front_frames
    review = motion.get("review")
    review = review if isinstance(review, dict) else {}
    film = str(review.get("film", "") or "").strip()
    if not film:
        add("two-view-no-review-film", "error",
            "no review film is declared (video next to the fit, "
            "plus a three-quarter view)",
            "render the review film before accepting the "
            "motion", "review")
    else:
        status = review.get("status")
        if status != "approved":
            add("two-view-review-not-approved", "error",
                "the review film is not approved by a human "
                "(status %r)" % (status,),
                "have a human watch the review film and "
                "approve it", "review")
        else:
            review_approved = True
            if not str(review.get("reviewer", "") or "").strip():
                add("two-view-review-no-reviewer", "warning",
                    "the review film is approved but no reviewer "
                    "is named",
                    "record who approved the review film",
                    "review")
    previous = motion.get("previous")
    previous = previous if isinstance(previous, dict) else {}
    if previous.get("decision") == "fail" \
            and not previous.get("regenerated"):
        add("two-view-fail-not-regenerated", "error",
            "the motion failed the two-view check and was not "
            "regenerated",
            "generate the clip again — a failed take never "
            "ships as-is", "regenerate")
    return findings, review_approved, worst_bone, worst_deg, \
        rms_deg, frames


def _two_view_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the review approval itself —
    ``motion_ready`` still needs an approved review film."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("two-view-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("two-view-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "motion" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _two_view_evaluate(motion):
    """Final findings, waived codes, review approval, worst bone,
    RMS and frame count for a motion dict (shared by the plan and
    the check, so the check re-derives them instead of trusting
    the plan's own list)."""
    raw, review_approved, worst_bone, worst_deg, rms_deg, frames = \
        _two_view_raw_findings(motion)
    accepted = motion.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _two_view_apply_accepted(raw, accepted)
    return final, waived, review_approved, worst_bone, worst_deg, \
        rms_deg, frames


def _two_view_findings(motion):
    """Final findings for a motion dict (plan/check shape)."""
    return _two_view_evaluate(motion)[0]


def _two_view_normalise(motion):
    """Normalise a raw motion dict into the plan's stored shape;
    findings are computed from this shape, never from the raw
    dict, so the check can re-derive them."""
    if not isinstance(motion, dict):
        raise ValueError("motion must be a dict")
    take = motion.get("motion")
    take = take if isinstance(take, dict) else {}
    raw_views = take.get("views")
    raw_views = raw_views if isinstance(raw_views, dict) else {}
    views = {}
    for name in ("front", "side"):
        view = raw_views.get(name)
        view = view if isinstance(view, dict) else {}
        bones = view.get("bones")
        bones = bones if isinstance(bones, dict) else {}
        views[name] = {
            "frames": _two_view_num(view.get("frames")),
            "bones": {b: [_two_view_num(v) for v in s]
                      if isinstance(s, list) else None
                      for b, s in bones.items()}}
    review = motion.get("review")
    review = review if isinstance(review, dict) else {}
    previous = motion.get("previous")
    previous = previous if isinstance(previous, dict) else {}
    accepted = []
    for a in motion.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "motion": {"name": take.get("name"),
                   "duration_s": _two_view_num(
                       take.get("duration_s")),
                   "fps": _two_view_num(take.get("fps")),
                   "views": views},
        "review": {"film": review.get("film"),
                   "status": review.get("status"),
                   "reviewer": review.get("reviewer")},
        "previous": {"decision": previous.get("decision"),
                     "regenerated": bool(
                         previous.get("regenerated", False))},
        "accepted": accepted}


def two_view_agreement_plan(motion, regenerate=None):
    """Plan the two-view agreement gate for a character motion
    (video2rig model: `check` says whether the generator drew the
    same motion in both views, and a FAIL means generate the clip
    again; `review` films the video next to the fit).

    ``motion`` is a dict: {"motion": {"name", "duration_s", "fps",
    "views": {"front": {"frames", "bones": {bone: [deg per
    frame]}}, "side": {...}}}, "review": {"film", "status":
    approved/not_checked/rejected, "reviewer"}, "previous":
    {"decision": fail/pass, "regenerated": bool}, "accepted":
    [{"code", "reason"}]}. ``regenerate`` here overrides the
    motion's own previous-regenerated flag. Errors block accepting
    the motion; a per-bone disagreement between 5 and 10 deg is a
    warning. A finding is waived only when an acceptance names its
    exact code with a reason; ``motion_ready`` is true only when
    there are no errors AND a human approved the review film —
    auto checks alone never accept a motion.
    """
    normalised = _two_view_normalise(motion)
    if regenerate is not None:
        normalised["previous"]["regenerated"] = bool(regenerate)
    findings, waived, review_approved, worst_bone, worst_deg, \
        rms_deg, frames = _two_view_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "two_view_agreement", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "motion_ready": errors == 0 and review_approved,
        "worst_bone": worst_bone, "worst_deg": worst_deg,
        "rms_deg": rms_deg, "frames": frames})
    return normalised


def two_view_agreement_check(plan):
    """Validate a :func:`two_view_agreement_plan` dict; findings
    are re-derived from the stored motion, never trusted from the
    plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "two_view_agreement":
        raise ValueError("not a two_view_agreement_plan dict")
    findings, waived, review_approved, worst_bone, worst_deg, \
        rms_deg, frames = _two_view_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "motion_ready": errors == 0 and review_approved,
            "worst_bone": worst_bone, "worst_deg": worst_deg,
            "rms_deg": rms_deg, "frames": frames,
            "coverage": two_view_agreement_coverage()}


def two_view_agreement_report(plan):
    """Gate result + per-code counts for one two-view plan."""
    result = two_view_agreement_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = two_view_agreement_text(plan)
    return result


def two_view_agreement_text(plan):
    """One-line summary + one line per finding."""
    result = two_view_agreement_check(plan)
    lines = ["two-view agreement: %d error(s), %d warning(s), "
             "motion_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["motion_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def two_view_agreement_coverage():
    """The six two-view agreement guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them: the
    gate checks that both views are present with the same frames
    and bones, that every bone agrees within 10 deg (warns above
    5), that the whole-clip RMS sits within 3 deg, that the worst
    bone is named, that a failed take was regenerated, and that
    the review film was approved by a human. It does not read
    joints from a video itself (readings are declared, not
    re-measured) and it does not render the two camera views from
    the motion track (views are declared readings)."""
    return {"total": len(TWO_VIEW_AGREEMENT_GUARANTEES),
            "enforced": len(TWO_VIEW_AGREEMENT_GUARANTEES),
            "guarantees": [g[0]
                           for g in TWO_VIEW_AGREEMENT_GUARANTEES],
            "pipeline": [
                {"stage": "views", "status": "covered",
                 "note": "both views are present with the same "
                 "frame count and the same bone set"},
                {"stage": "agreement", "status": "covered",
                 "note": "every bone's worst per-frame "
                 "disagreement between the views is at most "
                 "10 deg, warning above 5 deg"},
                {"stage": "fit", "status": "covered",
                 "note": "the whole-clip RMS disagreement over "
                 "all bones and frames is at most 3 deg"},
                {"stage": "worst-bone", "status": "covered",
                 "note": "the worst bone is named with its "
                 "worst disagreement"},
                {"stage": "regenerate", "status": "covered",
                 "note": "a motion that failed the check is "
                 "accepted only after it was regenerated"},
                {"stage": "review", "status": "covered",
                 "note": "the review film exists and a human "
                 "approved it"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared joint "
                 "readings; reading joints from the video "
                 "itself is not in the Pen yet"},
                {"stage": "render", "status": "new",
                 "note": "the two views are declared readings; "
                 "rendering both cameras from the same motion "
                 "track is not verified by this gate"}]}


STYLE_KIT_REVIEW_GUARANTEES = (
    ("kit", "a style kit is declared: a known Pen kit (from the "
     "style_kit_plan catalogue) with typography and motion rules"),
    ("palette", "every colour measured in the render is in the "
     "kit palette (paper, inks, accent) within 12 RGB units"),
    ("type", "every text role measured in the render uses the "
     "kit font for that role"),
    ("motion", "the measured motion follows the kit motion rules "
     "(easing, max speed, line weight)"),
    ("critique", "a review critique exists naming what to change "
     "per rule, every unfixed note is retried, and a human "
     "approved it"),
    ("learning", "the learning loop record exists: what changed "
     "since the previous kit, and a failed kit was regenerated"),
)

STYLE_KIT_COLOUR_TOL = 12.0


def _style_kit_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _style_kit_rgb(value):
    """An RGB triple of ints, or None when the value is not one."""
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return None
    nums = []
    for c in value:
        if isinstance(c, bool) or not isinstance(c, (int, float)):
            return None
        if not 0 <= c <= 255:
            return None
        nums.append(int(c))
    return tuple(nums)


def _style_kit_distance(a, b):
    """Euclidean RGB distance between two RGB triples."""
    return (sum((x - y) ** 2 for x, y in zip(a, b))) ** 0.5


def _style_kit_declared_kit(kit):
    """The declared kit validated through the Pen's own
    :func:`film_pipeline.style_kit_plan`: (ok, palette, error).
    ``palette`` is the paper + inks + accent RGB triples the
    measured colours are checked against; ``error`` is the first
    plan error when the kit is invalid."""
    from film_pipeline import style_kit_plan
    declared = kit.get("kit")
    declared = declared if isinstance(declared, dict) else {}
    plan = style_kit_plan(declared.get("style"),
                          line_weight=declared.get("line_weight"),
                          seed=declared.get("seed") or 7,
                          inks=declared.get("inks"))
    if not plan.get("ok"):
        errors = plan.get("errors") or ["invalid style kit"]
        return False, [], str(errors[0])
    inner = plan["kit"]
    palette = [tuple(inner["paper"])] \
        + [tuple(c) for c in inner["inks"]] \
        + [tuple(inner["accent"])]
    return True, palette, ""


def _style_kit_raw_findings(kit):
    """Raw findings before acceptance is applied, plus whether the
    review critique was approved by a human, the kit style name,
    the count of unknown measured colours and the count of
    measured colours (acceptance waives by exact code, so the raw
    list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    kit = kit if isinstance(kit, dict) else {}
    review_approved = False
    style = None
    unknown = 0
    measured_count = 0
    film = kit.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("style-kit-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "kit")
    declared = kit.get("kit")
    declared = declared if isinstance(declared, dict) else {}
    style = declared.get("style")
    kit_ok = False
    palette = []
    if not declared:
        add("style-kit-no-kit", "error",
            "no style kit is declared",
            "declare the style kit this film was rendered "
            "with", "kit")
    else:
        kit_ok, palette, error = _style_kit_declared_kit(kit)
        if not kit_ok:
            add("style-kit-invalid", "error",
                "the declared style kit is invalid: %s" % error,
                "declare a known Pen kit with a line weight in "
                "its range", "kit")
    typography = declared.get("typography")
    typography = typography if isinstance(typography, dict) else {}
    if declared and not typography:
        add("style-kit-no-typography", "error",
            "the style kit declares no typography",
            "name the font for every text role", "kit")
    motion_rules = declared.get("motion")
    motion_rules = motion_rules \
        if isinstance(motion_rules, dict) else {}
    if declared and not motion_rules:
        add("style-kit-no-motion-rules", "error",
            "the style kit declares no motion rules",
            "declare the easing, max speed and line weight "
            "the film must follow", "kit")
    measured = kit.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    if kit_ok:
        colours = measured.get("colours")
        colours = colours if isinstance(colours, list) else []
        if not colours:
            add("style-kit-no-measured-colours", "error",
                "no colours were measured from the render",
                "measure the colours of the rendered frames",
                "palette")
        for entry in colours:
            entry = entry if isinstance(entry, dict) else {}
            rgb = _style_kit_rgb(entry.get("rgb"))
            if rgb is None:
                add("style-kit-bad-colour", "error",
                    "a measured colour is not an RGB triple",
                    "measure colours as RGB triples", "palette")
                continue
            measured_count += 1
            nearest = min(_style_kit_distance(rgb, p)
                          for p in palette)
            if nearest > STYLE_KIT_COLOUR_TOL:
                unknown += 1
                add("style-kit-unknown-colour", "error",
                    "measured colour %s is %.1f RGB units from "
                    "the nearest kit colour (max %.1f)"
                    % (rgb, nearest, STYLE_KIT_COLOUR_TOL),
                    "re-render with the kit palette, or add the "
                    "colour to the kit", "palette")
        fonts = measured.get("fonts")
        fonts = fonts if isinstance(fonts, dict) else {}
        for role, font in sorted(typography.items()):
            if role not in fonts:
                add("style-kit-font-unmeasured", "error",
                    "text role %r has no measured font"
                    % (role,),
                    "measure the font each text role was "
                    "rendered in", "type")
            elif str(fonts[role]) != str(font):
                add("style-kit-wrong-font", "error",
                    "text role %r is rendered in %r, kit says %r"
                    % (role, fonts[role], font),
                    "render the role in the kit font", "type")
        for role in sorted(fonts):
            if role not in typography:
                add("style-kit-undeclared-role", "error",
                    "measured text role %r is not in the kit"
                    % (role,),
                    "declare the role in the kit typography, or "
                    "drop it from the render", "type")
        motion = measured.get("motion")
        motion = motion if isinstance(motion, dict) else {}
        if not motion and measured.get("line_weight") is None:
            add("style-kit-motion-unmeasured", "error",
                "no motion was measured from the render",
                "measure the easing, max speed and line weight "
                "of the render", "motion")
        else:
            easing = motion_rules.get("easing")
            if easing is not None \
                    and motion.get("easing") is not None \
                    and str(motion.get("easing")) != str(easing):
                add("style-kit-wrong-easing", "error",
                    "measured easing is %r, kit says %r"
                    % (motion.get("easing"), easing),
                    "render with the kit easing", "motion")
            max_speed = _style_kit_num(motion_rules.get("max_speed"))
            speed = _style_kit_num(motion.get("max_speed"))
            if max_speed is not None and speed is not None \
                    and speed > max_speed:
                add("style-kit-too-fast", "error",
                    "measured max speed %.2f is above the kit "
                    "max %.2f" % (speed, max_speed),
                    "slow the motion to the kit max speed",
                    "motion")
            line_weight = measured.get("line_weight")
            if line_weight is not None \
                    and line_weight != declared.get("line_weight"):
                add("style-kit-wrong-line-weight", "error",
                    "measured line weight %r is not the kit "
                    "line weight %r"
                    % (line_weight, declared.get("line_weight")),
                    "draw with the kit line weight", "motion")
    learning = kit.get("learning")
    learning = learning if isinstance(learning, dict) else {}
    retried = learning.get("retried")
    retried = retried if isinstance(retried, list) else []
    critique = kit.get("critique")
    critique = critique if isinstance(critique, dict) else {}
    # The normaliser turns a missing critique into an empty dict,
    # so an empty critique IS a missing one — not a critique that
    # merely lacks approval.
    if not critique:
        add("style-kit-no-critique", "error",
            "no review critique exists for this style kit",
            "write the critique: what to change per rule",
            "critique")
    else:
        status = critique.get("status")
        if status != "approved":
            add("style-kit-critique-not-approved", "error",
                "the review critique is not approved by a human "
                "(status %r)" % (status,),
                "have a human read the critique and approve "
                "it", "critique")
        else:
            review_approved = True
            if not str(critique.get("reviewer", "") or "").strip():
                add("style-kit-critique-no-reviewer", "warning",
                    "the critique is approved but no reviewer "
                    "is named",
                    "record who approved the critique",
                    "critique")
        notes = critique.get("notes")
        notes = notes if isinstance(notes, list) else []
        slugs = {g[0] for g in STYLE_KIT_REVIEW_GUARANTEES}
        for note in notes:
            note = note if isinstance(note, dict) else {}
            rule = note.get("rule")
            if rule not in slugs:
                add("style-kit-critique-unknown-rule", "error",
                    "critique note names unknown rule %r"
                    % (rule,),
                    "name a rule this gate enforces",
                    "critique")
            elif not note.get("fixed") and rule not in retried:
                add("style-kit-critique-unfixed", "error",
                    "critique note on %r is not fixed and not "
                    "retried" % (rule,),
                    "fix the note, or retry the rule and record "
                    "it in the learning loop", "critique")
    # Same as the critique above: the normaliser turns a missing
    # learning record into an empty dict, so an empty record IS a
    # missing one.
    if not learning:
        add("style-kit-no-learning", "error",
            "no learning loop record exists for this style kit",
            "record what changed since the previous kit",
            "learning")
    else:
        changed = learning.get("changed")
        if not isinstance(changed, list):
            add("style-kit-no-changes", "error",
                "the learning loop names no changes",
                "list what changed since the previous kit",
                "learning")
        elif not changed and not learning.get("first"):
            add("style-kit-no-changes-noted", "warning",
                "the learning loop records no changes since "
                "the previous kit",
                "record what changed, or mark this the first "
                "kit", "learning")
    previous = kit.get("previous")
    previous = previous if isinstance(previous, dict) else {}
    if previous.get("decision") == "fail" \
            and not previous.get("regenerated"):
        add("style-kit-fail-not-regenerated", "error",
            "the style kit failed the review and was not "
            "regenerated",
            "render the kit again — a failed kit never ships "
            "as-is", "learning")
    return findings, review_approved, style, unknown, \
        measured_count


def _style_kit_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the critique approval itself —
    ``style_kit_ready`` still needs an approved critique."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("style-kit-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("style-kit-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "style kit" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _style_kit_evaluate(kit):
    """Final findings, waived codes, critique approval, kit style,
    unknown-colour count and measured-colour count for a kit dict
    (shared by the plan and the check, so the check re-derives
    them instead of trusting the plan's own list)."""
    raw, review_approved, style, unknown, measured_count = \
        _style_kit_raw_findings(kit)
    accepted = kit.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _style_kit_apply_accepted(raw, accepted)
    return final, waived, review_approved, style, unknown, \
        measured_count


def _style_kit_findings(kit):
    """Final findings for a kit dict (plan/check shape)."""
    return _style_kit_evaluate(kit)[0]


def _style_kit_normalise(kit):
    """Normalise a raw kit dict into the plan's stored shape;
    findings are computed from this shape, never from the raw
    dict, so the check can re-derive them."""
    if not isinstance(kit, dict):
        raise ValueError("kit must be a dict")
    film = kit.get("film")
    film = film if isinstance(film, dict) else {}
    declared = kit.get("kit")
    declared = declared if isinstance(declared, dict) else {}
    typography = declared.get("typography")
    typography = typography if isinstance(typography, dict) else {}
    motion_rules = declared.get("motion")
    motion_rules = motion_rules \
        if isinstance(motion_rules, dict) else {}
    inks = declared.get("inks")
    inks = [_style_kit_rgb(c) for c in inks] \
        if isinstance(inks, list) else None
    measured = kit.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    colours = []
    for entry in measured.get("colours", []) or []:
        entry = entry if isinstance(entry, dict) else {}
        colours.append({"rgb": _style_kit_rgb(entry.get("rgb")),
                        "share": _style_kit_num(
                            entry.get("share"))})
    fonts = measured.get("fonts")
    fonts = fonts if isinstance(fonts, dict) else {}
    motion = measured.get("motion")
    motion = motion if isinstance(motion, dict) else {}
    raw_critique = kit.get("critique")
    if isinstance(raw_critique, dict):
        critique = raw_critique
        notes = []
        for note in critique.get("notes", []) or []:
            note = note if isinstance(note, dict) else {}
            notes.append({"rule": note.get("rule"),
                          "change": note.get("change"),
                          "fixed": bool(note.get("fixed", False))})
        normalised_critique = {"notes": notes,
                               "status": critique.get("status"),
                               "reviewer": critique.get("reviewer")}
    else:
        # A missing critique stays an empty dict — the raw
        # findings treat an empty critique as "no critique",
        # never as a critique that merely lacks approval.
        normalised_critique = {}
    raw_learning = kit.get("learning")
    if isinstance(raw_learning, dict):
        learning = raw_learning
        changed = learning.get("changed")
        changed = changed if isinstance(changed, list) else []
        retried = learning.get("retried")
        retried = retried if isinstance(retried, list) else []
        normalised_learning = {
            "previous_kit": learning.get("previous_kit"),
            "changed": list(changed),
            "retried": list(retried),
            "first": bool(learning.get("first", False))}
    else:
        # Same as the critique above: a missing learning record
        # stays an empty dict.
        normalised_learning = {}
    previous = kit.get("previous")
    previous = previous if isinstance(previous, dict) else {}
    accepted = []
    for a in kit.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name"),
                 "duration_s": _style_kit_num(
                     film.get("duration_s"))},
        "kit": {"style": declared.get("style"),
                "line_weight": declared.get("line_weight"),
                "seed": declared.get("seed"),
                "inks": inks,
                "typography": dict(typography),
                "motion": dict(motion_rules)},
        "measured": {"colours": colours,
                     "fonts": dict(fonts),
                     "motion": dict(motion),
                     "line_weight": measured.get("line_weight")},
        "critique": normalised_critique,
        "learning": normalised_learning,
        "previous": {"decision": previous.get("decision"),
                     "regenerated": bool(
                         previous.get("regenerated", False))},
        "accepted": accepted}


def style_kit_review_plan(kit, regenerate=None):
    """Plan the style-kit review gate for a rendered film
    (drawn-by-code model: a style kit is a measured look — palette
    + typography + motion — and ``review`` critiques it per rule
    while the learning loop records what changed; model + contract
    only, no code copied).

    ``kit`` is a dict: {"film": {"name", "duration_s"}, "kit":
    {"style", "line_weight", "seed", "inks", "typography": {role:
    font}, "motion": {"easing", "max_speed"}}, "measured":
    {"colours": [{"rgb", "share"}], "fonts": {role: font},
    "motion": {"easing", "max_speed"}, "line_weight"},
    "critique": {"notes": [{"rule", "change", "fixed"}], "status":
    approved/not_checked/rejected, "reviewer"}, "learning":
    {"previous_kit", "changed": [...], "retried": [...], "first":
    bool}, "previous": {"decision": fail/pass, "regenerated":
    bool}, "accepted": [{"code", "reason"}]}. The kit style must
    be one of the Pen's own style_kit_plan catalogue names, and
    its line weight must sit in that kit's range. Errors block
    accepting the film; an approved critique with no reviewer
    named, and a learning loop with no changes recorded, are
    warnings. A finding is waived only when an acceptance names
    its exact code with a reason; ``style_kit_ready`` is true only
    when there are no errors AND a human approved the critique —
    auto checks alone never accept a film.
    """
    normalised = _style_kit_normalise(kit)
    if regenerate is not None:
        normalised["previous"]["regenerated"] = bool(regenerate)
    findings, waived, review_approved, style, unknown, \
        measured_count = _style_kit_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "style_kit_review", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "style_kit_ready": errors == 0 and review_approved,
        "style": style, "unknown_colours": unknown,
        "measured_colours": measured_count})
    return normalised


def style_kit_review_check(plan):
    """Validate a :func:`style_kit_review_plan` dict; findings
    are re-derived from the stored kit, never trusted from the
    plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "style_kit_review":
        raise ValueError("not a style_kit_review_plan dict")
    findings, waived, review_approved, style, unknown, \
        measured_count = _style_kit_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "style_kit_ready": errors == 0 and review_approved,
            "style": style, "unknown_colours": unknown,
            "measured_colours": measured_count,
            "coverage": style_kit_review_coverage()}


def style_kit_review_report(plan):
    """Gate result + per-code counts for one style-kit plan."""
    result = style_kit_review_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = style_kit_review_text(plan)
    return result


def style_kit_review_text(plan):
    """One-line summary + one line per finding."""
    result = style_kit_review_check(plan)
    lines = ["style-kit review: %d error(s), %d warning(s), "
             "style_kit_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["style_kit_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def style_kit_review_coverage():
    """The six style-kit review guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the gate
    checks that a known Pen style kit is declared with typography
    and motion rules, that every colour measured in the render
    sits in the kit palette within 12 RGB units, that every text
    role uses the kit font, that the measured motion follows the
    kit rules, that the critique names what to change per rule
    with every unfixed note retried and a human approval, and
    that the learning loop records what changed and a failed kit
    was regenerated. It does not measure colours, fonts or motion
    from the rendered frames itself (measurements are declared,
    not re-measured) and it does not render the kit's frames
    itself (the kit plan is validated, not drawn)."""
    return {"total": len(STYLE_KIT_REVIEW_GUARANTEES),
            "enforced": len(STYLE_KIT_REVIEW_GUARANTEES),
            "guarantees": [g[0]
                           for g in STYLE_KIT_REVIEW_GUARANTEES],
            "pipeline": [
                {"stage": "kit", "status": "covered",
                 "note": "a known Pen style kit is declared with "
                 "typography and motion rules"},
                {"stage": "palette", "status": "covered",
                 "note": "every colour measured in the render is "
                 "in the kit palette within 12 RGB units"},
                {"stage": "type", "status": "covered",
                 "note": "every text role uses the kit font for "
                 "that role"},
                {"stage": "motion", "status": "covered",
                 "note": "the measured motion follows the kit "
                 "motion rules (easing, max speed, line "
                 "weight)"},
                {"stage": "critique", "status": "covered",
                 "note": "the critique names what to change per "
                 "rule, every unfixed note is retried, and a "
                 "human approved it"},
                {"stage": "learning", "status": "covered",
                 "note": "the learning loop records what changed "
                 "and a failed kit was regenerated"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared measurements; "
                 "measuring colours, fonts and motion from the "
                 "rendered frames is not in the Pen yet"},
                {"stage": "render", "status": "new",
                 "note": "the kit plan is validated, not drawn; "
                 "rendering the kit's frames is not verified by "
                 "this gate"}]}


# --- determinism contract gate (franken_manim model, from scratch) --------
DETERMINISM_GUARANTEES = (
    ("closure", "every input that can change a pixel is in the "
     "content-hashed input closure (script, assets, fonts, "
     "seed)"),
    ("seed", "every random draw is seeded from the declared "
     "seed; no unseeded draws"),
    ("clock", "time comes from a rational frame clock (frame "
     "index / fps), never wall-clock or float accumulation"),
    ("repeat", "two renders of the same closure produce "
     "identical frame hashes (SHA-256 per frame)"),
    ("env", "the render environment is pinned (tool versions "
     "recorded); an unpinned environment blocks"),
    ("stale", "a render ships only when its closure hash "
     "matches the current inputs; a stale render is rejected"),
)

DETERMINISM_FRAME_HASH_ALGO = "sha256"


def _determinism_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _determinism_sha(value):
    """True when *value* is a 64-hex SHA-256 string."""
    if not isinstance(value, str) or len(value) != 64:
        return False
    return all(c in "0123456789abcdefABCDEF" for c in value)


def _determinism_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    two renders of the same closure were verified identical, the
    closure hash and the render's closure hash (acceptance waives
    by exact code, so the raw list decides which codes are
    real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    repeat_verified = False
    closure_hash = None
    render_hash = None
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("determinism-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "closure")
    closure = d.get("closure")
    closure = closure if isinstance(closure, dict) else {}
    inputs = closure.get("inputs")
    inputs = inputs if isinstance(inputs, list) else []
    if not closure or not inputs:
        add("determinism-no-closure", "error",
            "no content-hashed input closure is declared",
            "list every input that can change a pixel with "
            "its SHA-256", "closure")
    else:
        for entry in inputs:
            entry = entry if isinstance(entry, dict) else {}
            if not _determinism_sha(entry.get("sha256")):
                add("determinism-input-unhashed", "error",
                    "closure input %r has no SHA-256 hash"
                    % (entry.get("path") or "unnamed",),
                    "hash every closure input with SHA-256",
                    "closure")
        closure_hash = closure.get("hash")
        if not _determinism_sha(closure_hash):
            add("determinism-no-closure-hash", "error",
                "the closure carries no SHA-256 hash of its "
                "inputs",
                "hash the whole closure so a render can prove "
                "it used these inputs", "closure")
    if d.get("seed") is None:
        add("determinism-no-seed", "error",
            "no seed is declared",
            "declare the seed every random draw is seeded "
            "from", "seed")
    random = d.get("random")
    random = random if isinstance(random, dict) else {}
    if not random.get("seeded", True):
        add("determinism-unseeded-random", "error",
            "the random source is not seeded from the "
            "declared seed",
            "seed every random draw from the declared seed",
            "seed")
    draws = _determinism_num(random.get("unseeded_draws"), 0.0)
    if draws is None or draws < 0:
        draws = 0.0
    if draws > 0:
        add("determinism-unseeded", "error",
            "%d unseeded draw(s) happened during the render"
            % int(draws),
            "seed every random draw from the declared seed",
            "seed")
    clock = d.get("clock")
    clock = clock if isinstance(clock, dict) else {}
    kind = clock.get("kind")
    if kind != "rational":
        add("determinism-wall-clock", "error",
            "the clock is %r, not a rational frame clock"
            % (kind,),
            "drive time from frame index / fps, never "
            "wall-clock or float accumulation", "clock")
    else:
        fps = _determinism_num(clock.get("fps"))
        if fps is None or fps <= 0:
            add("determinism-bad-clock", "error",
                "the rational clock has no positive fps",
                "declare the fps the frame clock divides by",
                "clock")
    renders = d.get("renders")
    renders = renders if isinstance(renders, list) else []
    if len(renders) < 2:
        add("determinism-no-repeat", "error",
            "fewer than two renders exist, so repeatability "
            "is unproven",
            "render the same closure twice and compare the "
            "frame hashes", "repeat")
    else:
        hashes = []
        missing = False
        for render in renders:
            render = render if isinstance(render, dict) else {}
            frame_hashes = render.get("frame_hashes")
            if not isinstance(frame_hashes, list) \
                    or not frame_hashes:
                missing = True
            else:
                hashes.append([str(h) for h in frame_hashes])
        if missing:
            add("determinism-no-frame-hashes", "error",
                "a render carries no per-frame hashes",
                "record the SHA-256 of every rendered frame",
                "repeat")
        elif len({len(h) for h in hashes}) > 1:
            add("determinism-frame-count", "error",
                "the renders have different frame counts",
                "render the same closure the same number of "
                "frames", "repeat")
        elif any(h != hashes[0] for h in hashes[1:]):
            first = next(
                i for i, h in enumerate(zip(*hashes))
                if len(set(h)) > 1)
            add("determinism-hash-mismatch", "error",
                "the renders disagree at frame %d" % first,
                "re-render until every frame hash matches, "
                "then find what leaked outside the closure",
                "repeat")
        else:
            repeat_verified = True
        if any((r if isinstance(r, dict) else {}).get("sampled")
               for r in renders):
            add("determinism-sampled-repeat", "warning",
                "repeatability was verified on sampled frames "
                "only, not every frame",
                "compare every frame hash before calling the "
                "render repeatable", "repeat")
    env = d.get("env")
    env = env if isinstance(env, dict) else {}
    if not env.get("pinned"):
        add("determinism-env-unpinned", "error",
            "the render environment is not pinned",
            "record every tool version the render used",
            "env")
    else:
        for tool in env.get("tools", []) or []:
            tool = tool if isinstance(tool, dict) else {}
            if not str(tool.get("version", "") or "").strip():
                add("determinism-tool-unversioned", "warning",
                    "tool %r is pinned with no version recorded"
                    % (tool.get("name") or "unnamed",),
                    "record the version of every tool in the "
                    "environment", "env")
    render_hash = d.get("render_closure_hash")
    if _determinism_sha(closure_hash) \
            and _determinism_sha(render_hash) \
            and render_hash != closure_hash:
        add("determinism-stale-render", "error",
            "the render's closure hash does not match the "
            "current inputs",
            "re-render from the current inputs — a stale "
            "render never ships", "stale")
    elif _determinism_sha(closure_hash) \
            and not _determinism_sha(render_hash):
        add("determinism-no-render-hash", "warning",
            "the render carries no closure hash, so its "
            "freshness is unproven",
            "record the closure hash beside every render",
            "stale")
    return findings, repeat_verified, closure_hash, render_hash


def _determinism_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the repeat proof itself —
    ``determinism_ready`` still needs two identical renders."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("determinism-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("determinism-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _determinism_evaluate(d):
    """Final findings, waived codes, repeat proof, closure hash
    and render hash for a determinism dict (shared by the plan
    and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, repeat_verified, closure_hash, render_hash = \
        _determinism_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _determinism_apply_accepted(raw, accepted)
    return final, waived, repeat_verified, closure_hash, \
        render_hash


def _determinism_findings(d):
    """Final findings for a determinism dict (plan/check
    shape)."""
    return _determinism_evaluate(d)[0]


def _determinism_normalise(d):
    """Normalise a raw determinism dict into the plan's stored
    shape; findings are computed from this shape, never from the
    raw dict, so the check can re-derive them."""
    if not isinstance(d, dict):
        raise ValueError("determinism must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    closure = d.get("closure")
    closure = closure if isinstance(closure, dict) else {}
    inputs = []
    for entry in closure.get("inputs", []) or []:
        entry = entry if isinstance(entry, dict) else {}
        inputs.append({"path": entry.get("path"),
                       "sha256": entry.get("sha256")})
    random = d.get("random")
    random = random if isinstance(random, dict) else {}
    clock = d.get("clock")
    clock = clock if isinstance(clock, dict) else {}
    renders = []
    for render in d.get("renders", []) or []:
        render = render if isinstance(render, dict) else {}
        hashes = render.get("frame_hashes")
        renders.append({
            "label": render.get("label"),
            "frame_hashes": [str(h) for h in hashes]
            if isinstance(hashes, list) else [],
            "sampled": bool(render.get("sampled", False))})
    env = d.get("env")
    env = env if isinstance(env, dict) else {}
    tools = []
    for tool in env.get("tools", []) or []:
        tool = tool if isinstance(tool, dict) else {}
        tools.append({"name": tool.get("name"),
                      "version": tool.get("version")})
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name"),
                 "duration_s": _determinism_num(
                     film.get("duration_s"))},
        "closure": {"inputs": inputs,
                    "hash": closure.get("hash")},
        "seed": d.get("seed"),
        "random": {"seeded": bool(random.get("seeded", True)),
                   "unseeded_draws": _determinism_num(
                       random.get("unseeded_draws"), 0.0)},
        "clock": {"kind": clock.get("kind"),
                  "fps": _determinism_num(clock.get("fps"))},
        "renders": renders,
        "env": {"pinned": bool(env.get("pinned", False)),
                "tools": tools},
        "render_closure_hash": d.get("render_closure_hash"),
        "accepted": accepted}


def determinism_plan(d):
    """Plan the determinism contract gate for a rendered film
    (franken_manim model: a render is reproducible only when the
    same inputs always draw the same frames — a content-hashed
    input closure, a seeded random source, a rational frame
    clock, two identical renders, a pinned environment and a
    fresh closure hash; model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name", "duration_s"},
    "closure": {"inputs": [{"path", "sha256"}], "hash"},
    "seed", "random": {"seeded", "unseeded_draws"}, "clock":
    {"kind": "rational"/other, "fps"}, "renders": [{"label",
    "frame_hashes": [SHA-256 per frame], "sampled"}], "env":
    {"pinned", "tools": [{"name", "version"}]},
    "render_closure_hash", "accepted": [{"code", "reason"}]}.
    Frame hashes use SHA-256. Errors block accepting the film; a
    sampled repeat check and an unversioned pinned tool are
    warnings. A finding is waived only when an acceptance names
    its exact code with a reason; ``determinism_ready`` is true
    only when there are no errors AND two renders of the same
    closure produced identical frame hashes — auto checks alone
    never accept a film whose repeatability is unproven.
    """
    normalised = _determinism_normalise(d)
    findings, waived, repeat_verified, closure_hash, \
        render_hash = _determinism_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "determinism", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "determinism_ready": errors == 0 and repeat_verified,
        "repeat_verified": repeat_verified,
        "closure_hash": closure_hash,
        "render_closure_hash": render_hash})
    return normalised


def determinism_check(plan):
    """Validate a :func:`determinism_plan` dict; findings are
    re-derived from the stored determinism dict, never trusted
    from the plan's own findings list."""
    if not isinstance(plan, dict) or plan.get("kind") != "determinism":
        raise ValueError("not a determinism_plan dict")
    findings, waived, repeat_verified, closure_hash, \
        render_hash = _determinism_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "determinism_ready": errors == 0 and repeat_verified,
            "repeat_verified": repeat_verified,
            "closure_hash": closure_hash,
            "render_closure_hash": render_hash,
            "coverage": determinism_coverage()}


def determinism_report(plan):
    """Gate result + per-code counts for one determinism plan."""
    result = determinism_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = determinism_text(plan)
    return result


def determinism_text(plan):
    """One-line summary + one line per finding."""
    result = determinism_check(plan)
    lines = ["determinism: %d error(s), %d warning(s), "
             "determinism_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["determinism_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def determinism_coverage():
    """The six determinism guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the gate
    checks that every input that can change a pixel is in the
    content-hashed closure, that every random draw is seeded from
    the declared seed, that time comes from a rational frame
    clock, that two renders of the same closure produced
    identical SHA-256 frame hashes, that the environment is
    pinned with every tool version recorded, and that the
    render's closure hash matches the current inputs. It does not
    re-render the film itself (the frame hashes are declared, not
    re-measured — re-rendering is the seek_gates G1/G2/G3 job)
    and it does not hash the closure inputs itself (the hashes
    are declared, not recomputed)."""
    return {"total": len(DETERMINISM_GUARANTEES),
            "enforced": len(DETERMINISM_GUARANTEES),
            "guarantees": [g[0]
                           for g in DETERMINISM_GUARANTEES],
            "pipeline": [
                {"stage": "closure", "status": "covered",
                 "note": "every input that can change a pixel is "
                 "in the content-hashed closure with a SHA-256 "
                 "per input and for the whole closure"},
                {"stage": "seed", "status": "covered",
                 "note": "every random draw is seeded from the "
                 "declared seed; no unseeded draws"},
                {"stage": "clock", "status": "covered",
                 "note": "time comes from a rational frame clock "
                 "(frame index / fps)"},
                {"stage": "repeat", "status": "covered",
                 "note": "two renders of the same closure "
                 "produced identical SHA-256 frame hashes"},
                {"stage": "env", "status": "covered",
                 "note": "the render environment is pinned with "
                 "every tool version recorded"},
                {"stage": "stale", "status": "covered",
                 "note": "the render's closure hash matches the "
                 "current inputs"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared frame hashes; "
                 "re-rendering and comparing frames is the "
                 "seek_gates G1/G2/G3 job"},
                {"stage": "hash", "status": "new",
                 "note": "the gate trusts declared closure "
                 "hashes; hashing the inputs itself is not in "
                 "the Pen yet"}]}


# --- segment-duration sync gate (explainer-video model, from scratch) ------
SEGMENT_SYNC_GUARANTEES = (
    ("segments", "every narration segment is declared with a "
     "name and a positive duration"),
    ("total", "the declared segment durations sum to the "
     "measured audio duration within 0.10 s"),
    ("measured", "every segment carries a measured duration "
     "that matches its declared duration within 0.05 s"),
    ("coverage", "segments cover the whole audio with no gaps "
     "and no overlaps, from 0 to the audio end"),
    ("done", "the scene signals done and its last frame "
     "reaches the audio end"),
    ("accepted", "a finding is waived only with its exact code "
     "and a reason"),
)

SEGMENT_SYNC_TOTAL_TOL_S = 0.10
SEGMENT_SYNC_SEGMENT_TOL_S = 0.05
SEGMENT_SYNC_SEGMENT_WARN_S = 0.02


def _segment_sync_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _segment_sync_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the scene signalled done, the measured audio duration and
    the declared segment total (acceptance waives by exact code,
    so the raw list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    fps = _segment_sync_num(d.get("fps"), 30.0)
    if fps is None or fps <= 0:
        fps = 30.0
    frame = 1.0 / fps
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("segment_sync-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "segments")
    audio_s = _segment_sync_num(film.get("duration_s"))
    if audio_s is None or audio_s <= 0:
        add("segment_sync-no-audio", "error",
            "no measured audio duration is declared",
            "measure the narration audio and declare its "
            "duration in seconds", "total")
        audio_s = None
    segments = d.get("segments")
    segments = segments if isinstance(segments, list) else []
    if not segments:
        add("segment_sync-no-segments", "error",
            "no narration segments are declared",
            "split the narration into segments with a name, "
            "a start and a duration each", "segments")
    total_declared = 0.0
    timed = []
    for i, entry in enumerate(segments):
        entry = entry if isinstance(entry, dict) else {}
        name = str(entry.get("name", "") or "").strip()
        if not name:
            add("segment_sync-unnamed-segment", "warning",
                "segment %d has no name" % (i + 1,),
                "name every segment so a drift names what "
                "slipped", "segments")
        duration = _segment_sync_num(entry.get("duration_s"))
        if duration is None or duration <= 0:
            add("segment_sync-no-duration", "error",
                "segment %r has no positive declared duration"
                % (name or (i + 1),),
                "declare a positive duration for every "
                "segment", "segments")
            continue
        total_declared += duration
        start = _segment_sync_num(entry.get("start_s"))
        if start is None or start < 0:
            add("segment_sync-no-start", "error",
                "segment %r has no start time"
                % (name or (i + 1),),
                "declare where every segment starts, in "
                "seconds", "coverage")
            continue
        timed.append({"name": name or (i + 1), "start": start,
                      "duration": duration})
        measured = _segment_sync_num(entry.get("measured_s"))
        if measured is None:
            add("segment_sync-no-measured", "error",
                "segment %r carries no measured duration"
                % (name or (i + 1),),
                "measure the segment from the rendered frames "
                "or the audio and record it", "measured")
        else:
            drift = abs(measured - duration)
            if drift > SEGMENT_SYNC_SEGMENT_TOL_S:
                add("segment_sync-segment-drift", "error",
                    "segment %r drifts by %.2f s (declared "
                    "%.2f s, measured %.2f s)"
                    % (name or (i + 1), drift, duration,
                       measured),
                    "re-time the segment to its measured "
                    "duration or re-render it", "measured")
            elif drift > SEGMENT_SYNC_SEGMENT_WARN_S:
                add("segment_sync-segment-drift-warn", "warning",
                    "segment %r drifts by %.2f s (declared "
                    "%.2f s, measured %.2f s)"
                    % (name or (i + 1), drift, duration,
                       measured),
                    "watch the drift; re-time the segment if "
                    "it grows", "measured")
    if audio_s is not None and segments:
        if abs(total_declared - audio_s) > SEGMENT_SYNC_TOTAL_TOL_S:
            add("segment_sync-total-drift", "error",
                "segment durations sum to %.2f s but the audio "
                "is %.2f s (drift %.2f s)"
                % (total_declared, audio_s,
                   abs(total_declared - audio_s)),
                "make the segments sum to the audio duration",
                "total")
    if timed:
        if timed[0]["start"] > frame:
            add("segment_sync-late-start", "error",
                "the first segment starts at %.2f s, not 0"
                % timed[0]["start"],
                "start the first segment at 0", "coverage")
        for prev, cur in zip(timed, timed[1:]):
            prev_end = prev["start"] + prev["duration"]
            if cur["start"] < prev_end - frame:
                add("segment_sync-overlap", "error",
                    "segment %r starts at %.2f s, %.2f s "
                    "before segment %r ends"
                    % (cur["name"], cur["start"],
                       prev_end - cur["start"], prev["name"]),
                    "move the segment to start where the "
                    "previous one ends", "coverage")
            elif cur["start"] > prev_end + frame:
                add("segment_sync-gap", "error",
                    "%.2f s of audio sit uncovered between "
                    "segment %r and segment %r"
                    % (cur["start"] - prev_end, prev["name"],
                       cur["name"]),
                    "close the gap or declare the silence as "
                    "its own segment", "coverage")
        if audio_s is not None:
            last_end = timed[-1]["start"] + timed[-1]["duration"]
            if abs(last_end - audio_s) > frame:
                add("segment_sync-uncovered-tail", "error",
                    "the last segment ends at %.2f s but the "
                    "audio ends at %.2f s"
                    % (last_end, audio_s),
                    "extend the segments to the audio end",
                    "coverage")
    done = bool(d.get("done", False))
    if not done:
        add("segment_sync-not-done", "error",
            "the scene never signalled done",
            "signal done only when the animation has "
            "finished", "done")
    last_frame = _segment_sync_num(d.get("last_frame_s"))
    if last_frame is None:
        add("segment_sync-no-last-frame", "warning",
            "no last rendered frame time is recorded",
            "record the last frame time so the check can "
            "prove the render reaches the audio end", "done")
    elif audio_s is not None and last_frame < audio_s - frame:
        add("segment_sync-early-end", "error",
            "the last rendered frame is at %.2f s but the "
            "audio ends at %.2f s"
            % (last_frame, audio_s),
            "render through the end of the audio", "done")
    return findings, done, audio_s, total_declared


def _segment_sync_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the done signal itself —
    ``segment_sync_ready`` still needs the scene to have
    signalled done."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("segment_sync-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("segment_sync-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _segment_sync_evaluate(d):
    """Final findings, waived codes, done signal, audio duration
    and declared total for a segment-sync dict (shared by the
    plan and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, done, audio_s, total_declared = \
        _segment_sync_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _segment_sync_apply_accepted(raw, accepted)
    return final, waived, done, audio_s, total_declared


def _segment_sync_findings(d):
    """Final findings for a segment-sync dict (plan/check
    shape)."""
    return _segment_sync_evaluate(d)[0]


def _segment_sync_normalise(d):
    """Normalise a raw segment-sync dict into the plan's stored
    shape; findings are computed from this shape, never from the
    raw dict, so the check can re-derive them."""
    if not isinstance(d, dict):
        raise ValueError("segment_sync must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    segments = []
    for entry in d.get("segments", []) or []:
        entry = entry if isinstance(entry, dict) else {}
        segments.append({
            "name": entry.get("name"),
            "start_s": _segment_sync_num(entry.get("start_s")),
            "duration_s": _segment_sync_num(
                entry.get("duration_s")),
            "measured_s": _segment_sync_num(
                entry.get("measured_s"))})
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name"),
                 "duration_s": _segment_sync_num(
                     film.get("duration_s"))},
        "fps": _segment_sync_num(d.get("fps"), 30.0),
        "segments": segments,
        "done": bool(d.get("done", False)),
        "last_frame_s": _segment_sync_num(
            d.get("last_frame_s")),
        "accepted": accepted}


def segment_sync_plan(d):
    """Plan the segment-duration sync gate for a narrated film
    (explainer-video model: the narration is split into segments
    and the page reads ``__AUDIO_DURATION`` for the total and
    ``__SEGMENT_DURATIONS`` per segment, then sets ``__done``
    when the animation finishes — model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name", "duration_s"} (the
    measured audio duration), "fps" (default 30), "segments":
    [{"name", "start_s", "duration_s", "measured_s"}], "done"
    (the scene signalled done), "last_frame_s", "accepted":
    [{"code", "reason"}]}. A segment's measured duration must
    match its declared duration within 0.05 s (warning above
    0.02 s); the declared durations must sum to the audio
    duration within 0.10 s; segments must cover the whole audio
    with no gaps and no overlaps, from 0 to the audio end, within
    one frame; the scene must signal done and its last frame must
    reach the audio end. Errors block accepting the film. A
    finding is waived only when an acceptance names its exact
    code with a reason; ``segment_sync_ready`` is true only when
    there are no errors AND the scene signalled done — auto
    checks alone never accept a film whose animation never
    finished.
    """
    normalised = _segment_sync_normalise(d)
    findings, waived, done, audio_s, total_declared = \
        _segment_sync_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "segment_sync", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "segment_sync_ready": errors == 0 and done,
        "done": done, "audio_s": audio_s,
        "total_declared_s": total_declared})
    return normalised


def segment_sync_check(plan):
    """Validate a :func:`segment_sync_plan` dict; findings are
    re-derived from the stored segment-sync dict, never trusted
    from the plan's own findings list."""
    if not isinstance(plan, dict) or plan.get("kind") != "segment_sync":
        raise ValueError("not a segment_sync_plan dict")
    findings, waived, done, audio_s, total_declared = \
        _segment_sync_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "segment_sync_ready": errors == 0 and done,
            "done": done, "audio_s": audio_s,
            "total_declared_s": total_declared,
            "coverage": segment_sync_coverage()}


def segment_sync_report(plan):
    """Gate result + per-code counts for one segment-sync plan."""
    result = segment_sync_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = segment_sync_text(plan)
    return result


def segment_sync_text(plan):
    """One-line summary + one line per finding."""
    result = segment_sync_check(plan)
    lines = ["segment_sync: %d error(s), %d warning(s), "
             "segment_sync_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["segment_sync_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def segment_sync_coverage():
    """The six segment-sync guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the gate
    checks that every narration segment is declared with a name
    and a positive duration, that the declared durations sum to
    the measured audio duration within 0.10 s, that every
    segment carries a measured duration matching its declared
    duration within 0.05 s, that the segments cover the whole
    audio with no gaps and no overlaps from 0 to the audio end,
    that the scene signalled done with its last frame reaching
    the audio end, and that a finding is waived only with its
    exact code and a reason. It does not measure the audio or
    the segments itself (the durations are declared, not
    re-measured — measuring is the film_audio / film_render
    job) and it does not render the scene (the done signal is
    declared, not observed)."""
    return {"total": len(SEGMENT_SYNC_GUARANTEES),
            "enforced": len(SEGMENT_SYNC_GUARANTEES),
            "guarantees": [g[0]
                           for g in SEGMENT_SYNC_GUARANTEES],
            "pipeline": [
                {"stage": "segments", "status": "covered",
                 "note": "every narration segment is declared "
                 "with a name and a positive duration"},
                {"stage": "total", "status": "covered",
                 "note": "the declared segment durations sum "
                 "to the measured audio duration within 0.10 s"},
                {"stage": "measured", "status": "covered",
                 "note": "every segment carries a measured "
                 "duration matching its declared duration "
                 "within 0.05 s"},
                {"stage": "coverage", "status": "covered",
                 "note": "segments cover the whole audio with "
                 "no gaps and no overlaps, from 0 to the audio "
                 "end"},
                {"stage": "done", "status": "covered",
                 "note": "the scene signalled done and its "
                 "last frame reaches the audio end"},
                {"stage": "accepted", "status": "covered",
                 "note": "a finding is waived only with its "
                 "exact code and a reason"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared durations; "
                 "measuring the audio and the segments is the "
                 "film_audio / film_render job"},
                {"stage": "observe", "status": "new",
                 "note": "the gate trusts the declared done "
                 "signal; observing the scene finish is not in "
                 "the Pen yet"}]}


# --- two-gate approval gate (ai-explainer-videos model, from scratch) --------

TWO_GATE_APPROVAL_GUARANTEES = (
    ("intent", "an intent record exists and is approved by a "
     "named human before any render starts"),
    ("preview", "a 720p preview render exists and carries a "
     "recorded human verdict"),
    ("resolution", "the final render is 720p unless 1080p was "
     "justified in writing"),
    ("verdict", "a rejected preview never proceeds to a final "
     "render, and a changes-requested preview is re-rendered "
     "with every requested change addressed"),
    ("order", "approvals happen in order: the intent is approved "
     "before the first render, the preview verdict comes before "
     "the final render"),
    ("accepted", "a finding is waived only with its exact code "
     "and a reason"),
)

TWO_GATE_PREVIEW_HEIGHT = 720
TWO_GATE_FINAL_HEIGHTS = (720, 1080)
TWO_GATE_VERDICTS = ("approved", "changes_requested", "rejected")


def _two_gate_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _two_gate_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the intent is approved and what the preview verdict is
    (acceptance waives by exact code, so the raw list decides
    which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("two_gate-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "intent")
    intent = d.get("intent")
    intent = intent if isinstance(intent, dict) else {}
    if not intent:
        add("two_gate-no-intent", "error",
            "no intent record is declared",
            "write the intent down and get it approved before "
            "any render starts", "intent")
    intent_approved = bool(intent.get("approved", False))
    if intent and not intent_approved:
        add("two_gate-intent-unapproved", "error",
            "the intent is not approved",
            "get a human to approve the intent before "
            "rendering", "intent")
    if intent_approved and not str(
            intent.get("reviewer", "") or "").strip():
        add("two_gate-intent-unnamed", "warning",
            "the approved intent names no reviewer",
            "record who approved the intent", "intent")
    intent_at = _two_gate_num(intent.get("approved_at"))
    preview = d.get("preview")
    preview = preview if isinstance(preview, dict) else {}
    if not preview:
        add("two_gate-no-preview", "error",
            "no 720p preview render is declared",
            "render a 720p preview and record a human verdict "
            "on it before the final render", "preview")
    preview_height = _two_gate_num(preview.get("height"))
    if preview and preview_height is None:
        add("two_gate-preview-no-height", "error",
            "the preview declares no height",
            "record the preview height — the verdict gate "
            "needs a 720p preview", "preview")
    elif preview and preview_height != TWO_GATE_PREVIEW_HEIGHT:
        add("two_gate-preview-not-720", "error",
            "the preview is %d p, not 720p"
            % int(preview_height),
            "render the preview at 720p — the cheap verdict "
            "comes before the expensive render", "preview")
    verdict = str(preview.get("verdict", "") or "").strip()
    if preview and not verdict:
        add("two_gate-preview-no-verdict", "error",
            "the preview carries no human verdict",
            "watch the preview and record approved, "
            "changes_requested or rejected", "preview")
    elif preview and verdict not in TWO_GATE_VERDICTS:
        add("two_gate-preview-bad-verdict", "error",
            "the preview verdict is %r, not approved, "
            "changes_requested or rejected" % verdict,
            "record one of the three verdicts", "preview")
    if preview and verdict and not str(
            preview.get("reviewer", "") or "").strip():
        add("two_gate-preview-unreviewed", "warning",
            "the preview verdict names no reviewer",
            "record who watched the preview", "preview")
    preview_at = _two_gate_num(preview.get("rendered_at"))
    verdict_at = _two_gate_num(preview.get("verdict_at"))
    final = d.get("final")
    final = final if isinstance(final, dict) else {}
    if not final:
        add("two_gate-no-final", "error",
            "no final render is declared",
            "render the final only after the preview verdict",
            "resolution")
    final_height = _two_gate_num(final.get("height"))
    if final and final_height is None:
        add("two_gate-final-no-height", "error",
            "the final render declares no height",
            "record the final height — 720p, or 1080p with a "
            "written justification", "resolution")
    elif final and final_height not in TWO_GATE_FINAL_HEIGHTS:
        add("two_gate-final-bad-height", "error",
            "the final render is %d p, not 720p or 1080p"
            % int(final_height),
            "render the final at 720p, or at 1080p with a "
            "written justification", "resolution")
    elif final and final_height == 1080 \
            and not str(final.get("justification_1080", "")
                        or "").strip():
        add("two_gate-final-not-720-unjustified", "error",
            "the final render is 1080p with no written "
            "justification",
            "justify 1080p in writing, or render the final "
            "at 720p", "resolution")
    final_at = _two_gate_num(final.get("rendered_at"))
    first_render_at = None
    for t in (preview_at, final_at):
        if t is not None and (first_render_at is None
                              or t < first_render_at):
            first_render_at = t
    if intent_approved and intent_at is not None \
            and first_render_at is not None \
            and intent_at > first_render_at:
        add("two_gate-intent-late", "error",
            "the intent was approved at %.1f s, after the "
            "first render started at %.1f s"
            % (intent_at, first_render_at),
            "approve the intent before any render starts",
            "order")
    if verdict == "rejected" and final:
        add("two_gate-rejected-proceeds", "error",
            "the preview was rejected but a final render "
            "exists",
            "do not render a final from a rejected preview — "
            "fix the intent and re-render the preview",
            "verdict")
    if verdict == "changes_requested":
        requested = [str(c) for c in
                     preview.get("changes_requested", []) or []]
        addressed = [str(c) for c in
                     final.get("changes_addressed", []) or []]
        missing = [c for c in requested if c not in addressed]
        if missing:
            add("two_gate-changes-unaddressed", "error",
                "the preview asked for %d change(s) the final "
                "does not address: %s"
                % (len(missing), ", ".join(missing)),
                "address every requested change in the final "
                "render, or record a new preview verdict",
                "verdict")
    if final_at is not None and verdict_at is not None \
            and final_at < verdict_at:
        add("two_gate-final-before-preview", "error",
            "the final was rendered at %.1f s, before the "
            "preview verdict at %.1f s"
            % (final_at, verdict_at),
            "wait for the preview verdict before rendering "
            "the final", "order")
    return findings, intent_approved, verdict


def _two_gate_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the approvals themselves —
    ``two_gate_ready`` still needs an approved intent and an
    approved preview verdict."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("two_gate-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("two_gate-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _two_gate_evaluate(d):
    """Final findings, waived codes, intent approval and preview
    verdict for a two-gate dict (shared by the plan and the
    check, so the check re-derives them instead of trusting the
    plan's own list)."""
    raw, intent_approved, verdict = _two_gate_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _two_gate_apply_accepted(raw, accepted)
    return final, waived, intent_approved, verdict


def _two_gate_findings(d):
    """Final findings for a two-gate dict (plan/check shape)."""
    return _two_gate_evaluate(d)[0]


def _two_gate_normalise(d):
    """Normalise a raw two-gate dict into the plan's stored
    shape; findings are computed from this shape, never from the
    raw dict, so the check can re-derive them. A missing intent,
    preview or final stays an empty dict, so the missing-record
    error still fires."""
    if not isinstance(d, dict):
        raise ValueError("two_gate_approval must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    intent = d.get("intent")
    intent = intent if isinstance(intent, dict) else {}
    preview = d.get("preview")
    preview = preview if isinstance(preview, dict) else {}
    final = d.get("final")
    final = final if isinstance(final, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name")},
        "intent": ({
            "approved": bool(intent.get("approved", False)),
            "reviewer": intent.get("reviewer"),
            "approved_at": _two_gate_num(
                intent.get("approved_at")),
        } if intent else {}),
        "preview": ({
            "height": _two_gate_num(preview.get("height")),
            "rendered_at": _two_gate_num(
                preview.get("rendered_at")),
            "verdict": preview.get("verdict"),
            "reviewer": preview.get("reviewer"),
            "verdict_at": _two_gate_num(
                preview.get("verdict_at")),
            "changes_requested": [
                str(c) for c in
                preview.get("changes_requested", []) or []],
        } if preview else {}),
        "final": ({
            "height": _two_gate_num(final.get("height")),
            "rendered_at": _two_gate_num(
                final.get("rendered_at")),
            "justification_1080": final.get(
                "justification_1080"),
            "changes_addressed": [
                str(c) for c in
                final.get("changes_addressed", []) or []],
        } if final else {}),
        "accepted": accepted}


def two_gate_approval_plan(d):
    """Plan the two-gate approval gate for a film
    (ai-explainer-videos model: the agent writes an intent file,
    a human approves it, the agent renders a 720p preview, a
    human gives a verdict on it, and the 1080p final is rendered
    only when justified — model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name"}, "intent": {"approved",
    "reviewer", "approved_at"} (seconds on the project clock),
    "preview": {"height", "rendered_at", "verdict" (approved /
    changes_requested / rejected), "reviewer", "verdict_at",
    "changes_requested": [str]}, "final": {"height",
    "rendered_at", "justification_1080", "changes_addressed":
    [str]}, "accepted": [{"code", "reason"}]}. Gate one: the
    intent must be approved by a named human before any render
    starts. Gate two: a 720p preview must carry a recorded human
    verdict before the final render — a rejected preview never
    proceeds to a final, and a changes-requested preview is
    re-rendered only with every requested change addressed. The
    final is 720p unless 1080p was justified in writing. Errors
    block accepting the film. A finding is waived only when an
    acceptance names its exact code with a reason;
    ``two_gate_ready`` is true only when there are no errors AND
    the intent is approved AND the preview verdict is approved —
    auto checks alone never accept a film no human approved.
    """
    normalised = _two_gate_normalise(d)
    findings, waived, intent_approved, verdict = \
        _two_gate_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "two_gate_approval", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "two_gate_ready": errors == 0 and intent_approved
        and verdict == "approved",
        "intent_approved": intent_approved,
        "preview_verdict": verdict})
    return normalised


def two_gate_approval_check(plan):
    """Validate a :func:`two_gate_approval_plan` dict; findings
    are re-derived from the stored two-gate dict, never trusted
    from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "two_gate_approval":
        raise ValueError("not a two_gate_approval_plan dict")
    findings, waived, intent_approved, verdict = \
        _two_gate_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "two_gate_ready": errors == 0 and intent_approved
            and verdict == "approved",
            "intent_approved": intent_approved,
            "preview_verdict": verdict,
            "coverage": two_gate_approval_coverage()}


def two_gate_approval_report(plan):
    """Gate result + per-code counts for one two-gate plan."""
    result = two_gate_approval_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = two_gate_approval_text(plan)
    return result


def two_gate_approval_text(plan):
    """One-line summary + one line per finding."""
    result = two_gate_approval_check(plan)
    lines = ["two_gate_approval: %d error(s), %d warning(s), "
             "two_gate_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["two_gate_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def two_gate_approval_coverage():
    """The six two-gate guarantees, all enforced by this gate,
    plus the honest pipeline coverage behind them: the gate
    checks that an intent record exists and is approved by a
    named human before any render starts, that a 720p preview
    render exists and carries a recorded human verdict, that the
    final render is 720p unless 1080p was justified in writing,
    that a rejected preview never proceeds to a final render and
    a changes-requested preview is re-rendered with every
    requested change addressed, that approvals happen in order
    (intent before the first render, preview verdict before the
    final render), and that a finding is waived only with its
    exact code and a reason. It does not verify that a human
    actually watched the preview (the verdict is declared, not
    observed) and it does not render or measure heights itself
    (the heights are declared, not re-measured — measuring is
    the film_render job)."""
    return {"total": len(TWO_GATE_APPROVAL_GUARANTEES),
            "enforced": len(TWO_GATE_APPROVAL_GUARANTEES),
            "guarantees": [g[0]
                           for g in TWO_GATE_APPROVAL_GUARANTEES],
            "pipeline": [
                {"stage": "intent", "status": "covered",
                 "note": "an intent record exists and is "
                 "approved by a named human before any render "
                 "starts"},
                {"stage": "preview", "status": "covered",
                 "note": "a 720p preview render exists and "
                 "carries a recorded human verdict"},
                {"stage": "resolution", "status": "covered",
                 "note": "the final render is 720p unless "
                 "1080p was justified in writing"},
                {"stage": "verdict", "status": "covered",
                 "note": "a rejected preview never proceeds to "
                 "a final render, and a changes-requested "
                 "preview is re-rendered with every requested "
                 "change addressed"},
                {"stage": "order", "status": "covered",
                 "note": "approvals happen in order: the intent "
                 "is approved before the first render, the "
                 "preview verdict comes before the final "
                 "render"},
                {"stage": "accepted", "status": "covered",
                 "note": "a finding is waived only with its "
                 "exact code and a reason"},
                {"stage": "watch", "status": "new",
                 "note": "the gate trusts the declared verdict; "
                 "verifying a human actually watched the "
                 "preview is not in the Pen yet"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared heights; "
                 "measuring the renders is the film_render "
                 "job"}]}


SEEK_T_GUARANTEES = (
    ("pure", "the scene is a pure function of time: seeking to "
     "a, then b, then a again returns identical pixels"),
    ("seeded", "every random draw is seeded from the declared "
     "seed and the scene source carries no forbidden time or "
     "state source"),
    ("pops", "no frame-diff spike or single-frame flash above "
     "the threshold except at a declared cut"),
    ("loop", "a looping scene's seam matches in position AND "
     "velocity"),
    ("ready", "fonts and assets are loaded before the first "
     "frame"),
    ("frames", "fps is declared, the frame count equals "
     "duration x fps, and every declared time lies inside the "
     "scene"),
)

SEEK_T_POP_TOL = 0.30
SEEK_T_POP_WARN = 0.15
SEEK_T_SEAM_VEL_TOL = 0.10
SEEK_T_FORBIDDEN_SOURCES = (
    "Date", "Math.random", "setTimeout", "setInterval",
    "requestAnimationFrame", "performance.now")


def _seek_t_num(value, default=None):
    """A float, or *default* when the value is missing or not a
    number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _seek_t_int(value, default=None):
    """An int, or *default* when the value is missing or not a
    whole number."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number != int(number):
        return default
    return int(number)


def _seek_t_near_cut(t, cuts, fps):
    """True when *t* sits on a declared cut (within half a
    frame, or 0.02 s when fps is unknown) — a cut is the only
    allowed discontinuity."""
    if fps:
        tol = 0.5 / fps
    else:
        tol = 0.02
    return any(abs(t - c) <= tol for c in cuts)


def _seek_t_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the pure re-seek proof holds and the scene is ready
    (acceptance waives by exact code, so the raw list decides
    which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("seek-t-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "pure")
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    seed = scene.get("seed")
    if seed is None:
        add("seek-t-no-seed", "error",
            "no seed is declared",
            "declare the seed every random draw is seeded "
            "from", "seeded")
    for source in scene.get("forbidden_sources", []) or []:
        add("seek-t-forbidden-source", "error",
            "the scene source uses %s" % source,
            "remove %s — seek(t) must be a pure function of "
            "time, with no wall clock, timers or carried state"
            % source, "seeded")
    ready = bool(scene.get("ready", False))
    if not ready:
        add("seek-t-not-ready", "error",
            "the scene is not ready",
            "load fonts and assets, then set ready before the "
            "first frame", "ready")
    if not scene.get("fonts_loaded", False):
        add("seek-t-fonts-not-loaded", "warning",
            "the fonts are not loaded",
            "load the fonts before the first frame — unloaded "
            "fonts fall back and frames can differ between "
            "machines", "ready")
    fps = _seek_t_num(scene.get("fps"))
    if fps is None or fps <= 0:
        add("seek-t-no-fps", "error",
            "no fps is declared",
            "declare the frame rate — frame times come from "
            "the frame clock", "frames")
        fps = None
    duration = _seek_t_num(scene.get("duration"))
    if duration is None or duration <= 0:
        add("seek-t-no-duration", "error",
            "no duration is declared",
            "declare the scene duration in seconds", "frames")
        duration = None
    frames = _seek_t_int(scene.get("frame_count"))
    if frames is None:
        add("seek-t-no-frame-count", "error",
            "no frame count is declared",
            "declare the frame count — it must equal duration "
            "x fps", "frames")
    elif fps is not None and duration is not None \
            and frames != round(duration * fps):
        add("seek-t-frame-count", "error",
            "the frame count is %d, not %d (duration %.2f s "
            "x %.2f fps)"
            % (frames, round(duration * fps), duration, fps),
            "declare the frame count that duration x fps "
            "gives", "frames")
    cuts = [_seek_t_num(c) for c in
            scene.get("cuts", []) or []]
    cuts = [c for c in cuts if c is not None]
    if duration is not None:
        for c in cuts:
            if c < 0 or c > duration:
                add("seek-t-cut-outside", "error",
                    "the declared cut at %.2f s lies outside "
                    "the scene (0 to %.2f s)" % (c, duration),
                    "declare cuts only inside the scene",
                    "frames")
    pure = d.get("pure")
    pure = pure if isinstance(pure, dict) else {}
    identical = pure.get("identical")
    identical = identical if isinstance(identical, bool) else None
    pure_verified = identical is True
    if identical is None:
        add("seek-t-pure-unproven", "error",
            "no seek(a, b, a) proof is declared",
            "seek to a, then b, then a again, and record "
            "whether the two a frames are pixel-identical",
            "pure")
    elif not identical:
        add("seek-t-not-pure", "error",
            "seek(a, b, a) returns different pixels for the "
            "two a frames",
            "make the scene a pure function of t: no Date, no "
            "timers, no carried state, seeded random only",
            "pure")
    for pop in d.get("pops", []) or []:
        pop = pop if isinstance(pop, dict) else {}
        t = _seek_t_num(pop.get("t"))
        diff = _seek_t_num(pop.get("diff"))
        if t is None or diff is None:
            continue
        if duration is not None and (t < 0 or t > duration):
            add("seek-t-time-outside", "error",
                "the pop at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (t, duration),
                "record pops only inside the scene", "frames")
        elif _seek_t_near_cut(t, cuts, fps):
            continue
        elif diff > SEEK_T_POP_TOL:
            add("seek-t-pop", "error",
                "a frame-diff spike of %.2f at %.2f s%s"
                % (diff, t,
                   " (off beat)" if not pop.get("on_beat")
                   else " (on beat)"),
                "smooth the motion at %.2f s, or declare a cut "
                "there" % t, "pops")
        elif diff > SEEK_T_POP_WARN:
            add("seek-t-pop-warn", "warning",
                "a visible frame step of %.2f at %.2f s"
                % (diff, t),
                "check the motion at %.2f s — a step this "
                "large reads as a pop" % t, "pops")
    for flash in d.get("flashes", []) or []:
        flash = flash if isinstance(flash, dict) else {}
        t = _seek_t_num(flash.get("t"))
        if t is None:
            continue
        if duration is not None and (t < 0 or t > duration):
            add("seek-t-time-outside", "error",
                "the flash at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (t, duration),
                "record flashes only inside the scene",
                "frames")
        else:
            add("seek-t-flash", "error",
                "a single-frame flash at %.2f s" % t,
                "find what flashes for one frame at %.2f s "
                "and hold it" % t, "pops")
    loop = bool(scene.get("loop", False))
    seam = d.get("loop_seam")
    seam = seam if isinstance(seam, dict) else {}
    if loop:
        if not seam:
            add("seek-t-no-loop-seam", "error",
                "the scene loops but no seam measurement is "
                "declared",
                "measure the loop seam: position and velocity "
                "at the loop point", "loop")
        else:
            pos = _seek_t_num(seam.get("pos_diff"))
            if pos is None:
                add("seek-t-loop-pos-missing", "error",
                    "the loop seam declares no position "
                    "difference",
                    "measure the position difference across "
                    "the seam", "loop")
            elif pos > SEEK_T_POP_TOL:
                add("seek-t-loop-pos", "error",
                    "the loop seam jumps %.2f in position"
                    % pos,
                    "close the seam: the last frame must meet "
                    "the first", "loop")
            vel_in = _seek_t_num(seam.get("vel_in"))
            vel_out = _seek_t_num(seam.get("vel_out"))
            if vel_in is None or vel_out is None:
                add("seek-t-loop-vel-missing", "error",
                    "the loop seam declares no velocity on "
                    "one side",
                    "measure the velocity into and out of the "
                    "seam", "loop")
            else:
                denom = max(abs(vel_in), abs(vel_out), 1e-9)
                if abs(vel_in - vel_out) / denom \
                        > SEEK_T_SEAM_VEL_TOL:
                    add("seek-t-loop-vel", "error",
                        "the loop seam velocity jumps from "
                        "%.2f to %.2f"
                        % (vel_in, vel_out),
                        "match the velocity across the seam — "
                        "position alone still pops", "loop")
    return findings, pure_verified, ready


def _seek_t_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the pure proof or the ready flag —
    ``seek_t_ready`` still needs both."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("seek-t-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("seek-t-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _seek_t_evaluate(d):
    """Final findings, waived codes, pure proof and ready flag
    for a seek(t) dict (shared by the plan and the check, so the
    check re-derives them instead of trusting the plan's own
    list)."""
    raw, pure_verified, ready = _seek_t_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _seek_t_apply_accepted(raw, accepted)
    return final, waived, pure_verified, ready


def _seek_t_findings(d):
    """Final findings for a seek(t) dict (plan/check shape)."""
    return _seek_t_evaluate(d)[0]


def _seek_t_normalise(d):
    """Normalise a raw seek(t) dict into the plan's stored
    shape; findings are computed from this shape, never from the
    raw dict, so the check can re-derive them. A missing scene,
    pure record or loop seam stays an empty dict, so the
    missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("seek_t_contract must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    pure = d.get("pure")
    pure = pure if isinstance(pure, dict) else {}
    identical = pure.get("identical")
    identical = identical if isinstance(identical, bool) else None
    seam = d.get("loop_seam")
    seam = seam if isinstance(seam, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    pops = []
    for p in d.get("pops", []) or []:
        p = p if isinstance(p, dict) else {}
        pops.append({"t": _seek_t_num(p.get("t")),
                     "diff": _seek_t_num(p.get("diff")),
                     "on_beat": bool(p.get("on_beat", False))})
    flashes = []
    for f in d.get("flashes", []) or []:
        f = f if isinstance(f, dict) else {}
        flashes.append({"t": _seek_t_num(f.get("t"))})
    cuts = [_seek_t_num(c) for c in
            scene.get("cuts", []) or []]
    cuts = [c for c in cuts if c is not None]
    return {
        "film": {"name": film.get("name")},
        "scene": ({
            "seed": scene.get("seed"),
            "fps": _seek_t_num(scene.get("fps")),
            "duration": _seek_t_num(scene.get("duration")),
            "frame_count": _seek_t_int(
                scene.get("frame_count")),
            "ready": bool(scene.get("ready", False)),
            "fonts_loaded": bool(
                scene.get("fonts_loaded", False)),
            "forbidden_sources": [
                str(s) for s in
                scene.get("forbidden_sources", []) or []],
            "loop": bool(scene.get("loop", False)),
            "cuts": cuts,
        } if scene else {}),
        "pure": ({
            "a": _seek_t_num(pure.get("a")),
            "b": _seek_t_num(pure.get("b")),
            "identical": identical,
        } if pure else {}),
        "pops": pops,
        "flashes": flashes,
        "loop_seam": ({
            "pos_diff": _seek_t_num(seam.get("pos_diff")),
            "vel_in": _seek_t_num(seam.get("vel_in")),
            "vel_out": _seek_t_num(seam.get("vel_out")),
        } if seam else {}),
        "accepted": accepted}


def seek_t_contract_plan(d):
    """Plan the seek(t) contract gate for a code-drawn scene
    (frame-motion model: the scene is an HTML page whose
    ``seek(t)`` draws the ENTIRE frame for exactly ``t``
    seconds — no Date, no timers, no rAF loops, no state
    carried from the last frame, seeded PRNG only, ``ready``
    set only after fonts load; model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name"}, "scene": {"seed",
    "fps", "duration", "frame_count", "ready", "fonts_loaded",
    "forbidden_sources": [str], "loop", "cuts": [seconds]},
    "pure": {"a", "b", "identical"} (the seek(a, b, a) proof),
    "pops": [{"t", "diff", "on_beat"}], "flashes": [{"t"}],
    "loop_seam": {"pos_diff", "vel_in", "vel_out"},
    "accepted": [{"code", "reason"}]}. Every frame must be a
    pure function of its time: seek(a, b, a) returns identical
    pixels, every random draw is seeded from the declared seed,
    and the source carries no forbidden time or state source.
    Frame-diff spikes and single-frame flashes above 0.30 are
    errors except at a declared cut (a step above 0.15 is a
    warning); a looping scene's seam must match in position AND
    velocity, since position alone still pops. Fonts and assets
    must be loaded before the first frame. Errors block
    accepting the film. A finding is waived only when an
    acceptance names its exact code with a reason;
    ``seek_t_ready`` is true only when there are no errors AND
    the seek(a, b, a) proof holds AND the scene is ready — auto
    checks alone never accept a scene whose purity is unproven.

    This gate checks the declared contract evidence; it does not
    measure pixels itself. The pixel measurements live in
    :func:`seek_gates` (re-render repeatability),
    :func:`loop_seam` (seam position) and :func:`flash_audit`
    (luminance flashes), and the two-render closure repeat lives
    in the determinism gate — this gate's pure proof is the
    in-session seek(a, b, a) re-seek, a different check from the
    determinism gate's two renders of one closure.
    """
    normalised = _seek_t_normalise(d)
    findings, waived, pure_verified, ready = \
        _seek_t_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "seek_t_contract", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "seek_t_ready": errors == 0 and pure_verified and ready,
        "pure_verified": pure_verified,
        "ready": ready})
    return normalised


def seek_t_contract_check(plan):
    """Validate a :func:`seek_t_contract_plan` dict; findings
    are re-derived from the stored seek(t) dict, never trusted
    from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "seek_t_contract":
        raise ValueError("not a seek_t_contract_plan dict")
    findings, waived, pure_verified, ready = \
        _seek_t_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "seek_t_ready": errors == 0 and pure_verified and ready,
            "pure_verified": pure_verified,
            "ready": ready,
            "coverage": seek_t_contract_coverage()}


def seek_t_contract_report(plan):
    """Gate result + per-code counts for one seek(t) plan."""
    result = seek_t_contract_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = seek_t_contract_text(plan)
    return result


def seek_t_contract_text(plan):
    """One-line summary + one line per finding."""
    result = seek_t_contract_check(plan)
    lines = ["seek_t_contract: %d error(s), %d warning(s), "
             "seek_t_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["seek_t_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def seek_t_contract_coverage():
    """The six seek(t) guarantees, all enforced by this gate,
    plus the honest pipeline coverage behind them: the gate
    checks that the scene is a pure function of time (seek(a,
    b, a) returns identical pixels), that every random draw is
    seeded from the declared seed and the scene source carries
    no forbidden time or state source, that no frame-diff spike
    or single-frame flash above the threshold appears except at
    a declared cut, that a looping scene's seam matches in
    position AND velocity, that fonts and assets are loaded
    before the first frame, and that fps is declared, the frame
    count equals duration x fps, and every declared time lies
    inside the scene. It does not measure pixels itself (the
    diffs, seam position and flashes are declared, not
    re-measured — measuring is the seek_gates / loop_seam /
    flash_audit job) and it does not scan the scene source
    itself (the forbidden-source list is declared from a scan,
    not produced by the gate)."""
    return {"total": len(SEEK_T_GUARANTEES),
            "enforced": len(SEEK_T_GUARANTEES),
            "guarantees": [g[0]
                           for g in SEEK_T_GUARANTEES],
            "pipeline": [
                {"stage": "pure", "status": "covered",
                 "note": "the scene is a pure function of "
                 "time: seek(a, b, a) returns identical "
                 "pixels"},
                {"stage": "seeded", "status": "covered",
                 "note": "every random draw is seeded from the "
                 "declared seed and the scene source carries no "
                 "forbidden time or state source"},
                {"stage": "pops", "status": "covered",
                 "note": "no frame-diff spike or single-frame "
                 "flash above the threshold except at a "
                 "declared cut"},
                {"stage": "loop", "status": "covered",
                 "note": "a looping scene's seam matches in "
                 "position AND velocity"},
                {"stage": "ready", "status": "covered",
                 "note": "fonts and assets are loaded before "
                 "the first frame"},
                {"stage": "frames", "status": "covered",
                 "note": "fps is declared, the frame count "
                 "equals duration x fps, and every declared "
                 "time lies inside the scene"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared diffs, seam "
                 "and flash measurements; measuring pixels is "
                 "the seek_gates / loop_seam / flash_audit job"},
                {"stage": "scan", "status": "new",
                 "note": "the gate trusts the declared "
                 "forbidden-source list; scanning the scene "
                 "source is the author's job"}]}


# --- cartoon timing gate (animeStudio model, 2026-12-09) -------------------
CARTOON_TIMING_GUARANTEES = (
    ("grid", "a timing grid is declared (ones, twos, threes "
     "or mixed) with fps, duration and a frame count equal "
     "to duration x fps"),
    ("keys", "every key pose time lands on a grid step"),
    ("holds", "every hold is a whole number of grid steps, "
     "at least one step long"),
    ("smears", "every smear is exactly one step long and "
     "sits strictly between two keys"),
    ("spacing", "every consecutive key pair declares a "
     "spacing with a valid ease"),
    ("anticipation", "every move travelling at least 0.4 of "
     "the frame declares an anticipation beat"),
)

CARTOON_TIMING_GRIDS = ("ones", "twos", "threes", "mixed")
CARTOON_TIMING_GRID_STEPS = {"ones": 1, "twos": 2, "threes": 3}
CARTOON_TIMING_EASES = ("linear", "ease-in", "ease-out",
                        "ease-in-out", "snap")
CARTOON_TIMING_ANTICIPATION_DIST = 0.4
CARTOON_TIMING_STILL_HOLD_WARN_S = 2.0


def _cartoon_timing_on_step(t, step, tol):
    """True when *t* sits on a grid step of *step* seconds
    (within *tol* seconds — a quarter of a frame, enough for
    float noise, too tight for a real off-grid time)."""
    if t is None or step is None or step <= 0:
        return True
    return abs(t / step - round(t / step)) * step <= tol


def _cartoon_timing_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    any key pose is declared (acceptance waives by exact code,
    so the raw list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("cartoon-timing-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "grid")
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    grid = scene.get("grid")
    if grid not in CARTOON_TIMING_GRIDS:
        add("cartoon-timing-no-grid", "error",
            "no timing grid is declared (ones, twos, threes "
            "or mixed)",
            "declare the timing grid the keys are timed on",
            "grid")
    fps = _seek_t_num(scene.get("fps"))
    if fps is None or fps <= 0:
        add("cartoon-timing-no-fps", "error",
            "no fps is declared",
            "declare the frame rate — the grid step is "
            "frames per drawing over fps", "grid")
        fps = None
    duration = _seek_t_num(scene.get("duration"))
    if duration is None or duration <= 0:
        add("cartoon-timing-no-duration", "error",
            "no duration is declared",
            "declare the scene duration in seconds", "grid")
        duration = None
    frames = _seek_t_int(scene.get("frame_count"))
    if frames is None:
        add("cartoon-timing-no-frame-count", "error",
            "no frame count is declared",
            "declare the frame count — it must equal duration "
            "x fps", "grid")
    elif fps is not None and duration is not None \
            and frames != round(duration * fps):
        add("cartoon-timing-frame-count", "error",
            "the frame count is %d, not %d (duration %.2f s "
            "x %.2f fps)"
            % (frames, round(duration * fps), duration, fps),
            "declare the frame count that duration x fps "
            "gives", "grid")
    step_s = None
    if grid in CARTOON_TIMING_GRID_STEPS and fps:
        step_s = CARTOON_TIMING_GRID_STEPS[grid] / fps
    tol = 0.25 / fps if fps else 0.02

    def time_outside(t):
        return duration is not None and (t < 0 or t > duration)

    keys = []
    for k in d.get("keys", []) or []:
        k = k if isinstance(k, dict) else {}
        keys.append({"t": _seek_t_num(k.get("t")),
                     "pose": k.get("pose"),
                     "step_frames": _seek_t_int(
                         k.get("step_frames"))})
    key_times = [k["t"] for k in keys if k["t"] is not None]
    if not keys:
        add("cartoon-timing-no-keys", "error",
            "no key poses are declared",
            "declare the key poses with their times", "keys")
    for k in keys:
        t = k["t"]
        if t is None:
            continue
        if time_outside(t):
            add("cartoon-timing-time-outside", "error",
                "the key at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (t, duration),
                "declare keys only inside the scene", "grid")
            continue
        if grid == "mixed":
            step_frames = k["step_frames"]
            if step_frames not in (1, 2, 3):
                add("cartoon-timing-no-key-step", "error",
                    "the key at %.2f s declares no step (a "
                    "mixed grid needs step_frames of 1, 2 or "
                    "3)" % t,
                    "declare step_frames on every key in a "
                    "mixed grid", "keys")
                continue
            step = step_frames / fps if fps else None
        else:
            step = step_s
        if step and not _cartoon_timing_on_step(t, step, tol):
            add("cartoon-timing-key-off-grid", "error",
                "the key at %.2f s is not on the %s grid "
                "(step %.3f s)" % (t, grid, step),
                "move the key onto a grid step, or declare "
                "the grid it sits on", "keys")
    for h in d.get("holds", []) or []:
        h = h if isinstance(h, dict) else {}
        start = _seek_t_num(h.get("start"))
        hold_dur = _seek_t_num(h.get("duration"))
        moving = bool(h.get("moving", False))
        if start is None or hold_dur is None:
            continue
        if time_outside(start):
            add("cartoon-timing-time-outside", "error",
                "the hold at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (start, duration),
                "declare holds only inside the scene", "grid")
            continue
        if step_s and not _cartoon_timing_on_step(
                start, step_s, tol):
            add("cartoon-timing-hold-off-grid", "error",
                "the hold at %.2f s starts off the grid "
                "(step %.3f s)" % (start, step_s),
                "start the hold on a grid step", "holds")
        if step_s is None:
            continue
        if hold_dur < step_s - tol:
            add("cartoon-timing-hold-short", "error",
                "the hold at %.2f s lasts %.3f s — shorter "
                "than one %s step (%.3f s)"
                % (start, hold_dur, grid, step_s),
                "a hold lasts at least one whole grid step",
                "holds")
        elif not _cartoon_timing_on_step(hold_dur, step_s, tol):
            add("cartoon-timing-hold-not-whole", "error",
                "the hold at %.2f s lasts %.3f s — not a "
                "whole number of %s steps"
                % (start, hold_dur, grid),
                "hold for a whole number of grid steps",
                "holds")
        if not moving and hold_dur > \
                CARTOON_TIMING_STILL_HOLD_WARN_S:
            add("cartoon-timing-still-hold", "warning",
                "the hold at %.2f s is still for %.1f s — a "
                "moving hold (breathing, line boil) keeps it "
                "alive" % (start, hold_dur),
                "give a long hold a moving hold, or cut it "
                "shorter", "holds")
    for s in d.get("smears", []) or []:
        s = s if isinstance(s, dict) else {}
        t = _seek_t_num(s.get("t"))
        smear_dur = _seek_t_num(s.get("duration"))
        if t is None:
            continue
        if time_outside(t):
            add("cartoon-timing-time-outside", "error",
                "the smear at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (t, duration),
                "declare smears only inside the scene", "grid")
            continue
        if smear_dur is None:
            smear_dur = step_s
        if step_s and smear_dur is not None \
                and abs(smear_dur - step_s) > tol:
            add("cartoon-timing-smear-length", "error",
                "the smear at %.2f s lasts %.3f s — a smear "
                "is exactly one step (%.3f s)"
                % (t, smear_dur, step_s),
                "a smear replaces one in-between: one step, "
                "no more", "smears")
        if step_s and not _cartoon_timing_on_step(t, step_s, tol):
            add("cartoon-timing-smear-off-grid", "error",
                "the smear at %.2f s is not on a grid step "
                "(step %.3f s)" % (t, step_s),
                "place the smear on a grid step between two "
                "keys", "smears")
        if key_times and not any(
                key_times[i] < t < key_times[i + 1]
                for i in range(len(key_times) - 1)):
            add("cartoon-timing-smear-unplaced", "error",
                "the smear at %.2f s sits on no in-between — "
                "a smear lives strictly between two keys" % t,
                "place the smear between two consecutive "
                "keys", "smears")
    for i in range(len(key_times) - 1):
        a, b = key_times[i], key_times[i + 1]
        match = None
        for sp in d.get("spacings", []) or []:
            sp = sp if isinstance(sp, dict) else {}
            f = _seek_t_num(sp.get("from"))
            to = _seek_t_num(sp.get("to"))
            if f is not None and to is not None \
                    and abs(f - a) <= tol and abs(to - b) <= tol:
                match = sp
                break
        if match is None:
            add("cartoon-timing-no-spacing", "error",
                "no spacing is declared between the keys at "
                "%.2f s and %.2f s" % (a, b),
                "declare the spacing and its ease for every "
                "key pair", "spacing")
        else:
            ease = match.get("ease")
            if ease not in CARTOON_TIMING_EASES:
                add("cartoon-timing-bad-ease", "error",
                    "the spacing from %.2f s to %.2f s "
                    "declares ease %r — use one of %s"
                    % (a, b, ease,
                       ", ".join(CARTOON_TIMING_EASES)),
                    "declare a valid ease (linear, ease-in, "
                    "ease-out, ease-in-out or snap)",
                    "spacing")
    for m in d.get("moves", []) or []:
        m = m if isinstance(m, dict) else {}
        dist = _seek_t_num(m.get("distance"))
        if dist is None:
            continue
        frm = _seek_t_num(m.get("from"))
        to = _seek_t_num(m.get("to"))
        if dist >= CARTOON_TIMING_ANTICIPATION_DIST \
                and not m.get("anticipation"):
            add("cartoon-timing-no-anticipation", "error",
                "the move from %.2f s to %.2f s travels %.2f "
                "of the frame with no anticipation beat"
                % (frm or 0.0, to or 0.0, dist),
                "declare an anticipation beat before a move "
                "this large, or shorten the move",
                "anticipation")
        elif m.get("anticipation") \
                and m.get("anticipation_t") is None:
            add("cartoon-timing-anticipation-no-time", "warning",
                "the move from %.2f s to %.2f s declares an "
                "anticipation beat with no time"
                % (frm or 0.0, to or 0.0),
                "record when the anticipation beat lands",
                "anticipation")
    return findings, len(keys) > 0


def _cartoon_timing_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the keys themselves —
    ``cartoon_timing_ready`` still needs at least one key."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("cartoon-timing-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("cartoon-timing-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _cartoon_timing_evaluate(d):
    """Final findings, waived codes and the keys flag for a
    cartoon-timing dict (shared by the plan and the check, so
    the check re-derives them instead of trusting the plan's
    own list)."""
    raw, keys_present = _cartoon_timing_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _cartoon_timing_apply_accepted(raw, accepted)
    return final, waived, keys_present


def _cartoon_timing_findings(d):
    """Final findings for a cartoon-timing dict (plan/check
    shape)."""
    return _cartoon_timing_evaluate(d)[0]


def _cartoon_timing_normalise(d):
    """Normalise a raw cartoon-timing dict into the plan's
    stored shape; findings are computed from this shape, never
    from the raw dict, so the check can re-derive them. A
    missing scene or film stays an empty dict, so the
    missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("cartoon_timing must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    keys = []
    for k in d.get("keys", []) or []:
        k = k if isinstance(k, dict) else {}
        keys.append({"t": _seek_t_num(k.get("t")),
                     "pose": k.get("pose"),
                     "step_frames": _seek_t_int(
                         k.get("step_frames"))})
    holds = []
    for h in d.get("holds", []) or []:
        h = h if isinstance(h, dict) else {}
        holds.append({"start": _seek_t_num(h.get("start")),
                      "duration": _seek_t_num(h.get("duration")),
                      "moving": bool(h.get("moving", False))})
    smears = []
    for s in d.get("smears", []) or []:
        s = s if isinstance(s, dict) else {}
        smears.append({"t": _seek_t_num(s.get("t")),
                       "duration": _seek_t_num(
                           s.get("duration"))})
    spacings = []
    for sp in d.get("spacings", []) or []:
        sp = sp if isinstance(sp, dict) else {}
        spacings.append({"from": _seek_t_num(sp.get("from")),
                         "to": _seek_t_num(sp.get("to")),
                         "ease": sp.get("ease")})
    moves = []
    for m in d.get("moves", []) or []:
        m = m if isinstance(m, dict) else {}
        moves.append({"from": _seek_t_num(m.get("from")),
                      "to": _seek_t_num(m.get("to")),
                      "distance": _seek_t_num(m.get("distance")),
                      "anticipation": bool(
                          m.get("anticipation", False)),
                      "anticipation_t": _seek_t_num(
                          m.get("anticipation_t"))})
    return {
        "film": {"name": film.get("name")},
        "scene": ({
            "grid": scene.get("grid"),
            "fps": _seek_t_num(scene.get("fps")),
            "duration": _seek_t_num(scene.get("duration")),
            "frame_count": _seek_t_int(
                scene.get("frame_count")),
        } if scene else {}),
        "keys": keys,
        "holds": holds,
        "smears": smears,
        "spacings": spacings,
        "moves": moves,
        "accepted": accepted}


def cartoon_timing_plan(d):
    """Plan the cartoon timing gate for a code-drawn scene
    (animeStudio model: the timing register is tv / adventure /
    film, keys are held on ones, twos or threes, smears are
    single frames between keys, holds move, and big moves open
    with an anticipation beat; model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name"}, "scene": {"grid",
    "fps", "duration", "frame_count"}, "keys": [{"t", "pose",
    "step_frames"}] (step_frames of 1, 2 or 3 is required on
    every key only when the grid is "mixed"), "holds":
    [{"start", "duration", "moving"}], "smears": [{"t",
    "duration"}], "spacings": [{"from", "to", "ease"}] (ease
    is one of linear, ease-in, ease-out, ease-in-out, snap),
    "moves": [{"from", "to", "distance", "anticipation",
    "anticipation_t"}] (distance is a fraction of the frame
    width), "accepted": [{"code", "reason"}]}. The grid is
    ones (a new drawing every frame), twos (every second
    frame) or threes (every third frame); every key pose time
    must land on a grid step, every hold must last a whole
    number of steps and at least one step, every smear must
    last exactly one step and sit strictly between two keys,
    every consecutive key pair must declare a spacing with a
    valid ease, and every move travelling at least 0.4 of the
    frame must declare an anticipation beat. A still hold
    longer than 2.0 s warns (a moving hold — breathing, line
    boil — keeps it alive), and an anticipation beat with no
    time warns. Errors block accepting the film. A finding is
    waived only when an acceptance names its exact code with
    a reason; ``cartoon_timing_ready`` is true only when
    there are no errors AND at least one key pose is
    declared — auto checks alone never accept a film with no
    keys.

    This gate checks the declared contract evidence; it does
    not measure pixels itself. The key times in the demo are
    measured, not declared: a probe render draws a disc that
    steps only every second frame, and the change frames are
    read back off the rendered frames.
    """
    normalised = _cartoon_timing_normalise(d)
    findings, waived, keys_present = \
        _cartoon_timing_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "cartoon_timing", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "cartoon_timing_ready": errors == 0 and keys_present,
        "keys_present": keys_present})
    return normalised


def cartoon_timing_check(plan):
    """Validate a :func:`cartoon_timing_plan` dict; findings
    are re-derived from the stored cartoon-timing dict, never
    trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "cartoon_timing":
        raise ValueError("not a cartoon_timing_plan dict")
    findings, waived, keys_present = \
        _cartoon_timing_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "cartoon_timing_ready": errors == 0 and keys_present,
            "keys_present": keys_present,
            "coverage": cartoon_timing_coverage()}


def cartoon_timing_report(plan):
    """Gate result + per-code counts for one cartoon-timing
    plan."""
    result = cartoon_timing_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = cartoon_timing_text(plan)
    return result


def cartoon_timing_text(plan):
    """One-line summary + one line per finding."""
    result = cartoon_timing_check(plan)
    lines = ["cartoon_timing: %d error(s), %d warning(s), "
             "cartoon_timing_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["cartoon_timing_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def cartoon_timing_coverage():
    """The six cartoon-timing guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the
    gate checks that a timing grid is declared with fps,
    duration and a frame count equal to duration x fps, that
    every key pose time lands on a grid step, that every hold
    lasts a whole number of grid steps and at least one step,
    that every smear lasts exactly one step and sits strictly
    between two keys, that every consecutive key pair declares
    a spacing with a valid ease, and that every move
    travelling at least 0.4 of the frame declares an
    anticipation beat. It does not measure pixels itself (the
    key, hold, smear and spacing times are declared, not
    re-measured — measuring when a pose actually changes on
    the rendered frames is the probe/render job) and it does
    not draw anything (the poses, smears and moving holds are
    the motion-tracks / film_motion job)."""
    return {"total": len(CARTOON_TIMING_GUARANTEES),
            "enforced": len(CARTOON_TIMING_GUARANTEES),
            "guarantees": [g[0]
                           for g in CARTOON_TIMING_GUARANTEES],
            "pipeline": [
                {"stage": "grid", "status": "covered",
                 "note": "a timing grid is declared with fps, "
                 "duration and a frame count equal to duration "
                 "x fps"},
                {"stage": "keys", "status": "covered",
                 "note": "every key pose time lands on a grid "
                 "step"},
                {"stage": "holds", "status": "covered",
                 "note": "every hold lasts a whole number of "
                 "grid steps and at least one step"},
                {"stage": "smears", "status": "covered",
                 "note": "every smear lasts exactly one step "
                 "and sits strictly between two keys"},
                {"stage": "spacing", "status": "covered",
                 "note": "every consecutive key pair declares "
                 "a spacing with a valid ease"},
                {"stage": "anticipation", "status": "covered",
                 "note": "every move travelling at least 0.4 "
                 "of the frame declares an anticipation beat"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared key, hold, "
                 "smear and spacing times; measuring when a "
                 "pose actually changes on the rendered frames "
                 "is the probe/render job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the timing contract "
                 "only; drawing the poses, smears and moving "
                 "holds is the motion-tracks / film_motion "
                 "job"}]}


# --- lip-sync gate (Keshin2D vowel-driven lip-sync model, 2026-12-09) ---
LIP_SYNC_GUARANTEES = (
    ("visemes", "every mouth segment uses a viseme from the "
     "character's declared set, and the mouth track covers "
     "the whole scene with no gaps or overlaps"),
    ("vowel_match", "the mouth shape over each spoken vowel "
     "matches that vowel (a -> open, e/i -> wide, o/u -> "
     "round)"),
    ("boundaries", "every mouth-shape change lands on a "
     "phoneme boundary — a letter of a spoken word, a vowel "
     "edge or a silence edge"),
    ("silence", "the mouth is closed during silence"),
    ("hold", "no single mouth shape is held past the "
     "frozen-mouth limit"),
    ("blink", "every blink is a short closed-eye morph, "
     "spaced from the next blink"),
)

# The Pen's viseme set (characters_v23.VISEMES): the five
# visible mouth shapes a drawn character can hold.
LIP_SYNC_VISEMES = ("closed", "open", "wide", "round", "teeth")
# Keshin2D vowel -> mouth shape: a opens, e/i widen, o/u round.
LIP_SYNC_VOWEL_VISEME = {"a": "open", "e": "wide", "i": "wide",
                         "o": "round", "u": "round"}
# Arabic vowel letters and harakat, normalised to a/i/u.
LIP_SYNC_ARABIC_VOWEL = {"َ": "a", "ِ": "i", "ُ": "u", "ا": "a",
                         "ى": "i", "ي": "i", "و": "u", "ؤ": "u",
                         "إ": "i", "أ": "a", "آ": "a"}
LIP_SYNC_BOUNDARY_TOL_S = 0.05
LIP_SYNC_HOLD_WARN_S = 0.6
LIP_SYNC_MAX_HOLD_S = 0.8
LIP_SYNC_BLINK_MIN_S = 0.08
LIP_SYNC_BLINK_MAX_S = 0.5
LIP_SYNC_BLINK_GAP_S = 0.3


def _lip_sync_vowel_key(vowel):
    """Normalise a vowel label to one of a/e/i/o/u, or None
    when the label names no vowel (an Arabic long vowel or
    haraka maps to its short vowel; a bare letter maps to
    itself)."""
    if not isinstance(vowel, str):
        return None
    v = vowel.strip().casefold()
    if v in LIP_SYNC_ARABIC_VOWEL:
        return LIP_SYNC_ARABIC_VOWEL[v]
    if len(v) == 1 and v in LIP_SYNC_VOWEL_VISEME:
        return v
    return None


def _lip_sync_letter_bounds(words):
    """Phoneme boundary times from the spoken words: letters
    share each word's span evenly (the characters_v23
    viseme_track convention), so every letter start — and
    every word end — is a boundary a mouth change may land
    on. Words without letters contribute no bounds."""
    bounds = []
    for w in words or []:
        w = w if isinstance(w, dict) else {}
        start = _seek_t_num(w.get("start"))
        end = _seek_t_num(w.get("end"))
        word = w.get("word")
        if start is None or end is None or end <= start \
                or not isinstance(word, str):
            continue
        letters = [c for c in word if c.isalpha()]
        if not letters:
            continue
        step = (end - start) / len(letters)
        bounds.extend(start + k * step
                      for k in range(len(letters)))
        bounds.append(end)
    return sorted(bounds)


def _lip_sync_raw_findings(d):
    """Raw findings before acceptance is applied, plus
    whether any vowel and any mouth segment is declared
    (acceptance waives by exact code, so the raw list
    decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("lip-sync-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "visemes")
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    if not str(character.get("name", "") or "").strip():
        add("lip-sync-no-character", "error",
            "no character name is declared",
            "name the character whose mouth this checks",
            "visemes")
    declared = character.get("visemes")
    declared = declared if isinstance(declared, list) else []
    declared = [v for v in declared if isinstance(v, str)]
    if not declared:
        add("lip-sync-no-visemes", "error",
            "no viseme set is declared for the character",
            "declare the character's visemes (closed, open, "
            "wide, round, teeth)", "visemes")
    for v in declared:
        if v not in LIP_SYNC_VISEMES:
            add("lip-sync-bad-viseme-set", "error",
                "the declared viseme set names %r, which is "
                "not a viseme (closed, open, wide, round, "
                "teeth)" % v,
                "declare only the five visemes", "visemes")
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    fps = _seek_t_num(scene.get("fps"))
    if fps is None or fps <= 0:
        add("lip-sync-no-fps", "error",
            "no fps is declared",
            "declare the frame rate", "visemes")
        fps = None
    duration = _seek_t_num(scene.get("duration"))
    if duration is None or duration <= 0:
        add("lip-sync-no-duration", "error",
            "no duration is declared",
            "declare the scene duration in seconds", "visemes")
        duration = None
    frames = _seek_t_int(scene.get("frame_count"))
    if frames is None:
        add("lip-sync-no-frame-count", "error",
            "no frame count is declared",
            "declare the frame count — it must equal duration "
            "x fps", "visemes")
    elif fps is not None and duration is not None \
            and frames != round(duration * fps):
        add("lip-sync-frame-count", "error",
            "the frame count is %d, not %d (duration %.2f s "
            "x %.2f fps)"
            % (frames, round(duration * fps), duration, fps),
            "declare the frame count that duration x fps "
            "gives", "visemes")
    tol = LIP_SYNC_BOUNDARY_TOL_S

    def time_outside(t):
        return duration is not None and (t < 0 or t > duration)

    mouth = []
    for m in d.get("mouth", []) or []:
        m = m if isinstance(m, dict) else {}
        mouth.append({"start": _seek_t_num(m.get("start")),
                      "end": _seek_t_num(m.get("end")),
                      "viseme": m.get("viseme")})
    if not mouth:
        add("lip-sync-no-mouth", "error",
            "no mouth track is declared",
            "declare the mouth segments with their visemes",
            "visemes")
    mouth.sort(key=lambda s: (s["start"] is None,
                              s["start"] or 0.0))
    for m in mouth:
        start, end = m["start"], m["end"]
        if start is None or end is None or end <= start:
            add("lip-sync-bad-segment", "error",
                "a mouth segment has no usable start/end "
                "(start %r, end %r)" % (start, end),
                "declare every mouth segment with start < end",
                "visemes")
            continue
        if time_outside(start) or time_outside(end):
            add("lip-sync-time-outside", "error",
                "the mouth segment at %.2f s lies outside the "
                "scene (0 to %.2f s)" % (start, duration),
                "declare mouth segments only inside the "
                "scene", "visemes")
        if m["viseme"] not in declared:
            add("lip-sync-bad-viseme", "error",
                "the mouth segment at %.2f s uses viseme %r, "
                "which the character does not declare"
                % (start, m["viseme"]),
                "use only the character's declared visemes",
                "visemes")
    good_spans = [m for m in mouth
                  if m["start"] is not None
                  and m["end"] is not None
                  and m["end"] > m["start"]]
    if good_spans and duration is not None:
        if abs(good_spans[0]["start"]) > tol:
            add("lip-sync-mouth-gap", "error",
                "the mouth track starts at %.2f s, not 0.00 s"
                % good_spans[0]["start"],
                "cover the whole scene from 0.00 s", "visemes")
        for prev, cur in zip(good_spans, good_spans[1:]):
            gap = cur["start"] - prev["end"]
            if gap > tol:
                add("lip-sync-mouth-gap", "error",
                    "the mouth track has a gap of %.2f s "
                    "after %.2f s" % (gap, prev["end"]),
                    "cover the whole scene with no gaps",
                    "visemes")
            elif gap < -tol:
                add("lip-sync-mouth-overlap", "error",
                    "the mouth segments overlap by %.2f s "
                    "at %.2f s" % (-gap, cur["start"]),
                    "mouth segments must follow one another "
                    "with no overlap", "visemes")
        if abs(good_spans[-1]["end"] - duration) > tol:
            add("lip-sync-mouth-gap", "error",
                "the mouth track ends at %.2f s, not %.2f s"
                % (good_spans[-1]["end"], duration),
                "cover the whole scene to its end", "visemes")

    vowels = []
    for v in d.get("vowels", []) or []:
        v = v if isinstance(v, dict) else {}
        vowels.append({"start": _seek_t_num(v.get("start")),
                       "end": _seek_t_num(v.get("end")),
                       "vowel": v.get("vowel"),
                       "key": _lip_sync_vowel_key(
                           v.get("vowel"))})
    if not vowels:
        add("lip-sync-no-vowels", "error",
            "no vowels are declared",
            "declare the spoken vowels with their times",
            "vowel_match")
    vowels.sort(key=lambda v: (v["start"] is None,
                               v["start"] or 0.0))
    prev_end = None
    for v in vowels:
        start, end = v["start"], v["end"]
        if start is None or end is None or end <= start:
            add("lip-sync-vowel-span", "error",
                "a vowel has no usable start/end (start %r, "
                "end %r)" % (start, end),
                "declare every vowel with start < end",
                "vowel_match")
            continue
        if time_outside(start) or time_outside(end):
            add("lip-sync-vowel-outside", "error",
                "the vowel at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (start, duration),
                "declare vowels only inside the scene",
                "vowel_match")
        if prev_end is not None and start < prev_end - 1e-9:
            add("lip-sync-vowel-overlap", "error",
                "the vowel at %.2f s overlaps the previous "
                "vowel (ends %.2f s)" % (start, prev_end),
                "vowels must follow one another with no "
                "overlap", "vowel_match")
        prev_end = end if prev_end is None else max(prev_end, end)
        if v["key"] is None:
            add("lip-sync-unknown-vowel", "error",
                "the vowel at %.2f s is %r, which names no "
                "vowel (a, e, i, o, u — or an Arabic long "
                "vowel / haraka)" % (start, v["vowel"]),
                "declare the vowel as a, e, i, o or u (Arabic "
                "ا/ي/و and َ/ِ/ُ map to a/i/u)",
                "vowel_match")
    silence = []
    for s in d.get("silence", []) or []:
        s = s if isinstance(s, dict) else {}
        silence.append({"start": _seek_t_num(s.get("start")),
                        "end": _seek_t_num(s.get("end"))})
    for v in vowels:
        start, end = v["start"], v["end"]
        if start is None or end is None or end <= start:
            continue
        for s in silence:
            if s["start"] is None or s["end"] is None:
                continue
            if start < s["end"] and end > s["start"]:
                add("lip-sync-vowel-in-silence", "error",
                    "the vowel at %.2f s overlaps silence "
                    "(%.2f s to %.2f s)"
                    % (start, s["start"], s["end"]),
                    "vowels belong to speech, not to silence",
                    "silence")
                break
    for v in vowels:
        if v["key"] is None:
            continue
        start, end = v["start"], v["end"]
        if start is None or end is None or end <= start:
            continue
        mid = (start + end) / 2.0
        held = None
        for m in good_spans:
            if m["start"] <= mid < m["end"]:
                held = m["viseme"]
                break
        if held is None and good_spans:
            held = good_spans[-1]["viseme"]
        if held is None:
            continue
        expected = LIP_SYNC_VOWEL_VISEME[v["key"]]
        if held != expected:
            add("lip-sync-vowel-mismatch", "error",
                "the vowel %r at %.2f s is mouthed %r, not %r"
                % (v["key"], mid, held, expected),
                "mouth the vowel with its own shape (a open, "
                "e/i wide, o/u round)", "vowel_match")
    bounds = _lip_sync_letter_bounds(d.get("words", []) or [])
    for v in vowels:
        for edge in (v["start"], v["end"]):
            if edge is not None:
                bounds.append(edge)
    for s in silence:
        for edge in (s["start"], s["end"]):
            if edge is not None:
                bounds.append(edge)
    for prev, m in zip(good_spans, good_spans[1:]):
        if m["viseme"] == prev["viseme"]:
            continue
        t = m["start"]
        if not bounds or min(abs(t - b) for b in bounds) > tol:
            add("lip-sync-change-off-boundary", "error",
                "the mouth changes at %.2f s, which is no "
                "phoneme boundary (a letter, vowel edge or "
                "silence edge)" % t,
                "change the mouth shape only when the sound "
                "changes", "boundaries")
    for s in silence:
        start, end = s["start"], s["end"]
        if start is None or end is None or end <= start:
            continue
        for m in good_spans:
            if m["start"] < end and m["end"] > start \
                    and m["viseme"] != "closed":
                add("lip-sync-open-in-silence", "error",
                    "the mouth is %r during silence "
                    "(%.2f s to %.2f s)"
                    % (m["viseme"], start, end),
                    "close the mouth when nobody is speaking",
                    "silence")
                break
    for m in good_spans:
        held = m["end"] - m["start"]
        if held > LIP_SYNC_MAX_HOLD_S:
            add("lip-sync-frozen-mouth", "error",
                "the mouth holds %r for %.2f s, past the "
                "%.2f s frozen-mouth limit"
                % (m["viseme"], held, LIP_SYNC_MAX_HOLD_S),
                "move the mouth at least every %.2f s"
                % LIP_SYNC_MAX_HOLD_S, "hold")
        elif held > LIP_SYNC_HOLD_WARN_S:
            add("lip-sync-long-hold", "warning",
                "the mouth holds %r for %.2f s, past the "
                "%.2f s warn line"
                % (m["viseme"], held, LIP_SYNC_HOLD_WARN_S),
                "keep a single mouth shape under %.2f s"
                % LIP_SYNC_HOLD_WARN_S, "hold")
    blinks = []
    for b in d.get("blinks", []) or []:
        b = b if isinstance(b, dict) else {}
        blinks.append({"start": _seek_t_num(b.get("start")),
                       "end": _seek_t_num(b.get("end"))})
    blinks.sort(key=lambda b: (b["start"] is None,
                               b["start"] or 0.0))
    prev_end = None
    for b in blinks:
        start, end = b["start"], b["end"]
        if start is None or end is None or end <= start:
            add("lip-sync-blink-span", "error",
                "a blink has no usable start/end (start %r, "
                "end %r)" % (start, end),
                "declare every blink with start < end",
                "blink")
            continue
        if time_outside(start) or time_outside(end):
            add("lip-sync-blink-outside", "error",
                "the blink at %.2f s lies outside the scene "
                "(0 to %.2f s)" % (start, duration),
                "declare blinks only inside the scene",
                "blink")
        held = end - start
        if held < LIP_SYNC_BLINK_MIN_S \
                or held > LIP_SYNC_BLINK_MAX_S:
            add("lip-sync-blink-duration", "error",
                "the blink at %.2f s lasts %.2f s — blinks "
                "run %.2f s to %.2f s"
                % (start, held, LIP_SYNC_BLINK_MIN_S,
                   LIP_SYNC_BLINK_MAX_S),
                "keep a blink inside %.2f s to %.2f s"
                % (LIP_SYNC_BLINK_MIN_S, LIP_SYNC_BLINK_MAX_S),
                "blink")
        if prev_end is not None \
                and start - prev_end < LIP_SYNC_BLINK_GAP_S:
            add("lip-sync-blink-flutter", "warning",
                "two blinks land %.2f s apart — under the "
                "%.2f s gap" % (start - prev_end,
                                LIP_SYNC_BLINK_GAP_S),
                "space blinks at least %.2f s apart"
                % LIP_SYNC_BLINK_GAP_S, "blink")
        prev_end = end if prev_end is None else max(prev_end, end)
    return findings, len(vowels) > 0, len(mouth) > 0


def _lip_sync_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives the vowels or the mouth themselves
    — ``lip_sync_ready`` still needs at least one of each."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("lip-sync-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("lip-sync-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _lip_sync_evaluate(d):
    """Final findings, waived codes and the vowels/mouth flags
    for a lip-sync dict (shared by the plan and the check, so
    the check re-derives them instead of trusting the plan's
    own list)."""
    raw, vowels_present, mouth_present = \
        _lip_sync_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _lip_sync_apply_accepted(raw, accepted)
    return final, waived, vowels_present, mouth_present


def _lip_sync_findings(d):
    """Final findings for a lip-sync dict (plan/check shape)."""
    return _lip_sync_evaluate(d)[0]


def _lip_sync_normalise(d):
    """Normalise a raw lip-sync dict into the plan's stored
    shape; findings are computed from this shape, never from
    the raw dict, so the check can re-derive them. A missing
    film, character or scene stays an empty dict, so the
    missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("lip_sync must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    scene = d.get("scene")
    scene = scene if isinstance(scene, dict) else {}
    visemes = character.get("visemes")
    visemes = list(visemes) if isinstance(visemes, list) else []
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    words = []
    for w in d.get("words", []) or []:
        w = w if isinstance(w, dict) else {}
        words.append({"word": w.get("word"),
                      "start": _seek_t_num(w.get("start")),
                      "end": _seek_t_num(w.get("end"))})
    vowels = []
    for v in d.get("vowels", []) or []:
        v = v if isinstance(v, dict) else {}
        vowels.append({"start": _seek_t_num(v.get("start")),
                       "end": _seek_t_num(v.get("end")),
                       "vowel": v.get("vowel")})
    mouth = []
    for m in d.get("mouth", []) or []:
        m = m if isinstance(m, dict) else {}
        mouth.append({"start": _seek_t_num(m.get("start")),
                      "end": _seek_t_num(m.get("end")),
                      "viseme": m.get("viseme")})
    silence = []
    for s in d.get("silence", []) or []:
        s = s if isinstance(s, dict) else {}
        silence.append({"start": _seek_t_num(s.get("start")),
                        "end": _seek_t_num(s.get("end"))})
    blinks = []
    for b in d.get("blinks", []) or []:
        b = b if isinstance(b, dict) else {}
        blinks.append({"start": _seek_t_num(b.get("start")),
                       "end": _seek_t_num(b.get("end"))})
    return {
        "film": {"name": film.get("name")},
        "character": {"name": character.get("name"),
                      "visemes": visemes},
        "scene": ({
            "fps": _seek_t_num(scene.get("fps")),
            "duration": _seek_t_num(scene.get("duration")),
            "frame_count": _seek_t_int(
                scene.get("frame_count")),
        } if scene else {}),
        "words": words,
        "vowels": vowels,
        "mouth": mouth,
        "silence": silence,
        "blinks": blinks,
        "accepted": accepted}


def lip_sync_plan(d):
    """Plan the lip-sync gate for a code-drawn scene
    (Keshin2D model: the mouth shape is chosen by vowel —
    a/i/u/e/o — with per-vowel tuning, and eyes blink as a
    short morph; model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "character": {"name",
    "visemes"} (the character's declared mouth shapes, from
    closed, open, wide, round, teeth), "scene": {"fps",
    "duration", "frame_count"}, "words": [{"word", "start",
    "end"}] (the spoken words; letters share each word's span
    evenly, the characters_v23 viseme_track convention),
    "vowels": [{"start", "end", "vowel"}] (vowel is a, e, i,
    o or u — an Arabic long vowel or haraka maps to a/i/u),
    "mouth": [{"start", "end", "viseme"}], "silence":
    [{"start", "end"}], "blinks": [{"start", "end"}],
    "accepted": [{"code", "reason"}]}. Every mouth segment
    must use a declared viseme and the track must cover the
    whole scene with no gaps or overlaps; the mouth shape over
    each vowel's midpoint must match that vowel (a -> open,
    e/i -> wide, o/u -> round); every mouth-shape change must
    land on a phoneme boundary (a letter of a spoken word, a
    vowel edge or a silence edge, within 0.05 s); the mouth
    must be closed during silence and no vowel may overlap
    silence; a single mouth shape held longer than 0.8 s is a
    frozen mouth (past 0.6 s warns); a blink must last 0.08 s
    to 0.5 s and sit at least 0.3 s from the next blink.
    Errors block accepting the film. A finding is waived only
    when an acceptance names its exact code with a reason;
    ``lip_sync_ready`` is true only when there are no errors
    AND at least one vowel and at least one mouth segment are
    declared — auto checks alone never accept a film with no
    speech or no mouth.

    This gate checks the declared contract evidence; it does
    not measure audio itself. The mouth track and vowel times
    in the demo are generated from the spoken words by a
    probe, not hand-declared: letters share each word's span
    evenly and map to visemes by the written-letter rules, so
    a wrong probe rule is caught by the gate's own vowel ->
    viseme table, not hidden by it.
    """
    normalised = _lip_sync_normalise(d)
    findings, waived, vowels_present, mouth_present = \
        _lip_sync_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "lip_sync", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "lip_sync_ready": errors == 0 and vowels_present
        and mouth_present,
        "vowels_present": vowels_present,
        "mouth_present": mouth_present})
    return normalised


def lip_sync_check(plan):
    """Validate a :func:`lip_sync_plan` dict; findings are
    re-derived from the stored lip-sync dict, never trusted
    from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "lip_sync":
        raise ValueError("not a lip_sync_plan dict")
    findings, waived, vowels_present, mouth_present = \
        _lip_sync_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "lip_sync_ready": errors == 0 and vowels_present
            and mouth_present,
            "vowels_present": vowels_present,
            "mouth_present": mouth_present,
            "coverage": lip_sync_coverage()}


def lip_sync_report(plan):
    """Gate result + per-code counts for one lip-sync plan."""
    result = lip_sync_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = lip_sync_text(plan)
    return result


def lip_sync_text(plan):
    """One-line summary + one line per finding."""
    result = lip_sync_check(plan)
    lines = ["lip_sync: %d error(s), %d warning(s), "
             "lip_sync_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["lip_sync_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def lip_sync_coverage():
    """The six lip-sync guarantees, all enforced by this
    gate, plus the honest pipeline coverage behind them: the
    gate checks that every mouth segment uses a declared
    viseme and the track covers the whole scene, that the
    mouth shape over each spoken vowel matches that vowel
    (a -> open, e/i -> wide, o/u -> round), that every
    mouth-shape change lands on a phoneme boundary, that the
    mouth is closed during silence, that no single mouth
    shape is held past the frozen-mouth limit, and that every
    blink is a short morph spaced from the next blink. It
    does not measure audio itself (the vowel times are
    declared, not recognised from a waveform — recognising
    vowels from audio is the aligner / wave_align job) and
    it does not draw anything (the mouth shapes and blinks
    are the characters_v23 / film_motion job)."""
    return {"total": len(LIP_SYNC_GUARANTEES),
            "enforced": len(LIP_SYNC_GUARANTEES),
            "guarantees": [g[0] for g in LIP_SYNC_GUARANTEES],
            "pipeline": [
                {"stage": "visemes", "status": "covered",
                 "note": "every mouth segment uses a declared "
                 "viseme and the track covers the whole scene "
                 "with no gaps or overlaps"},
                {"stage": "vowel_match", "status": "covered",
                 "note": "the mouth shape over each spoken "
                 "vowel matches that vowel (a open, e/i wide, "
                 "o/u round)"},
                {"stage": "boundaries", "status": "covered",
                 "note": "every mouth-shape change lands on a "
                 "phoneme boundary"},
                {"stage": "silence", "status": "covered",
                 "note": "the mouth is closed during silence"},
                {"stage": "hold", "status": "covered",
                 "note": "no single mouth shape is held past "
                 "the frozen-mouth limit"},
                {"stage": "blink", "status": "covered",
                 "note": "every blink is a short closed-eye "
                 "morph, spaced from the next blink"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared vowel and "
                 "mouth times; recognising vowels from audio "
                 "is the aligner / wave_align job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the lip-sync "
                 "contract only; drawing the mouth shapes and "
                 "blinks is the characters_v23 / film_motion "
                 "job"}]}


# --- expression-sheet gate (PachiPakuGen model, 2026-12-09) ----------------
# PachiPakuGen turns one standing-character illustration into
# SpriTalk animation materials from seven expression sheets
# prepared first: eyes-closed, mouth-closed, and one mouth per
# vowel — a/i/u/e/o. The seven sheets are the minimal
# lip-sync/blink input set: the blink reads the eyes-closed
# sheet, the mouth reads the five vowel sheets, and the
# mouth-closed sheet is the rest pose. Model + contract only,
# no code copied.
EXPRESSION_SHEET_GUARANTEES = (
    ("complete", "all seven sheets are present — eyes-closed, "
     "mouth-closed, and one mouth per vowel a/i/u/e/o — with "
     "no unknown or duplicated sheet"),
    ("aligned", "the eye and mouth anchors sit at the same "
     "place on every sheet, so the character never drifts "
     "when the expression changes"),
    ("distinct", "every vowel mouth differs from the closed "
     "mouth and from every other vowel mouth"),
    ("vowel_shape", "each vowel sheet's mouth shape matches "
     "its vowel — a widest open, e mid-open and wide, i wide, "
     "o round and open, u small and round — and the closed "
     "mouth is shut"),
    ("blink", "the eyes-closed sheet's eyes are shut and "
     "every other sheet's eyes are open"),
    ("coverage", "every vowel the track needs has a sheet, "
     "and every sheet is used by the track"),
)

# The seven canonical sheets, in PachiPakuGen order.
EXPRESSION_SHEET_NAMES = ("eyes_closed", "mouth_closed",
                          "mouth_a", "mouth_i", "mouth_u",
                          "mouth_e", "mouth_o")
# Vowel -> mouth box (open_min, open_max, width_min, width_max),
# all in 0..1 of the mouth's own size: a opens widest, e is
# mid-open and wide, i is wide and shallow, o is round and
# open, u is small and round. The box centres sit at least
# 0.15 apart in (open, width) from every other vowel and from
# the closed mouth, so two vowels never share a shape.
EXPRESSION_SHEET_VOWEL_BOXES = {
    "a": (0.70, 1.00, 0.50, 0.90),
    "e": (0.40, 0.70, 0.60, 1.00),
    "i": (0.20, 0.50, 0.70, 1.00),
    "o": (0.40, 0.80, 0.30, 0.60),
    "u": (0.05, 0.35, 0.30, 0.60),
}
EXPRESSION_SHEET_ALIGN_TOL = 0.02
EXPRESSION_SHEET_ALIGN_WARN = 0.01
EXPRESSION_SHEET_DISTINCT_TOL = 0.15
EXPRESSION_SHEET_EDGE_WARN = 0.05
EXPRESSION_SHEET_EYE_CLOSED_MAX = 0.10
EXPRESSION_SHEET_EYE_OPEN_MIN = 0.70
EXPRESSION_SHEET_MOUTH_CLOSED_MAX = 0.10


def _expression_sheet_vowel(name):
    """The vowel a mouth sheet draws, or None (eyes_closed and
    mouth_closed draw no vowel)."""
    if not isinstance(name, str):
        return None
    if name.startswith("mouth_"):
        v = name[len("mouth_"):]
        if v in EXPRESSION_SHEET_VOWEL_BOXES:
            return v
    return None


def _expression_sheet_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the set is complete (all seven sheets, each once) and
    whether the track uses at least one sheet (acceptance
    waives by exact code, so the raw list decides which codes
    are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("expression-sheet-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "complete")
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    if not str(character.get("name", "") or "").strip():
        add("expression-sheet-no-character", "error",
            "no character name is declared",
            "name the character whose sheets these are",
            "complete")
    raw_sheets = d.get("sheets")
    raw_sheets = raw_sheets if isinstance(raw_sheets, list) else []
    sheets = []
    for s in raw_sheets:
        s = s if isinstance(s, dict) else {}
        sheets.append({
            "name": s.get("name"),
            "eye_open": _seek_t_num(s.get("eye_open")),
            "mouth_open": _seek_t_num(s.get("mouth_open")),
            "mouth_width": _seek_t_num(s.get("mouth_width")),
            "eye_x": _seek_t_num(s.get("eye_x")),
            "eye_y": _seek_t_num(s.get("eye_y")),
            "mouth_x": _seek_t_num(s.get("mouth_x")),
            "mouth_y": _seek_t_num(s.get("mouth_y")),
        })
    by_name = {}
    for s in sheets:
        by_name.setdefault(s["name"], []).append(s)
    missing = [n for n in EXPRESSION_SHEET_NAMES
               if n not in by_name]
    for n in missing:
        add("expression-sheet-missing", "error",
            "the %s sheet is missing" % n,
            "draw all seven sheets: eyes-closed, "
            "mouth-closed and one mouth per vowel",
            "complete")
    for s in sheets:
        if s["name"] not in EXPRESSION_SHEET_NAMES:
            add("expression-sheet-unknown", "error",
                "sheet %r is not one of the seven expression "
                "sheets" % (s["name"],),
                "name sheets eyes_closed, mouth_closed, "
                "mouth_a, mouth_i, mouth_u, mouth_e, "
                "mouth_o", "complete")
    duplicates = [n for n, g in by_name.items() if len(g) > 1]
    for n in duplicates:
        add("expression-sheet-duplicate", "error",
            "the %s sheet is declared %d times"
            % (n, len(by_name[n])),
            "declare each sheet once", "complete")
    complete = not missing and not duplicates

    def bad_number(sheet, field, guarantee):
        v = sheet[field]
        if v is None or not 0.0 <= v <= 1.0:
            add("expression-sheet-bad-number", "error",
                "the %s sheet has no usable %s (%r)"
                % (sheet["name"], field, v),
                "measure every sheet value in 0..1",
                guarantee)
            return True
        return False

    def usable(sheet, *fields):
        return all(sheet[f] is not None
                   and 0.0 <= sheet[f] <= 1.0 for f in fields)

    first = {}
    for n in EXPRESSION_SHEET_NAMES:
        if n in by_name:
            first[n] = by_name[n][0]
    for s in sheets:
        bad_number(s, "eye_open", "blink")
        bad_number(s, "mouth_open", "vowel_shape")
        bad_number(s, "mouth_width", "vowel_shape")
        bad_number(s, "eye_x", "aligned")
        bad_number(s, "eye_y", "aligned")
        bad_number(s, "mouth_x", "aligned")
        bad_number(s, "mouth_y", "aligned")
    reference = first.get("eyes_closed") \
        or next(iter(first.values()), None)
    if reference is not None \
            and usable(reference, "eye_x", "eye_y",
                       "mouth_x", "mouth_y"):
        for n, s in first.items():
            if s is reference:
                continue
            if not usable(s, "eye_x", "eye_y",
                          "mouth_x", "mouth_y"):
                continue
            drift = max(abs(s[f] - reference[f])
                        for f in ("eye_x", "eye_y",
                                  "mouth_x", "mouth_y"))
            if drift > EXPRESSION_SHEET_ALIGN_TOL:
                add("expression-sheet-anchor-drift", "error",
                    "the %s sheet's anchors drift %.3f from "
                    "the eyes-closed sheet — past the %.2f "
                    "limit" % (n, drift,
                               EXPRESSION_SHEET_ALIGN_TOL),
                    "draw every sheet on the same anchors",
                    "aligned")
            elif drift > EXPRESSION_SHEET_ALIGN_WARN:
                add("expression-sheet-anchor-near", "warning",
                    "the %s sheet's anchors drift %.3f — "
                    "close to the %.2f limit"
                    % (n, drift, EXPRESSION_SHEET_ALIGN_TOL),
                    "keep every sheet on the same anchors",
                    "aligned")
    mouths = []
    for n, s in first.items():
        if n.startswith("mouth_") and usable(
                s, "mouth_open", "mouth_width"):
            mouths.append((n, s["mouth_open"],
                           s["mouth_width"]))
    for i, (n1, o1, w1) in enumerate(mouths):
        for n2, o2, w2 in mouths[i + 1:]:
            dist = ((o1 - o2) ** 2 + (w1 - w2) ** 2) ** 0.5
            if dist < EXPRESSION_SHEET_DISTINCT_TOL:
                add("expression-sheet-not-distinct", "error",
                    "the %s and %s mouths sit %.2f apart in "
                    "(open, width) — under the %.2f minimum"
                    % (n1, n2, dist,
                       EXPRESSION_SHEET_DISTINCT_TOL),
                    "draw each vowel mouth visibly different "
                    "from the closed mouth and from every "
                    "other vowel", "distinct")
    for n, s in first.items():
        v = _expression_sheet_vowel(n)
        if v is None or not usable(s, "mouth_open",
                                   "mouth_width"):
            continue
        lo_o, hi_o, lo_w, hi_w = \
            EXPRESSION_SHEET_VOWEL_BOXES[v]
        o, w = s["mouth_open"], s["mouth_width"]
        if not (lo_o <= o <= hi_o and lo_w <= w <= hi_w):
            add("expression-sheet-vowel-shape", "error",
                "the %s mouth is (open %.2f, width %.2f), "
                "outside the %s box (open %.2f-%.2f, width "
                "%.2f-%.2f)"
                % (n, o, w, v, lo_o, hi_o, lo_w, hi_w),
                "draw the %s mouth inside its vowel box"
                % v, "vowel_shape")
        elif min(o - lo_o, hi_o - o, w - lo_w, hi_w - w) \
                < EXPRESSION_SHEET_EDGE_WARN - 1e-9:
            add("expression-sheet-vowel-edge", "warning",
                "the %s mouth sits within %.2f of its vowel "
                "box edge" % (n, EXPRESSION_SHEET_EDGE_WARN),
                "keep vowel mouths clear of their box edges",
                "vowel_shape")
    closed = first.get("mouth_closed")
    if closed is not None and usable(closed, "mouth_open"):
        if closed["mouth_open"] > EXPRESSION_SHEET_MOUTH_CLOSED_MAX:
            add("expression-sheet-mouth-not-closed", "error",
                "the mouth-closed sheet's mouth is open %.2f "
                "— past the %.2f limit"
                % (closed["mouth_open"],
                   EXPRESSION_SHEET_MOUTH_CLOSED_MAX),
                "shut the mouth on the mouth-closed sheet",
                "vowel_shape")
    eyes_closed = first.get("eyes_closed")
    if eyes_closed is not None and usable(eyes_closed,
                                          "eye_open"):
        if eyes_closed["eye_open"] \
                > EXPRESSION_SHEET_EYE_CLOSED_MAX:
            add("expression-sheet-eyes-not-closed", "error",
                "the eyes-closed sheet's eyes are open %.2f "
                "— past the %.2f limit"
                % (eyes_closed["eye_open"],
                   EXPRESSION_SHEET_EYE_CLOSED_MAX),
                "shut the eyes on the eyes-closed sheet",
                "blink")
    for n, s in first.items():
        if n == "eyes_closed" \
                or n not in EXPRESSION_SHEET_NAMES:
            continue
        if not usable(s, "eye_open"):
            continue
        if s["eye_open"] < EXPRESSION_SHEET_EYE_OPEN_MIN:
            add("expression-sheet-eyes-not-open", "error",
                "the %s sheet's eyes are open %.2f — under "
                "the %.2f minimum"
                % (n, s["eye_open"],
                   EXPRESSION_SHEET_EYE_OPEN_MIN),
                "keep the eyes open on every sheet but "
                "eyes-closed", "blink")
    vowels = []
    for v in d.get("vowels", []) or []:
        v = v if isinstance(v, dict) else {}
        vowels.append({"vowel": v.get("vowel"),
                       "key": _lip_sync_vowel_key(
                           v.get("vowel"))})
    for v in vowels:
        if v["key"] is None:
            add("expression-sheet-unknown-vowel", "error",
                "the track needs vowel %r, which is not a "
                "vowel (a, e, i, o, u)"
                % (v["vowel"],),
                "declare only the five vowels", "coverage")
        elif "mouth_%s" % v["key"] not in first:
            add("expression-sheet-vowel-uncovered", "error",
                "the track needs the %s vowel but the "
                "mouth_%s sheet is missing"
                % (v["key"], v["key"]),
                "draw the mouth_%s sheet" % v["key"],
                "coverage")
    used = d.get("used")
    used = used if isinstance(used, list) else []
    used = [u for u in used if isinstance(u, str)]
    for u in used:
        if u not in EXPRESSION_SHEET_NAMES:
            add("expression-sheet-used-unknown", "error",
                "the track uses sheet %r, which is not one "
                "of the seven expression sheets" % (u,),
                "use only the seven expression sheets",
                "coverage")
    used_present = any(u in EXPRESSION_SHEET_NAMES
                       for u in used)
    for n in EXPRESSION_SHEET_NAMES:
        if n in first and n not in used:
            add("expression-sheet-unused", "warning",
                "the %s sheet is never used by the track"
                % n,
                "use every sheet, or drop it from the set",
                "coverage")
    return findings, complete, used_present


def _expression_sheet_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness or use —
    ``expression_sheet_ready`` still needs all seven sheets
    and at least one used sheet."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("expression-sheet-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("expression-sheet-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _expression_sheet_evaluate(d):
    """Final findings, waived codes and the completeness/use
    flags for an expression-sheet dict (shared by the plan
    and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, complete, used_present = \
        _expression_sheet_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _expression_sheet_apply_accepted(raw, accepted)
    return final, waived, complete, used_present


def _expression_sheet_findings(d):
    """Final findings for an expression-sheet dict (plan/check
    shape)."""
    return _expression_sheet_evaluate(d)[0]


def _expression_sheet_normalise(d):
    """Normalise a raw expression-sheet dict into the plan's
    stored shape; findings are computed from this shape,
    never from the raw dict, so the check can re-derive them.
    A missing film, character or sheet stays an empty dict or
    an empty list, so the missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("expression_sheet must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    sheets = []
    for s in d.get("sheets", []) or []:
        s = s if isinstance(s, dict) else {}
        sheets.append({
            "name": s.get("name"),
            "eye_open": _seek_t_num(s.get("eye_open")),
            "mouth_open": _seek_t_num(s.get("mouth_open")),
            "mouth_width": _seek_t_num(s.get("mouth_width")),
            "eye_x": _seek_t_num(s.get("eye_x")),
            "eye_y": _seek_t_num(s.get("eye_y")),
            "mouth_x": _seek_t_num(s.get("mouth_x")),
            "mouth_y": _seek_t_num(s.get("mouth_y")),
        })
    vowels = []
    for v in d.get("vowels", []) or []:
        v = v if isinstance(v, dict) else {}
        vowels.append({"vowel": v.get("vowel")})
    used = d.get("used")
    used = used if isinstance(used, list) else []
    used = [u for u in used if isinstance(u, str)]
    return {
        "film": {"name": film.get("name")},
        "character": {"name": character.get("name")},
        "sheets": sheets,
        "vowels": vowels,
        "used": used,
        "accepted": accepted}


def expression_sheet_plan(d):
    """Plan the expression-sheet gate for a code-drawn scene
    (PachiPakuGen model: one standing-character illustration
    is turned into SpriTalk animation materials from seven
    expression sheets — eyes-closed, mouth-closed, and one
    mouth per vowel a/i/u/e/o; model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name"}, "character": {"name"},
    "sheets": [{"name", "eye_open", "mouth_open",
    "mouth_width", "eye_x", "eye_y", "mouth_x", "mouth_y"}]
    (every value in 0..1 of the frame; "name" is one of
    eyes_closed, mouth_closed, mouth_a, mouth_i, mouth_u,
    mouth_e, mouth_o), "vowels": [{"vowel"}] (the vowels the
    lip-sync track needs — a, e, i, o or u, an Arabic long
    vowel or haraka maps to a/i/u), "used": [sheet names the
    lip-sync track actually uses], "accepted": [{"code",
    "reason"}]}. All seven sheets must be present, each once,
    with no unknown sheet; the eye and mouth anchors must sit
    at the same place on every sheet (drift past 0.02 is an
    error, past 0.01 warns); every vowel mouth must differ
    from the closed mouth and from every other vowel mouth by
    at least 0.15 in (open, width); each vowel mouth must fall
    inside its vowel's (open, width) box (a widest open, e
    mid-open and wide, i wide, o round and open, u small and
    round — sitting within 0.05 of a box edge warns) and the
    mouth-closed sheet's mouth must be shut (open at most
    0.10); the eyes-closed sheet's eyes must be shut (open at
    most 0.10) and every other sheet's eyes open (at least
    0.70); every vowel the track needs must have a sheet, and
    every sheet must be used by the track (an unused sheet
    warns). Errors block accepting the film. A finding is
    waived only when an acceptance names its exact code with
    a reason; ``expression_sheet_ready`` is true only when
    there are no errors AND all seven sheets are present AND
    the track uses at least one sheet — auto checks alone
    never accept a film with no sheets or no track.

    This gate checks the declared contract evidence; it does
    not measure artwork itself. The sheet measurements in the
    demo are generated from the vowel boxes by a probe, not
    hand-declared: the probe takes each vowel box's centre,
    so a wrong probe centre is caught by the gate's own box
    table, not hidden by it.
    """
    normalised = _expression_sheet_normalise(d)
    findings, waived, complete, used_present = \
        _expression_sheet_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "expression_sheet", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "expression_sheet_ready": errors == 0 and complete
        and used_present,
        "complete": complete,
        "used_present": used_present})
    return normalised


def expression_sheet_check(plan):
    """Validate an :func:`expression_sheet_plan` dict;
    findings are re-derived from the stored expression-sheet
    dict, never trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "expression_sheet":
        raise ValueError("not a expression_sheet_plan dict")
    findings, waived, complete, used_present = \
        _expression_sheet_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "expression_sheet_ready": errors == 0 and complete
            and used_present,
            "complete": complete,
            "used_present": used_present,
            "coverage": expression_sheet_coverage()}


def expression_sheet_report(plan):
    """Gate result + per-code counts for one expression-sheet
    plan."""
    result = expression_sheet_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = expression_sheet_text(plan)
    return result


def expression_sheet_text(plan):
    """One-line summary + one line per finding."""
    result = expression_sheet_check(plan)
    lines = ["expression_sheet: %d error(s), %d warning(s), "
             "expression_sheet_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["expression_sheet_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def expression_sheet_coverage():
    """The six expression-sheet guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them:
    the gate checks that all seven sheets are present, each
    once, that the anchors sit at the same place on every
    sheet, that every vowel mouth differs from the closed
    mouth and from every other vowel mouth, that each vowel
    mouth falls inside its vowel's (open, width) box and the
    closed mouth is shut, that the eyes-closed sheet's eyes
    are shut and every other sheet's eyes are open, and that
    every vowel the track needs has a sheet and every sheet
    is used. It does not measure artwork itself (the sheet
    measurements are declared, not read off the drawings —
    measuring mouth geometry from artwork is the
    film_character / characters_v23 job) and it does not draw
    anything (drawing the seven sheets is the film_character
    / characters_v23 job)."""
    return {"total": len(EXPRESSION_SHEET_GUARANTEES),
            "enforced": len(EXPRESSION_SHEET_GUARANTEES),
            "guarantees": [g[0] for g in EXPRESSION_SHEET_GUARANTEES],
            "pipeline": [
                {"stage": "complete", "status": "covered",
                 "note": "all seven sheets are present, each "
                 "once, with no unknown sheet"},
                {"stage": "aligned", "status": "covered",
                 "note": "the eye and mouth anchors sit at the "
                 "same place on every sheet"},
                {"stage": "distinct", "status": "covered",
                 "note": "every vowel mouth differs from the "
                 "closed mouth and from every other vowel "
                 "mouth"},
                {"stage": "vowel_shape", "status": "covered",
                 "note": "each vowel mouth falls inside its "
                 "vowel's (open, width) box and the closed "
                 "mouth is shut"},
                {"stage": "blink", "status": "covered",
                 "note": "the eyes-closed sheet's eyes are "
                 "shut and every other sheet's eyes are open"},
                {"stage": "coverage", "status": "covered",
                 "note": "every vowel the track needs has a "
                 "sheet and every sheet is used"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared sheet "
                 "measurements; measuring mouth geometry from "
                 "artwork is the film_character / "
                 "characters_v23 job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the expression-sheet "
                 "contract only; drawing the seven sheets is "
                 "the film_character / characters_v23 job"}]}


# --- avatar-package gate (PuruPuruPNGTuber model, 2026-12-10) --------------
# PuruPuruPNGTuber turns a handful of PNGs into a moving avatar:
# six expression PNGs (eyes-open/closed x mouth-closed/half/open),
# front-hair + back-hair PNGs, optional items (body, hairpin,
# ribbon), and a settings file with the face landmarks (face
# centre, eyes, nose, mouth, chin, neck pivot) and hair-strand
# lines — exported as one self-contained .purupuru package that
# carries its images + settings and references no file outside
# itself. Model + contract only, no code copied.
AVATAR_PACKAGE_GUARANTEES = (
    ("manifest", "the package declares a name, a supported "
     "version and the purupuru format"),
    ("expressions", "all six expression PNGs are present — "
     "eyes-open/closed x mouth-closed/half/open — each once, "
     "with no unknown expression"),
    ("canvas", "every PNG in the package shares the declared "
     "canvas size"),
    ("hair", "front-hair and back-hair are present with files "
     "declared"),
    ("settings", "the face landmarks are declared — face "
     "centre, both eyes, nose, mouth, chin and neck pivot — "
     "inside the canvas and in face order"),
    ("coverage", "every declared expression is used by a "
     "scene, every used expression is declared, and the "
     "package references no file outside itself"),
)

# The six canonical expressions, in PuruPuruPNGTuber order:
# eyes-open/closed x mouth-closed/half/open.
AVATAR_PACKAGE_EXPRESSIONS = ("eyes-open-mouth-closed",
                              "eyes-open-mouth-half",
                              "eyes-open-mouth-open",
                              "eyes-closed-mouth-closed",
                              "eyes-closed-mouth-half",
                              "eyes-closed-mouth-open")
AVATAR_PACKAGE_FORMAT = "purupuru"
AVATAR_PACKAGE_VERSIONS = ("1",)
# The landmarks every package settings file must declare.
AVATAR_PACKAGE_LANDMARKS = ("face_centre", "eye_left",
                            "eye_right", "nose", "mouth",
                            "chin", "neck_pivot")


def _avatar_package_point(value):
    """A [x, y] landmark in 0..1, or None."""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    x = _seek_t_num(value[0])
    y = _seek_t_num(value[1])
    if x is None or y is None:
        return None
    return (x, y)


def _avatar_package_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the package is complete (all six expressions, each once)
    and whether the film uses at least one expression
    (acceptance waives by exact code, so the raw list decides
    which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("avatar-package-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "manifest")
    package = d.get("package")
    package = package if isinstance(package, dict) else {}
    if not str(package.get("name", "") or "").strip():
        add("avatar-package-no-name", "error",
            "no package name is declared",
            "name the avatar package", "manifest")
    if package.get("format") != AVATAR_PACKAGE_FORMAT:
        add("avatar-package-bad-format", "error",
            "the package format is %r, not %r"
            % (package.get("format"), AVATAR_PACKAGE_FORMAT),
            "export the package in the purupuru format",
            "manifest")
    if str(package.get("version", "") or "") \
            not in AVATAR_PACKAGE_VERSIONS:
        add("avatar-package-bad-version", "error",
            "the package version is %r, not one of %s"
            % (package.get("version"),
               ", ".join(AVATAR_PACKAGE_VERSIONS)),
            "declare a supported package version", "manifest")
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    if not str(character.get("name", "") or "").strip():
        add("avatar-package-no-character", "error",
            "no character name is declared",
            "name the character this package draws",
            "manifest")
    canvas = d.get("canvas")
    canvas = canvas if isinstance(canvas, dict) else {}
    cw = _seek_t_num(canvas.get("width"))
    ch = _seek_t_num(canvas.get("height"))
    if cw is None or ch is None or cw <= 0 or ch <= 0:
        add("avatar-package-no-canvas", "error",
            "no usable canvas size is declared",
            "declare the canvas width and height in pixels",
            "canvas")
        cw = ch = None
    raw_exprs = d.get("expressions")
    raw_exprs = raw_exprs if isinstance(raw_exprs, list) else []
    exprs = []
    for e in raw_exprs:
        e = e if isinstance(e, dict) else {}
        exprs.append({
            "name": e.get("name"),
            "file": e.get("file"),
            "width": _seek_t_num(e.get("width")),
            "height": _seek_t_num(e.get("height")),
        })
    by_name = {}
    for e in exprs:
        by_name.setdefault(e["name"], []).append(e)
    missing = [n for n in AVATAR_PACKAGE_EXPRESSIONS
               if n not in by_name]
    for n in missing:
        add("avatar-package-missing", "error",
            "the %s expression PNG is missing" % n,
            "draw all six expressions: eyes-open/closed x "
            "mouth-closed/half/open", "expressions")
    for e in exprs:
        if e["name"] not in AVATAR_PACKAGE_EXPRESSIONS:
            add("avatar-package-unknown", "error",
                "expression %r is not one of the six "
                "expression PNGs" % (e["name"],),
                "name expressions eyes-open/closed-mouth-"
                "closed/half/open", "expressions")
    duplicates = [n for n, g in by_name.items() if len(g) > 1]
    for n in duplicates:
        add("avatar-package-duplicate", "error",
            "the %s expression is declared %d times"
            % (n, len(by_name[n])),
            "declare each expression once", "expressions")
    complete = not missing and not duplicates
    for e in exprs:
        if not str(e.get("file", "") or "").strip():
            add("avatar-package-no-file", "error",
                "the %s expression declares no file"
                % (e["name"],),
                "give every expression PNG a file",
                "expressions")
    hair = d.get("hair")
    hair = hair if isinstance(hair, dict) else {}
    hair_pngs = {}
    for side in ("front", "back"):
        h = hair.get(side)
        # A missing side normalises to None (see
        # _avatar_package_normalise), so the check re-derives
        # the missing-hair error from the plan too.
        h = h if isinstance(h, dict) else None
        if h is None:
            hair_pngs[side] = {"present": False,
                               "file": None,
                               "width": None, "height": None}
            add("avatar-package-no-%s-hair" % side, "error",
                "the %s-hair PNG is missing" % side,
                "draw front-hair and back-hair PNGs", "hair")
            continue
        hair_pngs[side] = {
            "present": True,
            "file": h.get("file"),
            "width": _seek_t_num(h.get("width")),
            "height": _seek_t_num(h.get("height")),
        }
        if not str(h.get("file", "") or "").strip():
            add("avatar-package-no-file", "error",
                "the %s-hair PNG declares no file" % side,
                "give every hair PNG a file", "hair")

    def check_size(owner, width, height):
        if width is None or height is None:
            add("avatar-package-no-size", "error",
                "%s declares no usable size" % owner,
                "declare every PNG's width and height",
                "canvas")
        elif cw is not None and (width != cw or height != ch):
            add("avatar-package-canvas-mismatch", "error",
                "%s is %g x %g, not the %g x %g canvas"
                % (owner, width, height, cw, ch),
                "draw every PNG on the same canvas",
                "canvas")

    for e in exprs:
        check_size("the %s expression" % e["name"],
                   e["width"], e["height"])
    for side in ("front", "back"):
        if hair_pngs[side]["present"]:
            check_size("the %s-hair PNG" % side,
                       hair_pngs[side]["width"],
                       hair_pngs[side]["height"])
    settings = d.get("settings")
    settings = settings if isinstance(settings, dict) else {}
    points = {}
    for name in AVATAR_PACKAGE_LANDMARKS:
        points[name] = _avatar_package_point(
            settings.get(name))
        if points[name] is None:
            add("avatar-package-no-landmark", "error",
                "the %s landmark is not declared" % name,
                "declare every face landmark in the "
                "settings", "settings")
    for name, pt in points.items():
        if pt is None:
            continue
        if not (0.0 <= pt[0] <= 1.0 and 0.0 <= pt[1] <= 1.0):
            add("avatar-package-landmark-range", "error",
                "the %s landmark sits at (%.2f, %.2f) — "
                "outside the 0..1 canvas"
                % (name, pt[0], pt[1]),
                "keep every landmark inside the canvas",
                "settings")

    def usable(*names):
        return all(points[n] is not None for n in names)

    if usable("eye_left", "eye_right") \
            and points["eye_left"][0] >= points["eye_right"][0]:
        add("avatar-package-eye-order", "error",
            "the left eye (x %.2f) sits at or past the right "
            "eye (x %.2f)"
            % (points["eye_left"][0], points["eye_right"][0]),
            "put the left eye left of the right eye",
            "settings")
    if usable("nose", "mouth", "chin") and not (
            points["nose"][1] < points["mouth"][1]
            < points["chin"][1]):
        add("avatar-package-mouth-order", "error",
            "the mouth (y %.2f) does not sit between the nose "
            "(y %.2f) and the chin (y %.2f)"
            % (points["mouth"][1], points["nose"][1],
               points["chin"][1]),
            "order the face nose, mouth, chin top to bottom",
            "settings")
    if usable("chin", "neck_pivot") and not (
            points["neck_pivot"][1] > points["chin"][1]):
        add("avatar-package-neck-order", "error",
            "the neck pivot (y %.2f) does not sit below the "
            "chin (y %.2f)"
            % (points["neck_pivot"][1], points["chin"][1]),
            "put the neck pivot below the chin", "settings")
    items = d.get("items")
    items = items if isinstance(items, list) else []
    for it in items:
        it = it if isinstance(it, dict) else {}
        if not str(it.get("file", "") or "").strip():
            add("avatar-package-item-no-file", "warning",
                "the %s item declares no file — it is skipped"
                % (it.get("name") or "unnamed item",),
                "give every item a file, or drop it",
                "coverage")
    used = d.get("used")
    used = used if isinstance(used, list) else []
    used = [u for u in used if isinstance(u, str)]
    for u in used:
        if u not in AVATAR_PACKAGE_EXPRESSIONS:
            add("avatar-package-used-unknown", "error",
                "the film uses expression %r, which is not "
                "one of the six expression PNGs" % (u,),
                "use only the six expression PNGs",
                "coverage")
    used_present = any(u in AVATAR_PACKAGE_EXPRESSIONS
                       for u in used)
    first = {}
    for n in AVATAR_PACKAGE_EXPRESSIONS:
        if n in by_name:
            first[n] = by_name[n][0]
    for n in AVATAR_PACKAGE_EXPRESSIONS:
        if n in first and n not in used:
            add("avatar-package-unused", "warning",
                "the %s expression is never used by the film"
                % n,
                "use every expression, or drop it from the "
                "package", "coverage")
    external = d.get("external")
    external = external if isinstance(external, list) else []
    external = [e for e in external if isinstance(e, str)]
    for e in external:
        add("avatar-package-external", "error",
            "the package references %r outside itself"
            % (e,),
            "keep every file the package needs inside the "
            "package", "coverage")
    return findings, complete, used_present


def _avatar_package_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness or use —
    ``avatar_package_ready`` still needs all six expressions
    and at least one used expression."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("avatar-package-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("avatar-package-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "package" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _avatar_package_evaluate(d):
    """Final findings, waived codes and the completeness/use
    flags for an avatar-package dict (shared by the plan
    and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, complete, used_present = \
        _avatar_package_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _avatar_package_apply_accepted(raw, accepted)
    return final, waived, complete, used_present


def _avatar_package_findings(d):
    """Final findings for an avatar-package dict (plan/check
    shape)."""
    return _avatar_package_evaluate(d)[0]


def _avatar_package_normalise(d):
    """Normalise a raw avatar-package dict into the plan's
    stored shape; findings are computed from this shape,
    never from the raw dict, so the check can re-derive them.
    A missing film, package, character or canvas stays an
    empty dict, so the missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("avatar_package must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    package = d.get("package")
    package = package if isinstance(package, dict) else {}
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    canvas = d.get("canvas")
    canvas = canvas if isinstance(canvas, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    exprs = []
    for e in d.get("expressions", []) or []:
        e = e if isinstance(e, dict) else {}
        exprs.append({
            "name": e.get("name"),
            "file": e.get("file"),
            "width": _seek_t_num(e.get("width")),
            "height": _seek_t_num(e.get("height")),
        })
    hair = d.get("hair")
    hair = hair if isinstance(hair, dict) else {}
    hair_out = {}
    for side in ("front", "back"):
        h = hair.get(side)
        h = h if isinstance(h, dict) else {}
        # An empty side stays None, so the check re-derives
        # the missing-hair error from the plan.
        if not h:
            hair_out[side] = None
            continue
        hair_out[side] = {
            "file": h.get("file"),
            "width": _seek_t_num(h.get("width")),
            "height": _seek_t_num(h.get("height")),
        }
    items = []
    for it in d.get("items", []) or []:
        it = it if isinstance(it, dict) else {}
        items.append({"name": it.get("name"),
                      "file": it.get("file")})
    settings = d.get("settings")
    settings = settings if isinstance(settings, dict) else {}
    settings_out = {}
    for name in AVATAR_PACKAGE_LANDMARKS:
        pt = _avatar_package_point(settings.get(name))
        settings_out[name] = list(pt) if pt is not None else None
    settings_out["hair_strands"] = _seek_t_int(
        settings.get("hair_strands"))
    used = d.get("used")
    used = used if isinstance(used, list) else []
    used = [u for u in used if isinstance(u, str)]
    external = d.get("external")
    external = external if isinstance(external, list) else []
    external = [e for e in external if isinstance(e, str)]
    return {
        "film": {"name": film.get("name")},
        "package": {"name": package.get("name"),
                    "version": package.get("version"),
                    "format": package.get("format")},
        "character": {"name": character.get("name")},
        "canvas": {"width": _seek_t_num(canvas.get("width")),
                   "height": _seek_t_num(canvas.get("height"))},
        "expressions": exprs,
        "hair": hair_out,
        "items": items,
        "settings": settings_out,
        "used": used,
        "external": external,
        "accepted": accepted}


def avatar_package_plan(d):
    """Plan the avatar-package gate for a code-drawn scene
    (PuruPuruPNGTuber model: a moving avatar is a
    self-contained package — six expression PNGs, front-hair
    + back-hair PNGs, optional items, and a settings file
    with the face landmarks — exported as one .purupuru
    package that references no file outside itself; model +
    contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "package": {"name",
    "version", "format"} (format is "purupuru", version is
    "1"), "character": {"name"}, "canvas": {"width",
    "height"} (pixels), "expressions": [{"name", "file",
    "width", "height"}] (name is one of
    eyes-open/closed-mouth-closed/half/open), "hair":
    {"front": {"file", "width", "height"}, "back": {...}},
    "items": [{"name", "file"}] (optional), "settings":
    {"face_centre", "eye_left", "eye_right", "nose",
    "mouth", "chin", "neck_pivot"} (each an [x, y] pair in
    0..1 of the canvas) + "hair_strands", "used": [expression
    names the film's scenes actually use], "external": [file
    paths referenced from outside the package],
    "accepted": [{"code", "reason"}]}. All six expressions
    must be present, each once, with no unknown expression;
    every PNG (expressions + hair) must share the declared
    canvas size; front-hair and back-hair must be present
    with files declared; every face landmark must be declared
    inside the 0..1 canvas, with the left eye left of the
    right eye, the mouth between the nose and the chin, and
    the neck pivot below the chin; an item with no file warns
    (it is skipped); every declared expression must be used
    by a scene (an unused expression warns), every used
    expression must be declared, and the package must
    reference no file outside itself. Errors block accepting
    the film. A finding is waived only when an acceptance
    names its exact code with a reason;
    ``avatar_package_ready`` is true only when there are no
    errors AND all six expressions are present AND the film
    uses at least one expression — auto checks alone never
    accept a film with no package or no scene using it.

    This gate checks the declared contract evidence; it does
    not measure artwork itself. The package measurements in
    the demo are generated from the canvas by a probe, not
    hand-declared: the probe takes the declared canvas size,
    so a wrong probe size is caught by the gate's own canvas
    table, not hidden by it.
    """
    normalised = _avatar_package_normalise(d)
    findings, waived, complete, used_present = \
        _avatar_package_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "avatar_package", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "avatar_package_ready": errors == 0 and complete
        and used_present,
        "complete": complete,
        "used_present": used_present})
    return normalised


def avatar_package_check(plan):
    """Validate an :func:`avatar_package_plan` dict;
    findings are re-derived from the stored avatar-package
    dict, never trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "avatar_package":
        raise ValueError("not a avatar_package_plan dict")
    findings, waived, complete, used_present = \
        _avatar_package_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "avatar_package_ready": errors == 0 and complete
            and used_present,
            "complete": complete,
            "used_present": used_present,
            "coverage": avatar_package_coverage()}


def avatar_package_report(plan):
    """Gate result + per-code counts for one avatar-package
    plan."""
    result = avatar_package_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = avatar_package_text(plan)
    return result


def avatar_package_text(plan):
    """One-line summary + one line per finding."""
    result = avatar_package_check(plan)
    lines = ["avatar_package: %d error(s), %d warning(s), "
             "avatar_package_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["avatar_package_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def avatar_package_coverage():
    """The six avatar-package guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them:
    the gate checks that the package declares a name, a
    supported version and the purupuru format, that all six
    expression PNGs are present, each once, that every PNG
    shares the declared canvas size, that front-hair and
    back-hair are present with files, that every face
    landmark is declared inside the canvas and in face order,
    and that every declared expression is used, every used
    expression is declared, and the package references no file
    outside itself. It does not measure artwork itself (the
    package measurements are declared, not read off the PNG
    files — reading PNG dimensions and pixels is the
    film_character / delivery job) and it does not draw
    anything (drawing the avatar from the package is the
    film_character / characters_v23 job)."""
    return {"total": len(AVATAR_PACKAGE_GUARANTEES),
            "enforced": len(AVATAR_PACKAGE_GUARANTEES),
            "guarantees": [g[0] for g in AVATAR_PACKAGE_GUARANTEES],
            "pipeline": [
                {"stage": "manifest", "status": "covered",
                 "note": "the package declares a name, a "
                 "supported version and the purupuru format"},
                {"stage": "expressions", "status": "covered",
                 "note": "all six expression PNGs are present, "
                 "each once, with no unknown expression"},
                {"stage": "canvas", "status": "covered",
                 "note": "every PNG shares the declared "
                 "canvas size"},
                {"stage": "hair", "status": "covered",
                 "note": "front-hair and back-hair are present "
                 "with files declared"},
                {"stage": "settings", "status": "covered",
                 "note": "every face landmark is declared "
                 "inside the canvas and in face order"},
                {"stage": "coverage", "status": "covered",
                 "note": "every declared expression is used, "
                 "every used expression is declared, and the "
                 "package references no file outside itself"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared package "
                 "measurements; reading PNG dimensions and "
                 "pixels is the film_character / delivery job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the avatar-package "
                 "contract only; drawing the avatar from the "
                 "package is the film_character / "
                 "characters_v23 job"}]}


# --- viseme-track gate (OpenFaceFX model, 2026-12-10) ----------------------
# OpenFaceFX turns audio + transcript into a 15-viseme (Oculus/Meta)
# animation track: sparse [time, value] keyframes per viseme channel,
# 60 fps, weights in [0, 1], written as track.json — phoneme to
# viseme, Cohen-Massaro dominance blending so mouth shapes flow
# into each other instead of switching, and Ramer-Douglas-Peucker
# thinning into sparse engine-friendly curves. Model + contract
# only, no code copied.
VISEME_TRACK_GUARANTEES = (
    ("vocabulary", "every channel names one of the fifteen "
     "Oculus/Meta visemes, each once"),
    ("range", "every keyframe weight is in 0..1 and every "
     "keyframe time is inside the scene"),
    ("ordered", "the keyframes on every channel run in "
     "strictly increasing time"),
    ("coverage", "the track declares its film, character and "
     "duration, has at least one channel, and every channel "
     "spans the whole scene"),
    ("coarticulation", "mouth shapes flow into each other "
     "instead of switching — no channel jumps faster than "
     "the Cohen-Massaro slope limit"),
    ("sparse", "no keyframe is redundant — RDP thinning "
     "would have removed it"),
)

# The fifteen Oculus/Meta visemes, in OpenFaceFX order.
VISEME_TRACK_VISEMES = ("sil", "PP", "FF", "TH", "DD", "kk", "CH",
                        "SS", "nn", "RR", "aa", "E", "I", "O", "U")
VISEME_TRACK_FPS = 60
# A channel may not change faster than 15/s: 0 -> 1 takes at
# least four frames at 60 fps (Cohen-Massaro dominance
# blending); past 12/s warns.
VISEME_TRACK_MAX_SLOPE = 15.0
VISEME_TRACK_SLOPE_WARN = 12.0
# A middle keyframe within 0.02 of the straight line between
# its neighbours is redundant (RDP thinning would have
# removed it); within 0.05 warns.
VISEME_TRACK_RDP_TOL = 0.02
VISEME_TRACK_RDP_WARN = 0.05
# A channel spans the scene when its first keyframe is within
# 0.05 s of the start and its last within 0.05 s of the end.
VISEME_TRACK_SPAN_TOL_S = 0.05
# A channel whose weight never rises past 0.05 never moves
# the mouth.
VISEME_TRACK_UNUSED_MAX = 0.05


def _viseme_track_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the track is complete (film, character and duration
    declared, at least one channel, every channel with
    keyframes spanning the scene) and whether the track moves
    at least one mouth (acceptance waives by exact code, so
    the raw list decides which codes are real)."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    if not str(film.get("name", "") or "").strip():
        add("viseme-track-no-film", "error",
            "no film name is declared",
            "name the film this check reads", "coverage")
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    if not str(character.get("name", "") or "").strip():
        add("viseme-track-no-character", "error",
            "no character name is declared",
            "name the character whose track this is",
            "coverage")
    duration = _seek_t_num(d.get("duration"))
    if duration is None or duration <= 0:
        add("viseme-track-no-duration", "error",
            "no usable scene duration is declared (%r)"
            % (d.get("duration"),),
            "declare the scene duration in seconds",
            "coverage")
        duration = None
    raw_channels = d.get("channels")
    raw_channels = raw_channels if isinstance(raw_channels,
                                              list) else []
    channels = []
    for c in raw_channels:
        c = c if isinstance(c, dict) else {}
        keys = []
        raw_keys = c.get("keyframes")
        raw_keys = raw_keys if isinstance(raw_keys, list) else []
        for k in raw_keys:
            if isinstance(k, (list, tuple)) and len(k) == 2:
                keys.append([_seek_t_num(k[0]),
                             _seek_t_num(k[1])])
            else:
                keys.append([None, None])
        channels.append({"viseme": c.get("viseme"),
                         "keyframes": keys})
    if not channels:
        add("viseme-track-no-channels", "error",
            "no viseme channel is declared",
            "declare at least one of the fifteen visemes",
            "coverage")
    first = {}
    for c in channels:
        v = c["viseme"]
        if v not in VISEME_TRACK_VISEMES:
            add("viseme-track-unknown-viseme", "error",
                "channel %r is not one of the fifteen visemes"
                % (v,),
                "name channels sil, PP, FF, TH, DD, kk, CH, "
                "SS, nn, RR, aa, E, I, O, U", "vocabulary")
        elif v in first:
            add("viseme-track-duplicate", "error",
                "the %s channel is declared twice" % v,
                "declare each viseme channel once",
                "vocabulary")
        else:
            first[v] = c
    complete = bool(str(film.get("name", "") or "").strip()
                    and str(character.get("name", "") or "")
                    .strip() and duration is not None
                    and channels)
    used_present = False
    for v, c in first.items():
        keys = c["keyframes"]
        if not keys:
            add("viseme-track-no-keyframes", "error",
                "the %s channel has no keyframes" % v,
                "give every channel at least one keyframe",
                "coverage")
            complete = False
            continue
        for t, w in keys:
            if t is None or w is None:
                add("viseme-track-bad-keyframe", "error",
                    "the %s channel has a keyframe that is "
                    "not a [time, weight] pair" % v,
                    "write every keyframe as [time, weight] "
                    "numbers", "range")
            elif not 0.0 <= w <= 1.0:
                add("viseme-track-bad-weight", "error",
                    "the %s channel has weight %.2f — outside "
                    "0..1" % (v, w),
                    "keep every weight in 0..1", "range")
            elif duration is not None \
                    and not 0.0 <= t <= duration:
                add("viseme-track-bad-time", "error",
                    "the %s channel has a keyframe at %.2f s "
                    "— outside the %.2f s scene" % (v, t,
                                                    duration),
                    "keep every keyframe inside the scene",
                    "range")
        # A bad keyframe is an error of its own (waivable);
        # completeness is structural only — film, character
        # and duration declared, every channel with keyframes
        # spanning the scene — so a bad value never touches
        # it, the way the expression-sheet gate's completeness
        # ignores bad numbers. The slope and thinning checks
        # below need numbers, so they run only when the times
        # and weights are usable; the span check still runs
        # when the times are usable.
        times_ok = all(t is not None for t, _ in keys)
        weights_ok = all(w is not None for _, w in keys)
        ordered = times_ok and all(
            keys[i][0] < keys[i + 1][0]
            for i in range(len(keys) - 1))
        if times_ok and not ordered:
            add("viseme-track-unordered", "error",
                "the %s channel's keyframes do not run in "
                "strictly increasing time" % v,
                "sort every channel's keyframes by time",
                "ordered")
        if duration is not None and times_ok:
            if keys[0][0] > VISEME_TRACK_SPAN_TOL_S \
                    or keys[-1][0] < duration \
                    - VISEME_TRACK_SPAN_TOL_S:
                add("viseme-track-not-spanning", "error",
                    "the %s channel runs %.2f-%.2f s but the "
                    "scene is %.2f s — it does not span the "
                    "scene" % (v, keys[0][0], keys[-1][0],
                               duration),
                    "start every channel at the scene start "
                    "and end it at the scene end", "coverage")
                complete = False
        if weights_ok and any(w > VISEME_TRACK_UNUSED_MAX
                              for _, w in keys):
            used_present = True
        if ordered and times_ok and weights_ok:
            for (t0, w0), (t1, w1) in zip(keys, keys[1:]):
                slope = abs(w1 - w0) / (t1 - t0)
                if slope > VISEME_TRACK_MAX_SLOPE:
                    add("viseme-track-hard-cut", "error",
                        "the %s channel jumps %.2f in %.2f s "
                        "(%.1f/s) — past the %.1f/s "
                        "coarticulation limit"
                        % (v, abs(w1 - w0), t1 - t0, slope,
                           VISEME_TRACK_MAX_SLOPE),
                        "let mouth shapes flow into each "
                        "other — ramp over at least four "
                        "frames", "coarticulation")
                elif slope > VISEME_TRACK_SLOPE_WARN:
                    add("viseme-track-steep", "warning",
                        "the %s channel jumps %.2f in %.2f s "
                        "(%.1f/s) — close to the %.1f/s "
                        "coarticulation limit"
                        % (v, abs(w1 - w0), t1 - t0, slope,
                           VISEME_TRACK_MAX_SLOPE),
                        "keep ramps clear of the slope limit",
                        "coarticulation")
            for i in range(1, len(keys) - 1):
                t0, w0 = keys[i - 1]
                t1, w1 = keys[i]
                t2, w2 = keys[i + 1]
                line = w0 + (w2 - w0) * (t1 - t0) / (t2 - t0)
                dev = abs(w1 - line)
                if dev <= VISEME_TRACK_RDP_TOL + 1e-9:
                    add("viseme-track-redundant", "error",
                        "the %s keyframe at %.2f s sits %.3f "
                        "from its neighbours' line — RDP "
                        "thinning would have removed it"
                        % (v, t1, dev),
                        "drop keyframes that add nothing to "
                        "the curve", "sparse")
                elif dev <= VISEME_TRACK_RDP_WARN + 1e-9:
                    add("viseme-track-near-redundant", "warning",
                        "the %s keyframe at %.2f s sits %.3f "
                        "from its neighbours' line — nearly "
                        "redundant" % (v, t1, dev),
                        "keep keyframes clear of their "
                        "neighbours' line", "sparse")
        if weights_ok \
                and max(w for _, w in keys) \
                <= VISEME_TRACK_UNUSED_MAX:
            add("viseme-track-unused", "warning",
                "the %s channel never rises past %.2f — it "
                "never moves the mouth"
                % (v, VISEME_TRACK_UNUSED_MAX),
                "drop channels that never move, or drive "
                "them", "coverage")
    return findings, complete, used_present


def _viseme_track_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness or use —
    ``viseme_track_ready`` still needs a declared film,
    character and duration, at least one channel spanning
    the scene, and at least one keyframe that moves a
    mouth."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("viseme-track-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("viseme-track-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "render" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _viseme_track_evaluate(d):
    """Final findings, waived codes and the completeness/use
    flags for a viseme-track dict (shared by the plan and
    the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, complete, used_present = \
        _viseme_track_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _viseme_track_apply_accepted(raw, accepted)
    return final, waived, complete, used_present


def _viseme_track_findings(d):
    """Final findings for a viseme-track dict (plan/check
    shape)."""
    return _viseme_track_evaluate(d)[0]


def _viseme_track_normalise(d):
    """Normalise a raw viseme-track dict into the plan's
    stored shape; findings are computed from this shape,
    never from the raw dict, so the check can re-derive them.
    A missing film, character, duration or channel stays an
    empty dict, None or an empty list, so the missing-record
    error still fires."""
    if not isinstance(d, dict):
        raise ValueError("viseme_track must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    character = d.get("character")
    character = character if isinstance(character, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    channels = []
    for c in d.get("channels", []) or []:
        c = c if isinstance(c, dict) else {}
        keys = []
        for k in c.get("keyframes", []) or []:
            if isinstance(k, (list, tuple)) and len(k) == 2:
                keys.append([_seek_t_num(k[0]),
                             _seek_t_num(k[1])])
            else:
                keys.append([None, None])
        channels.append({"viseme": c.get("viseme"),
                         "keyframes": keys})
    return {
        "film": {"name": film.get("name")},
        "character": {"name": character.get("name")},
        "duration": _seek_t_num(d.get("duration")),
        "channels": channels,
        "accepted": accepted}


def viseme_track_plan(d):
    """Plan the viseme-track gate for a code-drawn scene
    (OpenFaceFX model: audio + transcript become a 15-viseme
    animation track — sparse [time, value] keyframes per
    viseme channel at 60 fps, weights in [0, 1], written as
    track.json; model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "character": {"name"},
    "duration": seconds, "channels": [{"viseme", "keyframes":
    [[time, weight], ...]}] (one channel per viseme — sil,
    PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O, U),
    "accepted": [{"code", "reason"}]}. Every channel must
    name one of the fifteen visemes, each once; every weight
    must be in 0..1 and every time inside the scene; the
    keyframes on every channel must run in strictly
    increasing time; the track must declare its film,
    character and duration, have at least one channel, and
    every channel must span the whole scene (first keyframe
    within 0.05 s of the start, last within 0.05 s of the
    end); no channel may jump faster than 15/s — mouth
    shapes flow into each other (Cohen-Massaro dominance
    blending), so 0 -> 1 takes at least four frames at
    60 fps (past 12/s warns); and no keyframe may be
    redundant — a middle keyframe within 0.02 of the
    straight line between its neighbours is one RDP thinning
    would have removed (within 0.05 warns). A channel whose
    weight never rises past 0.05 never moves the mouth and
    warns. Errors block accepting the film. A finding is
    waived only when an acceptance names its exact code with
    a reason; ``viseme_track_ready`` is true only when
    there are no errors AND the film, character and duration
    are declared AND at least one channel spans the scene
    AND at least one keyframe moves a mouth — auto checks
    alone never accept a film with no track or a flat track.

    This gate checks the declared contract evidence; it does
    not measure audio itself. The track measurements in the
    demo are generated from the spoken words by a probe, not
    hand-declared: the probe takes each letter's viseme from
    its own table and ramps each cue over four frames, so a
    wrong probe rule is caught by the gate's own viseme
    table, not hidden by it.
    """
    normalised = _viseme_track_normalise(d)
    findings, waived, complete, used_present = \
        _viseme_track_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "viseme_track", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "viseme_track_ready": errors == 0 and complete
        and used_present,
        "complete": complete,
        "used_present": used_present})
    return normalised


def viseme_track_check(plan):
    """Validate a :func:`viseme_track_plan` dict; findings
    are re-derived from the stored viseme-track dict, never
    trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "viseme_track":
        raise ValueError("not a viseme_track_plan dict")
    findings, waived, complete, used_present = \
        _viseme_track_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "viseme_track_ready": errors == 0 and complete
            and used_present,
            "complete": complete,
            "used_present": used_present,
            "coverage": viseme_track_coverage()}


def viseme_track_report(plan):
    """Gate result + per-code counts for one viseme-track
    plan."""
    result = viseme_track_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = viseme_track_text(plan)
    return result


def viseme_track_text(plan):
    """One-line summary + one line per finding."""
    result = viseme_track_check(plan)
    lines = ["viseme_track: %d error(s), %d warning(s), "
             "viseme_track_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["viseme_track_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def viseme_track_coverage():
    """The six viseme-track guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them:
    the gate checks that every channel names one of the
    fifteen Oculus/Meta visemes, each once, that every weight
    is in 0..1 and every time inside the scene, that the
    keyframes on every channel run in strictly increasing
    time, that the track declares its film, character and
    duration, has at least one channel, and every channel
    spans the whole scene, that no channel jumps faster than
    the Cohen-Massaro slope limit, and that no keyframe is
    redundant by RDP thinning. It does not measure audio
    itself (the track measurements are declared, not read off
    the waveform — aligning audio to phonemes is the
    film_audio job) and it does not animate anything
    (turning a track into a moving mouth is the
    film_character / characters_v23 job)."""
    return {"total": len(VISEME_TRACK_GUARANTEES),
            "enforced": len(VISEME_TRACK_GUARANTEES),
            "guarantees": [g[0] for g in VISEME_TRACK_GUARANTEES],
            "pipeline": [
                {"stage": "vocabulary", "status": "covered",
                 "note": "every channel names one of the "
                 "fifteen Oculus/Meta visemes, each once"},
                {"stage": "range", "status": "covered",
                 "note": "every weight is in 0..1 and every "
                 "time inside the scene"},
                {"stage": "ordered", "status": "covered",
                 "note": "the keyframes on every channel run "
                 "in strictly increasing time"},
                {"stage": "coverage", "status": "covered",
                 "note": "the track declares its film, "
                 "character and duration, has at least one "
                 "channel, and every channel spans the whole "
                 "scene"},
                {"stage": "coarticulation", "status": "covered",
                 "note": "no channel jumps faster than the "
                 "Cohen-Massaro slope limit"},
                {"stage": "sparse", "status": "covered",
                 "note": "no keyframe is redundant by RDP "
                 "thinning"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared track "
                 "measurements; aligning audio to phonemes is "
                 "the film_audio job"},
                {"stage": "animate", "status": "new",
                 "note": "the gate checks the viseme-track "
                 "contract only; turning a track into a moving "
                 "mouth is the film_character / characters_v23 "
                 "job"}]}


# --- project-bible gate (universal-ai-film model) -------------------------
# A film project is a nine-stage journey with a Project Bible:
# 1 Discovery -> 2 Screenplay -> 3 Visual Bible -> 4 Storyboard ->
# 5 Sound direction -> 6 Generator setup -> 7 Generate -> 8 Review
# -> 9 Edit and deliver — with SEPARATE approvals for the
# screenplay, the Visual Bible and the storyboard (never approve
# all three at once; a first session ends in a plan, not rendered
# video). The Project Bible tracks approved revisions, character
# and location anchors, shot IDs, continuity decisions, unresolved
# issues and the next safe step; a copyable checkpoint resumes the
# project in another chat or agent. Model + contract only, no code
# copied.
PROJECT_BIBLE_GUARANTEES = (
    ("journey", "the film declares all nine stages, in order, "
     "each once, with a valid status"),
    ("approvals", "the screenplay, Visual Bible and storyboard "
     "are approved separately, never all three at once, and "
     "nothing generates before all three approvals"),
    ("anchors", "every character and location declares a real "
     "anchor"),
    ("shots", "every shot has a unique id naming a declared "
     "character and location"),
    ("continuity", "every continuity decision names a declared "
     "shot, every open issue names a shot, and the Bible "
     "declares the next safe step"),
    ("checkpoint", "a copyable checkpoint resumes the project "
     "in another chat or agent"),
)

# The nine stages of the universal-ai-film journey, in order.
PROJECT_BIBLE_STAGES = ("discovery", "screenplay", "visual_bible",
                        "storyboard", "sound", "setup", "generate",
                        "review", "deliver")
# The three stages with separate approvals.
PROJECT_BIBLE_APPROVAL_STAGES = ("screenplay", "visual_bible",
                                 "storyboard")
PROJECT_BIBLE_STAGE_STATUSES = ("done", "in_progress", "pending")
# An anchor shorter than this is a stub, not a real anchor.
PROJECT_BIBLE_ANCHOR_MIN = 8


def _project_bible_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the Bible is complete (film declared, the nine stages in
    order, at least one anchored character, at least one shot,
    checkpoint text declared) and whether the project is
    resumable (checkpoint text + copyable + a next safe step).
    Acceptance waives by exact code, so the raw list decides
    which codes are real."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("project-bible-no-film", "error",
            "no film name is declared",
            "name the film this Bible belongs to", "journey")
    raw_stages = d.get("stages")
    raw_stages = raw_stages if isinstance(raw_stages, list) \
        else []
    stages = []
    for s in raw_stages:
        s = s if isinstance(s, dict) else {}
        stages.append({"stage": s.get("stage"),
                       "status": s.get("status")})
    seen = {}
    declared = []
    status_of = {}
    for s in stages:
        slug = s["stage"]
        if slug not in PROJECT_BIBLE_STAGES:
            add("project-bible-unknown-stage", "error",
                "stage %r is not one of the nine journey "
                "stages" % (slug,),
                "use discovery, screenplay, visual_bible, "
                "storyboard, sound, setup, generate, review, "
                "deliver", "journey")
        elif slug in seen:
            add("project-bible-duplicate-stage", "error",
                "the %s stage is declared twice" % slug,
                "declare each journey stage once", "journey")
        else:
            seen[slug] = s
            declared.append(slug)
            status_of[slug] = s["status"]
        if s["status"] not in PROJECT_BIBLE_STAGE_STATUSES:
            add("project-bible-bad-status", "error",
                "the %s stage has status %r — not done, "
                "in_progress or pending" % (slug, s["status"]),
                "give every stage a done, in_progress or "
                "pending status", "journey")
    for slug in PROJECT_BIBLE_STAGES:
        if slug not in seen:
            add("project-bible-missing-stage", "error",
                "the %s stage is not declared" % slug,
                "declare all nine journey stages", "journey")
    expected = [s for s in PROJECT_BIBLE_STAGES
                if s in declared]
    if declared != expected:
        add("project-bible-stage-order", "error",
            "the stages do not run in journey order",
            "order the stages discovery, screenplay, "
            "visual_bible, storyboard, sound, setup, "
            "generate, review, deliver", "journey")
    stages_complete = declared == list(PROJECT_BIBLE_STAGES)
    raw_approvals = d.get("approvals")
    raw_approvals = raw_approvals \
        if isinstance(raw_approvals, list) else []
    approvals = []
    for a in raw_approvals:
        a = a if isinstance(a, dict) else {}
        approvals.append({"stage": a.get("stage"),
                          "approved": a.get("approved"),
                          "revision": a.get("revision")})
    approved = {}
    for a in approvals:
        stage = a["stage"]
        if isinstance(stage, (list, tuple)):
            if len(stage) != 1:
                add("project-bible-bulk-approval", "error",
                    "one approval record names %d stages — "
                    "never approve all three at once"
                    % len(stage),
                    "approve the screenplay, Visual Bible and "
                    "storyboard in separate records",
                    "approvals")
                continue
            stage = stage[0]
        if stage not in PROJECT_BIBLE_APPROVAL_STAGES:
            add("project-bible-approval-unknown-stage", "error",
                "approval for stage %r — only screenplay, "
                "visual_bible and storyboard take approvals"
                % (stage,),
                "approve only the screenplay, Visual Bible "
                "and storyboard", "approvals")
            continue
        if not a["approved"]:
            continue
        rev = a["revision"]
        if not (isinstance(rev, int)
                and not isinstance(rev, bool) and rev >= 1):
            add("project-bible-approval-no-revision", "error",
                "the %s approval declares no revision"
                % stage,
                "record the approved revision number",
                "approvals")
        approved[stage] = True
    for slug in PROJECT_BIBLE_APPROVAL_STAGES:
        if status_of.get(slug) == "done" \
                and slug not in approved:
            add("project-bible-no-approval", "error",
                "the %s stage is done with no approval"
                % slug,
                "approve the %s in its own record before "
                "marking it done" % slug, "approvals")
    if status_of.get("generate") == "done" and any(
            slug not in approved
            for slug in PROJECT_BIBLE_APPROVAL_STAGES):
        add("project-bible-generate-before-approval", "error",
            "generate is done while a screenplay, Visual "
            "Bible or storyboard approval is missing — a "
            "first session ends in a plan, not rendered "
            "video",
            "approve the screenplay, Visual Bible and "
            "storyboard before generating", "approvals")
    bible = d.get("bible")
    bible = bible if isinstance(bible, dict) else {}
    raw_characters = bible.get("characters")
    raw_characters = raw_characters \
        if isinstance(raw_characters, list) else []
    characters = []
    for c in raw_characters:
        c = c if isinstance(c, dict) else {}
        characters.append({"name": c.get("name"),
                           "anchor": c.get("anchor")})
    if not characters:
        add("project-bible-no-characters", "error",
            "no character is declared",
            "declare at least one character with an anchor",
            "anchors")
    char_names = set()
    anchored = False
    for c in characters:
        name = c["name"]
        anchor = str(c["anchor"] or "").strip()
        if name:
            char_names.add(name)
        if not name or not anchor:
            add("project-bible-anchor-missing", "error",
                "character %r has no anchor"
                % (name or "?",),
                "give every character an anchor that pins "
                "how they look", "anchors")
        elif len(anchor) < PROJECT_BIBLE_ANCHOR_MIN:
            add("project-bible-anchor-stub", "warning",
                "the %s anchor is %d characters — a stub, "
                "not a real anchor" % (name, len(anchor)),
                "write anchors that pin the look, not a "
                "label", "anchors")
        else:
            anchored = True
    raw_locations = bible.get("locations")
    raw_locations = raw_locations \
        if isinstance(raw_locations, list) else []
    locations = []
    for loc in raw_locations:
        loc = loc if isinstance(loc, dict) else {}
        locations.append({"name": loc.get("name"),
                          "anchor": loc.get("anchor")})
    loc_names = set()
    for loc in locations:
        name = loc["name"]
        anchor = str(loc["anchor"] or "").strip()
        if name:
            loc_names.add(name)
        if not name or not anchor:
            add("project-bible-anchor-missing", "error",
                "location %r has no anchor"
                % (name or "?",),
                "give every location an anchor that pins "
                "how it looks", "anchors")
        elif len(anchor) < PROJECT_BIBLE_ANCHOR_MIN:
            add("project-bible-anchor-stub", "warning",
                "the %s anchor is %d characters — a stub, "
                "not a real anchor" % (name, len(anchor)),
                "write anchors that pin the look, not a "
                "label", "anchors")
    raw_shots = bible.get("shots")
    raw_shots = raw_shots if isinstance(raw_shots, list) \
        else []
    shots = []
    for s in raw_shots:
        s = s if isinstance(s, dict) else {}
        shots.append({"id": s.get("id"),
                      "character": s.get("character"),
                      "location": s.get("location")})
    if not shots:
        add("project-bible-no-shots", "error",
            "no shot is declared",
            "declare at least one shot with an id",
            "shots")
    shot_ids = set()
    shot_ok = False
    for s in shots:
        shot_id = s["id"]
        if not shot_id:
            add("project-bible-shot-no-id", "error",
                "a shot has no id",
                "give every shot an id like S01", "shots")
        elif shot_id in shot_ids:
            add("project-bible-duplicate-shot", "error",
                "shot %s is declared twice" % shot_id,
                "declare each shot id once", "shots")
        else:
            shot_ids.add(shot_id)
            shot_ok = True
        if s["character"] \
                and s["character"] not in char_names:
            add("project-bible-shot-unknown-character", "error",
                "shot %s names character %r — not declared "
                "in the Bible"
                % (shot_id or "?", s["character"]),
                "shoot only characters the Bible anchors",
                "shots")
        if s["location"] \
                and s["location"] not in loc_names:
            add("project-bible-shot-unknown-location", "error",
                "shot %s names location %r — not declared "
                "in the Bible"
                % (shot_id or "?", s["location"]),
                "shoot only locations the Bible anchors",
                "shots")
    raw_continuity = bible.get("continuity")
    raw_continuity = raw_continuity \
        if isinstance(raw_continuity, list) else []
    for entry in raw_continuity:
        entry = entry if isinstance(entry, dict) else {}
        shot = entry.get("shot")
        if shot not in shot_ids:
            add("project-bible-continuity-unknown-shot",
                "error",
                "a continuity decision names shot %r — not "
                "declared" % (shot,),
                "pin every continuity decision to a declared "
                "shot", "continuity")
    raw_issues = bible.get("issues")
    raw_issues = raw_issues \
        if isinstance(raw_issues, list) else []
    for issue in raw_issues:
        issue = issue if isinstance(issue, dict) else {}
        if not issue.get("open"):
            continue
        shot = issue.get("shot")
        if not shot or shot not in shot_ids:
            add("project-bible-issue-no-shot", "warning",
                "an open issue names no declared shot: %s"
                % (str(issue.get("text") or "").strip()
                   or "?",),
                "pin every open issue to the shot it blocks",
                "continuity")
    next_step = str(bible.get("next_step") or "").strip()
    if not next_step:
        add("project-bible-no-next-step", "error",
            "no next safe step is declared",
            "declare the next safe step so the project can "
            "resume", "continuity")
    checkpoint = d.get("checkpoint")
    checkpoint = checkpoint \
        if isinstance(checkpoint, dict) else {}
    cp_text = str(checkpoint.get("text") or "").strip()
    if not cp_text:
        add("project-bible-no-checkpoint", "error",
            "no checkpoint text is declared",
            "write the checkpoint that resumes this project "
            "in another chat or agent", "checkpoint")
    copies = checkpoint.get("copies") is True
    if checkpoint and not copies:
        add("project-bible-checkpoint-not-copyable", "warning",
            "the checkpoint is not marked copyable",
            "mark the checkpoint copyable so it resumes "
            "anywhere", "checkpoint")
    complete = bool(film_ok and stages_complete and anchored
                    and shot_ok and cp_text)
    resumable = bool(cp_text and copies and next_step)
    return findings, complete, resumable


def _project_bible_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness or resumability —
    ``project_bible_ready`` still needs a declared film, the
    nine stages in order, an anchored character, a shot, and
    a copyable checkpoint with a next safe step."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("project-bible-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("project-bible-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "Bible" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _project_bible_evaluate(d):
    """Final findings, waived codes and the completeness /
    resumability flags for a project-bible dict (shared by
    the plan and the check, so the check re-derives them
    instead of trusting the plan's own list)."""
    raw, complete, resumable = _project_bible_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _project_bible_apply_accepted(raw, accepted)
    return final, waived, complete, resumable


def _project_bible_findings(d):
    """Final findings for a project-bible dict (plan/check
    shape)."""
    return _project_bible_evaluate(d)[0]


def _project_bible_normalise(d):
    """Normalise a raw project-bible dict into the plan's
    stored shape; findings are computed from this shape,
    never from the raw dict, so the check can re-derive them.
    A missing film, stage, character, shot or checkpoint
    stays an empty dict, None or an empty list, so the
    missing-record error still fires. A bulk approval keeps
    its list-valued stage, so the bulk check still fires."""
    if not isinstance(d, dict):
        raise ValueError("project_bible must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    stages = []
    for s in d.get("stages", []) or []:
        s = s if isinstance(s, dict) else {}
        stages.append({"stage": s.get("stage"),
                       "status": s.get("status")})
    approvals = []
    for a in d.get("approvals", []) or []:
        a = a if isinstance(a, dict) else {}
        approvals.append({"stage": a.get("stage"),
                          "approved": a.get("approved"),
                          "revision": a.get("revision")})
    bible = d.get("bible")
    bible = bible if isinstance(bible, dict) else {}
    characters = []
    for c in bible.get("characters", []) or []:
        c = c if isinstance(c, dict) else {}
        characters.append({"name": c.get("name"),
                           "anchor": c.get("anchor")})
    locations = []
    for loc in bible.get("locations", []) or []:
        loc = loc if isinstance(loc, dict) else {}
        locations.append({"name": loc.get("name"),
                          "anchor": loc.get("anchor")})
    shots = []
    for s in bible.get("shots", []) or []:
        s = s if isinstance(s, dict) else {}
        shots.append({"id": s.get("id"),
                      "character": s.get("character"),
                      "location": s.get("location")})
    continuity = []
    for entry in bible.get("continuity", []) or []:
        entry = entry if isinstance(entry, dict) else {}
        continuity.append({"shot": entry.get("shot"),
                           "decision": entry.get("decision")})
    issues = []
    for issue in bible.get("issues", []) or []:
        issue = issue if isinstance(issue, dict) else {}
        issues.append({"text": issue.get("text"),
                       "shot": issue.get("shot"),
                       "open": issue.get("open")})
    checkpoint = d.get("checkpoint")
    checkpoint = checkpoint \
        if isinstance(checkpoint, dict) else {}
    return {
        "film": {"name": film.get("name")},
        "stages": stages,
        "approvals": approvals,
        "bible": {
            "characters": characters,
            "locations": locations,
            "shots": shots,
            "continuity": continuity,
            "issues": issues,
            "next_step": bible.get("next_step")},
        "checkpoint": {"text": checkpoint.get("text"),
                       "copies": checkpoint.get("copies")},
        "accepted": accepted}


def project_bible_plan(d):
    """Plan the project-bible gate for a film (universal-ai-film
    model: a nine-stage journey with a Project Bible tracking
    approved revisions, anchors, shot IDs, continuity decisions,
    unresolved issues and the next safe step, plus a copyable
    checkpoint — model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "stages": [{"stage",
    "status"}] (the nine stages discovery, screenplay,
    visual_bible, storyboard, sound, setup, generate, review,
    deliver, each once, in order, with a done, in_progress or
    pending status), "approvals": [{"stage", "approved",
    "revision"}] (the screenplay, Visual Bible and storyboard
    each approved in its own record, with a revision number),
    "bible": {"characters": [{"name", "anchor"}], "locations":
    [{"name", "anchor"}], "shots": [{"id", "character",
    "location"}], "continuity": [{"shot", "decision"}],
    "issues": [{"text", "shot", "open"}], "next_step": "..."},
    "checkpoint": {"text": "...", "copies": True},
    "accepted": [{"code", "reason"}]}. Every stage must be
    declared once, in journey order, with a valid status; the
    screenplay, Visual Bible and storyboard must each be
    approved in a separate record — never all three at once —
    and generate must not be done before all three approvals
    (a first session ends in a plan, not rendered video);
    every character and location must declare a real anchor
    (at least 8 characters, or it warns as a stub); every shot
    must have a unique id naming a declared character and
    location; every continuity decision must name a declared
    shot, every open issue must name a shot (or it warns), and
    the Bible must declare the next safe step; and the
    checkpoint must carry text and be marked copyable, so the
    project resumes in another chat or agent. Errors block
    accepting the film. A finding is waived only when an
    acceptance names its exact code with a reason;
    ``project_bible_ready`` is true only when there are no
    errors AND the film, the nine stages in order, an anchored
    character, a shot and the checkpoint text are declared AND
    the checkpoint is copyable with a next safe step — auto
    checks alone never accept a film with no Bible or a Bible
    nobody can resume.

    This gate checks the declared contract evidence; it does
    not run the film itself. The Bible measurements in the
    demo are generated from the shot spec by a probe, not
    hand-declared: the probe builds the nine stages, the three
    approvals and the anchors from the shots, so a wrong probe
    rule is caught by the gate's own stage and anchor tables,
    not hidden by it.
    """
    normalised = _project_bible_normalise(d)
    findings, waived, complete, resumable = \
        _project_bible_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    normalised.update({
        "kind": "project_bible", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "project_bible_ready": errors == 0 and complete
        and resumable,
        "complete": complete,
        "resumable": resumable})
    return normalised


def project_bible_check(plan):
    """Validate a :func:`project_bible_plan` dict; findings
    are re-derived from the stored project-bible dict, never
    trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "project_bible":
        raise ValueError("not a project_bible_plan dict")
    findings, waived, complete, resumable = \
        _project_bible_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "project_bible_ready": errors == 0 and complete
            and resumable,
            "complete": complete,
            "resumable": resumable,
            "coverage": project_bible_coverage()}


def project_bible_report(plan):
    """Gate result + per-code counts for one project-bible
    plan."""
    result = project_bible_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = project_bible_text(plan)
    return result


def project_bible_text(plan):
    """One-line summary + one line per finding."""
    result = project_bible_check(plan)
    lines = ["project_bible: %d error(s), %d warning(s), "
             "project_bible_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["project_bible_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def project_bible_coverage():
    """The six project-bible guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them:
    the gate checks that the film declares all nine stages in
    order, each once, with a valid status, that the screenplay,
    Visual Bible and storyboard are approved separately, never
    all three at once, and nothing generates before all three
    approvals, that every character and location declares a
    real anchor, that every shot has a unique id naming a
    declared character and location, that every continuity
    decision names a declared shot, every open issue names a
    shot, and the Bible declares the next safe step, and that
    a copyable checkpoint resumes the project in another chat
    or agent. It does not run the film itself (the journey
    evidence is declared, not measured off a render — running
    a stage is the film_pipeline job) and it does not draw
    anything (turning a shot into frames is the film_pipeline
    / film_character job)."""
    return {"total": len(PROJECT_BIBLE_GUARANTEES),
            "enforced": len(PROJECT_BIBLE_GUARANTEES),
            "guarantees": [g[0] for g in PROJECT_BIBLE_GUARANTEES],
            "pipeline": [
                {"stage": "journey", "status": "covered",
                 "note": "the film declares all nine stages, "
                 "in order, each once, with a valid status"},
                {"stage": "approvals", "status": "covered",
                 "note": "the screenplay, Visual Bible and "
                 "storyboard are approved separately, never "
                 "all three at once, and nothing generates "
                 "before all three approvals"},
                {"stage": "anchors", "status": "covered",
                 "note": "every character and location "
                 "declares a real anchor"},
                {"stage": "shots", "status": "covered",
                 "note": "every shot has a unique id naming a "
                 "declared character and location"},
                {"stage": "continuity", "status": "covered",
                 "note": "every continuity decision names a "
                 "declared shot, every open issue names a "
                 "shot, and the Bible declares the next safe "
                 "step"},
                {"stage": "checkpoint", "status": "covered",
                 "note": "a copyable checkpoint resumes the "
                 "project in another chat or agent"},
                {"stage": "run", "status": "new",
                 "note": "the gate trusts declared journey "
                 "evidence; running a stage is the "
                 "film_pipeline job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the project-bible "
                 "contract only; turning a shot into frames "
                 "is the film_pipeline / film_character job"}]}


# --- audio-health gate (soundcraft model) ------------------------------
# A mix is shippable only when it is measured healthy: the film and
# mix are declared with a real duration, sample rate and channel
# count; the integrated loudness sits in the -16 to -14 LUFS publish
# band; the true peak stays at or below -1.5 dBTP and no sample
# clips; there is no DC offset and no long silence inside the mix;
# stereo channels stay balanced within 3 dB; and the bounce — the
# file that actually ships — matches the mix loudness within 0.5 LU
# with its own peak in bounds. Soundcraft's command-id, session
# inspect, audio-health and bounce-loudness ideas, as a contract:
# model + contract only, no code copied.
AUDIO_HEALTH_GUARANTEES = (
    ("declared", "the film and mix are declared: name, duration, "
     "sample rate, channels"),
    ("loudness", "integrated loudness sits in the -16 to -14 LUFS "
     "publish band"),
    ("peak", "true peak stays at or below -1.5 dBTP and no sample "
     "clips"),
    ("clean", "no DC offset and no long silence inside the mix"),
    ("balance", "stereo channels stay balanced within 3 dB"),
    ("bounce", "the bounce matches the mix loudness within 0.5 LU "
     "and its own peak stays in bounds"),
)

# The publish loudness band, shared with the publish gate and the
# explainer rubric (-16 to -14 LUFS, target -14).
AUDIO_HEALTH_LUFS = (-16.0, -14.0)
# True-peak ceiling for the mix and for the bounce.
AUDIO_HEALTH_TRUE_PEAK_MAX_DB = -1.5
# Sample rates a shippable mix may declare.
AUDIO_HEALTH_SAMPLE_RATES = (44100, 48000, 96000)
# A mean further from zero than this is a DC offset, not silence.
AUDIO_HEALTH_DC_OFFSET_MAX = 0.01
# A silence longer than this warns; longer than the max blocks.
AUDIO_HEALTH_SILENCE_WARN_S = 2.0
AUDIO_HEALTH_SILENCE_MAX_S = 5.0
# Stereo channels further apart than this are out of balance.
AUDIO_HEALTH_BALANCE_MAX_DB = 3.0
# A bounce further than this from the mix loudness is a new mix.
AUDIO_HEALTH_BOUNCE_LUFS_TOL = 0.5


def _audio_health_num(value):
    """A JSON number as a float, or None for anything else (a bool
    is not a measurement, and a string is not a number)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _audio_health_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the mix is complete (film declared, mix declared with a
    duration, a valid sample rate and channel count, and
    loudness + true peak measured) and whether the bounce is
    proven (a bounce declared with a loudness within 0.5 LU of
    the mix and a peak in bounds). Acceptance waives by exact
    code, so the raw list decides which codes are real."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("audio-health-no-film", "error",
            "no film name is declared",
            "name the film this mix belongs to", "declared")
    mix = d.get("mix")
    mix = mix if isinstance(mix, dict) else {}
    mix_ok = bool(str(mix.get("name", "") or "").strip())
    if not mix_ok:
        add("audio-health-no-mix", "error",
            "no mix name is declared",
            "name the mix (voiceover, music, final mix)",
            "declared")
    duration = _audio_health_num(mix.get("duration_s"))
    duration_ok = duration is not None and duration > 0
    if not duration_ok:
        add("audio-health-no-duration", "error",
            "no mix duration is declared",
            "declare the mix duration in seconds", "declared")
    rate = mix.get("sample_rate")
    rate_ok = rate in AUDIO_HEALTH_SAMPLE_RATES
    if not rate_ok:
        add("audio-health-bad-sample-rate", "error",
            "sample rate %r is not 44100, 48000 or 96000"
            % (rate,),
            "mix at 44100, 48000 or 96000 Hz", "declared")
    channels = mix.get("channels")
    channels_ok = channels in (1, 2)
    if not channels_ok:
        add("audio-health-bad-channels", "error",
            "channel count %r is not 1 (mono) or 2 (stereo)"
            % (channels,),
            "declare 1 channel for mono, 2 for stereo",
            "declared")
    measurements = d.get("measurements")
    measurements = measurements \
        if isinstance(measurements, dict) else {}
    loudness = _audio_health_num(
        measurements.get("loudness_lufs"))
    true_peak = _audio_health_num(
        measurements.get("true_peak_db"))
    measured_any = any(
        value is not None for value in measurements.values())
    if not measured_any:
        add("audio-health-no-measurements", "error",
            "no mix measurements are declared",
            "measure the mix: loudness, true peak, clipped "
            "samples, DC offset, silence, balance", "loudness")
    else:
        if loudness is None:
            add("audio-health-no-loudness", "error",
                "no integrated loudness is declared",
                "measure the integrated loudness in LUFS",
                "loudness")
        elif not (AUDIO_HEALTH_LUFS[0] <= loudness
                 <= AUDIO_HEALTH_LUFS[1]):
            add("audio-health-loudness-outside-band", "error",
                "mix loudness %.1f LUFS is outside the %g to %g "
                "LUFS publish band"
                % (loudness, AUDIO_HEALTH_LUFS[0],
                   AUDIO_HEALTH_LUFS[1]),
                "re-mix to -16 to -14 LUFS (target -14)",
                "loudness")
        if true_peak is None:
            add("audio-health-no-true-peak", "error",
                "no true peak is declared",
                "measure the true peak in dBTP", "peak")
        elif true_peak > AUDIO_HEALTH_TRUE_PEAK_MAX_DB:
            add("audio-health-true-peak-over", "error",
                "true peak %.1f dB exceeds the %.1f dB ceiling"
                % (true_peak, AUDIO_HEALTH_TRUE_PEAK_MAX_DB),
                "bring the true peak to -1.5 dB or lower",
                "peak")
        clipped = measurements.get("clipped_samples")
        if clipped is None:
            add("audio-health-no-clipped-count", "error",
                "no clipped-sample count is declared",
                "count the samples at full scale", "peak")
        elif isinstance(clipped, bool) \
                or not isinstance(clipped, (int, float)) \
                or clipped < 0:
            add("audio-health-bad-clipped-count", "error",
                "clipped-sample count %r is not a count"
                % (clipped,),
                "count the samples at full scale", "peak")
        elif clipped > 0:
            add("audio-health-clipped", "error",
                "%d sample(s) clip at full scale"
                % int(clipped),
                "lower the mix until nothing clips", "peak")
        dc_offset = _audio_health_num(
            measurements.get("dc_offset"))
        if dc_offset is None:
            add("audio-health-no-dc-offset", "error",
                "no DC offset is declared",
                "measure the mean sample value", "clean")
        elif abs(dc_offset) > AUDIO_HEALTH_DC_OFFSET_MAX:
            add("audio-health-dc-offset", "error",
                "DC offset %.4f is past the %.2f limit"
                % (dc_offset, AUDIO_HEALTH_DC_OFFSET_MAX),
                "remove the DC offset before the bounce",
                "clean")
        silence = _audio_health_num(
            measurements.get("longest_silence_s"))
        if silence is None:
            add("audio-health-no-silence", "error",
                "no longest silence is declared",
                "measure the longest run under -60 dBFS",
                "clean")
        elif silence > AUDIO_HEALTH_SILENCE_MAX_S:
            add("audio-health-long-silence", "error",
                "a %.1f s silence inside the mix is past the "
                "%.1f s limit"
                % (silence, AUDIO_HEALTH_SILENCE_MAX_S),
                "cut the dead air or check the missing audio",
                "clean")
        elif silence > AUDIO_HEALTH_SILENCE_WARN_S:
            add("audio-health-silence-gap", "warning",
                "a %.1f s silence inside the mix is past the "
                "%.1f s warning line"
                % (silence, AUDIO_HEALTH_SILENCE_WARN_S),
                "check the gap is a real pause, not lost audio",
                "clean")
        if channels == 2:
            balance = _audio_health_num(
                measurements.get("stereo_balance_db"))
            if balance is None:
                add("audio-health-no-balance", "error",
                    "no stereo balance is declared",
                    "measure the left/right level difference "
                    "in dB", "balance")
            elif abs(balance) > AUDIO_HEALTH_BALANCE_MAX_DB:
                add("audio-health-stereo-imbalance", "error",
                    "stereo channels sit %.1f dB apart, past "
                    "the %.1f dB limit"
                    % (balance, AUDIO_HEALTH_BALANCE_MAX_DB),
                    "re-balance the stereo channels", "balance")
    bounce = d.get("bounce")
    bounce = bounce if isinstance(bounce, dict) else {}
    bounce_loudness = _audio_health_num(
        bounce.get("loudness_lufs"))
    bounce_peak = _audio_health_num(
        bounce.get("true_peak_db"))
    bounce_declared = any(
        value is not None for value in bounce.values())
    if not bounce_declared:
        add("audio-health-no-bounce", "warning",
            "no bounce is declared, so nothing proves the "
            "shipped file matches the mix",
            "bounce the mix and measure it", "bounce")
        bounce_ok = False
    else:
        if bounce_loudness is None:
            add("audio-health-bounce-no-loudness", "error",
                "no bounce loudness is declared",
                "measure the bounce loudness in LUFS", "bounce")
        elif loudness is not None and abs(
                bounce_loudness - loudness) \
                > AUDIO_HEALTH_BOUNCE_LUFS_TOL:
            add("audio-health-bounce-loudness-drift", "error",
                "bounce loudness %.1f LUFS sits %.1f LU from "
                "the mix %.1f LUFS, past the %.1f LU tolerance"
                % (bounce_loudness,
                   abs(bounce_loudness - loudness), loudness,
                   AUDIO_HEALTH_BOUNCE_LUFS_TOL),
                "re-bounce from the same mix", "bounce")
        if bounce_peak is None:
            add("audio-health-bounce-no-true-peak", "error",
                "no bounce true peak is declared",
                "measure the bounce true peak in dBTP",
                "bounce")
        elif bounce_peak > AUDIO_HEALTH_TRUE_PEAK_MAX_DB:
            add("audio-health-bounce-true-peak-over", "error",
                "bounce true peak %.1f dB exceeds the %.1f dB "
                "ceiling"
                % (bounce_peak, AUDIO_HEALTH_TRUE_PEAK_MAX_DB),
                "bring the bounce true peak to -1.5 dB or "
                "lower", "bounce")
        bounce_ok = bool(
            bounce_loudness is not None
            and bounce_peak is not None
            and bounce_peak <= AUDIO_HEALTH_TRUE_PEAK_MAX_DB
            and (loudness is None or abs(
                bounce_loudness - loudness)
                <= AUDIO_HEALTH_BOUNCE_LUFS_TOL))
    complete = bool(film_ok and mix_ok and duration_ok
                    and rate_ok and channels_ok
                    and loudness is not None
                    and true_peak is not None)
    return findings, complete, bounce_ok


def _audio_health_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness or the bounce proof —
    ``audio_health_ready`` still needs a declared film and mix,
    measured loudness and true peak, and a matching bounce."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("audio-health-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and a "
                "reason")
        elif code not in raw_codes:
            add("audio-health-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "mix" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _audio_health_evaluate(d):
    """Final findings, waived codes and the completeness /
    bounce flags for an audio-health dict (shared by the plan
    and the check, so the check re-derives them instead of
    trusting the plan's own list)."""
    raw, complete, bounce_ok = _audio_health_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _audio_health_apply_accepted(raw, accepted)
    return final, waived, complete, bounce_ok


def _audio_health_findings(d):
    """Final findings for an audio-health dict (plan/check
    shape)."""
    return _audio_health_evaluate(d)[0]


def _audio_health_normalise(d):
    """Normalise a raw audio-health dict into the plan's stored
    shape; findings are computed from this shape, never from
    the raw dict, so the check can re-derive them. A missing
    film, mix, measurement or bounce stays an empty dict,
    None or an empty list, so the missing-record error still
    fires."""
    if not isinstance(d, dict):
        raise ValueError("audio_health must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    mix = d.get("mix")
    mix = mix if isinstance(mix, dict) else {}
    measurements = d.get("measurements")
    measurements = measurements \
        if isinstance(measurements, dict) else {}
    bounce = d.get("bounce")
    bounce = bounce if isinstance(bounce, dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name")},
        "mix": {"name": mix.get("name"),
                "duration_s": mix.get("duration_s"),
                "sample_rate": mix.get("sample_rate"),
                "channels": mix.get("channels")},
        "measurements": {
            "loudness_lufs": measurements.get("loudness_lufs"),
            "true_peak_db": measurements.get("true_peak_db"),
            "clipped_samples":
                measurements.get("clipped_samples"),
            "total_samples": measurements.get("total_samples"),
            "dc_offset": measurements.get("dc_offset"),
            "longest_silence_s":
                measurements.get("longest_silence_s"),
            "stereo_balance_db":
                measurements.get("stereo_balance_db")},
        "bounce": {"loudness_lufs": bounce.get("loudness_lufs"),
                   "true_peak_db": bounce.get("true_peak_db")},
        "accepted": accepted}


def audio_health_plan(d):
    """Plan the audio-health gate for a mix (soundcraft model:
    command-id, session inspect, audio health and bounce
    loudness — model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "mix": {"name",
    "duration_s", "sample_rate", "channels"}, "measurements":
    {"loudness_lufs", "true_peak_db", "clipped_samples",
    "total_samples", "dc_offset", "longest_silence_s",
    "stereo_balance_db"}, "bounce": {"loudness_lufs",
    "true_peak_db"}, "accepted": [{"code", "reason"}]}. The
    film and mix must be named, with a duration over zero, a
    sample rate of 44100, 48000 or 96000 Hz and 1 (mono) or 2
    (stereo) channels; the integrated loudness must sit in the
    -16 to -14 LUFS publish band and the true peak at or below
    -1.5 dBTP, with no sample clipping; the DC offset must stay
    within 0.01 and no silence inside the mix may run past 5.0
    s (past 2.0 s warns); stereo channels must stay within 3
    dB of each other (mono skips the balance check); and the
    bounce — the file that actually ships — must carry its own
    loudness within 0.5 LU of the mix and its own true peak in
    bounds, or the mix warns that nothing proves the shipped
    file matches it. Errors block shipping the mix. A finding
    is waived only when an acceptance names its exact code with
    a reason; ``audio_health_ready`` is true only when there
    are no errors AND the film, the mix and the loudness and
    true-peak measurements are declared AND the bounce is
    proven — auto checks alone never ship a mix nobody
    bounced.

    This gate checks the declared contract evidence; it does
    not run the mix itself. The measurements in the demo are
    measured off a synthesised stereo mix by a probe, not
    hand-declared: the probe renders a 2.0 s 48 kHz tone, counts
    its samples and derives loudness, peak, clipping, DC
    offset, silence and balance from the samples, so a wrong
    probe rule is caught by the gate's own loudness and peak
    tables, not hidden by it. The probe's loudness is an
    RMS-based estimate with the standard +0.7 dB K-weighting
    offset for a midband tone, not a full BS.1770 meter.
    """
    normalised = _audio_health_normalise(d)
    findings, waived, complete, bounce_ok = \
        _audio_health_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "audio_health", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "audio_health_ready": errors == 0 and complete
        and bounce_ok,
        "complete": complete,
        "bounce_ok": bounce_ok})
    return normalised


def audio_health_check(plan):
    """Validate an :func:`audio_health_plan` dict; findings
    are re-derived from the stored audio-health dict, never
    trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "audio_health":
        raise ValueError("not an audio_health_plan dict")
    findings, waived, complete, bounce_ok = \
        _audio_health_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "audio_health_ready": errors == 0 and complete
            and bounce_ok,
            "complete": complete,
            "bounce_ok": bounce_ok,
            "coverage": audio_health_coverage()}


def audio_health_report(plan):
    """Gate result + per-code counts for one audio-health
    plan."""
    result = audio_health_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = audio_health_text(plan)
    return result


def audio_health_text(plan):
    """One-line summary + one line per finding."""
    result = audio_health_check(plan)
    lines = ["audio_health: %d error(s), %d warning(s), "
             "audio_health_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["audio_health_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def audio_health_coverage():
    """The six audio-health guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind them:
    the gate checks that the film and mix are declared with a
    real duration, sample rate and channel count, that the
    integrated loudness sits in the -16 to -14 LUFS publish
    band, that the true peak stays at or below -1.5 dBTP with
    no sample clipping, that there is no DC offset and no long
    silence inside the mix, that stereo channels stay balanced
    within 3 dB, and that the bounce matches the mix loudness
    within 0.5 LU with its own peak in bounds. It does not
    measure the mix itself (the loudness, peak, clipping, DC
    offset, silence and balance numbers are declared
    measurements — measuring a real render is the film_audio
    job) and it does not draw anything (turning a mix into
    frames is the film_pipeline / film_audio job)."""
    return {"total": len(AUDIO_HEALTH_GUARANTEES),
            "enforced": len(AUDIO_HEALTH_GUARANTEES),
            "guarantees": [g[0] for g in AUDIO_HEALTH_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "the film and mix are declared with a "
                 "real duration, sample rate and channel count"},
                {"stage": "loudness", "status": "covered",
                 "note": "integrated loudness sits in the -16 "
                 "to -14 LUFS publish band"},
                {"stage": "peak", "status": "covered",
                 "note": "true peak stays at or below -1.5 dBTP "
                 "and no sample clips"},
                {"stage": "clean", "status": "covered",
                 "note": "no DC offset and no long silence "
                 "inside the mix"},
                {"stage": "balance", "status": "covered",
                 "note": "stereo channels stay balanced within "
                 "3 dB"},
                {"stage": "bounce", "status": "covered",
                 "note": "the bounce matches the mix loudness "
                 "within 0.5 LU and its own peak stays in "
                 "bounds"},
                {"stage": "measure", "status": "new",
                 "note": "the gate trusts declared measurements; "
                 "measuring a real render is the film_audio "
                 "job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the audio-health "
                 "contract only; turning a mix into frames is "
                 "the film_pipeline / film_audio job"}]}



# --- word-alignment gate (sherpa-onnx model) ---------------------------
# A forced alignment is shippable only when it proves itself: the
# film, transcript, audio duration, language and aligner are
# declared; every transcript word is aligned exactly once, in
# order, with the same text; every token sits inside the audio,
# starts before it ends, and never overlaps its neighbour; every
# token carries a confidence, the mean clears the publish line,
# and no token is a guess; no silence gap inside the speech runs
# long; and the speech span actually covers the audio instead of
# huddling in one corner. Sherpa-onnx's local forced-alignment /
# word-timestamp idea, as a contract: model + contract only, no
# code copied. Distinct from lyric_align (placed-vs-aligned
# honesty per word) and check_word_alignment (measured timings
# against a spine plan): this gate judges the aligner's own
# output against the transcript it claims to have aligned.
WORD_ALIGNMENT_GUARANTEES = (
    ("declared", "the film, transcript, audio duration, language "
     "and aligner are declared"),
    ("coverage", "every transcript word is aligned exactly once, "
     "in order, with the same text"),
    ("ordered", "every token sits inside the audio, starts before "
     "it ends, and never overlaps its neighbour"),
    ("confidence", "every token carries a confidence and the mean "
     "clears the publish line"),
    ("gaps", "no silence gap inside the speech runs long"),
    ("span", "the speech span covers the audio, not one corner"),
)

# Sample rates an aligner may declare (16 kHz is the speech-model
# standard; 44.1/48 kHz are the mix rates).
WORD_ALIGNMENT_SAMPLE_RATES = (16000, 44100, 48000)
# Mean token confidence below this blocks; ready needs the
# higher line, so a merely-passing alignment still warns the
# shipper by staying not-ready.
WORD_ALIGNMENT_CONF_MEAN_MIN = 0.80
WORD_ALIGNMENT_CONF_READY = 0.90
# A token below this confidence is a guess: it warns.
WORD_ALIGNMENT_CONF_TOKEN_WARN = 0.50
# A silence gap longer than this warns; longer than the max
# blocks (same lines as the audio-health silence gate).
WORD_ALIGNMENT_GAP_WARN_S = 2.0
WORD_ALIGNMENT_GAP_MAX_S = 5.0
# A word shorter than this is a click, not a word; longer than
# the max warns (a stretched token usually swallowed a pause).
WORD_ALIGNMENT_WORD_MIN_S = 0.04
WORD_ALIGNMENT_WORD_MAX_S = 3.0
# Leading/trailing silence past this warns; speech covering
# less than this share of the audio warns.
WORD_ALIGNMENT_EDGE_WARN_S = 2.0
WORD_ALIGNMENT_SPAN_MIN = 0.25
# A token may end this far past the declared duration (frame
# rounding) before it counts as outside the audio.
WORD_ALIGNMENT_END_TOL_S = 0.05


def _word_alignment_num(value):
    """A JSON number as a float, or None for anything else (a
    bool is not a measurement, and a string is not a number)."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _word_alignment_raw_findings(d):
    """Raw findings before acceptance is applied, plus whether
    the alignment is complete (film, transcript, duration,
    language, aligner and at least one token declared),
    whether coverage is exact (token texts equal the
    transcript words, in order) and the mean confidence.
    Acceptance waives by exact code, so the raw list decides
    which codes are real."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("word-alignment-no-film", "error",
            "no film name is declared",
            "name the film this alignment belongs to",
            "declared")
    transcript = str(d.get("transcript", "") or "")
    words = transcript.split()
    transcript_ok = bool(words)
    if not transcript_ok:
        add("word-alignment-no-transcript", "error",
            "no transcript is declared",
            "declare the exact words that were spoken",
            "declared")
    audio = d.get("audio")
    audio = audio if isinstance(audio, dict) else {}
    duration = _word_alignment_num(audio.get("duration_s"))
    duration_ok = duration is not None and duration > 0
    if not duration_ok:
        add("word-alignment-no-duration", "error",
            "no audio duration is declared",
            "declare the audio duration in seconds", "declared")
    language_ok = bool(str(d.get("language", "") or "").strip())
    if not language_ok:
        add("word-alignment-no-language", "error",
            "no language is declared",
            "declare the spoken language (ar, en, ...)",
            "declared")
    aligner = d.get("aligner")
    aligner = aligner if isinstance(aligner, dict) else {}
    aligner_ok = bool(
        str(aligner.get("name", "") or "").strip())
    if not aligner_ok:
        add("word-alignment-no-aligner", "error",
            "no aligner is declared",
            "name the aligner that produced the tokens",
            "declared")
    rate = aligner.get("sample_rate")
    rate_ok = rate in WORD_ALIGNMENT_SAMPLE_RATES
    if not rate_ok:
        add("word-alignment-bad-sample-rate", "error",
            "aligner sample rate %r is not 16000, 44100 or 48000"
            % (rate,),
            "align at 16000, 44100 or 48000 Hz", "declared")
    tokens = d.get("tokens")
    tokens = tokens if isinstance(tokens, list) else []
    tokens_ok = bool(tokens)
    if not tokens_ok:
        add("word-alignment-no-tokens", "error",
            "no aligned tokens are declared",
            "align every transcript word to a time span",
            "coverage")
    texts = []
    spans = []
    confidences = []
    for i, raw in enumerate(tokens):
        tok = raw if isinstance(raw, dict) else {}
        text = str(tok.get("text", "") or "")
        texts.append(text)
        start = _word_alignment_num(tok.get("start_s"))
        end = _word_alignment_num(tok.get("end_s"))
        spans.append((start, end))
        conf = _word_alignment_num(tok.get("confidence"))
        confidences.append(conf)
        if not text.strip():
            add("word-alignment-empty-token", "error",
                "token %d has no text" % i,
                "every token names the word it aligns",
                "coverage")
        if start is None or end is None:
            add("word-alignment-no-span", "error",
                "token %d (%s) has no start/end span"
                % (i, text or "?"),
                "give every token a start_s and end_s",
                "ordered")
        else:
            if start < 0:
                add("word-alignment-before-audio", "error",
                    "token %d (%s) starts at %.2f s, before the "
                    "audio" % (i, text, start),
                    "clamp the token inside the audio",
                    "ordered")
            if end <= start:
                add("word-alignment-empty-span", "error",
                    "token %d (%s) ends at %.2f s, not after "
                    "its start %.2f s" % (i, text, end, start),
                    "a word starts before it ends", "ordered")
            elif end - start < WORD_ALIGNMENT_WORD_MIN_S:
                add("word-alignment-word-too-short", "error",
                    "token %d (%s) spans %.3f s, under the "
                    "%.2f s word floor"
                    % (i, text, end - start,
                       WORD_ALIGNMENT_WORD_MIN_S),
                    "re-align: that span is a click, not a word",
                    "ordered")
            elif end - start > WORD_ALIGNMENT_WORD_MAX_S:
                add("word-alignment-word-too-long", "warning",
                    "token %d (%s) spans %.1f s, past the "
                    "%.1f s word line"
                    % (i, text, end - start,
                       WORD_ALIGNMENT_WORD_MAX_S),
                    "check the token did not swallow a pause",
                    "ordered")
            if duration_ok and end > duration \
                    + WORD_ALIGNMENT_END_TOL_S:
                add("word-alignment-past-audio", "error",
                    "token %d (%s) ends at %.2f s, past the "
                    "%.2f s audio" % (i, text, end, duration),
                    "the alignment outruns its own audio",
                    "ordered")
        if conf is None or not (0.0 <= conf <= 1.0):
            add("word-alignment-bad-confidence", "error",
                "token %d (%s) confidence %r is not in 0..1"
                % (i, text or "?", tok.get("confidence")),
                "every token carries a 0..1 confidence",
                "confidence")
        elif conf < WORD_ALIGNMENT_CONF_TOKEN_WARN:
            add("word-alignment-low-confidence", "warning",
                "token %d (%s) confidence %.2f is under the "
                "%.2f guess line"
                % (i, text, conf,
                   WORD_ALIGNMENT_CONF_TOKEN_WARN),
                "listen to that word before shipping its timing",
                "confidence")
    coverage_ok = bool(tokens_ok and transcript_ok
                       and texts == words)
    if tokens_ok and transcript_ok and not coverage_ok:
        if len(texts) != len(words):
            add("word-alignment-coverage-count", "error",
                "%d tokens align %d transcript words"
                % (len(texts), len(words)),
                "align every transcript word exactly once",
                "coverage")
        else:
            for i, (got, want) in enumerate(zip(texts, words)):
                if got != want:
                    add("word-alignment-coverage-text", "error",
                        "token %d is %r, transcript word is %r"
                        % (i, got, want),
                        "the tokens must be the transcript, "
                        "word for word", "coverage")
                    break
    valid = [(s, e) for s, e in spans
             if s is not None and e is not None and e > s]
    for i in range(1, len(spans)):
        prev_start, prev_end = spans[i - 1]
        start, end = spans[i]
        if None in (prev_start, prev_end, start, end):
            continue
        if start < prev_end:
            add("word-alignment-overlap", "error",
                "token %d starts at %.2f s, before token %d "
                "ends at %.2f s" % (i, start, i - 1, prev_end),
                "words do not overlap; re-align the boundary",
                "ordered")
        else:
            gap = start - prev_end
            if gap > WORD_ALIGNMENT_GAP_MAX_S:
                add("word-alignment-long-gap", "error",
                    "a %.1f s silence gap before token %d is "
                    "past the %.1f s limit"
                    % (gap, i, WORD_ALIGNMENT_GAP_MAX_S),
                    "cut the dead air or check for lost speech",
                    "gaps")
            elif gap > WORD_ALIGNMENT_GAP_WARN_S:
                add("word-alignment-gap", "warning",
                    "a %.1f s silence gap before token %d is "
                    "past the %.1f s warning line"
                    % (gap, i, WORD_ALIGNMENT_GAP_WARN_S),
                    "check the gap is a real pause",
                    "gaps")
    known = [c for c in confidences
             if c is not None and 0.0 <= c <= 1.0]
    mean_conf = (sum(known) / len(known)) if known else None
    if tokens_ok and mean_conf is not None \
            and len(known) == len(tokens) \
            and mean_conf < WORD_ALIGNMENT_CONF_MEAN_MIN:
        add("word-alignment-mean-confidence", "error",
            "mean token confidence %.2f is under the %.2f "
            "publish line"
            % (mean_conf, WORD_ALIGNMENT_CONF_MEAN_MIN),
            "re-align with a better model or cleaner audio",
            "confidence")
    if valid and duration_ok:
        first_start = min(s for s, e in valid)
        last_end = max(e for s, e in valid)
        if first_start > WORD_ALIGNMENT_EDGE_WARN_S:
            add("word-alignment-leading-silence", "warning",
                "speech starts at %.1f s, past the %.1f s "
                "edge line"
                % (first_start, WORD_ALIGNMENT_EDGE_WARN_S),
                "trim the leading silence or check the offset",
                "span")
        trailing = duration - last_end
        if trailing > WORD_ALIGNMENT_EDGE_WARN_S:
            add("word-alignment-trailing-silence", "warning",
                "%.1f s of audio runs after the last word, "
                "past the %.1f s edge line"
                % (trailing, WORD_ALIGNMENT_EDGE_WARN_S),
                "trim the trailing silence or check the offset",
                "span")
        speech = sum(e - s for s, e in valid)
        if speech / duration < WORD_ALIGNMENT_SPAN_MIN:
            add("word-alignment-thin-span", "warning",
                "aligned speech covers %.0f%% of the audio, "
                "under the %.0f%% span line"
                % (100.0 * speech / duration,
                   100.0 * WORD_ALIGNMENT_SPAN_MIN),
                "most of the audio is unaligned: check for "
                "missing speech", "span")
    complete = bool(film_ok and transcript_ok and duration_ok
                    and language_ok and aligner_ok and rate_ok
                    and tokens_ok)
    return findings, complete, coverage_ok, mean_conf


def _word_alignment_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; invalid acceptances are findings of their own. An
    acceptance never waives completeness, exact coverage or
    the ready confidence line — ``word_alignment_ready`` still
    needs a declared alignment whose tokens are the transcript
    at a mean confidence of 0.90 or better."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("word-alignment-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code and "
                "a reason")
        elif code not in raw_codes:
            add("word-alignment-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "alignment" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _word_alignment_evaluate(d):
    """Final findings, waived codes and the completeness /
    coverage / mean-confidence values for a word-alignment
    dict (shared by the plan and the check, so the check
    re-derives them instead of trusting the plan's own
    list)."""
    raw, complete, coverage_ok, mean_conf = \
        _word_alignment_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _word_alignment_apply_accepted(raw, accepted)
    return final, waived, complete, coverage_ok, mean_conf


def _word_alignment_findings(d):
    """Final findings for a word-alignment dict (plan/check
    shape)."""
    return _word_alignment_evaluate(d)[0]


def _word_alignment_normalise(d):
    """Normalise a raw word-alignment dict into the plan's
    stored shape; findings are computed from this shape,
    never from the raw dict, so the check can re-derive
    them. A missing film, transcript, audio, aligner or
    token stays an empty dict, None or an empty list, so the
    missing-record error still fires."""
    if not isinstance(d, dict):
        raise ValueError("word_alignment must be a dict")
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    audio = d.get("audio")
    audio = audio if isinstance(audio, dict) else {}
    aligner = d.get("aligner")
    aligner = aligner if isinstance(aligner, dict) else {}
    tokens = []
    for raw in d.get("tokens", []) or []:
        tok = raw if isinstance(raw, dict) else {}
        tokens.append({"text": tok.get("text"),
                       "start_s": tok.get("start_s"),
                       "end_s": tok.get("end_s"),
                       "confidence": tok.get("confidence")})
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": {"name": film.get("name")},
        "transcript": d.get("transcript"),
        "language": d.get("language"),
        "audio": {"duration_s": audio.get("duration_s")},
        "aligner": {"name": aligner.get("name"),
                    "sample_rate": aligner.get("sample_rate")},
        "tokens": tokens,
        "accepted": accepted}


def word_alignment_plan(d):
    """Plan the word-alignment gate for a forced alignment
    (sherpa-onnx model: local forced alignment and word
    timestamps — model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "transcript": str,
    "language": str, "audio": {"duration_s"}, "aligner":
    {"name", "sample_rate"}, "tokens": [{"text", "start_s",
    "end_s", "confidence"}], "accepted": [{"code",
    "reason"}]}. The film, transcript, audio duration,
    language and aligner must be declared, at 16000, 44100
    or 48000 Hz; the tokens must be the transcript words
    exactly once, in order, with the same text; every token
    must sit inside the audio, start before it ends, span at
    least 0.04 s and never overlap its neighbour; every
    token must carry a 0..1 confidence, a token under 0.50
    warns as a guess, and the mean must clear 0.80; no
    silence gap inside the speech may run past 5.0 s (past
    2.0 s warns); and the speech must cover the audio —
    leading or trailing silence past 2.0 s warns, as does
    aligned speech under 25% of the audio. Errors block
    shipping the alignment. A finding is waived only when
    an acceptance names its exact code with a reason;
    ``word_alignment_ready`` is true only when there are no
    errors AND the alignment is complete AND coverage is
    exact AND the mean confidence clears 0.90 — auto checks
    alone never ship timings nobody proved.

    This gate checks the declared contract evidence; it does
    not run the aligner itself. The tokens in the demo are
    aligned by a probe, not hand-declared: the probe
    synthesises one tone burst per transcript word at
    16 kHz, detects the bursts by frame energy, and derives
    each token's span and confidence from the samples, so a
    wrong probe rule is caught by the gate's own coverage
    and ordering tables, not hidden by it. The probe is an
    energy aligner over synthetic bursts, not a speech
    model.
    """
    normalised = _word_alignment_normalise(d)
    findings, waived, complete, coverage_ok, mean_conf = \
        _word_alignment_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "word_alignment", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "word_alignment_ready": errors == 0 and complete
        and coverage_ok and mean_conf is not None
        and mean_conf >= WORD_ALIGNMENT_CONF_READY,
        "complete": complete,
        "coverage_ok": coverage_ok,
        "mean_confidence": (round(mean_conf, 4)
                            if mean_conf is not None
                            else None)})
    return normalised


def word_alignment_check(plan):
    """Validate a :func:`word_alignment_plan` dict; findings
    are re-derived from the stored word-alignment dict,
    never trusted from the plan's own findings list."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "word_alignment":
        raise ValueError("not a word_alignment_plan dict")
    findings, waived, complete, coverage_ok, mean_conf = \
        _word_alignment_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "word_alignment_ready": errors == 0 and complete
            and coverage_ok and mean_conf is not None
            and mean_conf >= WORD_ALIGNMENT_CONF_READY,
            "complete": complete,
            "coverage_ok": coverage_ok,
            "mean_confidence": (round(mean_conf, 4)
                                if mean_conf is not None
                                else None),
            "coverage": word_alignment_coverage()}


def word_alignment_report(plan):
    """Gate result + per-code counts for one word-alignment
    plan."""
    result = word_alignment_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = word_alignment_text(plan)
    return result


def word_alignment_text(plan):
    """One-line summary + one line per finding."""
    result = word_alignment_check(plan)
    lines = ["word_alignment: %d error(s), %d warning(s), "
             "word_alignment_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["word_alignment_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def word_alignment_coverage():
    """The six word-alignment guarantees, all enforced by
    this gate, plus the honest pipeline coverage behind
    them: the gate checks that the film, transcript, audio
    duration, language and aligner are declared, that every
    transcript word is aligned exactly once in order with
    the same text, that every token sits inside the audio
    without overlapping its neighbour, that every token
    carries a confidence with the mean over the publish
    line, that no silence gap inside the speech runs long,
    and that the speech span covers the audio. It does not
    align anything itself (running a speech model over real
    audio is the aligner's job — sherpa-onnx locally, or
    the dua pipeline's Whisper timings) and it does not
    draw anything (turning word timings into frames is the
    film_typography / film_word_timeline job)."""
    return {"total": len(WORD_ALIGNMENT_GUARANTEES),
            "enforced": len(WORD_ALIGNMENT_GUARANTEES),
            "guarantees": [g[0]
                           for g in WORD_ALIGNMENT_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "the film, transcript, audio "
                 "duration, language and aligner are "
                 "declared"},
                {"stage": "coverage", "status": "covered",
                 "note": "every transcript word is aligned "
                 "exactly once, in order, with the same "
                 "text"},
                {"stage": "ordered", "status": "covered",
                 "note": "every token sits inside the audio "
                 "and never overlaps its neighbour"},
                {"stage": "confidence", "status": "covered",
                 "note": "every token carries a confidence "
                 "and the mean clears the publish line"},
                {"stage": "gaps", "status": "covered",
                 "note": "no silence gap inside the speech "
                 "runs long"},
                {"stage": "span", "status": "covered",
                 "note": "the speech span covers the audio, "
                 "not one corner"},
                {"stage": "align", "status": "new",
                 "note": "the gate trusts declared tokens; "
                 "running a speech model is the aligner's "
                 "job"},
                {"stage": "draw", "status": "new",
                 "note": "the gate checks the word-alignment "
                 "contract only; turning timings into "
                 "frames is the film_typography job"}]}


# --- loudnorm-job gate (ffmpeg-normalize model, from scratch) --------
# A loudness-normalisation job is shippable only when it proves
# itself: the film, source and EBU R128 target are declared; the
# first pass actually measured the input (integrated loudness,
# true peak, loudness range, gating threshold — the loudnorm
# measured_* values); the decision is honest — skip only when the
# input already sits at the target, linear only when the gain
# keeps the true peak in bounds, dynamic only when linear would
# clip (dynamic changes the dynamics, so using it needlessly
# warns); the declared gain is the target-minus-measured
# arithmetic, not a guess; the output that ships was re-measured
# and lands on target with its peak in bounds (a skipped job
# ships the input unchanged); and the reported status matches
# what was actually done. ffmpeg-normalize's two-pass EBU R128
# + skip-if-at-target + status-report idea, as a contract:
# model + contract only, no code copied. Distinct from
# audio_health (is this mix healthy?) and from
# film_audio.loudnorm_*_command / audio_v25.loudness_normalise
# (the commands that run loudnorm): this gate judges the job
# record — measured, decided, gained, verified — before the
# normalised file is trusted.
LOUDNORM_JOB_GUARANTEES = (
    ("declared", "the film, source and loudness target are "
     "declared"),
    ("measured", "the first pass measured integrated loudness, "
     "true peak, range and threshold"),
    ("decision", "skip, linear or dynamic is the honest choice "
     "for the measured input"),
    ("gain", "the declared gain is target minus measured, and "
     "the predicted peak stays in bounds"),
    ("output", "the shipped output was re-measured on target, "
     "or a skip shipped the input unchanged"),
    ("status", "the reported status matches what was done"),
)

LOUDNORM_JOB_MODES = ("skip", "linear", "dynamic")
LOUDNORM_JOB_STATUSES = ("skipped", "normalized", "failed")
LOUDNORM_JOB_SAMPLE_RATES = (44100, 48000, 96000)
# EBU R128 targets live in this band (-23 broadcast to -9 loud
# social); the publish band the Pen ships in warns outside it.
LOUDNORM_JOB_TARGET_LUFS = (-23.0, -9.0)
LOUDNORM_JOB_PUBLISH_LUFS = (-16.0, -14.0)
# A true-peak ceiling above this leaves no codec headroom.
LOUDNORM_JOB_TRUE_PEAK_MAX_DB = -1.0
LOUDNORM_JOB_LRA = (1.0, 20.0)
# Skip only this close to target (ffmpeg-normalize's
# skip-if-at-target idea); output must land this close to
# count as verified, warns to the wider line, blocks past it.
LOUDNORM_JOB_SKIP_TOL_LU = 0.5
LOUDNORM_JOB_OUTPUT_TOL_LU = 0.5
LOUDNORM_JOB_OUTPUT_WARN_LU = 1.0
# Declared gain may differ from target-minus-measured by this
# much (loudnorm's own target_offset rounding).
LOUDNORM_JOB_GAIN_TOL_DB = 0.5
# A gain past this usually means the source was broken, not
# merely quiet: it warns.
LOUDNORM_JOB_GAIN_WARN_DB = 24.0
# Predicted/output true peak may exceed the ceiling by this
# much (meter rounding) before it blocks.
LOUDNORM_JOB_PEAK_TOL_DB = 0.1


def _loudnorm_job_num(value):
    """A JSON number as a float, or None for anything else."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _loudnorm_job_raw_findings(d):
    """Raw findings before acceptance, plus completeness,
    whether the output is verified on target (or a proven
    skip), the expected gain and the predicted peak."""
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film")
    film = film if isinstance(film, dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("loudnorm-job-no-film", "error",
            "no film name is declared",
            "name the film this normalisation belongs to",
            "declared")
    source = d.get("source")
    source = source if isinstance(source, dict) else {}
    source_ok = bool(str(source.get("name", "") or "").strip())
    if not source_ok:
        add("loudnorm-job-no-source", "error",
            "no source file is declared",
            "name the audio file that was measured",
            "declared")
    duration = _loudnorm_job_num(source.get("duration_s"))
    duration_ok = duration is not None and duration > 0
    if not duration_ok:
        add("loudnorm-job-no-duration", "error",
            "no source duration is declared",
            "declare the source duration in seconds",
            "declared")
    rate = source.get("sample_rate")
    rate_ok = rate in LOUDNORM_JOB_SAMPLE_RATES
    if not rate_ok:
        add("loudnorm-job-bad-sample-rate", "error",
            "source sample rate %r is not 44100, 48000 or 96000"
            % (rate,),
            "normalise at 44100, 48000 or 96000 Hz", "declared")
    channels = source.get("channels")
    channels_ok = channels in (1, 2)
    if not channels_ok:
        add("loudnorm-job-bad-channels", "error",
            "source channels %r is not 1 or 2" % (channels,),
            "declare mono or stereo", "declared")
    target = d.get("target")
    target = target if isinstance(target, dict) else {}
    target_lufs = _loudnorm_job_num(target.get("lufs"))
    lo, hi = LOUDNORM_JOB_TARGET_LUFS
    target_ok = target_lufs is not None and lo <= target_lufs <= hi
    if not target_ok:
        add("loudnorm-job-bad-target", "error",
            "target loudness %r is not in %.0f..%.0f LUFS"
            % (target.get("lufs"), lo, hi),
            "declare an EBU R128 target in -23..-9 LUFS",
            "declared")
    elif not (LOUDNORM_JOB_PUBLISH_LUFS[0] <= target_lufs
              <= LOUDNORM_JOB_PUBLISH_LUFS[1]):
        add("loudnorm-job-target-off-band", "warning",
            "target %.1f LUFS is outside the -16..-14 publish "
            "band" % target_lufs,
            "ship dua/lyric reels at -16..-14 LUFS unless a "
            "platform asks otherwise", "declared")
    target_tp = _loudnorm_job_num(target.get("true_peak_db"))
    tp_ok = target_tp is not None \
        and target_tp <= LOUDNORM_JOB_TRUE_PEAK_MAX_DB
    if not tp_ok:
        add("loudnorm-job-bad-true-peak", "error",
            "true-peak ceiling %r is above %.1f dBTP"
            % (target.get("true_peak_db"),
               LOUDNORM_JOB_TRUE_PEAK_MAX_DB),
            "leave codec headroom: ceiling at or below "
            "-1.0 dBTP", "declared")
    target_lra = _loudnorm_job_num(target.get("lra"))
    lra_ok = target_lra is not None \
        and LOUDNORM_JOB_LRA[0] <= target_lra \
        <= LOUDNORM_JOB_LRA[1]
    if not lra_ok:
        add("loudnorm-job-bad-lra", "error",
            "target loudness range %r is not in %.0f..%.0f LU"
            % (target.get("lra"), LOUDNORM_JOB_LRA[0],
               LOUDNORM_JOB_LRA[1]),
            "declare a loudness range in 1..20 LU", "declared")
    measured = d.get("measured")
    measured = measured if isinstance(measured, dict) else {}
    input_i = _loudnorm_job_num(measured.get("input_i"))
    input_tp = _loudnorm_job_num(measured.get("input_tp"))
    input_lra = _loudnorm_job_num(measured.get("input_lra"))
    input_thresh = _loudnorm_job_num(
        measured.get("input_thresh"))
    measured_ok = True
    for key, value, low, high in (
            ("input_i", input_i, -70.0, 0.0),
            ("input_tp", input_tp, -70.0, 3.0),
            ("input_lra", input_lra, 0.0, 30.0),
            ("input_thresh", input_thresh, -70.0, 0.0)):
        if value is None or not (low <= value <= high):
            measured_ok = False
            add("loudnorm-job-bad-measured", "error",
                "measured %s %r is missing or outside "
                "%.0f..%.0f" % (key, measured.get(key),
                                low, high),
                "run the first loudnorm pass and record its "
                "measured_* values", "measured")
    if input_tp is not None and input_tp > 0:
        add("loudnorm-job-input-over", "warning",
            "input true peak %.2f dBTP is over full scale"
            % input_tp,
            "the source already clips between samples; "
            "normalising cannot un-clip it", "measured")
    decision = d.get("decision")
    decision = decision if isinstance(decision, dict) else {}
    mode = decision.get("mode")
    mode_ok = mode in LOUDNORM_JOB_MODES
    if not mode_ok:
        add("loudnorm-job-bad-mode", "error",
            "decision mode %r is not skip, linear or dynamic"
            % (mode,),
            "decide from the measurement: skip, linear or "
            "dynamic", "decision")
    gain = _loudnorm_job_num(decision.get("gain_db"))
    expected_gain = None
    if target_ok and input_i is not None:
        expected_gain = target_lufs - input_i
    predicted_peak = None
    if input_tp is not None and gain is not None:
        predicted_peak = input_tp + gain
    at_target = bool(
        target_ok and tp_ok and input_i is not None
        and input_tp is not None
        and abs(input_i - target_lufs)
        <= LOUDNORM_JOB_SKIP_TOL_LU
        and input_tp <= target_tp + LOUDNORM_JOB_PEAK_TOL_DB)
    linear_possible = bool(
        tp_ok and input_tp is not None
        and expected_gain is not None
        and input_tp + expected_gain
        <= target_tp + LOUDNORM_JOB_PEAK_TOL_DB)
    if mode_ok and measured_ok and target_ok:
        if mode == "skip" and not at_target:
            add("loudnorm-job-skip-not-at-target", "error",
                "skipped, but input %.2f LUFS / %.2f dBTP is "
                "not at the %.1f LUFS / %.1f dBTP target"
                % (input_i, input_tp, target_lufs, target_tp),
                "skip only an input already at target; "
                "otherwise normalise it", "decision")
        if mode != "skip" and at_target:
            add("loudnorm-job-needless-normalize", "warning",
                "input is already at target but mode is %s"
                % mode,
                "skip an at-target input instead of "
                "re-encoding it", "decision")
        if mode == "linear" and not linear_possible:
            add("loudnorm-job-linear-clips", "error",
                "linear gain %.2f dB puts the true peak at "
                "%.2f dBTP, past the %.1f ceiling"
                % (expected_gain, input_tp + expected_gain,
                   target_tp),
                "linear cannot reach this target without "
                "clipping: use dynamic, or lower the target",
                "decision")
        if mode == "dynamic" and linear_possible:
            add("loudnorm-job-dynamic-needless", "warning",
                "dynamic mode used although linear gain "
                "%.2f dB keeps the peak in bounds"
                % expected_gain,
                "prefer linear: dynamic changes the dynamics "
                "of the mix", "decision")
        if mode == "dynamic" and not str(
                decision.get("reason", "") or "").strip():
            add("loudnorm-job-dynamic-no-reason", "warning",
                "dynamic mode with no reason recorded",
                "record why linear was not possible",
                "decision")
    if mode_ok:
        if gain is None:
            add("loudnorm-job-no-gain", "error",
                "no gain is declared",
                "declare the gain the second pass applied "
                "(0 for a skip)", "gain")
        else:
            want = 0.0 if mode == "skip" else expected_gain
            if want is not None and abs(gain - want) \
                    > LOUDNORM_JOB_GAIN_TOL_DB:
                add("loudnorm-job-gain-math", "error",
                    "declared gain %.2f dB is not target "
                    "minus measured (%.2f dB)"
                    % (gain, want),
                    "the gain is arithmetic, not a guess: "
                    "target - input_i", "gain")
            if abs(gain) > LOUDNORM_JOB_GAIN_WARN_DB:
                add("loudnorm-job-huge-gain", "warning",
                    "gain %.1f dB is past the %.0f dB line"
                    % (gain, LOUDNORM_JOB_GAIN_WARN_DB),
                    "check the source was merely quiet, not "
                    "broken", "gain")
            if mode == "linear" and tp_ok \
                    and predicted_peak is not None \
                    and predicted_peak > target_tp \
                    + LOUDNORM_JOB_PEAK_TOL_DB:
                add("loudnorm-job-predicted-peak", "error",
                    "predicted output peak %.2f dBTP is past "
                    "the %.1f ceiling"
                    % (predicted_peak, target_tp),
                    "lower the gain or the target so the "
                    "peak stays in bounds", "gain")
    output = d.get("output")
    output = output if isinstance(output, dict) else {}
    out_lufs = _loudnorm_job_num(output.get("measured_lufs"))
    out_tp = _loudnorm_job_num(output.get("true_peak_db"))
    output_verified = False
    if mode_ok and mode == "skip":
        output_verified = at_target
        if out_lufs is not None and input_i is not None \
                and abs(out_lufs - input_i) \
                > LOUDNORM_JOB_SKIP_TOL_LU:
            add("loudnorm-job-skip-changed", "error",
                "skipped job ships %.2f LUFS, not the "
                "measured input %.2f LUFS"
                % (out_lufs, input_i),
                "a skip ships the input unchanged",
                "output")
            output_verified = False
    elif mode_ok:
        if not str(output.get("name", "") or "").strip() \
                or out_lufs is None or out_tp is None:
            add("loudnorm-job-no-output", "error",
                "no re-measured output is declared",
                "re-measure the normalised file and record "
                "its loudness and true peak", "output")
        elif target_ok and tp_ok:
            off = abs(out_lufs - target_lufs)
            if off > LOUDNORM_JOB_OUTPUT_WARN_LU:
                add("loudnorm-job-output-off-target", "error",
                    "output measures %.2f LUFS, %.2f LU off "
                    "the %.1f target"
                    % (out_lufs, off, target_lufs),
                    "the second pass missed: re-run it with "
                    "the measured values", "output")
            elif off > LOUDNORM_JOB_OUTPUT_TOL_LU:
                add("loudnorm-job-output-drift", "warning",
                    "output measures %.2f LUFS, %.2f LU off "
                    "the %.1f target"
                    % (out_lufs, off, target_lufs),
                    "close, but not on target: check the "
                    "measured values fed to pass two",
                    "output")
            else:
                output_verified = True
            if out_tp > target_tp + LOUDNORM_JOB_PEAK_TOL_DB:
                add("loudnorm-job-output-peak", "error",
                    "output true peak %.2f dBTP is past the "
                    "%.1f ceiling" % (out_tp, target_tp),
                    "the shipped file clips: lower the "
                    "ceiling or the gain", "output")
                output_verified = False
    status = d.get("status")
    status_ok = status in LOUDNORM_JOB_STATUSES
    if not status_ok:
        add("loudnorm-job-bad-status", "error",
            "status %r is not skipped, normalized or failed"
            % (status,),
            "report the job status honestly", "status")
    elif status == "failed":
        add("loudnorm-job-failed", "error",
            "the normalisation job failed",
            "fix the failure and re-run; never ship a "
            "failed job's output", "status")
    elif mode_ok:
        want_status = "skipped" if mode == "skip" \
            else "normalized"
        if status != want_status:
            add("loudnorm-job-status-mismatch", "error",
                "status %r does not match mode %r (want %r)"
                % (status, mode, want_status),
                "the status must say what was actually done",
                "status")
    complete = bool(film_ok and source_ok and duration_ok
                    and rate_ok and channels_ok and target_ok
                    and tp_ok and lra_ok and measured_ok
                    and mode_ok and gain is not None
                    and status_ok)
    return findings, complete, output_verified, \
        expected_gain, predicted_peak


def _loudnorm_job_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; acceptance never waives completeness or the
    verified-output line."""
    raw_codes = {f["code"] for f in raw}
    waived = []
    extra = []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("loudnorm-job-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("loudnorm-job-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "job" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _loudnorm_job_evaluate(d):
    raw, complete, verified, expected, predicted = \
        _loudnorm_job_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _loudnorm_job_apply_accepted(raw, accepted)
    return final, waived, complete, verified, expected, \
        predicted


def _loudnorm_job_findings(d):
    return _loudnorm_job_evaluate(d)[0]


def _loudnorm_job_normalise(d):
    """Normalise a raw loudnorm-job dict into the plan's
    stored shape; findings are computed from this shape."""
    if not isinstance(d, dict):
        raise ValueError("loudnorm_job must be a dict")

    def sub(key, fields):
        value = d.get(key)
        value = value if isinstance(value, dict) else {}
        return {f: value.get(f) for f in fields}

    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": sub("film", ("name",)),
        "source": sub("source", ("name", "duration_s",
                                 "sample_rate", "channels")),
        "target": sub("target", ("lufs", "true_peak_db",
                                 "lra")),
        "measured": sub("measured", ("input_i", "input_tp",
                                     "input_lra",
                                     "input_thresh")),
        "decision": sub("decision", ("mode", "gain_db",
                                     "reason")),
        "output": sub("output", ("name", "measured_lufs",
                                 "true_peak_db")),
        "status": d.get("status"),
        "accepted": accepted}


def loudnorm_job_plan(d):
    """Plan the loudnorm-job gate for one normalisation job
    (ffmpeg-normalize model: two-pass EBU R128, skip if at
    target, honest status — model + contract only, no code
    copied).

    ``d`` is a dict: {"film": {"name"}, "source": {"name",
    "duration_s", "sample_rate", "channels"}, "target":
    {"lufs", "true_peak_db", "lra"}, "measured": {"input_i",
    "input_tp", "input_lra", "input_thresh"}, "decision":
    {"mode": "skip"|"linear"|"dynamic", "gain_db", "reason"},
    "output": {"name", "measured_lufs", "true_peak_db"},
    "status": "skipped"|"normalized"|"failed", "accepted":
    [{"code", "reason"}]}. The target must sit in -23..-9
    LUFS (outside the -16..-14 publish band warns) with a
    true-peak ceiling at or below -1.0 dBTP; the first pass
    must have measured the input; skip is honest only at
    target, linear only when the gain keeps the peak in
    bounds, dynamic needlessly warns; the gain must be
    target minus measured; the shipped output must be
    re-measured within 0.5 LU of target (warns to 1.0 LU,
    blocks past it) with its peak in bounds, or a skip must
    ship the input unchanged; and the status must match the
    mode. ``loudnorm_job_ready`` needs zero errors AND
    completeness AND a verified output (or proven skip).

    This gate checks the declared job record; it does not
    run loudnorm itself (film_audio.loudnorm_*_command and
    audio_v25.loudness_normalise do that). The demo job is
    measured off synthesised samples by a probe — RMS-based
    loudness with the +0.7 dB K-weighting offset, segment
    loudness range, gain applied to the samples and the
    output re-measured — not a full BS.1770 meter.
    """
    normalised = _loudnorm_job_normalise(d)
    findings, waived, complete, verified, expected, \
        predicted = _loudnorm_job_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "loudnorm_job", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "loudnorm_job_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "output_verified": verified,
        "expected_gain_db": (round(expected, 4)
                             if expected is not None
                             else None),
        "predicted_peak_db": (round(predicted, 4)
                              if predicted is not None
                              else None)})
    return normalised


def loudnorm_job_check(plan):
    """Validate a :func:`loudnorm_job_plan` dict; findings
    are re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "loudnorm_job":
        raise ValueError("not a loudnorm_job_plan dict")
    findings, waived, complete, verified, expected, \
        predicted = _loudnorm_job_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "loudnorm_job_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "output_verified": verified,
            "expected_gain_db": (round(expected, 4)
                                 if expected is not None
                                 else None),
            "predicted_peak_db": (round(predicted, 4)
                                  if predicted is not None
                                  else None),
            "coverage": loudnorm_job_coverage()}


def loudnorm_job_report(plan):
    """Gate result + per-code counts for one loudnorm job."""
    result = loudnorm_job_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = loudnorm_job_text(plan)
    return result


def loudnorm_job_text(plan):
    """One-line summary + one line per finding."""
    result = loudnorm_job_check(plan)
    lines = ["loudnorm_job: %d error(s), %d warning(s), "
             "loudnorm_job_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["loudnorm_job_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def loudnorm_job_coverage():
    """The six loudnorm-job guarantees, all enforced, plus
    the honest pipeline coverage behind them: the gate
    checks the declared target, the first-pass measurement,
    the skip/linear/dynamic decision, the gain arithmetic,
    the re-measured output and the status. It does not run
    loudnorm (film_audio / audio_v25 do) and it does not
    judge mix health (audio_health does)."""
    return {"total": len(LOUDNORM_JOB_GUARANTEES),
            "enforced": len(LOUDNORM_JOB_GUARANTEES),
            "guarantees": [g[0]
                           for g in LOUDNORM_JOB_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, source and EBU R128 target "
                 "declared"},
                {"stage": "measured", "status": "covered",
                 "note": "first-pass input_i/tp/lra/thresh "
                 "recorded"},
                {"stage": "decision", "status": "covered",
                 "note": "skip only at target, linear only "
                 "when the peak stays in bounds"},
                {"stage": "gain", "status": "covered",
                 "note": "gain is target minus measured"},
                {"stage": "output", "status": "covered",
                 "note": "shipped output re-measured on "
                 "target, or a proven skip"},
                {"stage": "status", "status": "covered",
                 "note": "status matches the mode"},
                {"stage": "run", "status": "new",
                 "note": "the gate trusts the job record; "
                 "running loudnorm is film_audio / "
                 "audio_v25"},
                {"stage": "health", "status": "new",
                 "note": "mix health (clipping, DC, "
                 "silence, balance) is audio_health"}]}


# --- tiled-upscale gate (Real-ESRGAN model, from scratch) -------
# A tiled upscale job is shippable only when it proves itself:
# the film, source and model are declared; the output geometry
# is exactly source x scale; the tiling actually covers the
# frame (the measured tile count is the ceil-division count,
# no pixel left uncovered); the tile pad (the overlap each
# tile borrows from its neighbours, Real-ESRGAN's tile_pad)
# is present but never half the tile; the seams where tiles
# meet were measured against a whole-frame upscale and stay
# invisible; and the status says the job completed.
# Real-ESRGAN's tile / tile_pad / pre_pad / outscale idea, as
# a contract: model + contract only, no code copied (BSD-3,
# STUDIED 355). Distinct from film_composite's resolution
# plan (never upscales a master): this gate judges an
# upscale job record before the enlarged frame is trusted.
TILED_UPSCALE_GUARANTEES = (
    ("declared", "the film, source frame and upscale model "
     "are declared"),
    ("geometry", "the output is exactly source size times "
     "the scale"),
    ("tiling", "the tiles cover the whole frame, counted "
     "by ceil division"),
    ("overlap", "each tile borrows a sane pad from its "
     "neighbours"),
    ("seams", "the tile seams were measured and stay "
     "invisible"),
    ("output", "no pixel is uncovered and the job "
     "completed"),
)

TILED_UPSCALE_STATUSES = ("completed", "failed")
# Netscale beyond this hallucinates more than it restores.
TILED_UPSCALE_SCALE_MAX = 4.0
# A tile smaller than this spends its life on pad overhead.
TILED_UPSCALE_TILE_MIN = 64
# Below this pad the seam has nothing to blend with (warns);
# at half the tile the pad is the tile (blocks).
TILED_UPSCALE_PAD_WARN = 8
TILED_UPSCALE_PRE_PAD_MAX = 64
# Seam difference vs a whole-frame upscale, in 0..255 units:
# invisible at or below the warn line, broken past the max.
TILED_UPSCALE_SEAM_WARN = 2.0
TILED_UPSCALE_SEAM_MAX = 8.0
# Whole-frame (tile=0) past this source size risks the
# memory wall tiling exists to avoid: it warns.
TILED_UPSCALE_LARGE_SOURCE = 1024
# One upscaled tile wider than this defeats the tiling.
TILED_UPSCALE_TILE_OUT_WARN = 2048


def _tiled_upscale_num(value):
    """A JSON number as a float, or None for anything else."""
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _tiled_upscale_raw_findings(d):
    """Raw findings before acceptance, plus completeness,
    whether the output is verified (tiles counted, seams
    invisible, nothing uncovered, geometry exact), the
    expected tile count and the expected output size."""
    import math as _math
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}

    def sub(key):
        value = d.get(key)
        return value if isinstance(value, dict) else {}

    film, source, model = sub("film"), sub("source"), sub("model")
    tiling, output, measured = (sub("tiling"), sub("output"),
                                sub("measured"))
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("tiled-upscale-no-film", "error",
            "no film name is declared",
            "name the film this upscale belongs to", "declared")
    source_ok = bool(str(source.get("name", "") or "").strip())
    if not source_ok:
        add("tiled-upscale-no-source", "error",
            "no source frame is declared",
            "name the frame being upscaled", "declared")
    sw = _tiled_upscale_num(source.get("width"))
    sh = _tiled_upscale_num(source.get("height"))
    size_ok = bool(sw and sh and sw > 0 and sh > 0
                   and sw == int(sw) and sh == int(sh))
    if not size_ok:
        add("tiled-upscale-bad-source-size", "error",
            "source size %sx%s is not a positive whole size"
            % (source.get("width"), source.get("height")),
            "declare the source width and height in pixels",
            "declared")
    model_ok = bool(str(model.get("name", "") or "").strip())
    if not model_ok:
        add("tiled-upscale-no-model", "error",
            "no upscale model is declared",
            "name the model (or the local resampler) that ran",
            "declared")
    scale = _tiled_upscale_num(model.get("scale"))
    scale_ok = bool(scale and 1.0 < scale
                    <= TILED_UPSCALE_SCALE_MAX)
    if not scale_ok:
        add("tiled-upscale-bad-scale", "error",
            "scale %s is outside 1..%s"
            % (model.get("scale"), TILED_UPSCALE_SCALE_MAX),
            "upscale by more than 1 and at most %s"
            % TILED_UPSCALE_SCALE_MAX, "geometry")
    expected_out = None
    geometry_ok = False
    if size_ok and scale_ok:
        expected_out = [int(round(sw * scale)),
                        int(round(sh * scale))]
        ow = _tiled_upscale_num(output.get("width"))
        oh = _tiled_upscale_num(output.get("height"))
        geometry_ok = bool(ow == expected_out[0]
                           and oh == expected_out[1])
        if not geometry_ok:
            add("tiled-upscale-output-size", "error",
                "output %sx%s is not source x scale %sx%s"
                % (output.get("width"), output.get("height"),
                   expected_out[0], expected_out[1]),
                "the shipped frame must be exactly source "
                "times scale", "geometry")
    tile = _tiled_upscale_num(tiling.get("tile"))
    tile_ok = bool(tile is not None and tile >= 0
                   and tile == int(tile)
                   and (tile == 0
                        or tile >= TILED_UPSCALE_TILE_MIN))
    if not tile_ok:
        add("tiled-upscale-bad-tile", "error",
            "tile %s is not 0 (whole frame) or at least %d"
            % (tiling.get("tile"), TILED_UPSCALE_TILE_MIN),
            "tile at %d or more, or 0 for a whole-frame job"
            % TILED_UPSCALE_TILE_MIN, "tiling")
    expected_tiles = None
    tiles_ok = False
    if size_ok and tile_ok:
        if tile == 0:
            expected_tiles = 1
            if max(sw, sh) > TILED_UPSCALE_LARGE_SOURCE:
                add("tiled-upscale-no-tiling-large", "warning",
                    "whole-frame upscale of a %dx%d source "
                    "risks the memory wall" % (sw, sh),
                    "tile large sources; that is what tiling "
                    "is for", "tiling")
        else:
            expected_tiles = int(_math.ceil(sw / tile)
                                 * _math.ceil(sh / tile))
            if scale_ok and tile * scale \
                    > TILED_UPSCALE_TILE_OUT_WARN:
                add("tiled-upscale-tile-output-large", "warning",
                    "one tile upscales to %d px wide, past %d"
                    % (tile * scale,
                       TILED_UPSCALE_TILE_OUT_WARN),
                    "smaller tiles keep the memory win",
                    "tiling")
        tiles = _tiled_upscale_num(measured.get("tiles"))
        tiles_ok = bool(tiles is not None
                        and tiles == expected_tiles)
        if not tiles_ok:
            add("tiled-upscale-tile-count", "error",
                "measured %s tiles, the frame needs %d"
                % (measured.get("tiles"), expected_tiles),
                "every ceil-division tile must actually run",
                "tiling")
    pad = _tiled_upscale_num(tiling.get("tile_pad"))
    pre_pad = _tiled_upscale_num(tiling.get("pre_pad"))
    pad_ok = bool(pad is not None and pad >= 0
                  and pad == int(pad)
                  and pre_pad is not None and pre_pad >= 0
                  and pre_pad <= TILED_UPSCALE_PRE_PAD_MAX
                  and (not tile_ok or tile == 0
                       or pad * 2 < tile))
    if not pad_ok:
        add("tiled-upscale-bad-pad", "error",
            "tile_pad %s / pre_pad %s is not a sane overlap "
            "for tile %s" % (tiling.get("tile_pad"),
                             tiling.get("pre_pad"),
                             tiling.get("tile")),
            "pad at least 0 and under half the tile; "
            "pre_pad at most %d" % TILED_UPSCALE_PRE_PAD_MAX,
            "overlap")
    elif tile_ok and tile > 0 and pad < TILED_UPSCALE_PAD_WARN:
        add("tiled-upscale-small-pad", "warning",
            "tile_pad %d leaves the seam almost nothing to "
            "blend with" % pad,
            "pad %d or more hides the seam"
            % TILED_UPSCALE_PAD_WARN, "overlap")
    seam = _tiled_upscale_num(measured.get("seam_max"))
    seam_ok = bool(seam is not None and 0 <= seam
                   <= TILED_UPSCALE_SEAM_WARN)
    if seam is None or seam < 0:
        add("tiled-upscale-no-seam-measure", "error",
            "the tile seams were never measured",
            "measure the seam against a whole-frame upscale",
            "seams")
    elif seam > TILED_UPSCALE_SEAM_MAX:
        add("tiled-upscale-seam-broken", "error",
            "seam difference %.2f is past %.1f: the tile "
            "grid shows" % (seam, TILED_UPSCALE_SEAM_MAX),
            "more pad, or a model that respects its borders",
            "seams")
    elif seam > TILED_UPSCALE_SEAM_WARN:
        add("tiled-upscale-seam-visible", "warning",
            "seam difference %.2f is past the invisible "
            "line %.1f" % (seam, TILED_UPSCALE_SEAM_WARN),
            "more pad usually closes the seam", "seams")
    uncovered = _tiled_upscale_num(
        measured.get("uncovered_pixels"))
    uncovered_ok = bool(uncovered is not None
                        and uncovered == 0)
    if uncovered is None:
        add("tiled-upscale-no-coverage-measure", "error",
            "pixel coverage was never measured",
            "count the output pixels no tile wrote", "output")
    elif uncovered != 0:
        add("tiled-upscale-uncovered-pixels", "error",
            "%d output pixels were written by no tile"
            % uncovered,
            "the tiles must tile: no gaps, no leftovers",
            "output")
    status = d.get("status")
    status_ok = status in TILED_UPSCALE_STATUSES
    if not status_ok:
        add("tiled-upscale-bad-status", "error",
            "status %r is not one of %s"
            % (status, TILED_UPSCALE_STATUSES),
            "report completed or failed, honestly", "output")
    elif status != "completed":
        add("tiled-upscale-not-completed", "error",
            "the upscale job did not complete",
            "a failed job ships nothing", "output")
    complete = bool(film_ok and source_ok and size_ok
                    and model_ok and scale_ok and tile_ok
                    and pad_ok and seam is not None
                    and uncovered is not None and status_ok)
    verified = bool(geometry_ok and tiles_ok and seam_ok
                    and uncovered_ok
                    and status == "completed")
    return findings, complete, verified, expected_tiles, \
        expected_out


def _tiled_upscale_apply_accepted(raw, accepted):
    """Waive raw findings whose exact code is accepted with a
    reason; acceptance never waives completeness or the
    verified-output line."""
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("tiled-upscale-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("tiled-upscale-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "job" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _tiled_upscale_evaluate(d):
    raw, complete, verified, tiles, out = \
        _tiled_upscale_raw_findings(d)
    accepted = d.get("accepted")
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _tiled_upscale_apply_accepted(raw, accepted)
    return final, waived, complete, verified, tiles, out


def _tiled_upscale_findings(d):
    return _tiled_upscale_evaluate(d)[0]


def _tiled_upscale_normalise(d):
    """Normalise a raw tiled-upscale dict into the plan's
    stored shape; findings are computed from this shape."""
    if not isinstance(d, dict):
        raise ValueError("tiled_upscale must be a dict")

    def sub(key, fields):
        value = d.get(key)
        value = value if isinstance(value, dict) else {}
        return {f: value.get(f) for f in fields}

    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {
        "film": sub("film", ("name",)),
        "source": sub("source", ("name", "width", "height")),
        "model": sub("model", ("name", "scale")),
        "tiling": sub("tiling", ("tile", "tile_pad",
                                 "pre_pad")),
        "output": sub("output", ("name", "width", "height")),
        "measured": sub("measured", ("tiles", "seam_max",
                                     "uncovered_pixels")),
        "status": d.get("status"),
        "accepted": accepted}


def tiled_upscale_plan(d):
    """Plan the tiled-upscale gate for one upscale job
    (Real-ESRGAN model: tile / tile_pad / pre_pad /
    outscale — model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "source": {"name",
    "width", "height"}, "model": {"name", "scale"},
    "tiling": {"tile", "tile_pad", "pre_pad"}, "output":
    {"name", "width", "height"}, "measured": {"tiles",
    "seam_max", "uncovered_pixels"}, "status":
    "completed"|"failed", "accepted": [{"code", "reason"}]}.
    The output must be exactly source x scale (scale in
    1..4); tile is 0 (whole frame, warns on large sources)
    or at least 64; the measured tile count must be the
    ceil-division count; tile_pad must stay under half the
    tile (under 8 warns); the seam difference against a
    whole-frame upscale must be measured (past 2.0 warns,
    past 8.0 blocks); no output pixel may be uncovered;
    and the job must have completed.
    ``tiled_upscale_ready`` needs zero errors AND
    completeness AND a verified output (exact geometry,
    counted tiles, invisible seams, full coverage).

    This gate checks the declared job record; it does not
    run a model itself. The demo job is measured off a
    synthesised frame by a probe — a real tiled Lanczos
    upscale with pad borrowing, seams measured against the
    whole-frame upscale — not a neural model.
    """
    normalised = _tiled_upscale_normalise(d)
    findings, waived, complete, verified, tiles, out = \
        _tiled_upscale_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "tiled_upscale", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "tiled_upscale_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "output_verified": verified,
        "expected_tiles": tiles,
        "expected_output": out})
    return normalised


def tiled_upscale_check(plan):
    """Validate a :func:`tiled_upscale_plan` dict; findings
    are re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "tiled_upscale":
        raise ValueError("not a tiled_upscale_plan dict")
    findings, waived, complete, verified, tiles, out = \
        _tiled_upscale_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "tiled_upscale_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "output_verified": verified,
            "expected_tiles": tiles,
            "expected_output": out,
            "coverage": tiled_upscale_coverage()}


def tiled_upscale_report(plan):
    """Gate result + per-code counts for one upscale job."""
    result = tiled_upscale_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = tiled_upscale_text(plan)
    return result


def tiled_upscale_text(plan):
    """One-line summary + one line per finding."""
    result = tiled_upscale_check(plan)
    lines = ["tiled_upscale: %d error(s), %d warning(s), "
             "tiled_upscale_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["tiled_upscale_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def tiled_upscale_coverage():
    """The six tiled-upscale guarantees, all enforced, plus
    the honest pipeline coverage behind them: the gate
    checks the declared model, the exact output geometry,
    the ceil-division tile count, the pad overlap, the
    measured seams and the pixel coverage. It does not run
    a neural model and it does not judge whether the
    upscale looks good — only that the job record proves
    the frame was covered, seamed invisibly and shipped
    at the promised size."""
    return {"total": len(TILED_UPSCALE_GUARANTEES),
            "enforced": len(TILED_UPSCALE_GUARANTEES),
            "guarantees": [g[0]
                           for g in TILED_UPSCALE_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, source frame and model "
                 "declared"},
                {"stage": "geometry", "status": "covered",
                 "note": "output is exactly source x scale"},
                {"stage": "tiling", "status": "covered",
                 "note": "measured tiles = ceil-division "
                 "count"},
                {"stage": "overlap", "status": "covered",
                 "note": "tile_pad present, under half "
                 "the tile"},
                {"stage": "seams", "status": "covered",
                 "note": "seam measured against whole-frame "
                 "upscale"},
                {"stage": "output", "status": "covered",
                 "note": "no uncovered pixels, job "
                 "completed"},
                {"stage": "run", "status": "new",
                 "note": "the gate trusts the job record; "
                 "running a model is the upscaler's job"},
                {"stage": "look", "status": "new",
                 "note": "whether the upscale looks good "
                 "is a human / critic call"}]}


# --- palette gate (color-analysis-tool model, from scratch) -------
# A palette is shippable only when it proves itself in OKLab:
# film and palette declared; 3-8 named colours with valid hex,
# known roles (background, text and accent all present) and
# shares summing to 1; every pair perceptually distinct in
# OKLab (closest pair under 0.06 blocks, under 0.10 warns);
# text on background clears WCAG 4.5:1 and accent on
# background clears 3:1 (reusing contrast_ratio); the OKLab
# lightness spread is wide enough to read as hierarchy; and
# the measured shares from the actual frame match the declared
# shares (past 0.03 warns, past 0.06 blocks) — a palette on
# paper that the frame does not use ships nothing.
# color-analysis-tool's OKLab palette + contrast idea, as a
# contract: model + contract only, no code copied (MIT,
# STUDIED 362). Distinct from design_v23 harmony palettes
# (generates palettes) and the low_contrast storyboard rule
# (one text layer): this gate judges a whole declared palette
# against the frame that claims to use it.
PALETTE_GUARANTEES = (
    ("declared", "the film and palette are declared"),
    ("roles", "3-8 colours, background/text/accent present"),
    ("shares", "declared shares are positive and sum to 1"),
    ("distinct", "every pair is distinct in OKLab"),
    ("contrast", "text and accent clear contrast on background"),
    ("measured", "measured frame shares match the palette"),
)

PALETTE_ROLES = ("background", "text", "accent", "secondary",
                 "highlight")
PALETTE_MIN_COLORS = 3
PALETTE_MAX_COLORS = 8
PALETTE_SHARE_TOL = 0.02
PALETTE_DISTINCT_MIN = 0.06
PALETTE_DISTINCT_WARN = 0.10
PALETTE_TEXT_CONTRAST_MIN = 4.5
PALETTE_ACCENT_CONTRAST_MIN = 3.0
PALETTE_SPREAD_MIN = 0.30
PALETTE_SPREAD_WARN = 0.45
PALETTE_MEASURED_WARN = 0.03
PALETTE_MEASURED_MAX = 0.06


def palette_oklab(hex_color):
    """sRGB ``#RRGGBB`` to OKLab (L, a, b), Bjorn Ottosson's
    matrices; raises ValueError on a bad hex string."""
    r, g, b = _parse_hex(hex_color)

    def lin(v):
        s = v / 255.0
        return s / 12.92 if s <= 0.04045 \
            else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = lin(r), lin(g), lin(b)
    l = 0.4122214708 * r + 0.5363325363 * g \
        + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g \
        + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g \
        + 0.6299787005 * b
    l, m, s = l ** (1 / 3), m ** (1 / 3), s ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m
            - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m
            + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m
            - 0.8086757660 * s)


def _palette_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _palette_colors(d):
    palette = d.get("palette") if isinstance(d, dict) else None
    colors = palette.get("colors") \
        if isinstance(palette, dict) else None
    if not isinstance(colors, list):
        return []
    return [c if isinstance(c, dict) else {} for c in colors]


def _palette_raw_findings(d):
    """Raw findings, completeness, verified flag, and the
    measured facts (closest OKLab pair, contrasts, spread,
    worst measured deviation)."""
    import math as _math
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    palette = d.get("palette") \
        if isinstance(d.get("palette"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("palette-no-film", "error",
            "no film name is declared",
            "name the film this palette belongs to", "declared")
    name_ok = bool(str(palette.get("name", "") or "").strip())
    if not name_ok:
        add("palette-no-name", "error",
            "no palette name is declared",
            "name the palette so frames can cite it", "declared")
    colors = _palette_colors(d)
    count_ok = PALETTE_MIN_COLORS <= len(colors) \
        <= PALETTE_MAX_COLORS
    if not count_ok:
        add("palette-color-count", "error",
            "%d colours, a palette carries %d-%d"
            % (len(colors), PALETTE_MIN_COLORS,
               PALETTE_MAX_COLORS),
            "declare %d-%d colours" % (PALETTE_MIN_COLORS,
                                       PALETTE_MAX_COLORS),
            "roles")
    names = [str(c.get("name", "") or "").strip()
             for c in colors]
    names_ok = bool(colors) and all(names) \
        and len(set(names)) == len(names)
    if colors and not names_ok:
        add("palette-color-names", "error",
            "colour names are missing or duplicated: %s"
            % (names,),
            "give every colour one unique name", "roles")
    roles = [c.get("role") for c in colors]
    roles_ok = all(r in PALETTE_ROLES for r in roles) \
        and all(r in roles for r in
                ("background", "text", "accent"))
    if colors and not roles_ok:
        add("palette-roles", "error",
            "roles %s miss background/text/accent or carry "
            "an unknown role" % (roles,),
            "roles come from %s with background, text and "
            "accent present" % (PALETTE_ROLES,), "roles")
    labs = {}
    hex_ok = bool(colors)
    for c, name in zip(colors, names):
        try:
            labs[name] = palette_oklab(c.get("hex"))
        except (ValueError, TypeError, AttributeError):
            hex_ok = False
    if colors and not hex_ok:
        add("palette-bad-hex", "error",
            "a colour hex is not #RRGGBB: %s"
            % ([c.get("hex") for c in colors],),
            "declare every colour as #RRGGBB", "roles")
    shares = [_palette_num(c.get("share")) for c in colors]
    shares_ok = bool(colors) and all(
        s is not None and 0 < s <= 1 for s in shares) \
        and abs(sum(s for s in shares if s is not None) - 1.0) \
        <= PALETTE_SHARE_TOL
    if colors and not shares_ok:
        add("palette-shares", "error",
            "shares %s are not positive parts of 1"
            % (shares,),
            "shares must be positive and sum to 1", "shares")
    closest = None
    distinct_ok = False
    if hex_ok and names_ok and len(colors) >= 2:
        pairs = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = labs[names[i]], labs[names[j]]
                dist = _math.sqrt(sum((x - y) ** 2
                                      for x, y in zip(a, b)))
                pairs.append((dist, names[i], names[j]))
        closest = min(pairs)
        distinct_ok = closest[0] >= PALETTE_DISTINCT_WARN
        if closest[0] < PALETTE_DISTINCT_MIN:
            add("palette-colors-too-close", "error",
                "%s and %s are %.3f apart in OKLab, under "
                "%.2f: one colour wearing two names"
                % (closest[1], closest[2], closest[0],
                   PALETTE_DISTINCT_MIN),
                "merge them or move one until the eye can "
                "tell them apart", "distinct")
        elif closest[0] < PALETTE_DISTINCT_WARN:
            add("palette-colors-close", "warning",
                "%s and %s are only %.3f apart in OKLab"
                % (closest[1], closest[2], closest[0]),
                "%.2f or more reads as two colours"
                % PALETTE_DISTINCT_WARN, "distinct")
    by_role = {}
    for c in colors:
        by_role.setdefault(c.get("role"), c)
    contrasts = {}
    contrast_ok = False
    if hex_ok and all(r in by_role for r in
                      ("background", "text", "accent")):
        bg = by_role["background"]["hex"]
        contrasts["text"] = contrast_ratio(
            by_role["text"]["hex"], bg)
        contrasts["accent"] = contrast_ratio(
            by_role["accent"]["hex"], bg)
        contrast_ok = contrasts["text"] \
            >= PALETTE_TEXT_CONTRAST_MIN \
            and contrasts["accent"] \
            >= PALETTE_ACCENT_CONTRAST_MIN
        if contrasts["text"] < PALETTE_TEXT_CONTRAST_MIN:
            add("palette-text-contrast", "error",
                "text on background is %.2f:1, under %.1f:1"
                % (contrasts["text"],
                   PALETTE_TEXT_CONTRAST_MIN),
                "lighten the text or darken the background",
                "contrast")
        if contrasts["accent"] < PALETTE_ACCENT_CONTRAST_MIN:
            add("palette-accent-contrast", "error",
                "accent on background is %.2f:1, under %.1f:1"
                % (contrasts["accent"],
                   PALETTE_ACCENT_CONTRAST_MIN),
                "the accent must survive on the background",
                "contrast")
    spread = None
    spread_ok = False
    if hex_ok and labs:
        lightness = [lab[0] for lab in labs.values()]
        spread = max(lightness) - min(lightness)
        spread_ok = spread >= PALETTE_SPREAD_WARN
        if spread < PALETTE_SPREAD_MIN:
            add("palette-flat-lightness", "error",
                "OKLab lightness spread %.3f is under %.2f: "
                "no hierarchy" % (spread, PALETTE_SPREAD_MIN),
                "a palette needs a dark and a light end",
                "contrast")
        elif spread < PALETTE_SPREAD_WARN:
            add("palette-narrow-lightness", "warning",
                "OKLab lightness spread %.3f is narrow"
                % spread,
                "%.2f or more reads as hierarchy"
                % PALETTE_SPREAD_WARN, "contrast")
    worst_dev = None
    measured_ok = False
    measured_present = bool(names) and all(
        _palette_num(measured.get(n)) is not None
        for n in names)
    if colors and not measured_present:
        add("palette-no-measured", "error",
            "measured frame shares are missing for %s"
            % ([n for n in names
                if _palette_num(measured.get(n)) is None],),
            "measure the frame: count pixels per colour",
            "measured")
    elif measured_present and shares_ok:
        devs = [(abs(measured[n] - s), n)
                for n, s in zip(names, shares)]
        worst_dev = max(devs)
        measured_ok = worst_dev[0] <= PALETTE_MEASURED_WARN
        for dev, n in devs:
            if dev > PALETTE_MEASURED_MAX:
                add("palette-measured-off", "error",
                    "%s measures %.3f of the frame, declared "
                    "%.3f" % (n, measured[n],
                              shares[names.index(n)]),
                    "the frame does not use the declared "
                    "palette", "measured")
            elif dev > PALETTE_MEASURED_WARN:
                add("palette-measured-drift", "warning",
                    "%s measures %.3f of the frame, declared "
                    "%.3f" % (n, measured[n],
                              shares[names.index(n)]),
                    "drift past %.2f stops being the palette"
                    % PALETTE_MEASURED_WARN, "measured")
    complete = bool(film_ok and name_ok and count_ok
                    and names_ok and roles_ok and hex_ok
                    and shares_ok and measured_present)
    verified = bool(distinct_ok and contrast_ok and spread_ok
                    and measured_ok)
    facts = {"closest_pair": list(closest) if closest else None,
             "contrasts": contrasts,
             "lightness_spread": spread,
             "worst_measured_deviation":
                 list(worst_dev) if worst_dev else None}
    return findings, complete, verified, facts


def _palette_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("palette-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("palette-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "palette" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _palette_evaluate(d):
    raw, complete, verified, facts = _palette_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _palette_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _palette_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("palette must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    palette = d.get("palette") \
        if isinstance(d.get("palette"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    colors = []
    for c in _palette_colors(d):
        colors.append({"name": c.get("name"),
                       "hex": c.get("hex"),
                       "role": c.get("role"),
                       "share": c.get("share")})
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "palette": {"name": palette.get("name"),
                        "colors": colors},
            "measured": dict(measured),
            "accepted": accepted}


def palette_plan(d):
    """Plan the palette gate for one declared palette
    (color-analysis-tool model: OKLab palette + contrast —
    model + contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "palette": {"name",
    "colors": [{"name", "hex", "role", "share"}]},
    "measured": {colour_name: frame_share}, "accepted":
    [{"code", "reason"}]}. 3-8 colours with background, text
    and accent present; shares positive, summing to 1; the
    closest pair at least 0.06 apart in OKLab (under 0.10
    warns); text/background contrast at least 4.5:1, accent
    at least 3:1; lightness spread at least 0.30 (under 0.45
    warns); measured frame shares within 0.06 of declared
    (past 0.03 warns). ``palette_ready`` needs zero errors
    AND completeness AND verification (distinct, contrast,
    spread and measured all past their warn lines).

    The gate computes OKLab and contrast itself from the
    hex values; the demo's measured shares are counted off
    a synthesised frame pixel by pixel.
    """
    normalised = _palette_normalise(d)
    findings, waived, complete, verified, facts = \
        _palette_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "palette", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "palette_ready": errors == 0 and complete and verified,
        "complete": complete, "palette_verified": verified,
        "facts": facts})
    return normalised


def palette_check(plan):
    """Validate a :func:`palette_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "palette":
        raise ValueError("not a palette_plan dict")
    findings, waived, complete, verified, facts = \
        _palette_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "palette_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "palette_verified": verified, "facts": facts,
            "coverage": palette_coverage()}


def palette_report(plan):
    """Gate result + per-code counts for one palette."""
    result = palette_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = palette_text(plan)
    return result


def palette_text(plan):
    """One-line summary + one line per finding."""
    result = palette_check(plan)
    lines = ["palette: %d error(s), %d warning(s), "
             "palette_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["palette_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def palette_coverage():
    """The six palette guarantees, all enforced, plus the
    honest pipeline coverage behind them: the gate computes
    OKLab distinctness, WCAG contrast and lightness spread
    from the hex values itself and judges the measured
    frame shares against the declared ones. It does not
    extract a palette from an image and it does not judge
    whether the palette is beautiful — only that it is
    distinct, readable and actually used."""
    return {"total": len(PALETTE_GUARANTEES),
            "enforced": len(PALETTE_GUARANTEES),
            "guarantees": [g[0] for g in PALETTE_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and palette declared"},
                {"stage": "roles", "status": "covered",
                 "note": "background/text/accent present"},
                {"stage": "shares", "status": "covered",
                 "note": "shares positive, sum to 1"},
                {"stage": "distinct", "status": "covered",
                 "note": "closest OKLab pair measured"},
                {"stage": "contrast", "status": "covered",
                 "note": "WCAG text/accent contrast + "
                 "lightness spread"},
                {"stage": "measured", "status": "covered",
                 "note": "frame shares vs declared shares"},
                {"stage": "extract", "status": "new",
                 "note": "extracting a palette from an image "
                 "is the analyser's job"},
                {"stage": "taste", "status": "new",
                 "note": "whether it is beautiful is a human "
                 "/ critic call"}]}


# --- panorama stitch gate (stitching model, from scratch) -------
# A stitched panorama plate is shippable only when it proves
# itself: film and panorama declared with real geometry; at
# least two uniquely named sources placed inside the plate;
# consecutive sources overlap enough to align (under 15% of
# the narrower source blocks, under 25% warns); every seam
# carries a measured reprojection error (past 1 px warns,
# past 3 px blocks) and a measured seam difference (past 4
# warns, past 12 blocks) with a real blend width (under 4 px
# blocks, under 16 px warns); the placed sources actually
# cover the plate (union area computed by the gate itself,
# uncovered pixels block); and the job completed.
# OpenStitching/stitching's panorama + seam-QA idea, as a
# contract: model + contract only, no code copied (Apache-2.0,
# STUDIED 372). Distinct from the tiled-upscale gate (tiles of
# one frame) and film_camera moves: this gate judges several
# source frames placed into one plate and the seams between
# them.
STITCH_GUARANTEES = (
    ("declared", "the film and panorama are declared"),
    ("sources", "2+ named sources placed inside the plate"),
    ("overlap", "consecutive sources overlap enough to align"),
    ("alignment", "seam reprojection error is measured, small"),
    ("seams", "seam difference measured, blend width real"),
    ("output", "sources cover the plate, job completed"),
)

STITCH_STATUSES = ("completed", "failed")
STITCH_MIN_SOURCES = 2
STITCH_OVERLAP_MIN = 0.15
STITCH_OVERLAP_WARN = 0.25
STITCH_REPROJ_WARN_PX = 1.0
STITCH_REPROJ_MAX_PX = 3.0
STITCH_SEAM_DIFF_WARN = 4.0
STITCH_SEAM_DIFF_MAX = 12.0
STITCH_BLEND_MIN_PX = 4
STITCH_BLEND_WARN_PX = 16
STITCH_COVERAGE_MIN = 0.999


def _stitch_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _stitch_sources(d):
    sources = d.get("sources") if isinstance(d, dict) else None
    if not isinstance(sources, list):
        return []
    return [s if isinstance(s, dict) else {} for s in sources]


def _stitch_seams(d):
    seams = d.get("seams") if isinstance(d, dict) else None
    if not isinstance(seams, list):
        return []
    return [s if isinstance(s, dict) else {} for s in seams]


def stitch_coverage_fraction(sources, width, height):
    """Exact union-area fraction of placed source rectangles
    clipped to a ``width`` x ``height`` plate, by coordinate
    compression. Raises ValueError on a bad plate size."""
    if not width or not height or width <= 0 or height <= 0:
        raise ValueError("plate width/height must be positive")
    rects = []
    for s in sources or []:
        if not isinstance(s, dict):
            continue
        vals = [_stitch_num(s.get(k))
                for k in ("x", "y", "width", "height")]
        if any(v is None for v in vals):
            continue
        x, y, w, h = vals
        x0, y0 = max(0.0, x), max(0.0, y)
        x1 = min(float(width), x + w)
        y1 = min(float(height), y + h)
        if x1 > x0 and y1 > y0:
            rects.append((x0, y0, x1, y1))
    if not rects:
        return 0.0
    xs = sorted({r[0] for r in rects} | {r[2] for r in rects})
    covered = 0.0
    for i in range(len(xs) - 1):
        spans = sorted((r[1], r[3]) for r in rects
                       if r[0] <= xs[i] and r[2] >= xs[i + 1])
        merged, cur0, cur1 = 0.0, None, None
        for y0, y1 in spans:
            if cur0 is None:
                cur0, cur1 = y0, y1
            elif y0 <= cur1:
                cur1 = max(cur1, y1)
            else:
                merged += cur1 - cur0
                cur0, cur1 = y0, y1
        if cur0 is not None:
            merged += cur1 - cur0
        covered += (xs[i + 1] - xs[i]) * merged
    return covered / (float(width) * float(height))


def _stitch_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    pano = d.get("panorama") \
        if isinstance(d.get("panorama"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("stitch-no-film", "error",
            "no film name is declared",
            "name the film this plate belongs to", "declared")
    name_ok = bool(str(pano.get("name", "") or "").strip())
    if not name_ok:
        add("stitch-no-name", "error",
            "no panorama name is declared",
            "name the plate so shots can cite it", "declared")
    pw = _stitch_num(pano.get("width"))
    ph = _stitch_num(pano.get("height"))
    geom_ok = bool(pw and ph and pw > 0 and ph > 0)
    if not geom_ok:
        add("stitch-bad-geometry", "error",
            "panorama geometry %sx%s is not positive"
            % (pano.get("width"), pano.get("height")),
            "declare the plate width and height in pixels",
            "declared")
    sources = _stitch_sources(d)
    names = [str(s.get("name", "") or "").strip()
             for s in sources]
    count_ok = len(sources) >= STITCH_MIN_SOURCES
    if not count_ok:
        add("stitch-source-count", "error",
            "%d source(s), a stitch needs at least %d"
            % (len(sources), STITCH_MIN_SOURCES),
            "place at least two source frames", "sources")
    names_ok = bool(sources) and all(names) \
        and len(set(names)) == len(names)
    if sources and not names_ok:
        add("stitch-source-names", "error",
            "source names are missing or duplicated: %s"
            % (names,),
            "give every source one unique name", "sources")
    placed = []
    inside_ok = bool(sources)
    for s, name in zip(sources, names):
        vals = [_stitch_num(s.get(k))
                for k in ("x", "y", "width", "height")]
        if any(v is None for v in vals) \
                or vals[2] <= 0 or vals[3] <= 0:
            inside_ok = False
            add("stitch-source-geometry", "error",
                "source %s has no positive placed geometry"
                % (name or "?",),
                "declare x, y, width, height per source",
                "sources")
            continue
        placed.append((name, vals))
        if geom_ok and (vals[0] < 0 or vals[1] < 0
                        or vals[0] + vals[2] > pw
                        or vals[1] + vals[3] > ph):
            inside_ok = False
            add("stitch-source-outside", "error",
                "source %s at (%g,%g) %gx%g leaves the "
                "%gx%g plate" % (name, vals[0], vals[1],
                                 vals[2], vals[3], pw, ph),
                "crop or re-place it inside the plate",
                "sources")
    ordered = sorted(placed, key=lambda item: item[1][0])
    overlaps = []
    overlap_ok = len(ordered) >= 2
    for (n1, a), (n2, b) in zip(ordered, ordered[1:]):
        ow = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
        oh = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
        frac = (ow / min(a[2], b[2])) if ow > 0 and oh > 0 \
            else 0.0
        overlaps.append((frac, n1, n2))
        if frac < STITCH_OVERLAP_MIN:
            overlap_ok = False
            add("stitch-overlap-too-small", "error",
                "%s/%s overlap %.1f%% of the narrower "
                "source, under %.0f%%: nothing to align on"
                % (n1, n2, frac * 100,
                   STITCH_OVERLAP_MIN * 100),
                "shoot or place with more overlap", "overlap")
        elif frac < STITCH_OVERLAP_WARN:
            overlap_ok = False
            add("stitch-overlap-thin", "warning",
                "%s/%s overlap only %.1f%%"
                % (n1, n2, frac * 100),
                "%.0f%% or more aligns reliably"
                % (STITCH_OVERLAP_WARN * 100,), "overlap")
    seams = _stitch_seams(d)
    seam_pairs = [tuple(s.get("between") or ())
                  for s in seams]
    expected = [(a[0], b[0])
                for a, b in zip(ordered, ordered[1:])]
    seams_declared = bool(expected) and all(
        pair in seam_pairs or pair[::-1] in seam_pairs
        for pair in expected)
    if expected and not seams_declared:
        add("stitch-seams-missing", "error",
            "seams %s do not cover consecutive pairs %s"
            % (seam_pairs, expected),
            "measure every consecutive seam", "alignment")
    worst_reproj = None
    worst_diff = None
    min_blend = None
    align_ok = seams_declared
    seam_ok = seams_declared
    for s in seams:
        pair = "/".join(str(p) for p in (s.get("between")
                                         or ("?", "?")))
        reproj = _stitch_num(s.get("reproj_error_px"))
        diff = _stitch_num(s.get("seam_diff"))
        blend = _stitch_num(s.get("blend_width_px"))
        if reproj is None or reproj < 0:
            align_ok = False
            add("stitch-reproj-unmeasured", "error",
                "seam %s has no measured reprojection error"
                % pair,
                "measure alignment, do not assume it",
                "alignment")
        else:
            worst_reproj = reproj if worst_reproj is None \
                else max(worst_reproj, reproj)
            if reproj > STITCH_REPROJ_MAX_PX:
                align_ok = False
                add("stitch-reproj-high", "error",
                    "seam %s reprojection error %.2f px, "
                    "past %.1f: doubled edges"
                    % (pair, reproj, STITCH_REPROJ_MAX_PX),
                    "re-align this pair", "alignment")
            elif reproj > STITCH_REPROJ_WARN_PX:
                align_ok = False
                add("stitch-reproj-soft", "warning",
                    "seam %s reprojection error %.2f px"
                    % (pair, reproj),
                    "%.1f px or less reads as one frame"
                    % STITCH_REPROJ_WARN_PX, "alignment")
        if diff is None or diff < 0:
            seam_ok = False
            add("stitch-seam-unmeasured", "error",
                "seam %s has no measured seam difference"
                % pair,
                "measure the blend band against the sources",
                "seams")
        else:
            worst_diff = diff if worst_diff is None \
                else max(worst_diff, diff)
            if diff > STITCH_SEAM_DIFF_MAX:
                seam_ok = False
                add("stitch-seam-visible", "error",
                    "seam %s difference %.1f, past %.0f: "
                    "the join shows" % (pair, diff,
                                        STITCH_SEAM_DIFF_MAX),
                    "match exposure or widen the blend",
                    "seams")
            elif diff > STITCH_SEAM_DIFF_WARN:
                seam_ok = False
                add("stitch-seam-soft", "warning",
                    "seam %s difference %.1f" % (pair, diff),
                    "%.0f or less disappears"
                    % STITCH_SEAM_DIFF_WARN, "seams")
        if blend is None or blend < STITCH_BLEND_MIN_PX:
            seam_ok = False
            add("stitch-blend-too-narrow", "error",
                "seam %s blend width %s px, under %d: a "
                "hard cut" % (pair, s.get("blend_width_px"),
                              STITCH_BLEND_MIN_PX),
                "blend across at least %d px"
                % STITCH_BLEND_WARN_PX, "seams")
        else:
            min_blend = blend if min_blend is None \
                else min(min_blend, blend)
            if blend < STITCH_BLEND_WARN_PX:
                seam_ok = False
                add("stitch-blend-narrow", "warning",
                    "seam %s blend width %g px"
                    % (pair, blend),
                    "%d px or more hides the join"
                    % STITCH_BLEND_WARN_PX, "seams")
    coverage = None
    coverage_ok = False
    if geom_ok and placed:
        coverage = stitch_coverage_fraction(sources, pw, ph)
        coverage_ok = coverage >= STITCH_COVERAGE_MIN
        if not coverage_ok:
            add("stitch-uncovered", "error",
                "sources cover %.2f%% of the plate: %d "
                "uncovered pixel(s)"
                % (coverage * 100,
                   round((1 - coverage) * pw * ph)),
                "place sources over the whole plate",
                "output")
    status = measured.get("status")
    status_ok = status == "completed"
    if status not in STITCH_STATUSES:
        add("stitch-status-unknown", "error",
            "job status %r is not one of %s"
            % (status, STITCH_STATUSES),
            "report completed or failed honestly", "output")
    elif not status_ok:
        add("stitch-job-failed", "error",
            "the stitch job failed",
            "fix the failure before shipping the plate",
            "output")
    complete = bool(film_ok and name_ok and geom_ok
                    and count_ok and names_ok and inside_ok
                    and seams_declared and status_ok)
    verified = bool(overlap_ok and align_ok and seam_ok
                    and coverage_ok)
    facts = {"coverage": coverage,
             "min_overlap": min(overlaps) if overlaps else None,
             "worst_reproj_px": worst_reproj,
             "worst_seam_diff": worst_diff,
             "min_blend_px": min_blend}
    return findings, complete, verified, facts


def _stitch_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("stitch-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("stitch-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "stitch" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _stitch_evaluate(d):
    raw, complete, verified, facts = _stitch_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _stitch_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _stitch_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("stitch must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    pano = d.get("panorama") \
        if isinstance(d.get("panorama"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    sources = [{"name": s.get("name"), "x": s.get("x"),
                "y": s.get("y"), "width": s.get("width"),
                "height": s.get("height")}
               for s in _stitch_sources(d)]
    seams = [{"between": list(s.get("between") or ()),
              "reproj_error_px": s.get("reproj_error_px"),
              "seam_diff": s.get("seam_diff"),
              "blend_width_px": s.get("blend_width_px")}
             for s in _stitch_seams(d)]
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "panorama": {"name": pano.get("name"),
                         "width": pano.get("width"),
                         "height": pano.get("height")},
            "sources": sources, "seams": seams,
            "measured": {"status": measured.get("status")},
            "accepted": accepted}


def stitch_plan(d):
    """Plan the panorama stitch gate for one plate
    (stitching model: panorama + seam QA — model + contract
    only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "panorama": {"name",
    "width", "height"}, "sources": [{"name", "x", "y",
    "width", "height"}], "seams": [{"between": [a, b],
    "reproj_error_px", "seam_diff", "blend_width_px"}],
    "measured": {"status"}, "accepted": [{"code",
    "reason"}]}. Consecutive sources (sorted by x) must
    overlap at least 15% of the narrower source (under 25%
    warns); every consecutive pair needs a measured seam:
    reprojection error at most 3 px (past 1 warns), seam
    difference at most 12 (past 4 warns), blend at least
    4 px (under 16 warns). The gate computes the exact
    union coverage of the placed sources itself; uncovered
    plate blocks. ``stitch_ready`` needs zero errors AND
    completeness AND verification (overlap, alignment,
    seams and coverage all past their warn lines).

    The demo's seam difference is measured off a real
    blend of overlapping crops of a synthesised plate.
    """
    normalised = _stitch_normalise(d)
    findings, waived, complete, verified, facts = \
        _stitch_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "stitch", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "stitch_ready": errors == 0 and complete and verified,
        "complete": complete, "stitch_verified": verified,
        "facts": facts})
    return normalised


def stitch_check(plan):
    """Validate a :func:`stitch_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "stitch":
        raise ValueError("not a stitch_plan dict")
    findings, waived, complete, verified, facts = \
        _stitch_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "stitch_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "stitch_verified": verified, "facts": facts,
            "coverage": stitch_coverage()}


def stitch_report(plan):
    """Gate result + per-code counts for one stitch."""
    result = stitch_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = stitch_text(plan)
    return result


def stitch_text(plan):
    """One-line summary + one line per finding."""
    result = stitch_check(plan)
    lines = ["stitch: %d error(s), %d warning(s), "
             "stitch_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["stitch_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def stitch_coverage():
    """The six stitch guarantees, all enforced, plus the
    honest pipeline coverage behind them: the gate computes
    overlap and exact union coverage from the placed
    geometry itself and judges the measured seam errors.
    It does not detect features, estimate homographies or
    blend pixels — that is the stitcher's job."""
    return {"total": len(STITCH_GUARANTEES),
            "enforced": len(STITCH_GUARANTEES),
            "guarantees": [g[0] for g in STITCH_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and panorama declared"},
                {"stage": "sources", "status": "covered",
                 "note": "2+ named sources inside the plate"},
                {"stage": "overlap", "status": "covered",
                 "note": "consecutive overlap computed"},
                {"stage": "alignment", "status": "covered",
                 "note": "reprojection error judged"},
                {"stage": "seams", "status": "covered",
                 "note": "seam difference + blend width judged"},
                {"stage": "output", "status": "covered",
                 "note": "exact union coverage + job status"},
                {"stage": "align", "status": "new",
                 "note": "feature matching / homography is "
                 "the stitcher's job"},
                {"stage": "blend", "status": "new",
                 "note": "pixel blending is the stitcher's "
                 "job"}]}


# --- SVG export gate (svgo model, from scratch) ----------------
# An optimised SVG export is shippable only when it proves
# itself: film and SVG declared with a real viewBox; the
# optimisation plugins named (unknown or risky plugins --
# removeViewBox, cleanupIDs, removeTitle -- warn);
# the file actually got smaller (no savings blocks, under
# 10% warns); what the film depends on survived -- the
# viewBox unchanged, every referenced id still present,
# every text string intact, element count not gutted
# (over 25% dropped warns); the rendered difference is
# measured (past 1 warns, past 4 blocks, unmeasured
# blocks); and the job completed. svg/svgo's plugin-based
# SVG optimisation idea, as a contract: model + contract
# only, no code copied (MIT, STUDIED 373). Distinct from
# animated_svg_export (graphics_v27, which builds a SMIL
# document) and the export_check gate (video export):
# this gate judges an SVG optimisation job record.
SVG_EXPORT_GUARANTEES = (
    ("declared", "the film and SVG are declared"),
    ("plugins", "optimisation plugins named, none risky"),
    ("savings", "the file actually got smaller"),
    ("preserved", "viewBox, referenced ids, texts survive"),
    ("fidelity", "rendered difference measured, small"),
    ("output", "the optimisation job completed"),
)

SVG_EXPORT_STATUSES = ("completed", "failed")
SVG_EXPORT_SAFE_PLUGINS = (
    "removeDoctype", "removeXMLProcInst", "removeComments",
    "removeMetadata", "removeEditorsNSData",
    "cleanupAttrs", "mergeStyles", "inlineStyles",
    "minifyStyles", "cleanupNumericValues",
    "convertColors", "removeNonInheritableGroupAttrs",
    "removeUselessStrokeAndFill", "removeUnknownsAndDefaults",
    "removeEmptyText", "removeEmptyAttrs", "removeEmptyContainers",
    "cleanupEnableBackground", "removeUnusedNS",
    "sortAttrs", "sortDefsChildren", "removeDesc",
)
SVG_EXPORT_RISKY_PLUGINS = (
    "removeViewBox", "cleanupIDs", "removeTitle",
    "removeDimensions", "convertPathData",
    "convertTransform", "collapseGroups", "mergePaths",
)
SVG_EXPORT_SAVINGS_WARN = 0.10
SVG_EXPORT_RENDER_DIFF_WARN = 1.0
SVG_EXPORT_RENDER_DIFF_MAX = 4.0
SVG_EXPORT_ELEMENT_DROP_WARN = 0.25


def _svg_export_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _svg_export_view_box(value):
    """Parse a viewBox (list/tuple or 'x y w h' string) to
    a 4-tuple of floats, or None."""
    if isinstance(value, str):
        parts = value.replace(",", " ").split()
    elif isinstance(value, (list, tuple)):
        parts = list(value)
    else:
        return None
    if len(parts) != 4:
        return None
    nums = []
    for part in parts:
        try:
            nums.append(float(part))
        except (TypeError, ValueError):
            return None
    if nums[2] <= 0 or nums[3] <= 0:
        return None
    return tuple(nums)


def _svg_export_side(d, key):
    side = d.get(key) if isinstance(d, dict) else None
    return side if isinstance(side, dict) else {}


def _svg_export_strs(value):
    if not isinstance(value, list):
        return []
    return [str(v) for v in value]


def svg_export_savings_fraction(before_bytes, after_bytes):
    """Fraction of bytes saved, (before-after)/before.
    Raises ValueError on a non-positive before size."""
    before = _svg_export_num(before_bytes)
    after = _svg_export_num(after_bytes)
    if before is None or before <= 0 or after is None:
        raise ValueError("before/after bytes must be numbers, "
                         "before positive")
    return (before - after) / before


def _svg_export_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    svg = d.get("svg") if isinstance(d.get("svg"), dict) \
        else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    before = _svg_export_side(d, "before")
    after = _svg_export_side(d, "after")
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("svg-export-no-film", "error",
            "no film name is declared",
            "name the film this SVG belongs to", "declared")
    name_ok = bool(str(svg.get("name", "") or "").strip())
    if not name_ok:
        add("svg-export-no-name", "error",
            "no SVG name is declared",
            "name the asset so shots can cite it", "declared")
    view_box = _svg_export_view_box(svg.get("view_box"))
    view_box_ok = view_box is not None
    if not view_box_ok:
        add("svg-export-bad-view-box", "error",
            "declared viewBox %r is not x y w h with "
            "positive size" % (svg.get("view_box"),),
            "declare the viewBox the film scales by",
            "declared")
    plugins = _svg_export_strs(d.get("plugins"))
    plugins_ok = bool(plugins) \
        and len(set(plugins)) == len(plugins)
    if not plugins:
        add("svg-export-no-plugins", "error",
            "no optimisation plugins are named",
            "name the plugins that ran, in order", "plugins")
    elif len(set(plugins)) != len(plugins):
        add("svg-export-duplicate-plugins", "error",
            "plugins are duplicated: %s" % (plugins,),
            "each plugin runs once, in one place", "plugins")
    known = set(SVG_EXPORT_SAFE_PLUGINS) \
        | set(SVG_EXPORT_RISKY_PLUGINS)
    unknown = [p for p in plugins if p not in known]
    if unknown:
        add("svg-export-unknown-plugin", "warning",
            "unknown plugin(s) %s: effect unjudged"
            % (unknown,),
            "use named plugins the gate can judge", "plugins")
    risky = [p for p in plugins
             if p in SVG_EXPORT_RISKY_PLUGINS]
    if risky:
        add("svg-export-risky-plugin", "warning",
            "risky plugin(s) %s can break scaling, "
            "references or text" % (risky,),
            "drop them or prove preservation below",
            "plugins")
    before_bytes = _svg_export_num(before.get("bytes"))
    after_bytes = _svg_export_num(after.get("bytes"))
    bytes_ok = bool(before_bytes and after_bytes
                    and before_bytes > 0 and after_bytes > 0)
    savings = None
    savings_ok = False
    if not bytes_ok:
        add("svg-export-bad-bytes", "error",
            "before/after bytes %s/%s are not positive"
            % (before.get("bytes"), after.get("bytes")),
            "measure both files in bytes", "savings")
    else:
        savings = svg_export_savings_fraction(
            before_bytes, after_bytes)
        if savings <= 0:
            add("svg-export-no-savings", "error",
                "optimised file is %g bytes vs %g before: "
                "nothing saved" % (after_bytes, before_bytes),
                "an export that grows is not an optimisation",
                "savings")
        elif savings < SVG_EXPORT_SAVINGS_WARN:
            add("svg-export-thin-savings", "warning",
                "only %.1f%% saved (%g -> %g bytes)"
                % (savings * 100, before_bytes, after_bytes),
                "%.0f%% or more is worth the risk"
                % (SVG_EXPORT_SAVINGS_WARN * 100,), "savings")
        else:
            savings_ok = True
    after_view_box = _svg_export_view_box(after.get("view_box"))
    preserved_ok = True
    if view_box_ok and after_view_box != view_box:
        preserved_ok = False
        add("svg-export-view-box-lost", "error",
            "viewBox %s became %s: the asset no longer "
            "scales as declared"
            % (svg.get("view_box"), after.get("view_box")),
            "keep the viewBox (drop removeViewBox)",
            "preserved")
    referenced = _svg_export_strs(before.get("referenced_ids"))
    after_ids = set(_svg_export_strs(after.get("ids")))
    missing_ids = [i for i in referenced if i not in after_ids]
    if missing_ids:
        preserved_ok = False
        add("svg-export-referenced-id-lost", "error",
            "referenced id(s) %s are gone after optimisation"
            % (missing_ids,),
            "keep ids other elements point at "
            "(drop cleanupIDs)", "preserved")
    before_texts = _svg_export_strs(before.get("texts"))
    after_texts = _svg_export_strs(after.get("texts"))
    if before_texts != after_texts:
        preserved_ok = False
        add("svg-export-text-lost", "error",
            "texts %s became %s" % (before_texts, after_texts),
            "optimisation must not eat the words", "preserved")
    before_elements = _svg_export_num(before.get("elements"))
    after_elements = _svg_export_num(after.get("elements"))
    element_drop = None
    if before_elements and after_elements is not None \
            and before_elements > 0:
        element_drop = (before_elements - after_elements) \
            / before_elements
        if element_drop > SVG_EXPORT_ELEMENT_DROP_WARN:
            preserved_ok = False
            add("svg-export-elements-dropped", "warning",
                "elements %g -> %g (%.0f%% dropped)"
                % (before_elements, after_elements,
                   element_drop * 100),
                "a quarter of the drawing vanishing is "
                "not cleanup", "preserved")
    render_diff = _svg_export_num(measured.get("render_diff"))
    fidelity_ok = False
    if render_diff is None or render_diff < 0:
        add("svg-export-render-unmeasured", "error",
            "no measured rendered difference",
            "render before/after and measure the pixels",
            "fidelity")
    elif render_diff > SVG_EXPORT_RENDER_DIFF_MAX:
        add("svg-export-render-diff-high", "error",
            "rendered difference %.2f, past %.1f: the "
            "optimised asset draws differently"
            % (render_diff, SVG_EXPORT_RENDER_DIFF_MAX),
            "find the plugin that moved the drawing",
            "fidelity")
    elif render_diff > SVG_EXPORT_RENDER_DIFF_WARN:
        add("svg-export-render-diff-soft", "warning",
            "rendered difference %.2f" % render_diff,
            "%.1f or less is invisible"
            % SVG_EXPORT_RENDER_DIFF_WARN, "fidelity")
    else:
        fidelity_ok = True
    status = measured.get("status")
    status_ok = status == "completed"
    if status not in SVG_EXPORT_STATUSES:
        add("svg-export-status-unknown", "error",
            "job status %r is not one of %s"
            % (status, SVG_EXPORT_STATUSES),
            "report completed or failed honestly", "output")
    elif not status_ok:
        add("svg-export-job-failed", "error",
            "the optimisation job failed",
            "fix the failure before shipping the asset",
            "output")
    complete = bool(film_ok and name_ok and view_box_ok
                    and plugins_ok and bytes_ok and status_ok)
    verified = bool(savings_ok and preserved_ok
                    and fidelity_ok and not unknown
                    and not risky)
    facts = {"savings_fraction": savings,
             "bytes_saved": (before_bytes - after_bytes)
             if bytes_ok else None,
             "element_drop_fraction": element_drop,
             "render_diff": render_diff,
             "missing_referenced_ids": missing_ids,
             "plugin_count": len(plugins)}
    return findings, complete, verified, facts


def _svg_export_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("svg-export-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("svg-export-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "export" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _svg_export_evaluate(d):
    raw, complete, verified, facts = \
        _svg_export_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _svg_export_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _svg_export_normalise_side(side):
    return {"bytes": side.get("bytes"),
            "elements": side.get("elements"),
            "view_box": side.get("view_box"),
            "ids": _svg_export_strs(side.get("ids")),
            "referenced_ids": _svg_export_strs(
                side.get("referenced_ids")),
            "texts": _svg_export_strs(side.get("texts"))}


def _svg_export_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("svg_export must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    svg = d.get("svg") if isinstance(d.get("svg"), dict) \
        else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "svg": {"name": svg.get("name"),
                    "view_box": svg.get("view_box")},
            "plugins": _svg_export_strs(d.get("plugins")),
            "before": _svg_export_normalise_side(
                _svg_export_side(d, "before")),
            "after": _svg_export_normalise_side(
                _svg_export_side(d, "after")),
            "measured": {"render_diff":
                         measured.get("render_diff"),
                         "status": measured.get("status")},
            "accepted": accepted}


def svg_export_plan(d):
    """Plan the SVG export gate for one optimised asset
    (svgo model: plugin-based SVG optimisation — model +
    contract only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "svg": {"name",
    "view_box"}, "plugins": [names], "before"/"after":
    {"bytes", "elements", "view_box", "ids",
    "referenced_ids", "texts"}, "measured":
    {"render_diff", "status"}, "accepted": [{"code",
    "reason"}]}. Plugins must be named once each; unknown
    or risky plugins (removeViewBox, cleanupIDs,
    removeTitle, ...) warn. The gate computes the savings
    fraction itself: no savings blocks, under 10% warns.
    The after viewBox must equal the declared one, every
    referenced id must survive, texts must be intact, and
    over 25% of elements dropped warns. The rendered
    difference must be measured: past 1 warns, past 4
    blocks. ``svg_export_ready`` needs zero errors AND
    completeness AND verification (real savings,
    preservation, invisible render difference, no
    unknown/risky plugins).

    The demo optimises a real SVG string (comments,
    metadata and whitespace stripped) and measures bytes,
    ids, texts and viewBox off both versions.
    """
    normalised = _svg_export_normalise(d)
    findings, waived, complete, verified, facts = \
        _svg_export_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "svg_export", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "svg_export_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "svg_export_verified": verified,
        "facts": facts})
    return normalised


def svg_export_check(plan):
    """Validate a :func:`svg_export_plan` dict; findings
    are re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "svg_export":
        raise ValueError("not a svg_export_plan dict")
    findings, waived, complete, verified, facts = \
        _svg_export_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "svg_export_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "svg_export_verified": verified, "facts": facts,
            "coverage": svg_export_coverage()}


def svg_export_report(plan):
    """Gate result + per-code counts for one export."""
    result = svg_export_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = svg_export_text(plan)
    return result


def svg_export_text(plan):
    """One-line summary + one line per finding."""
    result = svg_export_check(plan)
    lines = ["svg_export: %d error(s), %d warning(s), "
             "svg_export_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["svg_export_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def svg_export_coverage():
    """The six SVG-export guarantees, all enforced, plus
    the honest pipeline coverage behind them: the gate
    computes savings and preservation from the declared
    before/after records and judges the measured render
    difference. It does not run the optimiser or render
    the SVG — that is the exporter's job."""
    return {"total": len(SVG_EXPORT_GUARANTEES),
            "enforced": len(SVG_EXPORT_GUARANTEES),
            "guarantees": [g[0] for g in SVG_EXPORT_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, SVG and viewBox declared"},
                {"stage": "plugins", "status": "covered",
                 "note": "named once, unknown/risky warn"},
                {"stage": "savings", "status": "covered",
                 "note": "savings fraction computed"},
                {"stage": "preserved", "status": "covered",
                 "note": "viewBox/ids/texts/elements judged"},
                {"stage": "fidelity", "status": "covered",
                 "note": "rendered difference judged"},
                {"stage": "output", "status": "covered",
                 "note": "job status judged"},
                {"stage": "optimise", "status": "new",
                 "note": "running plugins is the "
                 "optimiser's job"},
                {"stage": "render", "status": "new",
                 "note": "rendering before/after is the "
                 "exporter's job"}]}


# --- Texture atlas gate (PyTexturePacker model, from scratch) --------
# A packed sprite atlas is shippable only when it proves itself:
# film and atlas declared with sane geometry; every sprite named
# once with positive size and placed exactly once at its declared
# size (rotated only when rotation is allowed); every placement
# inside the atlas; no two placements overlap or sit closer than
# the declared padding (bleed guard); occupancy is real (under
# 60% warns, under 35% blocks -- a mostly-empty atlas wastes GPU
# memory); power-of-two claimed only when true (non-POT warns);
# and the packing job completed. texture_atlas_pack is a real
# MaxRects best-area-fit packer (deterministic order, optional
# rotation) so the Pen packs variable-size sprites itself, not
# just judges a record. wo1fsea/PyTexturePacker's atlas-packing
# idea as executable code + contract: model only, no code copied
# (MIT, STUDIED 378). Distinct from pixel_fx.atlas_layout (uniform
# grid, one row per animation state): this packs mixed sizes.
TEXTURE_ATLAS_GUARANTEES = (
    ("declared", "the film and atlas are declared"),
    ("placed", "every sprite placed exactly once"),
    ("geometry", "placements match declared sprite sizes"),
    ("separation", "inside atlas, padding honoured, no overlap"),
    ("efficiency", "occupancy real, power-of-two honest"),
    ("output", "the packing job completed"),
)

TEXTURE_ATLAS_STATUSES = ("completed", "failed")
TEXTURE_ATLAS_MAX_SIDE = 8192
TEXTURE_ATLAS_MAX_PADDING = 32
TEXTURE_ATLAS_MIN_SPRITES = 2
TEXTURE_ATLAS_OCCUPANCY_WARN = 0.60
TEXTURE_ATLAS_OCCUPANCY_MIN = 0.35


def _texture_atlas_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _texture_atlas_is_pot(value):
    return isinstance(value, int) and value > 0 \
        and (value & (value - 1)) == 0


def texture_atlas_occupancy(sprites, width, height):
    """Sprite area over atlas area; bad geometry raises."""
    w = _texture_atlas_num(width)
    h = _texture_atlas_num(height)
    if not w or not h or w <= 0 or h <= 0:
        raise ValueError("atlas width/height positive")
    area = 0.0
    for s in sprites or []:
        s = s if isinstance(s, dict) else {}
        sw = _texture_atlas_num(s.get("width"))
        sh = _texture_atlas_num(s.get("height"))
        if not sw or not sh or sw <= 0 or sh <= 0:
            raise ValueError("sprite width/height positive")
        area += sw * sh
    return area / (w * h)


def texture_atlas_pack(sprites, width, height, padding=2,
                       allow_rotate=False):
    """Pack variable-size sprites into one atlas (MaxRects
    best-area-fit, from scratch). Deterministic: sprites are
    tried largest-first (max side, then area, then name).
    ``padding`` is reserved around every sprite as a bleed
    guard. Returns {"placements": [{name,x,y,width,height,
    rotated}], "unplaced": [names], "occupancy": float}.
    Duplicate names or bad geometry raise ValueError."""
    w = _texture_atlas_num(width)
    h = _texture_atlas_num(height)
    pad = _texture_atlas_num(padding)
    if not w or not h or w <= 0 or h <= 0 \
            or int(w) != w or int(h) != h:
        raise ValueError("atlas width/height positive ints")
    if pad is None or pad < 0 or int(pad) != pad:
        raise ValueError("padding a non-negative int")
    w, h, pad = int(w), int(h), int(pad)
    items = []
    seen = set()
    for s in sprites or []:
        s = s if isinstance(s, dict) else {}
        name = str(s.get("name", "") or "").strip()
        sw = _texture_atlas_num(s.get("width"))
        sh = _texture_atlas_num(s.get("height"))
        if not name or name in seen:
            raise ValueError("sprite names unique, non-empty")
        if not sw or not sh or sw <= 0 or sh <= 0 \
                or int(sw) != sw or int(sh) != sh:
            raise ValueError("sprite width/height positive ints")
        seen.add(name)
        items.append((name, int(sw), int(sh)))
    items.sort(key=lambda t: (-max(t[1], t[2]),
                              -(t[1] * t[2]), t[0]))
    free = [(pad, pad, w - 2 * pad, h - 2 * pad)] \
        if w > 2 * pad and h > 2 * pad else []
    placements, unplaced = [], []
    for name, sw, sh in items:
        best = None
        for fi, (fx, fy, fw, fh) in enumerate(free):
            for rotated in ((False, True) if allow_rotate
                            and sw != sh else (False,)):
                pw, ph = (sh, sw) if rotated else (sw, sh)
                if pw + pad <= fw and ph + pad <= fh:
                    score = (fw * fh - (pw + pad) * (ph + pad),
                             min(fw - pw - pad, fh - ph - pad),
                             fi, rotated)
                    if best is None or score < best[0]:
                        best = (score, fi, rotated, pw, ph)
        if best is None:
            unplaced.append(name)
            continue
        _, fi, rotated, pw, ph = best
        fx, fy, fw, fh = free[fi]
        placements.append({"name": name, "x": fx, "y": fy,
                           "width": pw, "height": ph,
                           "rotated": bool(rotated)})
        used = (fx, fy, pw + pad, ph + pad)
        new_free = []
        for rect in free:
            rx, ry, rw, rh = rect
            if used[0] >= rx + rw or used[0] + used[2] <= rx \
                    or used[1] >= ry + rh \
                    or used[1] + used[3] <= ry:
                new_free.append(rect)
                continue
            if used[0] > rx:
                new_free.append((rx, ry, used[0] - rx, rh))
            if used[0] + used[2] < rx + rw:
                new_free.append((used[0] + used[2], ry,
                                 rx + rw - used[0] - used[2], rh))
            if used[1] > ry:
                new_free.append((rx, ry, rw, used[1] - ry))
            if used[1] + used[3] < ry + rh:
                new_free.append((rx, used[1] + used[3], rw,
                                 ry + rh - used[1] - used[3]))
        free = [r for r in new_free if r[2] > 0 and r[3] > 0]
        free = [r for i, r in enumerate(free)
                if not any(i != j and r[0] >= o[0]
                           and r[1] >= o[1]
                           and r[0] + r[2] <= o[0] + o[2]
                           and r[1] + r[3] <= o[1] + o[3]
                           for j, o in enumerate(free))]
    placements.sort(key=lambda p: p["name"])
    return {"placements": placements, "unplaced": unplaced,
            "occupancy": texture_atlas_occupancy(
                [{"width": p["width"], "height": p["height"]}
                 for p in placements], w, h)}


def _texture_atlas_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    atlas = d.get("atlas") if isinstance(d.get("atlas"), dict) \
        else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    sprites = [s if isinstance(s, dict) else {}
               for s in (d.get("sprites") or [])] \
        if isinstance(d.get("sprites"), list) else []
    placements = [p if isinstance(p, dict) else {}
                  for p in (d.get("placements") or [])] \
        if isinstance(d.get("placements"), list) else []
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("texture-atlas-no-film", "error",
            "no film name is declared",
            "name the film this atlas belongs to", "declared")
    name_ok = bool(str(atlas.get("name", "") or "").strip())
    if not name_ok:
        add("texture-atlas-no-name", "error",
            "no atlas name is declared",
            "name the atlas so shots can cite it", "declared")
    aw = _texture_atlas_num(atlas.get("width"))
    ah = _texture_atlas_num(atlas.get("height"))
    pad = _texture_atlas_num(atlas.get("padding"))
    geom_ok = bool(aw and ah and 0 < aw <= TEXTURE_ATLAS_MAX_SIDE
                   and 0 < ah <= TEXTURE_ATLAS_MAX_SIDE
                   and int(aw) == aw and int(ah) == ah)
    if not geom_ok:
        add("texture-atlas-bad-geometry", "error",
            "atlas size %sx%s is not positive ints up to %d"
            % (atlas.get("width"), atlas.get("height"),
               TEXTURE_ATLAS_MAX_SIDE),
            "declare the real atlas pixel size", "declared")
    pad_ok = pad is not None and 0 <= pad \
        <= TEXTURE_ATLAS_MAX_PADDING and int(pad) == pad
    if not pad_ok:
        add("texture-atlas-bad-padding", "error",
            "padding %r is not an int in 0..%d"
            % (atlas.get("padding"), TEXTURE_ATLAS_MAX_PADDING),
            "declare the bleed-guard padding in pixels",
            "declared")
        pad = 0
    allow_rotate = bool(atlas.get("allow_rotate"))
    sprite_by_name = {}
    sprites_ok = len(sprites) >= TEXTURE_ATLAS_MIN_SPRITES
    if not sprites_ok:
        add("texture-atlas-too-few-sprites", "error",
            "%d sprite(s), under %d: an atlas of one is a file"
            % (len(sprites), TEXTURE_ATLAS_MIN_SPRITES),
            "pack at least two sprites or ship the image",
            "placed")
    for s in sprites:
        nm = str(s.get("name", "") or "").strip()
        sw = _texture_atlas_num(s.get("width"))
        sh = _texture_atlas_num(s.get("height"))
        if not nm or nm in sprite_by_name or not sw or not sh \
                or sw <= 0 or sh <= 0:
            sprites_ok = False
            add("texture-atlas-bad-sprite", "error",
                "sprite %r is unnamed, duplicated or sizeless"
                % (s.get("name"),),
                "every sprite named once with positive size",
                "placed")
        else:
            sprite_by_name[nm] = (sw, sh)
    placed_names = [str(p.get("name", "") or "").strip()
                    for p in placements]
    missing = [n for n in sprite_by_name
               if n not in placed_names]
    unknown = [n for n in placed_names if n not in sprite_by_name]
    dupes = sorted({n for n in placed_names
                    if placed_names.count(n) > 1})
    placed_ok = not missing and not unknown and not dupes \
        and bool(placements)
    if missing:
        add("texture-atlas-sprite-unplaced", "error",
            "sprite(s) %s have no placement" % (missing,),
            "place every sprite or drop it from the atlas",
            "placed")
    if unknown or dupes:
        add("texture-atlas-placement-unknown", "error",
            "placement(s) unknown %s duplicated %s"
            % (unknown, dupes),
            "one placement per declared sprite", "placed")
    rects = []
    geometry_ok = True
    for p in placements:
        nm = str(p.get("name", "") or "").strip()
        x = _texture_atlas_num(p.get("x"))
        y = _texture_atlas_num(p.get("y"))
        pw = _texture_atlas_num(p.get("width"))
        ph = _texture_atlas_num(p.get("height"))
        rotated = bool(p.get("rotated"))
        if nm in sprite_by_name and pw and ph:
            sw, sh = sprite_by_name[nm]
            want = (sh, sw) if rotated else (sw, sh)
            if (pw, ph) != want:
                geometry_ok = False
                add("texture-atlas-size-mismatch", "error",
                    "sprite %s placed %gx%g, declared %gx%g%s"
                    % (nm, pw, ph, sw, sh,
                       " rotated" if rotated else ""),
                    "placements carry the sprite's real size",
                    "geometry")
            if rotated and not allow_rotate:
                geometry_ok = False
                add("texture-atlas-rotation-not-allowed", "error",
                    "sprite %s is rotated but rotation is off"
                    % nm,
                    "allow rotation or pack it upright",
                    "geometry")
        if x is None or y is None or not pw or not ph \
                or pw <= 0 or ph <= 0:
            geometry_ok = False
            add("texture-atlas-bad-placement", "error",
                "placement %r has no real rectangle" % (nm,),
                "x/y/width/height in pixels", "geometry")
        else:
            rects.append((nm, x, y, pw, ph))
    separation_ok = True
    if geom_ok:
        for nm, x, y, pw, ph in rects:
            if x < 0 or y < 0 or x + pw > aw or y + ph > ah:
                separation_ok = False
                add("texture-atlas-out-of-bounds", "error",
                    "sprite %s at %g,%g %gx%g leaves the %gx%g "
                    "atlas" % (nm, x, y, pw, ph, aw, ah),
                    "keep every placement inside the atlas",
                    "separation")
    overlaps, tight = [], []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
            if ox > 0 and oy > 0:
                overlaps.append((a[0], b[0]))
            elif pad and ox > -pad and oy > -pad:
                tight.append((a[0], b[0]))
    if overlaps:
        separation_ok = False
        add("texture-atlas-overlap", "error",
            "placement(s) overlap: %s" % (overlaps,),
            "sprites must not share pixels", "separation")
    if tight:
        separation_ok = False
        add("texture-atlas-padding-violated", "error",
            "placement(s) closer than %gpx padding: %s"
            % (pad, tight),
            "keep the bleed guard between sprites",
            "separation")
    occupancy = None
    efficiency_ok = False
    if geom_ok and sprite_by_name:
        occupancy = texture_atlas_occupancy(
            [{"width": v[0], "height": v[1]}
             for v in sprite_by_name.values()], aw, ah)
        if occupancy < TEXTURE_ATLAS_OCCUPANCY_MIN:
            add("texture-atlas-occupancy-low", "error",
                "occupancy %.1f%%, under %.0f%%: mostly air"
                % (occupancy * 100,
                   TEXTURE_ATLAS_OCCUPANCY_MIN * 100),
                "shrink the atlas or pack more sprites",
                "efficiency")
        elif occupancy < TEXTURE_ATLAS_OCCUPANCY_WARN:
            add("texture-atlas-occupancy-thin", "warning",
                "occupancy %.1f%%, under %.0f%%"
                % (occupancy * 100,
                   TEXTURE_ATLAS_OCCUPANCY_WARN * 100),
                "a tighter pack wastes less GPU memory",
                "efficiency")
        else:
            efficiency_ok = True
    pot = bool(geom_ok and _texture_atlas_is_pot(int(aw))
               and _texture_atlas_is_pot(int(ah)))
    if atlas.get("power_of_two") and geom_ok and not pot:
        efficiency_ok = False
        add("texture-atlas-pot-claim-false", "error",
            "power_of_two claimed for %gx%g" % (aw, ah),
            "claim POT only when both sides are powers of two",
            "efficiency")
    elif geom_ok and not pot:
        efficiency_ok = False
        add("texture-atlas-not-pot", "warning",
            "atlas %gx%g is not power-of-two" % (aw, ah),
            "POT atlases mip and wrap everywhere",
            "efficiency")
    status = measured.get("status")
    status_ok = status == "completed"
    if status not in TEXTURE_ATLAS_STATUSES:
        add("texture-atlas-status-unknown", "error",
            "job status %r is not one of %s"
            % (status, TEXTURE_ATLAS_STATUSES),
            "report completed or failed honestly", "output")
    elif not status_ok:
        add("texture-atlas-job-failed", "error",
            "the packing job failed",
            "fix the failure before shipping the atlas",
            "output")
    complete = bool(film_ok and name_ok and geom_ok and pad_ok
                    and sprites_ok and placed_ok and status_ok)
    verified = bool(geometry_ok and separation_ok
                    and efficiency_ok)
    facts = {"occupancy": occupancy,
             "sprite_count": len(sprite_by_name),
             "placed_count": len(rects),
             "power_of_two": pot,
             "overlaps": overlaps, "tight_pairs": tight,
             "missing": missing}
    return findings, complete, verified, facts


def _texture_atlas_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("texture-atlas-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("texture-atlas-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "atlas" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _texture_atlas_evaluate(d):
    raw, complete, verified, facts = \
        _texture_atlas_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _texture_atlas_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _texture_atlas_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("texture_atlas must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    atlas = d.get("atlas") if isinstance(d.get("atlas"), dict) \
        else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "atlas": {"name": atlas.get("name"),
                      "width": atlas.get("width"),
                      "height": atlas.get("height"),
                      "padding": atlas.get("padding"),
                      "allow_rotate": bool(atlas.get(
                          "allow_rotate")),
                      "power_of_two": bool(atlas.get(
                          "power_of_two"))},
            "sprites": [dict(s) if isinstance(s, dict) else {}
                        for s in (d.get("sprites") or [])],
            "placements": [dict(p) if isinstance(p, dict) else {}
                           for p in (d.get("placements") or [])],
            "measured": {"status": measured.get("status")},
            "accepted": accepted}


def texture_atlas_plan(d):
    """Plan the texture-atlas gate for one packed atlas
    (PyTexturePacker model — model only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "atlas": {"name",
    "width", "height", "padding", "allow_rotate",
    "power_of_two"}, "sprites": [{"name","width","height"}],
    "placements": [{"name","x","y","width","height",
    "rotated"}], "measured": {"status"}, "accepted": [...]}.
    Use :func:`texture_atlas_pack` to produce placements.
    ``texture_atlas_ready`` needs zero errors AND completeness
    AND verification (sizes honest, separation clean,
    occupancy at least 60%, power-of-two)."""
    normalised = _texture_atlas_normalise(d)
    findings, waived, complete, verified, facts = \
        _texture_atlas_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "texture_atlas", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "texture_atlas_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "texture_atlas_verified": verified,
        "facts": facts})
    return normalised


def texture_atlas_check(plan):
    """Validate a :func:`texture_atlas_plan` dict; findings
    are re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "texture_atlas":
        raise ValueError("not a texture_atlas_plan dict")
    findings, waived, complete, verified, facts = \
        _texture_atlas_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "texture_atlas_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "texture_atlas_verified": verified, "facts": facts,
            "coverage": texture_atlas_coverage()}


def texture_atlas_report(plan):
    """Gate result + per-code counts for one atlas."""
    result = texture_atlas_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = texture_atlas_text(plan)
    return result


def texture_atlas_text(plan):
    """One-line summary + one line per finding."""
    result = texture_atlas_check(plan)
    lines = ["texture_atlas: %d error(s), %d warning(s), "
             "texture_atlas_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["texture_atlas_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def texture_atlas_coverage():
    """The six texture-atlas guarantees, all enforced, plus
    the honest pipeline coverage: texture_atlas_pack really
    packs (MaxRects), and the gate judges the result."""
    return {"total": len(TEXTURE_ATLAS_GUARANTEES),
            "enforced": len(TEXTURE_ATLAS_GUARANTEES),
            "guarantees": [g[0] for g in TEXTURE_ATLAS_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, atlas, padding declared"},
                {"stage": "placed", "status": "covered",
                 "note": "every sprite exactly once"},
                {"stage": "geometry", "status": "covered",
                 "note": "sizes and rotation judged"},
                {"stage": "separation", "status": "covered",
                 "note": "bounds, overlap, padding judged"},
                {"stage": "efficiency", "status": "covered",
                 "note": "occupancy + POT judged"},
                {"stage": "output", "status": "covered",
                 "note": "job status judged"},
                {"stage": "pack", "status": "covered",
                 "note": "texture_atlas_pack packs for real"},
                {"stage": "render", "status": "new",
                 "note": "blitting pixels is the exporter's "
                 "job"}]}


# --- ARAP deform gate (as-rigid-as-possible model, from scratch) -----
# A mesh deformation is shippable only when it proves itself: film
# and mesh declared; a real triangulated mesh (every vertex used,
# no degenerate triangle); at least two handles, each honoured
# exactly in the deformed positions; local rigidity measured off
# the actual geometry (edge strain: max over 20% warns, over 45%
# blocks; mean over 5% warns, over 12% blocks); no triangle flips
# and area ratios stay sane (outside 0.75..1.35 warns, outside
# 0.55..1.80 blocks); and the solve completed (unconverged warns).
# arap_deform is a real local/global ARAP solver (per-vertex
# rotation by SVD of the edge covariance, global Poisson solve
# with pinned handles, iterated to convergence) so the Pen bends
# a scarf/braid/coat mesh itself, not just judges a record.
# alexwarth/as-rigid-as-possible-shape-manipulation's idea as
# executable code + contract: model only, no code copied
# (MIT, STUDIED 407). Distinct from squash_stretch.deform_point
# (global axis scaling) and verify_rig_deformation (rig samples):
# this solves handle-driven mesh deformation with rigidity proof.
ARAP_GUARANTEES = (
    ("declared", "the film and mesh are declared"),
    ("mesh", "real triangulated mesh, every vertex used"),
    ("handles", "at least two handles, honoured exactly"),
    ("rigidity", "edge strain measured and bounded"),
    ("topology", "no flipped triangles, area ratios sane"),
    ("output", "the solve completed and converged"),
)

ARAP_STATUSES = ("completed", "failed")
ARAP_MIN_VERTICES = 4
ARAP_MIN_HANDLES = 2
ARAP_HANDLE_TOL = 0.01
ARAP_STRAIN_WARN = 0.20
ARAP_STRAIN_MAX = 0.45
ARAP_MEAN_STRAIN_WARN = 0.05
ARAP_MEAN_STRAIN_MAX = 0.12
ARAP_AREA_WARN = (0.75, 1.35)
ARAP_AREA_MAX = (0.55, 1.80)


def _arap_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _arap_point(value):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        x = _arap_num(value[0])
        y = _arap_num(value[1])
        if x is not None and y is not None:
            return (x, y)
    return None


def arap_grid_mesh(cols, rows, dx=40.0, dy=40.0):
    """A triangulated grid mesh: {"vertices", "triangles"}.
    Vertex index is row * cols + col; each cell splits into
    two triangles. Bad geometry raises ValueError."""
    if not isinstance(cols, int) or not isinstance(rows, int) \
            or cols < 2 or rows < 2:
        raise ValueError("cols/rows ints >= 2")
    dx = _arap_num(dx)
    dy = _arap_num(dy)
    if not dx or not dy or dx <= 0 or dy <= 0:
        raise ValueError("dx/dy positive")
    vertices = [[c * dx, r * dy]
                for r in range(rows) for c in range(cols)]
    triangles = []
    for r in range(rows - 1):
        for c in range(cols - 1):
            a = r * cols + c
            b = a + 1
            d = a + cols
            e = d + 1
            triangles.append([a, b, e])
            triangles.append([a, e, d])
    return {"vertices": vertices, "triangles": triangles}


def _arap_edges(triangles):
    edges = set()
    for tri in triangles:
        a, b, c = tri
        for i, j in ((a, b), (b, c), (c, a)):
            edges.add((min(i, j), max(i, j)))
    return sorted(edges)


def arap_deform(vertices, triangles, handles, iterations=60):
    """Deform a mesh as-rigid-as-possible (local/global ARAP,
    from scratch). ``handles`` maps vertex index -> [x, y]
    target (or is a list of {"vertex", "x", "y"}). Iterates
    per-vertex best-fit rotations (SVD) against a global
    Poisson solve with pinned handles until the largest move
    is under 1e-9 or ``iterations`` runs out. Returns
    {"positions", "iterations", "converged", "max_strain",
    "mean_strain", "flipped", "area_ratio_min",
    "area_ratio_max", "handle_error"}. Bad input raises."""
    pts = [_arap_point(v) for v in (vertices or [])]
    if len(pts) < ARAP_MIN_VERTICES or None in pts:
        raise ValueError("vertices: >= %d [x, y] points"
                         % ARAP_MIN_VERTICES)
    n = len(pts)
    tris = []
    for tri in triangles or []:
        if not isinstance(tri, (list, tuple)) \
                or len(tri) != 3 \
                or any(not isinstance(i, int)
                       or isinstance(i, bool)
                       or i < 0 or i >= n for i in tri) \
                or len(set(tri)) != 3:
            raise ValueError("triangles: index triples in range")
        tris.append(tuple(tri))
    if not tris:
        raise ValueError("triangles: at least one")
    pinned = {}
    if isinstance(handles, dict):
        items = [(k, v) for k, v in handles.items()]
    else:
        items = [(h.get("vertex"), [h.get("x"), h.get("y")])
                 if isinstance(h, dict) else (None, None)
                 for h in (handles or [])]
    for vertex, target in items:
        point = _arap_point(target)
        if not isinstance(vertex, int) \
                or isinstance(vertex, bool) \
                or vertex < 0 or vertex >= n or point is None:
            raise ValueError("handles: vertex index -> [x, y]")
        pinned[vertex] = point
    if len(pinned) < ARAP_MIN_HANDLES:
        raise ValueError("handles: at least %d pinned vertices"
                         % ARAP_MIN_HANDLES)
    if not isinstance(iterations, int) or iterations < 1:
        raise ValueError("iterations: int >= 1")
    rest = np.array(pts, dtype=float)
    adjacency = [[] for _ in range(n)]
    for i, j in _arap_edges(tris):
        adjacency[i].append(j)
        adjacency[j].append(i)
    if any(not neighbours for neighbours in adjacency):
        raise ValueError("every vertex must be used by a triangle")
    system = np.zeros((n, n))
    for i in range(n):
        system[i, i] = len(adjacency[i])
        for j in adjacency[i]:
            system[i, j] -= 1.0
    for vertex in pinned:
        system[vertex, :] = 0.0
        system[vertex, vertex] = 1.0
    pos = rest.copy()
    for vertex, target in pinned.items():
        pos[vertex] = target
    converged = False
    used = 0
    for used in range(1, iterations + 1):
        rotations = []
        for i in range(n):
            cov = np.zeros((2, 2))
            for j in adjacency[i]:
                cov += np.outer(pos[i] - pos[j],
                                rest[i] - rest[j])
            u, _sv, vt = np.linalg.svd(cov)
            rot = u @ vt
            if np.linalg.det(rot) < 0:
                u[:, -1] *= -1.0
                rot = u @ vt
            rotations.append(rot)
        rhs = np.zeros((n, 2))
        for i in range(n):
            for j in adjacency[i]:
                rhs[i] += 0.5 * (rotations[i] + rotations[j]) \
                    @ (rest[i] - rest[j])
        for vertex, target in pinned.items():
            rhs[vertex] = target
        new = np.linalg.solve(system, rhs)
        delta = float(np.max(np.abs(new - pos)))
        pos = new
        if delta < 1e-9:
            converged = True
            break
    stats = _arap_measure(pts, tris, [tuple(p) for p in pos],
                          pinned)
    stats.update({"positions": [[float(x), float(y)]
                                 for x, y in pos],
                  "iterations": used,
                  "converged": converged})
    return stats


def _arap_measure(rest, tris, deformed, pinned):
    """Strain/flip/area/handle facts measured off geometry."""
    strains = []
    for i, j in _arap_edges(tris):
        rest_len = math.hypot(rest[i][0] - rest[j][0],
                              rest[i][1] - rest[j][1])
        if rest_len <= 0:
            continue
        new_len = math.hypot(deformed[i][0] - deformed[j][0],
                             deformed[i][1] - deformed[j][1])
        strains.append(abs(new_len / rest_len - 1.0))
    ratios = []
    flipped = 0
    for a, b, c in tris:
        rest_area = 0.5 * ((rest[b][0] - rest[a][0])
                           * (rest[c][1] - rest[a][1])
                           - (rest[b][1] - rest[a][1])
                           * (rest[c][0] - rest[a][0]))
        new_area = 0.5 * ((deformed[b][0] - deformed[a][0])
                          * (deformed[c][1] - deformed[a][1])
                          - (deformed[b][1] - deformed[a][1])
                          * (deformed[c][0] - deformed[a][0]))
        if rest_area == 0:
            continue
        ratio = new_area / rest_area
        ratios.append(ratio)
        if ratio <= 0:
            flipped += 1
    handle_error = 0.0
    for vertex, target in pinned.items():
        handle_error = max(
            handle_error,
            math.hypot(deformed[vertex][0] - target[0],
                       deformed[vertex][1] - target[1]))
    return {"max_strain": max(strains) if strains else None,
            "mean_strain": (sum(strains) / len(strains)
                            if strains else None),
            "flipped": flipped,
            "area_ratio_min": min(ratios) if ratios else None,
            "area_ratio_max": max(ratios) if ratios else None,
            "handle_error": handle_error,
            "edge_count": len(strains),
            "triangle_count": len(tris)}


def _arap_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    mesh = d.get("mesh") if isinstance(d.get("mesh"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("arap-no-film", "error",
            "no film name is declared",
            "name the film this deformation belongs to",
            "declared")
    name_ok = bool(str(mesh.get("name", "") or "").strip())
    if not name_ok:
        add("arap-no-name", "error",
            "no mesh name is declared",
            "name the mesh so shots can cite it", "declared")
    raw_vertices = mesh.get("vertices") \
        if isinstance(mesh.get("vertices"), list) else []
    vertices = [_arap_point(v) for v in raw_vertices]
    vertices_ok = len(vertices) >= ARAP_MIN_VERTICES \
        and None not in vertices
    if not vertices_ok:
        add("arap-bad-vertices", "error",
            "%d vertex(es) or a non-[x, y] point, need >= %d"
            % (len(vertices), ARAP_MIN_VERTICES),
            "declare the real rest-pose vertices", "mesh")
    n = len(vertices)
    raw_tris = mesh.get("triangles") \
        if isinstance(mesh.get("triangles"), list) else []
    tris = []
    tris_ok = bool(raw_tris)
    used = set()
    for tri in raw_tris:
        if not isinstance(tri, (list, tuple)) or len(tri) != 3 \
                or any(not isinstance(i, int)
                       or isinstance(i, bool)
                       or i < 0 or i >= n for i in tri) \
                or len(set(tri)) != 3:
            tris_ok = False
            continue
        a, b, c = tri
        if vertices_ok:
            area = 0.5 * ((vertices[b][0] - vertices[a][0])
                          * (vertices[c][1] - vertices[a][1])
                          - (vertices[b][1] - vertices[a][1])
                          * (vertices[c][0] - vertices[a][0]))
            if area == 0:
                tris_ok = False
                continue
        tris.append(tuple(tri))
        used.update(tri)
    if not tris_ok:
        add("arap-bad-triangles", "error",
            "a triangle is out of range, repeated or degenerate",
            "every triangle three distinct in-range vertices "
            "with real area", "mesh")
    isolated = sorted(set(range(n)) - used) if vertices_ok else []
    if isolated:
        add("arap-isolated-vertex", "error",
            "vertex(es) %s used by no triangle" % (isolated,),
            "triangulate every vertex or drop it", "mesh")
    raw_handles = d.get("handles") \
        if isinstance(d.get("handles"), list) else []
    pinned = {}
    handles_ok = len(raw_handles) >= ARAP_MIN_HANDLES
    for h in raw_handles:
        h = h if isinstance(h, dict) else {}
        vertex = h.get("vertex")
        target = _arap_point([h.get("x"), h.get("y")])
        if not isinstance(vertex, int) \
                or isinstance(vertex, bool) \
                or vertex < 0 or vertex >= n \
                or target is None or vertex in pinned:
            handles_ok = False
            continue
        pinned[vertex] = target
    if not handles_ok:
        add("arap-bad-handles", "error",
            "handles must pin >= %d distinct in-range vertices "
            "to [x, y] targets" % ARAP_MIN_HANDLES,
            "pin the anchor and the moving handle", "handles")
    raw_deformed = d.get("deformed") \
        if isinstance(d.get("deformed"), list) else []
    deformed = [_arap_point(p) for p in raw_deformed]
    deformed_ok = vertices_ok and len(deformed) == n \
        and None not in deformed
    if not deformed_ok:
        add("arap-bad-deformed", "error",
            "deformed positions do not match the %d vertices"
            % n,
            "ship one [x, y] per vertex, in order", "handles")
    facts = {"vertex_count": n, "triangle_count": len(tris),
             "handle_count": len(pinned),
             "max_strain": None, "mean_strain": None,
             "flipped": None, "area_ratio_min": None,
             "area_ratio_max": None, "handle_error": None}
    rigidity_ok = False
    topology_ok = False
    honoured_ok = False
    if deformed_ok and tris and pinned:
        facts.update(_arap_measure(vertices, tris, deformed,
                                   pinned))
        honoured_ok = facts["handle_error"] <= ARAP_HANDLE_TOL
        if not honoured_ok:
            add("arap-handle-not-honoured", "error",
                "a handle sits %.3fpx from its target"
                % facts["handle_error"],
                "pinned vertices land exactly on their targets",
                "handles")
        rigidity_ok = True
        if facts["max_strain"] > ARAP_STRAIN_MAX:
            rigidity_ok = False
            add("arap-strain-high", "error",
                "worst edge strain %.1f%%, over %.0f%%: the "
                "mesh stretches like rubber"
                % (facts["max_strain"] * 100,
                   ARAP_STRAIN_MAX * 100),
                "add handles or soften the move", "rigidity")
        elif facts["max_strain"] > ARAP_STRAIN_WARN:
            rigidity_ok = False
            add("arap-strain-thin", "warning",
                "worst edge strain %.1f%%, over %.0f%%"
                % (facts["max_strain"] * 100,
                   ARAP_STRAIN_WARN * 100),
                "watch the tightest edge for stretching",
                "rigidity")
        if facts["mean_strain"] > ARAP_MEAN_STRAIN_MAX:
            rigidity_ok = False
            add("arap-mean-strain-high", "error",
                "mean edge strain %.1f%%, over %.0f%%"
                % (facts["mean_strain"] * 100,
                   ARAP_MEAN_STRAIN_MAX * 100),
                "the whole mesh is deforming, not bending",
                "rigidity")
        elif facts["mean_strain"] > ARAP_MEAN_STRAIN_WARN:
            rigidity_ok = False
            add("arap-mean-strain-thin", "warning",
                "mean edge strain %.1f%%, over %.0f%%"
                % (facts["mean_strain"] * 100,
                   ARAP_MEAN_STRAIN_WARN * 100),
                "a gentler move keeps the cloth honest",
                "rigidity")
        topology_ok = True
        if facts["flipped"]:
            topology_ok = False
            add("arap-triangle-flipped", "error",
                "%d triangle(s) flipped inside-out"
                % facts["flipped"],
                "unfold the mesh; flipped triangles tear the "
                "texture", "topology")
        lo = facts["area_ratio_min"]
        hi = facts["area_ratio_max"]
        if lo is not None and (lo < ARAP_AREA_MAX[0]
                               or hi > ARAP_AREA_MAX[1]):
            topology_ok = False
            add("arap-area-extreme", "error",
                "triangle area ratios %.2f..%.2f, outside "
                "%.2f..%.2f" % (lo, hi, ARAP_AREA_MAX[0],
                                ARAP_AREA_MAX[1]),
                "area must survive the bend", "topology")
        elif lo is not None and (lo < ARAP_AREA_WARN[0]
                                 or hi > ARAP_AREA_WARN[1]):
            topology_ok = False
            add("arap-area-thin", "warning",
                "triangle area ratios %.2f..%.2f, outside "
                "%.2f..%.2f" % (lo, hi, ARAP_AREA_WARN[0],
                                ARAP_AREA_WARN[1]),
                "watch for pinching or ballooning", "topology")
    status = measured.get("status")
    status_ok = status == "completed"
    if status not in ARAP_STATUSES:
        add("arap-status-unknown", "error",
            "solve status %r is not one of %s"
            % (status, ARAP_STATUSES),
            "report completed or failed honestly", "output")
    elif not status_ok:
        add("arap-solve-failed", "error",
            "the ARAP solve failed",
            "fix the failure before shipping the deformation",
            "output")
    converged = bool(measured.get("converged"))
    if status_ok and not converged:
        add("arap-not-converged", "warning",
            "the solve stopped before converging",
            "run more iterations so the pose is settled",
            "output")
    complete = bool(film_ok and name_ok and vertices_ok
                    and tris_ok and not isolated and handles_ok
                    and deformed_ok and status_ok)
    verified = bool(honoured_ok and rigidity_ok and topology_ok
                    and converged)
    return findings, complete, verified, facts


def _arap_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("arap-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("arap-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "deformation" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _arap_evaluate(d):
    raw, complete, verified, facts = _arap_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _arap_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _arap_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("arap must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    mesh = d.get("mesh") if isinstance(d.get("mesh"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "mesh": {"name": mesh.get("name"),
                     "vertices": [list(v) if isinstance(
                         v, (list, tuple)) else v
                         for v in (mesh.get("vertices") or [])],
                     "triangles": [list(t) if isinstance(
                         t, (list, tuple)) else t
                         for t in (mesh.get("triangles") or [])]},
            "handles": [dict(h) if isinstance(h, dict) else {}
                        for h in (d.get("handles") or [])],
            "deformed": [list(p) if isinstance(
                p, (list, tuple)) else p
                for p in (d.get("deformed") or [])],
            "measured": {"status": measured.get("status"),
                         "iterations": measured.get("iterations"),
                         "converged": bool(
                             measured.get("converged"))},
            "accepted": accepted}


def arap_plan(d):
    """Plan the ARAP deform gate for one deformed mesh
    (as-rigid-as-possible model — model only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "mesh": {"name",
    "vertices", "triangles"}, "handles": [{"vertex", "x",
    "y"}], "deformed": [[x, y], ...], "measured": {"status",
    "iterations", "converged"}, "accepted": [...]}. Use
    :func:`arap_deform` to produce the deformed positions.
    ``arap_ready`` needs zero errors AND completeness AND
    verification (handles honoured, strain bounded, no flips,
    area sane, converged)."""
    normalised = _arap_normalise(d)
    findings, waived, complete, verified, facts = \
        _arap_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "arap", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "arap_ready": errors == 0 and complete and verified,
        "complete": complete,
        "arap_verified": verified,
        "facts": facts})
    return normalised


def arap_check(plan):
    """Validate an :func:`arap_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) or plan.get("kind") != "arap":
        raise ValueError("not an arap_plan dict")
    findings, waived, complete, verified, facts = \
        _arap_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "arap_ready": errors == 0 and complete and verified,
            "complete": complete,
            "arap_verified": verified, "facts": facts,
            "coverage": arap_coverage()}


def arap_report(plan):
    """Gate result + per-code counts for one deformation."""
    result = arap_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = arap_text(plan)
    return result


def arap_text(plan):
    """One-line summary + one line per finding."""
    result = arap_check(plan)
    lines = ["arap: %d error(s), %d warning(s), "
             "arap_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["arap_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def arap_coverage():
    """The six ARAP guarantees, all enforced, plus the honest
    pipeline coverage: arap_deform really solves (local/global
    ARAP), and the gate judges the result."""
    return {"total": len(ARAP_GUARANTEES),
            "enforced": len(ARAP_GUARANTEES),
            "guarantees": [g[0] for g in ARAP_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and mesh declared"},
                {"stage": "mesh", "status": "covered",
                 "note": "triangulation judged"},
                {"stage": "handles", "status": "covered",
                 "note": "pins honoured exactly"},
                {"stage": "rigidity", "status": "covered",
                 "note": "edge strain measured"},
                {"stage": "topology", "status": "covered",
                 "note": "flips and area judged"},
                {"stage": "output", "status": "covered",
                 "note": "solve status judged"},
                {"stage": "solve", "status": "covered",
                 "note": "arap_deform solves for real"},
                {"stage": "render", "status": "new",
                 "note": "texturing the mesh is the "
                 "renderer's job"}]}


# --- shape morph gate (flubber model, from scratch) ------------------
# A shape morph is shippable only when it proves itself: film and
# morph declared; both endpoint polygons real (closed, nonzero area,
# no self-intersection); at least three frames sharing one point
# count; first/last frames actually landing on the resampled,
# start-aligned endpoints; no frame self-intersecting or collapsing
# in area; per-step point travel bounded so the eye can follow; and
# the morph job completed. morph_shapes is a real solver (arc-length
# resampling of both polygons, orientation fix, start-point rotation
# chosen for least total travel, eased interpolation, measured
# facts) so the Pen morphs a moon into a star itself, not just
# judges a record. flubber's idea as executable code + contract:
# model only, no code copied (MIT, STUDIED 408). Distinct from
# graphics_v27.shape_morph (preset SVG rendering) and
# motion_tracks.morph_bridge (transform dicts): this morphs
# arbitrary polygons with a measured quality gate.
MORPH_GUARANTEES = (
    ("declared", "the film and morph are declared"),
    ("shapes", "both endpoint polygons are real and simple"),
    ("frames", "at least three frames, one shared point count"),
    ("endpoints", "first/last frames land on the endpoints"),
    ("topology", "no frame self-intersects or collapses"),
    ("output", "travel bounded and the job completed"),
)

MORPH_STATUSES = ("completed", "failed")
MORPH_MIN_POINTS = 8
MORPH_MIN_FRAMES = 3
MORPH_ENDPOINT_TOL = 0.02
MORPH_ENDPOINT_WARN = 0.005
MORPH_AREA_MIN = 0.35
MORPH_AREA_WARN = 0.55
MORPH_STEP_WARN = 0.12
MORPH_STEP_MAX = 0.30


def _morph_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _morph_point(value):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        x = _morph_num(value[0])
        y = _morph_num(value[1])
        if x is not None and y is not None:
            return (x, y)
    return None


def _morph_polygon(value):
    if not isinstance(value, (list, tuple)):
        return None
    pts = [_morph_point(p) for p in value]
    if len(pts) < 3 or None in pts:
        return None
    if pts[0] == pts[-1] and len(pts) > 3:
        pts = pts[:-1]
    return pts


def _morph_signed_area(pts):
    total = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        total += x1 * y2 - x2 * y1
    return total / 2.0


def _morph_cross(o, a, b):
    return ((a[0] - o[0]) * (b[1] - o[1])
            - (a[1] - o[1]) * (b[0] - o[0]))


def _morph_self_intersections(pts):
    n = len(pts)
    count = 0
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            c, d = pts[j], pts[(j + 1) % n]
            d1 = _morph_cross(c, d, a)
            d2 = _morph_cross(c, d, b)
            d3 = _morph_cross(a, b, c)
            d4 = _morph_cross(a, b, d)
            if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
                    and d1 and d2 and d3 and d4:
                count += 1
    return count


def morph_resample(pts, points):
    """Resample a closed polygon to ``points`` arc-length-even
    points, starting at the first vertex. Bad input raises."""
    poly = _morph_polygon(pts)
    if poly is None or not isinstance(points, int) \
            or isinstance(points, bool) or points < 3:
        raise ValueError("polygon and points >= 3 required")
    segs = []
    total = 0.0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        length = ((b[0] - a[0]) ** 2
                  + (b[1] - a[1]) ** 2) ** 0.5
        segs.append((a, b, length))
        total += length
    if total <= 0:
        raise ValueError("polygon has zero perimeter")
    out = []
    step = total / points
    target = 0.0
    walked = 0.0
    idx = 0
    for _ in range(points):
        while idx < len(segs) - 1 \
                and walked + segs[idx][2] < target:
            walked += segs[idx][2]
            idx += 1
        a, b, length = segs[idx]
        frac = 0.0 if length == 0 else (target - walked) / length
        frac = min(1.0, max(0.0, frac))
        out.append([a[0] + (b[0] - a[0]) * frac,
                    a[1] + (b[1] - a[1]) * frac])
        target += step
    return out


def _morph_align(source, target):
    """Rotate target's start point for least total travel;
    flip its winding first if it opposes the source."""
    src = [tuple(p) for p in source]
    tgt = [tuple(p) for p in target]
    if (_morph_signed_area(src) > 0) \
            != (_morph_signed_area(tgt) > 0):
        tgt = [tgt[0]] + list(reversed(tgt[1:]))
    n = len(src)
    best, best_cost = tgt, None
    for shift in range(n):
        cost = 0.0
        for i in range(n):
            dx = src[i][0] - tgt[(i + shift) % n][0]
            dy = src[i][1] - tgt[(i + shift) % n][1]
            cost += dx * dx + dy * dy
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best = [tgt[(i + shift) % n] for i in range(n)]
    return [list(p) for p in best]


def _morph_measure(frames, source, target):
    diag = 1.0
    all_pts = [p for frame in frames for p in frame]
    if all_pts:
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        diag = max(((max(xs) - min(xs)) ** 2
                    + (max(ys) - min(ys)) ** 2) ** 0.5, 1e-9)
    areas = [abs(_morph_signed_area([tuple(p) for p in f]))
             for f in frames]
    base = max(abs(_morph_signed_area(
        [tuple(p) for p in source])),
        abs(_morph_signed_area(
            [tuple(p) for p in target])), 1e-9)
    step_max = 0.0
    for a, b in zip(frames, frames[1:]):
        for p, q in zip(a, b):
            step_max = max(step_max, ((q[0] - p[0]) ** 2
                                      + (q[1] - p[1]) ** 2) ** 0.5)
    endpoint = 0.0
    if frames and source and target:
        for frame, ref in ((frames[0], source),
                           (frames[-1], target)):
            for p, q in zip(frame, ref):
                endpoint = max(endpoint, ((p[0] - q[0]) ** 2
                                          + (p[1] - q[1]) ** 2)
                               ** 0.5)
    return {"frame_count": len(frames),
            "point_count": len(frames[0]) if frames else 0,
            "diag": diag,
            "endpoint_error": endpoint / diag,
            "area_ratio_min": (min(areas) / base) if areas else None,
            "self_intersections": sum(
                _morph_self_intersections(
                    [tuple(p) for p in f]) for f in frames),
            "step_max": step_max / diag}


def morph_shapes(from_pts, to_pts, points=64, frames=9):
    """Morph one closed polygon into another (flubber model,
    from scratch): arc-length resample both, align winding and
    start point for least travel, ease-interpolate ``frames``
    frames. Returns frames plus measured facts. Bad input
    raises ValueError."""
    if not isinstance(frames, int) or isinstance(frames, bool) \
            or frames < MORPH_MIN_FRAMES:
        raise ValueError("frames int >= %d" % MORPH_MIN_FRAMES)
    if not isinstance(points, int) or isinstance(points, bool) \
            or points < MORPH_MIN_POINTS:
        raise ValueError("points int >= %d" % MORPH_MIN_POINTS)
    source = morph_resample(from_pts, points)
    target = _morph_align(source, morph_resample(to_pts, points))
    out = []
    for k in range(frames):
        t = k / (frames - 1)
        eased = t * t * (3 - 2 * t)
        out.append([[a[0] + (b[0] - a[0]) * eased,
                     a[1] + (b[1] - a[1]) * eased]
                    for a, b in zip(source, target)])
    facts = _morph_measure(out, source, target)
    return {"frames": out, "source": source, "target": target,
            "facts": facts}


def _morph_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    d = d if isinstance(d, dict) else {}
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    morph = d.get("morph") if isinstance(d.get("morph"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    film_ok = bool(str(film.get("name", "") or "").strip())
    if not film_ok:
        add("morph-no-film", "error",
            "no film name is declared",
            "name the film this morph belongs to", "declared")
    name_ok = bool(str(morph.get("name", "") or "").strip())
    if not name_ok:
        add("morph-no-name", "error",
            "no morph name is declared",
            "name the morph so shots can cite it", "declared")
    source = _morph_polygon(morph.get("from"))
    target = _morph_polygon(morph.get("to"))
    shapes_ok = True
    for label, poly in (("from", source), ("to", target)):
        if poly is None or abs(_morph_signed_area(poly)) <= 0 \
                or _morph_self_intersections(poly):
            shapes_ok = False
            add("morph-bad-%s-shape" % label, "error",
                "the %s polygon is missing, degenerate or "
                "self-intersecting" % label,
                "declare a simple closed polygon with real area",
                "shapes")
    raw_frames = d.get("frames") \
        if isinstance(d.get("frames"), list) else []
    frames = []
    frames_ok = len(raw_frames) >= MORPH_MIN_FRAMES
    counts = set()
    for raw in raw_frames:
        poly = _morph_polygon(raw)
        if poly is None:
            frames_ok = False
            continue
        frames.append([list(p) for p in poly])
        counts.add(len(poly))
    if len(counts) != 1 or (counts and min(counts)
                            < MORPH_MIN_POINTS):
        frames_ok = False
    if not frames_ok:
        add("morph-bad-frames", "error",
            "need >= %d frames sharing one point count >= %d, "
            "got %d frame(s), counts %s"
            % (MORPH_MIN_FRAMES, MORPH_MIN_POINTS,
               len(raw_frames), sorted(counts)),
            "ship morph_shapes frames, one count throughout",
            "frames")
    facts = {"frame_count": len(frames), "point_count": 0,
             "diag": None, "endpoint_error": None,
             "area_ratio_min": None, "self_intersections": None,
             "step_max": None}
    endpoints_ok = topology_ok = travel_ok = False
    if shapes_ok and frames_ok:
        count = len(frames[0])
        ref_source = morph_resample(source, count)
        ref_target = _morph_align(
            ref_source, morph_resample(target, count))
        facts = _morph_measure(frames, ref_source, ref_target)
        endpoints_ok = True
        if facts["endpoint_error"] > MORPH_ENDPOINT_TOL:
            endpoints_ok = False
            add("morph-endpoint-miss", "error",
                "first/last frame sits %.1f%% of the diagonal "
                "from its endpoint shape"
                % (facts["endpoint_error"] * 100),
                "the morph must start and land on its shapes",
                "endpoints")
        elif facts["endpoint_error"] > MORPH_ENDPOINT_WARN:
            endpoints_ok = False
            add("morph-endpoint-thin", "warning",
                "endpoint landing is %.2f%% off"
                % (facts["endpoint_error"] * 100),
                "land exactly on the endpoint shapes",
                "endpoints")
        topology_ok = True
        if facts["self_intersections"]:
            topology_ok = False
            add("morph-self-intersecting", "error",
                "%d frame edge crossing(s): the shape folds "
                "through itself" % facts["self_intersections"],
                "realign the start point or add frames",
                "topology")
        if facts["area_ratio_min"] < MORPH_AREA_MIN:
            topology_ok = False
            add("morph-area-collapse", "error",
                "a frame keeps only %.0f%% of the endpoint area"
                % (facts["area_ratio_min"] * 100),
                "the shape must not collapse mid-morph",
                "topology")
        elif facts["area_ratio_min"] < MORPH_AREA_WARN:
            topology_ok = False
            add("morph-area-thin", "warning",
                "thinnest frame keeps %.0f%% of endpoint area"
                % (facts["area_ratio_min"] * 100),
                "watch the pinch at the thinnest frame",
                "topology")
        travel_ok = True
        if facts["step_max"] > MORPH_STEP_MAX:
            travel_ok = False
            add("morph-step-jump", "error",
                "a point jumps %.0f%% of the diagonal in one "
                "frame" % (facts["step_max"] * 100),
                "add frames so the eye can follow", "output")
        elif facts["step_max"] > MORPH_STEP_WARN:
            travel_ok = False
            add("morph-step-thin", "warning",
                "largest per-frame jump is %.0f%% of diagonal"
                % (facts["step_max"] * 100),
                "more frames would smooth the travel", "output")
    status = measured.get("status")
    status_ok = status == "completed"
    if status not in MORPH_STATUSES:
        add("morph-status-unknown", "error",
            "morph status %r is not one of %s"
            % (status, MORPH_STATUSES),
            "report completed or failed honestly", "output")
    elif not status_ok:
        add("morph-job-failed", "error",
            "the morph job failed",
            "fix the failure before shipping the morph", "output")
    complete = bool(film_ok and name_ok and shapes_ok
                    and frames_ok and status_ok)
    verified = bool(endpoints_ok and topology_ok and travel_ok)
    return findings, complete, verified, facts


def _morph_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []

    def add(code, message, hint):
        extra.append({"code": code, "severity": "error",
                      "message": message, "hint": hint,
                      "guarantee": "accepted"})

    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            add("morph-accept-no-reason",
                "finding %r is accepted with no reason" % (code,),
                "accept a finding only with its exact code "
                "and a reason")
        elif code not in raw_codes:
            add("morph-accept-unknown-code",
                "accepted code %r matches no finding on this "
                "morph" % (code,),
                "accept only a finding this gate actually "
                "raised, with its exact code")
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _morph_evaluate(d):
    raw, complete, verified, facts = _morph_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _morph_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _morph_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("morph must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    morph = d.get("morph") if isinstance(d.get("morph"), dict) else {}
    measured = d.get("measured") \
        if isinstance(d.get("measured"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "morph": {"name": morph.get("name"),
                      "from": morph.get("from"),
                      "to": morph.get("to")},
            "frames": d.get("frames") or [],
            "measured": {"status": measured.get("status")},
            "accepted": accepted}


def morph_plan(d):
    """Plan the shape morph gate for one morph (flubber model
    — model only, no code copied).

    ``d`` is a dict: {"film": {"name"}, "morph": {"name",
    "from": [[x, y], ...], "to": [[x, y], ...]}, "frames":
    [[[x, y], ...], ...], "measured": {"status"},
    "accepted": [...]}. Use :func:`morph_shapes` to produce
    the frames. ``morph_ready`` needs zero errors AND
    completeness AND verification (endpoints landed, no
    self-intersection or collapse, travel bounded)."""
    normalised = _morph_normalise(d)
    findings, waived, complete, verified, facts = \
        _morph_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "morph", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "morph_ready": errors == 0 and complete and verified,
        "complete": complete,
        "morph_verified": verified,
        "facts": facts})
    return normalised


def morph_check(plan):
    """Validate a :func:`morph_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) or plan.get("kind") != "morph":
        raise ValueError("not a morph_plan dict")
    findings, waived, complete, verified, facts = \
        _morph_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "morph_ready": errors == 0 and complete and verified,
            "complete": complete,
            "morph_verified": verified, "facts": facts,
            "coverage": morph_coverage()}


def morph_report(plan):
    """Gate result + per-code counts for one morph."""
    result = morph_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = morph_text(plan)
    return result


def morph_text(plan):
    """One-line summary + one line per finding."""
    result = morph_check(plan)
    lines = ["morph: %d error(s), %d warning(s), "
             "morph_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["morph_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def morph_coverage():
    """The six morph guarantees, all enforced, plus the honest
    pipeline coverage: morph_shapes really morphs (resample +
    align + ease), and the gate judges the frames."""
    return {"total": len(MORPH_GUARANTEES),
            "enforced": len(MORPH_GUARANTEES),
            "guarantees": [g[0] for g in MORPH_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and morph declared"},
                {"stage": "shapes", "status": "covered",
                 "note": "endpoint polygons judged"},
                {"stage": "frames", "status": "covered",
                 "note": "frame set judged"},
                {"stage": "endpoints", "status": "covered",
                 "note": "landing measured vs resampled shapes"},
                {"stage": "topology", "status": "covered",
                 "note": "crossings and area judged"},
                {"stage": "output", "status": "covered",
                 "note": "travel and status judged"},
                {"stage": "morph", "status": "covered",
                 "note": "morph_shapes morphs for real"},
                {"stage": "render", "status": "new",
                 "note": "filling the outline is the "
                 "renderer's job"}]}



# --- closed shot-sheet gate (html-anime model, from scratch) --------
# film_pipeline.shot_sheet_plan already compiles the closed sheet
# (fixed 8/12/20 s total, exactly one sakuga shot, closed palette,
# dialogue verbatim). What was missing is proof the RENDER obeyed
# the sheet: this gate judges the measured output against it --
# film/logline declared; shot times sum to an allowed total and
# tile contiguously; exactly one hero (sakuga) shot; every hex the
# render actually used is on the sheet (closed colour script, no
# invented mood colour); non-hero shots stay inside the drawing
# budget in the measured output too; spoken dialogue is verbatim;
# and the render job completed. shot_sheet_schedule really expands
# a sheet into a per-frame schedule (acting on twos, fast elements
# on ones, drawings spread across each shot) so the Pen can time
# frames from the sheet itself, not just judge a record.
# html-anime's idea as executable code + contract: model only, no
# code copied (MIT, STUDIED 420).
SHOT_SHEET_GUARANTEES = (
    ("declared", "the film and logline are declared"),
    ("runtime", "shot times sum to an allowed total, tiling"),
    ("hero", "exactly one sakuga (hero) shot"),
    ("palette", "rendered hexes stay inside the closed palette"),
    ("drawings", "non-hero shots keep the drawing budget"),
    ("output", "dialogue verbatim and the job completed"),
)

SHOT_SHEET_STATUSES = ("completed", "failed")
SHOT_SHEET_TOTALS = (8.0, 12.0, 20.0)
SHOT_SHEET_MAX_DRAWINGS = 3
SHOT_SHEET_HERO_SHARE_WARN = 0.60
SHOT_SHEET_TIME_TOL = 0.05


def _shot_sheet_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def _shot_sheet_hex(value):
    if not isinstance(value, str):
        return None
    h = value.strip().lower()
    if len(h) != 7 or not h.startswith("#") or any(
            c not in "0123456789abcdef" for c in h[1:]):
        return None
    return h


def shot_sheet_schedule(sheet, fps=12):
    """Expand a closed shot sheet into a per-frame schedule.

    Acting runs on twos (a drawing holds two frames); each shot's
    drawings are spread evenly across its seconds; fast elements
    are flagged on ones. Returns {"fps", "total_seconds",
    "frames": [{"frame", "t", "shot", "drawing", "sakuga",
    "fast_on_ones"}]}. Bad input raises ValueError."""
    if not isinstance(sheet, dict) \
            or not isinstance(sheet.get("shots"), list) \
            or not sheet["shots"]:
        raise ValueError("sheet with shots required")
    if isinstance(fps, bool) or not isinstance(fps, int) \
            or not 1 <= fps <= 60:
        raise ValueError("fps must be an int in 1..60")
    frames = []
    for shot in sheet["shots"]:
        if not isinstance(shot, dict):
            raise ValueError("shot must be a dict")
        name = str(shot.get("name", "") or "").strip()
        seconds = _shot_sheet_num(shot.get("seconds"))
        start = _shot_sheet_num(shot.get("start"))
        drawings = shot.get("drawings")
        if not name or seconds is None or seconds <= 0 \
                or start is None or start < 0 \
                or isinstance(drawings, bool) \
                or not isinstance(drawings, int) or drawings < 1:
            raise ValueError("shot needs name/start/seconds/"
                             "drawings")
        count = int(round(seconds * fps))
        if count < 1:
            raise ValueError("shot shorter than one frame")
        fast = [str(e) for e in shot.get("fast_on_ones") or ()]
        for i in range(count):
            frac = i / count
            drawing = min(drawings - 1,
                          int(frac * drawings))
            frames.append({
                "frame": len(frames),
                "t": round(start + i / fps, 6),
                "shot": name, "drawing": drawing,
                "hold": 2 if i % 2 == 0 else 1,
                "sakuga": bool(shot.get("sakuga")),
                "fast_on_ones": list(fast)})
    total = _shot_sheet_num(sheet.get("total_seconds"))
    return {"fps": fps,
            "total_seconds": total if total is not None
            else round(frames[-1]["t"] + 1.0 / fps, 6),
            "frames": frames}


def _shot_sheet_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    sheet = d.get("sheet") if isinstance(d, dict) else {}
    sheet = sheet if isinstance(sheet, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    shots = sheet.get("shots") \
        if isinstance(sheet.get("shots"), list) else []
    shots = [s if isinstance(s, dict) else {} for s in shots]
    mshots = measured.get("shots") \
        if isinstance(measured.get("shots"), list) else []
    mshots = [s if isinstance(s, dict) else {} for s in mshots]
    palette = [_shot_sheet_hex(h)
               for h in sheet.get("palette") or ()]
    palette_set = {h for h in palette if h}
    facts = {"shots": len(shots), "total_seconds": None,
             "hero_shots": 0, "hero_share": None,
             "palette_size": len(palette_set),
             "outside_hexes": [],
             "max_nonhero_drawings": None,
             "measured_total": None}
    complete = True

    if not str(film.get("name", "") or "").strip():
        add("shot-sheet-film-unnamed", "error",
            "the film is not named",
            "declare film.name", "declared")
        complete = False
    if not str(sheet.get("logline", "") or "").strip():
        add("shot-sheet-no-logline", "error",
            "the sheet has no logline",
            "the logline's verb is the hero shot", "declared")
        complete = False
    if not shots:
        add("shot-sheet-no-shots", "error",
            "the sheet declares no shots",
            "compile the sheet before drawing", "runtime")
        complete = False
    if not palette_set or None in palette:
        add("shot-sheet-palette-open", "error",
            "the palette is empty or carries a bad hex",
            "close the colour script: sheet hexes only",
            "palette")
        complete = False

    total = _shot_sheet_num(sheet.get("total_seconds"))
    seconds = [_shot_sheet_num(s.get("seconds")) for s in shots]
    starts = [_shot_sheet_num(s.get("start")) for s in shots]
    if shots and (total is None or None in seconds
                  or None in starts
                  or any(s <= 0 for s in seconds)):
        add("shot-sheet-times-missing", "error",
            "shot starts/seconds or the total are missing",
            "every shot declares start and seconds", "runtime")
        complete = False
    elif shots:
        summed = sum(seconds)
        facts["total_seconds"] = round(summed, 6)
        if not any(abs(total - t) < 1e-9
                   for t in SHOT_SHEET_TOTALS) \
                or abs(summed - total) > SHOT_SHEET_TIME_TOL:
            add("shot-sheet-runtime-total", "error",
                "shots sum to %.3fs, sheet total %ss; allowed "
                "totals are 8/12/20s" % (summed, total),
                "retime the shots to an allowed total",
                "runtime")
        clock = 0.0
        for s, start, secs in zip(shots, starts, seconds):
            if abs(start - clock) > SHOT_SHEET_TIME_TOL:
                add("shot-sheet-runtime-gap", "error",
                    "shot %r starts at %.3fs, expected %.3fs"
                    % (s.get("name"), start, clock),
                    "shots tile contiguously, no gaps/overlaps",
                    "runtime")
                break
            clock += secs

    heroes = [s for s in shots if s.get("sakuga")]
    facts["hero_shots"] = len(heroes)
    if shots and len(heroes) != 1:
        add("shot-sheet-hero-count", "error",
            "%d sakuga shots declared, exactly one allowed"
            % len(heroes),
            "spend the budget on the logline's verb only",
            "hero")
    elif heroes and facts["total_seconds"]:
        share = (_shot_sheet_num(heroes[0].get("seconds")) or 0) \
            / facts["total_seconds"]
        facts["hero_share"] = round(share, 6)
        if share > SHOT_SHEET_HERO_SHARE_WARN:
            add("shot-sheet-hero-dominant", "warning",
                "the hero shot is %.0f%% of the runtime"
                % (share * 100),
                "a hero that is most of the film is no hero",
                "hero")

    names = [str(s.get("name", "") or "").strip() for s in shots]
    if shots and (not all(names)
                  or len(set(names)) != len(names)):
        add("shot-sheet-shot-names", "error",
            "shot names must be unique and non-empty",
            "name every shot once", "declared")
        complete = False
    by_name = {str(m.get("name", "") or "").strip(): m
               for m in mshots}
    if shots and set(by_name) != set(names):
        add("shot-sheet-measured-mismatch", "error",
            "measured shots %s do not match the sheet %s"
            % (sorted(by_name), sorted(names)),
            "measure every sheet shot, nothing extra", "output")
        complete = False
    else:
        outside = []
        used = set()
        mtotal = 0.0
        max_nonhero = 0
        for s in shots:
            m = by_name[str(s.get("name")).strip()]
            msec = _shot_sheet_num(m.get("seconds"))
            if msec is None or abs(
                    msec - (_shot_sheet_num(s.get("seconds"))
                            or 0)) > SHOT_SHEET_TIME_TOL:
                add("shot-sheet-measured-seconds", "error",
                    "shot %r rendered %ss, sheet says %ss"
                    % (s.get("name"), msec, s.get("seconds")),
                    "render the sheet's timing", "runtime")
            else:
                mtotal += msec
            for h in m.get("hexes_used") or ():
                hx = _shot_sheet_hex(h)
                if hx is None or hx not in palette_set:
                    outside.append(str(h))
                else:
                    used.add(hx)
            drawings = m.get("drawings")
            if isinstance(drawings, bool) \
                    or not isinstance(drawings, int) \
                    or drawings < 1:
                add("shot-sheet-drawings-unmeasured", "error",
                    "shot %r has no measured drawing count"
                    % (s.get("name"),),
                    "count the drawings actually rendered",
                    "drawings")
                complete = False
            elif not s.get("sakuga"):
                max_nonhero = max(max_nonhero, drawings)
                if drawings > SHOT_SHEET_MAX_DRAWINGS:
                    add("shot-sheet-drawings-budget", "error",
                        "non-hero shot %r used %d drawings, "
                        "budget is %d"
                        % (s.get("name"), drawings,
                           SHOT_SHEET_MAX_DRAWINGS),
                        "only the hero shot may exceed the "
                        "budget", "drawings")
        facts["measured_total"] = round(mtotal, 6)
        facts["max_nonhero_drawings"] = max_nonhero or None
        facts["outside_hexes"] = sorted(set(outside))
        if outside:
            add("shot-sheet-palette-outside", "error",
                "render used hexes off the sheet: %s"
                % ", ".join(sorted(set(outside))),
                "closed colour script: no invented colours",
                "palette")
        unused = sorted(palette_set - used)
        if unused and not outside:
            add("shot-sheet-palette-unused", "warning",
                "sheet hexes never rendered: %s"
                % ", ".join(unused),
                "drop them from the sheet or use them",
                "palette")

    spoken = measured.get("dialogue_spoken", "")
    if str(spoken or "") != str(sheet.get("dialogue", "")
                                 or ""):
        add("shot-sheet-dialogue-verbatim", "error",
            "spoken dialogue is not the sheet's line verbatim",
            "dialogue verbatim or none", "output")
    status = measured.get("status")
    if status not in SHOT_SHEET_STATUSES:
        add("shot-sheet-status-unknown", "error",
            "render status %r is not completed/failed"
            % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("shot-sheet-output-failed", "error",
            "the render job failed",
            "fix the render before shipping", "output")
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _shot_sheet_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "shot-sheet-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "shot-sheet-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _shot_sheet_evaluate(d):
    raw, complete, verified, facts = \
        _shot_sheet_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _shot_sheet_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _shot_sheet_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("shot sheet bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "sheet": d.get("sheet") or {},
            "measured": d.get("measured") or {},
            "accepted": accepted}


def shot_sheet_plan(d):
    """Plan the closed shot-sheet gate for one render
    (html-anime model — model only, no code copied).

    ``d`` is {"film": {"name"}, "sheet": <shot_sheet_plan dict
    from film_pipeline>, "measured": {"status", "shots":
    [{"name", "seconds", "drawings", "hexes_used"}],
    "dialogue_spoken"}, "accepted": [...]}.
    ``shot_sheet_ready`` needs zero errors AND completeness AND
    verification (allowed total, one hero, closed palette in the
    render, drawing budget kept, dialogue verbatim)."""
    normalised = _shot_sheet_normalise(d)
    findings, waived, complete, verified, facts = \
        _shot_sheet_evaluate(normalised)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "shot_sheet", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "shot_sheet_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "shot_sheet_verified": verified,
        "facts": facts})
    return normalised


def shot_sheet_check(plan):
    """Validate a :func:`shot_sheet_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "shot_sheet":
        raise ValueError("not a shot_sheet_plan dict")
    findings, waived, complete, verified, facts = \
        _shot_sheet_evaluate(plan)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "shot_sheet_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "shot_sheet_verified": verified, "facts": facts,
            "coverage": shot_sheet_coverage()}


def shot_sheet_report(plan):
    """Gate result + per-code counts for one shot sheet."""
    result = shot_sheet_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = shot_sheet_text(plan)
    return result


def shot_sheet_text(plan):
    """One-line summary + one line per finding."""
    result = shot_sheet_check(plan)
    lines = ["shot_sheet: %d error(s), %d warning(s), "
             "shot_sheet_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["shot_sheet_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def shot_sheet_coverage():
    """The six shot-sheet guarantees, all enforced, plus the
    honest pipeline coverage: shot_sheet_plan (film_pipeline)
    compiles the sheet, shot_sheet_schedule expands it to
    frames, and this gate judges the measured render."""
    return {"total": len(SHOT_SHEET_GUARANTEES),
            "enforced": len(SHOT_SHEET_GUARANTEES),
            "guarantees": [g[0] for g in SHOT_SHEET_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and logline declared"},
                {"stage": "runtime", "status": "covered",
                 "note": "allowed total, contiguous tiling"},
                {"stage": "hero", "status": "covered",
                 "note": "exactly one sakuga shot"},
                {"stage": "palette", "status": "covered",
                 "note": "rendered hexes inside the sheet"},
                {"stage": "drawings", "status": "covered",
                 "note": "non-hero drawing budget measured"},
                {"stage": "output", "status": "covered",
                 "note": "dialogue verbatim, job completed"},
                {"stage": "schedule", "status": "covered",
                 "note": "shot_sheet_schedule expands frames"},
                {"stage": "render", "status": "new",
                 "note": "drawing the frames is the "
                 "renderer's job"}]}



# --- sprite manifest gate (sprite-gen model, from scratch) ----------
# texture_atlas_pack already packs the atlas image. What was missing
# is the manifest a player actually consumes -- frame rects, pivots
# and named animations with timing -- and proof it is honest:
# sprite_manifest_compile really builds that manifest (per-animation
# timelines with start/duration per frame), and this gate judges a
# manifest + measured output: film/image declared, frame rects
# inside the atlas and non-overlapping, pivots in range and steady
# inside each animation (a wandering pivot is visible jitter),
# animation frame refs real, fps sane, declared totals equal the
# summed durations, every frame used, measured image/frames match.
# sprite-gen's atlas+manifest.json idea as executable code +
# contract: model only, no code copied (Apache-2.0, STUDIED 421).
SPRITE_MANIFEST_GUARANTEES = (
    ("declared", "the film and atlas image are declared"),
    ("frames", "frame rects inside the atlas, non-overlapping"),
    ("animations", "named animations reference real frames"),
    ("timing", "fps sane and totals equal summed durations"),
    ("pivot", "pivots in range and steady per animation"),
    ("output", "measured image/frames match, job completed"),
)

SPRITE_MANIFEST_STATUSES = ("completed", "failed")
SPRITE_MANIFEST_MIN_FRAMES = 2
SPRITE_MANIFEST_FPS_MAX = 60.0
SPRITE_MANIFEST_PIVOT_WARN = 0.15
SPRITE_MANIFEST_PIVOT_MAX = 0.35
SPRITE_MANIFEST_TIME_TOL = 0.01


def _sprite_num(value):
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    return float(value)


def sprite_manifest_compile(image, width, height, frames,
                            animations):
    """Compile an atlas manifest a player can consume.

    ``frames`` is [{name,x,y,width,height,pivot:[px,py]}];
    ``animations`` is [{name,fps,loop,frames:[name or
    {frame,hold}]}] where hold counts fps ticks (default 1).
    Returns {"version":1,"meta":{image,size},"frames":{name:
    {rect,pivot}},"animations":{name:{fps,loop,total_seconds,
    timeline:[{frame,start,duration}]}}}. Bad input raises
    ValueError; geometry honesty is the gate's job."""
    if not str(image or "").strip():
        raise ValueError("image name required")
    w, h = _sprite_num(width), _sprite_num(height)
    if not w or not h or w <= 0 or h <= 0 \
            or int(w) != w or int(h) != h:
        raise ValueError("atlas width/height positive ints")
    if not isinstance(frames, list) or not frames:
        raise ValueError("frames required")
    out_frames = {}
    for f in frames:
        f = f if isinstance(f, dict) else {}
        name = str(f.get("name", "") or "").strip()
        rect = [_sprite_num(f.get(k))
                for k in ("x", "y", "width", "height")]
        if not name or name in out_frames \
                or None in rect or rect[2] <= 0 \
                or rect[3] <= 0:
            raise ValueError("frame needs unique name + rect")
        pivot = f.get("pivot") or [0.5, 0.5]
        if not isinstance(pivot, (list, tuple)) \
                or len(pivot) != 2 \
                or None in [_sprite_num(v) for v in pivot]:
            raise ValueError("pivot must be [px, py]")
        out_frames[name] = {
            "rect": [int(v) if float(v).is_integer() else v
                     for v in rect],
            "pivot": [float(pivot[0]), float(pivot[1])]}
    if not isinstance(animations, list) or not animations:
        raise ValueError("animations required")
    out_anims = {}
    for a in animations:
        a = a if isinstance(a, dict) else {}
        name = str(a.get("name", "") or "").strip()
        fps = _sprite_num(a.get("fps"))
        refs = a.get("frames")
        if not name or name in out_anims or not fps \
                or fps <= 0 or not isinstance(refs, list) \
                or not refs:
            raise ValueError("animation needs name/fps/frames")
        timeline, clock = [], 0.0
        for ref in refs:
            if isinstance(ref, dict):
                fname = str(ref.get("frame", "") or "").strip()
                hold = _sprite_num(ref.get("hold", 1))
            else:
                fname, hold = str(ref or "").strip(), 1.0
            if fname not in out_frames or not hold \
                    or hold <= 0:
                raise ValueError(
                    "animation frame %r unknown/bad hold"
                    % (fname,))
            dur = hold / fps
            timeline.append({"frame": fname,
                             "start": round(clock, 6),
                             "duration": round(dur, 6)})
            clock += dur
        out_anims[name] = {
            "fps": fps, "loop": bool(a.get("loop")),
            "total_seconds": round(clock, 6),
            "timeline": timeline}
    return {"version": 1,
            "meta": {"image": str(image).strip(),
                     "size": [int(w), int(h)]},
            "frames": out_frames, "animations": out_anims}


def _sprite_manifest_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    man = d.get("manifest") if isinstance(d, dict) else {}
    man = man if isinstance(man, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    meta = man.get("meta") if isinstance(man.get("meta"), dict) \
        else {}
    size = meta.get("size") if isinstance(meta.get("size"),
                                          (list, tuple)) else []
    aw = _sprite_num(size[0]) if len(size) == 2 else None
    ah = _sprite_num(size[1]) if len(size) == 2 else None
    frames = man.get("frames") if isinstance(man.get("frames"),
                                             dict) else {}
    anims = man.get("animations") \
        if isinstance(man.get("animations"), dict) else {}
    facts = {"frames": len(frames), "animations": len(anims),
             "atlas_size": [aw, ah], "unused_frames": [],
             "max_pivot_drift": None, "totals": {}}
    complete = True

    if not str(film.get("name", "") or "").strip():
        add("sprite-manifest-film-unnamed", "error",
            "the film is not named", "declare film.name",
            "declared")
        complete = False
    if not str(meta.get("image", "") or "").strip() \
            or not aw or not ah or aw <= 0 or ah <= 0:
        add("sprite-manifest-image-undeclared", "error",
            "atlas image/size not declared",
            "declare meta.image and meta.size", "declared")
        complete = False
    elif any(int(v) & (int(v) - 1) for v in (aw, ah)):
        add("sprite-manifest-npot", "warning",
            "atlas %sx%s is not power-of-two" % (aw, ah),
            "POT atlases upload everywhere", "declared")
    if len(frames) < SPRITE_MANIFEST_MIN_FRAMES:
        add("sprite-manifest-too-few-frames", "error",
            "%d frame(s): a manifest of one is a file"
            % len(frames), "pack at least two frames", "frames")
        complete = False
    if not anims:
        add("sprite-manifest-no-animations", "error",
            "no animations declared",
            "a manifest without motion is a picture",
            "animations")
        complete = False

    rects = {}
    for name, f in frames.items():
        f = f if isinstance(f, dict) else {}
        rect = f.get("rect") if isinstance(f.get("rect"),
                                           (list, tuple)) else []
        vals = [_sprite_num(v) for v in rect] \
            if len(rect) == 4 else [None]
        if None in vals or vals[2] <= 0 or vals[3] <= 0:
            add("sprite-manifest-bad-rect", "error",
                "frame %r has no honest rect" % (name,),
                "every frame declares x/y/width/height",
                "frames")
            complete = False
            continue
        rects[name] = vals
        if aw and ah and (vals[0] < 0 or vals[1] < 0
                          or vals[0] + vals[2] > aw
                          or vals[1] + vals[3] > ah):
            add("sprite-manifest-rect-outside", "error",
                "frame %r rect %s escapes the %sx%s atlas"
                % (name, vals, aw, ah),
                "repack or grow the atlas", "frames")
        pivot = f.get("pivot") if isinstance(f.get("pivot"),
                                             (list, tuple)) \
            else []
        pv = [_sprite_num(v) for v in pivot] \
            if len(pivot) == 2 else [None]
        if None in pv or not all(0.0 <= v <= 1.0 for v in pv):
            add("sprite-manifest-pivot-outside", "error",
                "frame %r pivot %s outside 0..1"
                % (name, pivot),
                "pivot is normalised inside the frame",
                "pivot")
    names = sorted(rects)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ra, rb = rects[a], rects[b]
            if ra[0] < rb[0] + rb[2] and rb[0] < ra[0] + ra[2] \
                    and ra[1] < rb[1] + rb[3] \
                    and rb[1] < ra[1] + ra[3]:
                add("sprite-manifest-rect-overlap", "error",
                    "frames %r and %r overlap in the atlas"
                    % (a, b), "repack with padding", "frames")

    used, drifts = set(), []
    for aname, a in anims.items():
        a = a if isinstance(a, dict) else {}
        fps = _sprite_num(a.get("fps"))
        if not fps or fps <= 0 or fps > SPRITE_MANIFEST_FPS_MAX:
            add("sprite-manifest-fps-invalid", "error",
                "animation %r fps %r outside 1..%s"
                % (aname, a.get("fps"),
                   SPRITE_MANIFEST_FPS_MAX),
                "declare a playable fps", "timing")
        timeline = a.get("timeline") \
            if isinstance(a.get("timeline"), list) else []
        if len(timeline) < 2:
            add("sprite-manifest-anim-too-short", "warning",
                "animation %r has %d timeline entr(ies)"
                % (aname, len(timeline)),
                "one frame is a still, not an animation",
                "animations")
        total, clock, pivots = 0.0, 0.0, []
        for entry in timeline:
            entry = entry if isinstance(entry, dict) else {}
            fname = entry.get("frame")
            if fname not in frames:
                add("sprite-manifest-frame-ref-missing",
                    "error",
                    "animation %r references missing frame %r"
                    % (aname, fname),
                    "reference packed frames only",
                    "animations")
                continue
            used.add(fname)
            dur = _sprite_num(entry.get("duration"))
            start = _sprite_num(entry.get("start"))
            if not dur or dur <= 0 or start is None \
                    or abs(start - clock) \
                    > SPRITE_MANIFEST_TIME_TOL:
                add("sprite-manifest-timeline-broken",
                    "error",
                    "animation %r entry %r start/duration "
                    "breaks the timeline" % (aname, fname),
                    "compile the timeline, do not hand-time",
                    "timing")
                if dur and dur > 0:
                    clock += dur
                    total += dur
                continue
            clock += dur
            total += dur
            pv = (frames[fname] or {}).get("pivot") or []
            if len(pv) == 2 and all(
                    _sprite_num(v) is not None
                    and 0.0 <= _sprite_num(v) <= 1.0
                    for v in pv):
                pivots.append((float(pv[0]), float(pv[1])))
        facts["totals"][aname] = round(total, 6)
        declared = _sprite_num(a.get("total_seconds"))
        if declared is None or abs(declared - total) \
                > SPRITE_MANIFEST_TIME_TOL:
            add("sprite-manifest-total-mismatch", "error",
                "animation %r declares %ss, timeline sums "
                "%.3fs" % (aname, declared, total),
                "declared total must equal summed durations",
                "timing")
        if len(pivots) >= 2:
            drift = max(
                ((x - pivots[0][0]) ** 2
                 + (y - pivots[0][1]) ** 2) ** 0.5
                for x, y in pivots)
            drifts.append(drift)
            if drift > SPRITE_MANIFEST_PIVOT_MAX:
                add("sprite-manifest-pivot-drift", "error",
                    "animation %r pivot wanders %.2f: "
                    "visible jitter" % (aname, drift),
                    "anchor every frame on the same pivot",
                    "pivot")
            elif drift > SPRITE_MANIFEST_PIVOT_WARN:
                add("sprite-manifest-pivot-drift", "warning",
                    "animation %r pivot drifts %.2f"
                    % (aname, drift),
                    "steady the pivot before shipping",
                    "pivot")
    facts["max_pivot_drift"] = round(max(drifts), 6) \
        if drifts else None
    unused = sorted(set(frames) - used)
    facts["unused_frames"] = unused
    if unused and anims:
        add("sprite-manifest-frames-unused", "warning",
            "packed frame(s) never animated: %s"
            % ", ".join(unused),
            "animate them or drop them from the atlas",
            "animations")

    msize = measured.get("image_size") \
        if isinstance(measured.get("image_size"),
                      (list, tuple)) else []
    if aw and ah and ([_sprite_num(v) for v in msize]
                       != [aw, ah]):
        add("sprite-manifest-measured-size", "error",
            "measured image %s != manifest %sx%s"
            % (msize, aw, ah),
            "ship the image the manifest describes", "output")
        complete = False
    present = measured.get("frames_present")
    if not isinstance(present, list) \
            or sorted(map(str, present)) != sorted(frames):
        add("sprite-manifest-measured-frames", "error",
            "measured frames do not match the manifest",
            "measure every manifest frame, nothing extra",
            "output")
        complete = False
    status = measured.get("status")
    if status not in SPRITE_MANIFEST_STATUSES:
        add("sprite-manifest-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("sprite-manifest-output-failed", "error",
            "the atlas job failed",
            "fix the pack before shipping", "output")
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _sprite_manifest_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "sprite-manifest-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "sprite-manifest-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _sprite_manifest_evaluate(d):
    raw, complete, verified, facts = \
        _sprite_manifest_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _sprite_manifest_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _sprite_manifest_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("sprite manifest bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "manifest": d.get("manifest") or {},
            "measured": d.get("measured") or {},
            "accepted": accepted}


def sprite_manifest_plan(d):
    """Plan the sprite-manifest gate for one atlas
    (sprite-gen model — model only, no code copied).

    ``d`` is {"film": {"name"}, "manifest": <compiled by
    sprite_manifest_compile>, "measured": {"status",
    "image_size": [w, h], "frames_present": [names]},
    "accepted": [...]}. ``sprite_manifest_ready`` needs zero
    errors AND completeness AND verification (rects inside and
    non-overlapping, refs real, timing honest, pivots steady,
    measured output matching)."""
    normalised = _sprite_manifest_normalise(d)
    findings, waived, complete, verified, facts = \
        _sprite_manifest_evaluate(normalised)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "sprite_manifest", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "sprite_manifest_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "sprite_manifest_verified": verified,
        "facts": facts})
    return normalised


def sprite_manifest_check(plan):
    """Validate a :func:`sprite_manifest_plan` dict; findings
    are re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "sprite_manifest":
        raise ValueError("not a sprite_manifest_plan dict")
    findings, waived, complete, verified, facts = \
        _sprite_manifest_evaluate(plan)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "sprite_manifest_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "sprite_manifest_verified": verified,
            "facts": facts,
            "coverage": sprite_manifest_coverage()}


def sprite_manifest_report(plan):
    """Gate result + per-code counts for one manifest."""
    result = sprite_manifest_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = sprite_manifest_text(plan)
    return result


def sprite_manifest_text(plan):
    """One-line summary + one line per finding."""
    result = sprite_manifest_check(plan)
    lines = ["sprite_manifest: %d error(s), %d warning(s), "
             "sprite_manifest_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["sprite_manifest_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def sprite_manifest_coverage():
    """The six sprite-manifest guarantees, all enforced, plus
    honest pipeline coverage: texture_atlas_pack packs,
    sprite_manifest_compile builds the player manifest, this
    gate judges it against the measured atlas."""
    return {"total": len(SPRITE_MANIFEST_GUARANTEES),
            "enforced": len(SPRITE_MANIFEST_GUARANTEES),
            "guarantees": [g[0]
                           for g in SPRITE_MANIFEST_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and atlas image declared"},
                {"stage": "frames", "status": "covered",
                 "note": "rects inside, non-overlapping"},
                {"stage": "animations", "status": "covered",
                 "note": "refs real, frames used"},
                {"stage": "timing", "status": "covered",
                 "note": "fps and totals honest"},
                {"stage": "pivot", "status": "covered",
                 "note": "pivot drift measured per animation"},
                {"stage": "output", "status": "covered",
                 "note": "measured image/frames match"},
                {"stage": "compile", "status": "covered",
                 "note": "sprite_manifest_compile timelines"},
                {"stage": "render", "status": "new",
                 "note": "playing the atlas is the "
                         "player's job"}]}



# --- Arabic font QA gate (fontspector/fontbakery + shaperglot
# model, from scratch) -------------------------------------------
# Dua/lyric typography is the owner's top priority, yet nothing
# proved the chosen font can actually set the words: a missing
# glyph renders as .notdef boxes and a font without init/medi/
# fina shaping features breaks the joins. font_qa_probe really
# reads the font file with the stdlib only (sfnt directory,
# cmap format 4/12, head/maxp/hhea, name, GSUB/GPOS feature
# tags) and measures coverage of the exact texts; this gate
# judges declared font + texts + measured probe: film/font
# declared, every required codepoint present, no presentation-
# form codepoints smuggled into the source text, shaping
# features present, mark/mkmk present when the text carries
# tashkeel, sane metrics, job completed. fontspector (Apache-
# 2.0, STUDIED 449) / fontbakery (Apache-2.0, STUDIED 440)
# check-suite idea + shaperglot (Apache-2.0, STUDIED 450)
# behaviour-over-metadata idea as executable code + contract:
# model only, no code copied.
FONT_QA_GUARANTEES = (
    ("declared", "the film and font are declared"),
    ("coverage", "every required codepoint has a glyph"),
    ("shaping", "init/medi/fina shaping features present"),
    ("marks", "mark/mkmk present when text has tashkeel"),
    ("metrics", "units-per-em and glyph counts are sane"),
    ("output", "measured family matches, job completed"),
)

FONT_QA_STATUSES = ("completed", "failed")
FONT_QA_SHAPING_FEATURES = ("init", "medi", "fina")
FONT_QA_MARK_FEATURES = ("mark", "mkmk")
FONT_QA_UPEM_COMMON = (1000, 2048)


def _font_u16(data, off):
    return int.from_bytes(data[off:off + 2], "big")


def _font_i16(data, off):
    return int.from_bytes(data[off:off + 2], "big",
                          signed=True)


def _font_u32(data, off):
    return int.from_bytes(data[off:off + 4], "big")


def _font_tables(data):
    if len(data) < 12:
        raise ValueError("font file too short")
    base = 0
    if data[:4] == b"ttcf":
        base = _font_u32(data, 12)
    elif data[:4] not in (b"\x00\x01\x00\x00", b"OTTO",
                          b"true", b"typ1"):
        raise ValueError("not an sfnt font")
    count = _font_u16(data, base + 4)
    tables = {}
    for i in range(count):
        rec = base + 12 + i * 16
        tag = data[rec:rec + 4].decode("latin-1")
        tables[tag] = (_font_u32(data, rec + 8),
                       _font_u32(data, rec + 12))
    return tables


def _font_cmap(data, tables):
    if "cmap" not in tables:
        raise ValueError("font has no cmap table")
    off, _ = tables["cmap"]
    count = _font_u16(data, off + 2)
    subs = []
    for i in range(count):
        rec = off + 4 + i * 8
        subs.append((_font_u16(data, rec),
                     _font_u16(data, rec + 2),
                     off + _font_u32(data, rec + 4)))
    rank = {(3, 10): 0, (0, 6): 1, (0, 4): 2, (3, 1): 3,
            (0, 3): 4, (0, 1): 5, (1, 0): 6}
    subs.sort(key=lambda s: rank.get((s[0], s[1]), 9))
    codepoints = set()
    for _plat, _enc, sub in subs:
        fmt = _font_u16(data, sub)
        if fmt == 12:
            groups = _font_u32(data, sub + 12)
            for g in range(groups):
                rec = sub + 16 + g * 12
                start = _font_u32(data, rec)
                end = _font_u32(data, rec + 4)
                glyph = _font_u32(data, rec + 8)
                for cp in range(start, end + 1):
                    if glyph + (cp - start) != 0:
                        codepoints.add(cp)
            return codepoints
        if fmt == 4:
            seg2 = _font_u16(data, sub + 6)
            seg = seg2 // 2
            end_off = sub + 14
            start_off = end_off + seg2 + 2
            delta_off = start_off + seg2
            range_off = delta_off + seg2
            for i in range(seg):
                end = _font_u16(data, end_off + i * 2)
                start = _font_u16(data, start_off + i * 2)
                delta = _font_i16(data, delta_off + i * 2)
                roff = _font_u16(data, range_off + i * 2)
                for cp in range(start, end + 1):
                    if cp == 0xFFFF:
                        continue
                    if roff == 0:
                        glyph = (cp + delta) % 65536
                    else:
                        glyph_at = range_off + i * 2 + roff \
                            + (cp - start) * 2
                        glyph = _font_u16(data, glyph_at)
                        if glyph:
                            glyph = (glyph + delta) % 65536
                    if glyph:
                        codepoints.add(cp)
            return codepoints
    raise ValueError("no format 4/12 cmap subtable")


def _font_features(data, tables, tag):
    if tag not in tables:
        return []
    off, _ = tables[tag]
    feature_list = off + _font_u16(data, off + 6)
    count = _font_u16(data, feature_list)
    tags = []
    for i in range(count):
        rec = feature_list + 2 + i * 6
        tags.append(data[rec:rec + 4].decode("latin-1"))
    return sorted(set(tags))


def _font_family(data, tables):
    if "name" not in tables:
        return ""
    off, _ = tables["name"]
    count = _font_u16(data, off + 2)
    storage = off + _font_u16(data, off + 4)
    best = ""
    for i in range(count):
        rec = off + 6 + i * 12
        plat = _font_u16(data, rec)
        enc = _font_u16(data, rec + 2)
        name_id = _font_u16(data, rec + 6)
        length = _font_u16(data, rec + 8)
        start = storage + _font_u16(data, rec + 10)
        if name_id != 1:
            continue
        raw = data[start:start + length]
        if plat == 3 or (plat == 0 and enc in (3, 4, 6)):
            text = raw.decode("utf-16-be", "replace")
            return text.strip()
        if plat == 1 and not best:
            best = raw.decode("mac-roman", "replace").strip()
    return best


def font_qa_required(texts):
    """Codepoints the texts need (controls excluded)."""
    required = set()
    for text in texts or []:
        for ch in str(text or ""):
            if ord(ch) >= 0x20:
                required.add(ord(ch))
    return sorted(required)


def font_qa_probe(path, texts):
    """Measure a real font file against real texts, stdlib
    only. Returns the measured dict the gate judges: family,
    units_per_em, num_glyphs, ascender/descender, tables,
    GSUB/GPOS feature tags, cmap_count and present/missing
    codepoints for *texts*. Bad files raise ValueError."""
    with open(path, "rb") as fh:
        data = fh.read()
    tables = _font_tables(data)
    cmap = _font_cmap(data, tables)
    required = font_qa_required(texts)
    head = tables.get("head", (0, 0))[0]
    maxp = tables.get("maxp", (0, 0))[0]
    hhea = tables.get("hhea", (0, 0))[0]
    return {
        "status": "completed",
        "family": _font_family(data, tables),
        "units_per_em": _font_u16(data, head + 18)
        if head else 0,
        "num_glyphs": _font_u16(data, maxp + 4)
        if maxp else 0,
        "ascender": _font_i16(data, hhea + 4) if hhea else 0,
        "descender": _font_i16(data, hhea + 6) if hhea else 0,
        "tables": sorted(tables),
        "features": sorted(set(
            _font_features(data, tables, "GSUB")
            + _font_features(data, tables, "GPOS"))),
        "cmap_count": len(cmap),
        "present": [cp for cp in required if cp in cmap],
        "missing": [cp for cp in required if cp not in cmap],
    }


def _font_qa_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    font = d.get("font") if isinstance(d, dict) else {}
    font = font if isinstance(font, dict) else {}
    texts = d.get("texts") if isinstance(d, dict) else []
    texts = texts if isinstance(texts, list) else []
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    required = font_qa_required(texts)
    present = measured.get("present") \
        if isinstance(measured.get("present"), list) else []
    present = {int(cp) for cp in present
               if isinstance(cp, int)
               and not isinstance(cp, bool)}
    missing = [cp for cp in required if cp not in present]
    features = measured.get("features") \
        if isinstance(measured.get("features"), list) else []
    features = {str(f) for f in features}
    joined = "".join(str(t or "") for t in texts)
    marks = sorted({ord(c) for c in joined
                    if 0x064B <= ord(c) <= 0x065F
                    or ord(c) == 0x0670
                    or 0x06D6 <= ord(c) <= 0x06ED})
    pres_forms = sorted({ord(c) for c in joined
                         if 0xFB50 <= ord(c) <= 0xFDFF
                         or 0xFE70 <= ord(c) <= 0xFEFF})
    arabic = [cp for cp in required
              if 0x0600 <= cp <= 0x06FF
              or 0x0750 <= cp <= 0x077F
              or 0x08A0 <= cp <= 0x08FF]
    facts = {"required": len(required),
             "present": len(required) - len(missing),
             "missing": ["U+%04X" % cp for cp in missing],
             "coverage": round(
                 (len(required) - len(missing))
                 / len(required), 6) if required else 0.0,
             "features": sorted(features),
             "marks_in_text": len(marks),
             "presentation_forms": ["U+%04X" % cp
                                    for cp in pres_forms],
             "family": measured.get("family"),
             "units_per_em": measured.get("units_per_em"),
             "num_glyphs": measured.get("num_glyphs"),
             "cmap_count": measured.get("cmap_count")}
    complete = True

    if not str(film.get("name", "") or "").strip():
        add("font-qa-film-unnamed", "error",
            "the film is not named", "declare film.name",
            "declared")
        complete = False
    declared_family = str(font.get("family", "") or "").strip()
    if not declared_family \
            or not str(font.get("path", "") or "").strip():
        add("font-qa-font-undeclared", "error",
            "font family/path not declared",
            "declare font.family and font.path", "declared")
        complete = False
    if not texts or not required:
        add("font-qa-no-texts", "error",
            "no texts declared to set",
            "declare the exact dua/lyric texts", "coverage")
        complete = False
    elif not arabic:
        add("font-qa-no-arabic-text", "error",
            "texts carry no Arabic codepoints",
            "this gate judges Arabic setting", "coverage")
        complete = False
    if missing:
        add("font-qa-missing-glyphs", "error",
            "%d required codepoint(s) have no glyph: %s"
            % (len(missing),
               ", ".join("U+%04X" % cp for cp in missing[:8])),
            "pick a font covering the words, or fix the words",
            "coverage")
    if pres_forms:
        add("font-qa-presentation-forms", "error",
            "source text uses presentation-form codepoints: %s"
            % ", ".join("U+%04X" % cp for cp in pres_forms[:8]),
            "store logical-order Arabic, let shaping form it",
            "shaping")
    shaping_missing = [f for f in FONT_QA_SHAPING_FEATURES
                       if f not in features]
    if arabic and shaping_missing:
        add("font-qa-shaping-features-missing", "error",
            "shaping feature(s) missing: %s — joins will break"
            % ", ".join(shaping_missing),
            "use a properly shaped Arabic font", "shaping")
    if "liga" not in features and arabic:
        add("font-qa-no-ligatures", "warning",
            "no liga feature: lam-alef will not ligate",
            "prefer a font with liga for dua typography",
            "shaping")
    mark_missing = [f for f in FONT_QA_MARK_FEATURES
                    if f not in features]
    if marks and mark_missing:
        add("font-qa-mark-features-missing", "error",
            "text carries %d tashkeel mark(s) but feature(s) "
            "missing: %s" % (len(marks),
                             ", ".join(mark_missing)),
            "tashkeel needs mark/mkmk positioning", "marks")
    upem = measured.get("units_per_em")
    glyphs = measured.get("num_glyphs")
    cmap_count = measured.get("cmap_count")
    metric_problems = []
    if not isinstance(upem, int) or upem <= 0 or upem > 10000:
        metric_problems.append("units_per_em %r" % (upem,))
    if not isinstance(glyphs, int) or glyphs <= 0:
        metric_problems.append("num_glyphs %r" % (glyphs,))
    if not isinstance(cmap_count, int) \
            or cmap_count < len(present):
        metric_problems.append("cmap_count %r" % (cmap_count,))
    if metric_problems:
        add("font-qa-metrics-insane", "error",
            "font metrics are not sane: %s"
            % "; ".join(metric_problems),
            "probe the real font file", "metrics")
        complete = False
    elif upem not in FONT_QA_UPEM_COMMON:
        add("font-qa-upem-unusual", "warning",
            "units_per_em %s is unusual (1000/2048 expected)"
            % upem, "check scaling assumptions", "metrics")
    tables = measured.get("tables") \
        if isinstance(measured.get("tables"), list) else []
    if tables and "GDEF" not in tables:
        add("font-qa-no-gdef", "warning",
            "no GDEF table: mark classes are guesswork",
            "prefer a font shipping GDEF", "marks")
    measured_family = str(measured.get("family", "")
                          or "").strip()
    if declared_family and measured_family \
            and declared_family != measured_family:
        add("font-qa-family-mismatch", "warning",
            "declared family %r, measured %r"
            % (declared_family, measured_family),
            "declare the font actually probed", "output")
    status = measured.get("status")
    if status not in FONT_QA_STATUSES:
        add("font-qa-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("font-qa-output-failed", "error",
            "the font QA job failed",
            "fix the probe before shipping", "output")
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _font_qa_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "font-qa-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "font-qa-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _font_qa_evaluate(d):
    raw, complete, verified, facts = _font_qa_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _font_qa_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _font_qa_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("font QA bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) \
        else {}
    font = d.get("font") if isinstance(d.get("font"), dict) \
        else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "font": {"family": font.get("family"),
                     "path": font.get("path")},
            "texts": d.get("texts") or [],
            "measured": d.get("measured") or {},
            "accepted": accepted}


def font_qa_plan(d):
    """Plan the Arabic font QA gate for one font + texts
    (fontspector/fontbakery/shaperglot model — model only,
    no code copied).

    ``d`` is {"film": {"name"}, "font": {"family", "path"},
    "texts": [...], "measured": <font_qa_probe output>,
    "accepted": [...]}. ``font_qa_ready`` needs zero errors
    AND completeness AND verification (full coverage, shaping
    + mark features, sane metrics, family matching)."""
    normalised = _font_qa_normalise(d)
    findings, waived, complete, verified, facts = \
        _font_qa_evaluate(normalised)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "font_qa", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "font_qa_ready": errors == 0 and complete and verified,
        "complete": complete,
        "font_qa_verified": verified,
        "facts": facts})
    return normalised


def font_qa_check(plan):
    """Validate a :func:`font_qa_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "font_qa":
        raise ValueError("not a font_qa_plan dict")
    findings, waived, complete, verified, facts = \
        _font_qa_evaluate(plan)
    errors = sum(1 for f in findings
                 if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "font_qa_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "font_qa_verified": verified,
            "facts": facts,
            "coverage": font_qa_coverage()}


def font_qa_report(plan):
    """Gate result + per-code counts for one font QA job."""
    result = font_qa_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = font_qa_text(plan)
    return result


def font_qa_text(plan):
    """One-line summary + one line per finding."""
    result = font_qa_check(plan)
    lines = ["font_qa: %d error(s), %d warning(s), "
             "font_qa_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["font_qa_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def font_qa_coverage():
    """The six font-QA guarantees, all enforced, plus honest
    pipeline coverage: font_qa_probe measures the real font,
    this gate judges it against the exact texts."""
    return {"total": len(FONT_QA_GUARANTEES),
            "enforced": len(FONT_QA_GUARANTEES),
            "guarantees": [g[0] for g in FONT_QA_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and font declared"},
                {"stage": "coverage", "status": "covered",
                 "note": "required codepoints measured"},
                {"stage": "shaping", "status": "covered",
                 "note": "init/medi/fina + liga judged"},
                {"stage": "marks", "status": "covered",
                 "note": "mark/mkmk vs tashkeel in text"},
                {"stage": "metrics", "status": "covered",
                 "note": "upem/glyphs/cmap sanity"},
                {"stage": "output", "status": "covered",
                 "note": "family match, job completed"},
                {"stage": "probe", "status": "covered",
                 "note": "font_qa_probe reads sfnt/cmap"},
                {"stage": "render", "status": "new",
                 "note": "setting the type is the "
                         "renderer's job"}]}



# --- Caption QA gate (caption-qa / subtitle-validator model,
# from scratch) --------------------------------------------------
# Dua/lyric captions are the owner's words on screen, yet the
# existing subtitle_cue_qc_plan only warns inside a plan and
# nothing proved a shipped .srt/.vtt file itself: cues can
# overlap, flash past unreadably, run over the film's end, or
# quietly differ from the transcript. caption_qa_parse really
# parses SRT/WebVTT text (stdlib only) into measured cues;
# this gate judges declared film/source/transcript + measured
# parse: declared, timing sane and inside the film, reading
# speed (chars/sec) humane, layout within two lines, text
# verbatim against the transcript, job completed.
# caption-qa (MIT, STUDIED 442) + subtitle-validator
# (MIT-claimed, STUDIED 444) check-suite idea as executable
# code + contract: model only, no code copied.
CAPTION_QA_GUARANTEES = (
    ("declared", "the film and caption source are declared"),
    ("timing", "cues ordered, non-overlapping, inside film"),
    ("reading", "reading speed and cue durations humane"),
    ("layout", "at most two lines, line length bounded"),
    ("verbatim", "cue text matches the transcript exactly"),
    ("output", "parse completed with no parse errors"),
)
CAPTION_QA_STATUSES = ("completed", "failed")
CAPTION_QA_FORMATS = ("srt", "vtt")
CAPTION_QA_CPS_WARN = 17.0
CAPTION_QA_CPS_MAX = 20.0
CAPTION_QA_LINE_WARN = 36
CAPTION_QA_LINE_MAX = 42
CAPTION_QA_MIN_S = 0.6
CAPTION_QA_SHORT_WARN_S = 1.0
CAPTION_QA_LONG_WARN_S = 7.0
CAPTION_QA_MAX_S = 10.0
CAPTION_QA_GAP_WARN_S = 0.08


def _caption_time(token):
    token = token.strip().replace(",", ".")
    parts = token.split(":")
    if len(parts) == 3:
        h, m, sec = parts
    elif len(parts) == 2:
        h, m, sec = "0", parts[0], parts[1]
    else:
        raise ValueError("bad timestamp %r" % token)
    return int(h) * 3600 + int(m) * 60 + float(sec)


def caption_qa_parse(text, fmt=None):
    """Parse real SRT/WebVTT *text* into measured cues.

    Returns {"status", "format", "cues", "parse_errors"} where
    each cue is {"id", "start", "end", "lines", "text"} with
    seconds as floats. Malformed timing lines are recorded in
    parse_errors (never silently dropped); a header/format
    mismatch is a parse error too."""
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    detected = "vtt" if raw.lstrip().startswith("WEBVTT") else "srt"
    fmt = str(fmt or detected).lower()
    errors = []
    if fmt not in CAPTION_QA_FORMATS:
        errors.append("unknown format %r" % fmt)
        fmt = detected
    if fmt != detected:
        errors.append("declared %s but content looks %s"
                      % (fmt, detected))
    blocks = [b.strip("\n") for b in raw.split("\n\n")]
    cues = []
    for block in blocks:
        lines = [ln.rstrip() for ln in block.split("\n")]
        lines = [ln for ln in lines if ln.strip()]
        if not lines:
            continue
        if lines[0].startswith("WEBVTT"):
            lines = lines[1:]
            if not lines:
                continue
        if lines[0].startswith(("NOTE", "STYLE", "REGION")):
            continue
        timing_at = None
        for i, ln in enumerate(lines[:2]):
            if "-->" in ln:
                timing_at = i
                break
        if timing_at is None:
            errors.append("block without timing: %r"
                          % lines[0][:40])
            continue
        cue_id = lines[0].strip() if timing_at == 1 \
            else str(len(cues) + 1)
        timing = lines[timing_at].split("-->")
        try:
            start = _caption_time(timing[0])
            end = _caption_time(timing[1].split()[0])
        except (ValueError, IndexError):
            errors.append("bad timing line: %r"
                          % lines[timing_at][:60])
            continue
        body = lines[timing_at + 1:]
        cues.append({"id": cue_id, "start": round(start, 3),
                     "end": round(end, 3), "lines": body,
                     "text": " ".join(body)})
    return {"status": "completed", "format": fmt,
            "cues": cues, "parse_errors": errors}


def _caption_norm(text):
    return " ".join(str(text or "").split())


def _caption_qa_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    source = d.get("source") if isinstance(d, dict) else {}
    source = source if isinstance(source, dict) else {}
    transcript = d.get("transcript") if isinstance(d, dict) else ""
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    cues = measured.get("cues") \
        if isinstance(measured.get("cues"), list) else []
    cues = [c for c in cues if isinstance(c, dict)]
    parse_errors = measured.get("parse_errors") \
        if isinstance(measured.get("parse_errors"), list) else []
    duration = film.get("duration_s")
    duration = float(duration) if isinstance(
        duration, (int, float)) and not isinstance(
        duration, bool) else 0.0
    cps_rows = []
    for cue in cues:
        dur = float(cue.get("end", 0)) - float(cue.get("start", 0))
        chars = len(str(cue.get("text", "")).replace(" ", ""))
        cps_rows.append(round(chars / dur, 2) if dur > 0 else 0.0)
    facts = {"format": measured.get("format"),
             "cue_count": len(cues),
             "parse_errors": len(parse_errors),
             "max_cps": max(cps_rows) if cps_rows else 0.0,
             "mean_cps": round(sum(cps_rows) / len(cps_rows), 2)
             if cps_rows else 0.0,
             "first_start": cues[0].get("start") if cues else None,
             "last_end": cues[-1].get("end") if cues else None,
             "film_duration_s": duration or None}
    complete = True
    if not str(film.get("name", "") or "").strip() or duration <= 0:
        add("caption-qa-film-undeclared", "error",
            "film name/duration not declared",
            "declare film.name and film.duration_s", "declared")
        complete = False
    declared_fmt = str(source.get("format", "") or "").lower()
    if declared_fmt not in CAPTION_QA_FORMATS \
            or not str(source.get("path", "") or "").strip():
        add("caption-qa-source-undeclared", "error",
            "caption source format/path not declared",
            "declare source.format (srt/vtt) and source.path",
            "declared")
        complete = False
    elif measured.get("format") not in (None, declared_fmt):
        add("caption-qa-format-mismatch", "error",
            "declared %s, parsed %s"
            % (declared_fmt, measured.get("format")),
            "ship the format you declared", "declared")
    if not cues:
        add("caption-qa-no-cues", "error", "no cues parsed",
            "parse a real caption file", "timing")
        complete = False
    prev = None
    for i, cue in enumerate(cues):
        start = float(cue.get("start", 0))
        end = float(cue.get("end", 0))
        dur = end - start
        label = "cue %s" % cue.get("id", i + 1)
        if end <= start:
            add("caption-qa-cue-inverted", "error",
                "%s ends at/before its start" % label,
                "end must follow start", "timing")
        if prev is not None and start < prev[1]:
            add("caption-qa-cue-overlap", "error",
                "%s starts %.3fs before previous cue ends"
                % (label, prev[1] - start),
                "cues must not overlap", "timing")
        elif prev is not None and start - prev[1] \
                < CAPTION_QA_GAP_WARN_S:
            add("caption-qa-gap-flash", "warning",
                "%s follows previous cue after only %.3fs"
                % (label, start - prev[1]),
                "leave a visible gap between cues", "timing")
        if prev is not None and start < prev[0]:
            add("caption-qa-cue-unordered", "error",
                "%s is out of start order" % label,
                "sort cues by start", "timing")
        if duration > 0 and end > duration + 0.05:
            add("caption-qa-past-film-end", "error",
                "%s ends %.2fs, past film end %.2fs"
                % (label, end, duration),
                "retime captions inside the film", "timing")
        if 0 < dur < CAPTION_QA_MIN_S:
            add("caption-qa-cue-too-short", "error",
                "%s shows only %.2fs" % (label, dur),
                "hold each cue at least %.1fs"
                % CAPTION_QA_MIN_S, "reading")
        elif 0 < dur < CAPTION_QA_SHORT_WARN_S:
            add("caption-qa-cue-short", "warning",
                "%s shows only %.2fs" % (label, dur),
                "prefer at least %.1fs per cue"
                % CAPTION_QA_SHORT_WARN_S, "reading")
        if dur > CAPTION_QA_MAX_S:
            add("caption-qa-cue-too-long", "error",
                "%s holds %.2fs" % (label, dur),
                "split cues longer than %.0fs"
                % CAPTION_QA_MAX_S, "reading")
        elif dur > CAPTION_QA_LONG_WARN_S:
            add("caption-qa-cue-long", "warning",
                "%s holds %.2fs" % (label, dur),
                "prefer splitting past %.0fs"
                % CAPTION_QA_LONG_WARN_S, "reading")
        cps = cps_rows[i]
        if cps > CAPTION_QA_CPS_MAX:
            add("caption-qa-reading-too-fast", "error",
                "%s reads at %.1f chars/s (max %.0f)"
                % (label, cps, CAPTION_QA_CPS_MAX),
                "give the words more time or fewer chars",
                "reading")
        elif cps > CAPTION_QA_CPS_WARN:
            add("caption-qa-reading-fast", "warning",
                "%s reads at %.1f chars/s" % (label, cps),
                "dua/lyric captions read best under %.0f cps"
                % CAPTION_QA_CPS_WARN, "reading")
        lines = cue.get("lines") \
            if isinstance(cue.get("lines"), list) else []
        if len(lines) > 2:
            add("caption-qa-too-many-lines", "error",
                "%s has %d lines" % (label, len(lines)),
                "at most two lines per cue", "layout")
        for ln in lines:
            if len(str(ln)) > CAPTION_QA_LINE_MAX:
                add("caption-qa-line-too-long", "error",
                    "%s line is %d chars (max %d)"
                    % (label, len(str(ln)), CAPTION_QA_LINE_MAX),
                    "break the line", "layout")
            elif len(str(ln)) > CAPTION_QA_LINE_WARN:
                add("caption-qa-line-long", "warning",
                    "%s line is %d chars" % (label, len(str(ln))),
                    "prefer lines under %d chars"
                    % CAPTION_QA_LINE_WARN, "layout")
        pres = sorted({ord(c) for c in str(cue.get("text", ""))
                       if 0xFB50 <= ord(c) <= 0xFDFF
                       or 0xFE70 <= ord(c) <= 0xFEFF})
        if pres:
            add("caption-qa-presentation-forms", "error",
                "%s uses presentation-form codepoints: %s"
                % (label, ", ".join("U+%04X" % cp
                                    for cp in pres[:6])),
                "store logical-order Arabic", "layout")
        prev = (start, end)
    joined = _caption_norm(" ".join(
        str(c.get("text", "")) for c in cues))
    expected = _caption_norm(transcript)
    if not expected:
        add("caption-qa-no-transcript", "error",
            "no transcript declared to verify against",
            "declare the exact spoken transcript", "verbatim")
        complete = False
    elif cues and joined != expected:
        add("caption-qa-not-verbatim", "error",
            "cue text differs from transcript (%d vs %d chars)"
            % (len(joined), len(expected)),
            "captions must carry the words verbatim", "verbatim")
    if parse_errors:
        add("caption-qa-parse-errors", "error",
            "%d parse error(s): %s"
            % (len(parse_errors), "; ".join(
                str(e) for e in parse_errors[:3])),
            "fix the caption file syntax", "output")
    status = measured.get("status")
    if status not in CAPTION_QA_STATUSES:
        add("caption-qa-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("caption-qa-output-failed", "error",
            "the caption QA job failed",
            "fix the parse before shipping", "output")
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _caption_qa_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "caption-qa-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "caption-qa-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _caption_qa_evaluate(d):
    raw, complete, verified, facts = _caption_qa_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _caption_qa_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _caption_qa_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("caption QA bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    source = d.get("source") \
        if isinstance(d.get("source"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name"),
                     "duration_s": film.get("duration_s")},
            "source": {"format": source.get("format"),
                       "path": source.get("path")},
            "transcript": d.get("transcript") or "",
            "measured": d.get("measured") or {},
            "accepted": accepted}


def caption_qa_plan(d):
    """Plan the caption QA gate for one caption file
    (caption-qa/subtitle-validator model — model only, no
    code copied).

    ``d`` is {"film": {"name", "duration_s"}, "source":
    {"format", "path"}, "transcript": exact spoken text,
    "measured": <caption_qa_parse output>, "accepted": [...]}.
    ``caption_qa_ready`` needs zero errors AND completeness
    AND verification (verbatim, humane reading, clean parse).
    """
    normalised = _caption_qa_normalise(d)
    findings, waived, complete, verified, facts = \
        _caption_qa_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "caption_qa", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "caption_qa_ready": errors == 0 and complete and verified,
        "complete": complete,
        "caption_qa_verified": verified,
        "facts": facts})
    return normalised


def caption_qa_check(plan):
    """Validate a :func:`caption_qa_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "caption_qa":
        raise ValueError("not a caption_qa_plan dict")
    findings, waived, complete, verified, facts = \
        _caption_qa_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "caption_qa_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "caption_qa_verified": verified,
            "facts": facts,
            "coverage": caption_qa_coverage()}


def caption_qa_report(plan):
    """Gate result + per-code counts for one caption QA job."""
    result = caption_qa_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = caption_qa_text(plan)
    return result


def caption_qa_text(plan):
    """One-line summary + one line per finding."""
    result = caption_qa_check(plan)
    lines = ["caption_qa: %d error(s), %d warning(s), "
             "caption_qa_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["caption_qa_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def caption_qa_coverage():
    """The six caption-QA guarantees, all enforced, plus
    honest pipeline coverage: caption_qa_parse measures the
    real file, this gate judges it against the transcript."""
    return {"total": len(CAPTION_QA_GUARANTEES),
            "enforced": len(CAPTION_QA_GUARANTEES),
            "guarantees": [g[0] for g in CAPTION_QA_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and source declared"},
                {"stage": "timing", "status": "covered",
                 "note": "order/overlap/film-end judged"},
                {"stage": "reading", "status": "covered",
                 "note": "cps and durations measured"},
                {"stage": "layout", "status": "covered",
                 "note": "lines and length bounded"},
                {"stage": "verbatim", "status": "covered",
                 "note": "exact transcript match"},
                {"stage": "output", "status": "covered",
                 "note": "parse errors, job completed"},
                {"stage": "parse", "status": "covered",
                 "note": "caption_qa_parse reads srt/vtt"},
                {"stage": "render", "status": "new",
                 "note": "burning captions in is the "
                         "renderer's job"}]}


# --- Arabic spelling margin gate (tinyfix-ar model, from scratch) ---
# Dua/lyric copy typed by hand carries hamza/taa-marbuta/yaa
# slips, yet a blind corrector is worse than the typo: it can
# rewrite a dialect word or a name. arabic_spell_fix really
# corrects text against a declared lexicon with an Arabic-aware
# weighted edit distance (confusable letters cost less), and
# swaps a word ONLY when the best candidate beats the runner-up
# by a calibrated margin; protected (dialect/name) words are
# never touched, uncertain words stay and are reported.
# tinyfix-ar (MIT weights/code, STUDIED 462) candidate-margin +
# dialect-untouched idea as executable code + contract: model
# only, no code/weights copied.
ARABIC_SPELL_GUARANTEES = (
    ("declared", "film, source text and lexicon declared"),
    ("margin", "every swap beat the runner-up by the margin"),
    ("protected", "protected dialect/name words untouched"),
    ("budget", "changed share inside the wrong-change budget"),
    ("faithful", "corrected text differs only by listed swaps"),
    ("output", "fix job completed, uncertain words reported"),
)
ARABIC_SPELL_STATUSES = ("completed", "failed")
ARABIC_SPELL_MARGIN = 0.25
ARABIC_SPELL_MAX_COST = 1.2
ARABIC_SPELL_MAX_CANDIDATES = 8
ARABIC_SPELL_CHANGED_WARN = 0.10
ARABIC_SPELL_CHANGED_MAX = 0.25
_ARABIC_SPELL_CONFUSE = (
    frozenset("ةه"), frozenset("يىئ"), frozenset("اأإآ"),
    frozenset("وؤ"), frozenset("تة"), frozenset("ضظ"),
    frozenset("دذ"), frozenset("سص"), frozenset("حخ"),
    frozenset("عغ"), frozenset("قك"),
)
_ARABIC_SPELL_TOKEN = None


def _arabic_spell_sub_cost(a, b):
    if a == b:
        return 0.0
    for group in _ARABIC_SPELL_CONFUSE:
        if a in group and b in group:
            return 0.3
    return 1.0


def arabic_spell_distance(a, b):
    """Arabic-aware weighted edit distance: confusable-letter
    substitutions cost 0.3, transposition 0.6, other edits 1."""
    a, b = str(a), str(b)
    prev = [float(j) for j in range(len(b) + 1)]
    prev2 = None
    for i, ca in enumerate(a, 1):
        cur = [float(i)] + [0.0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1.0, cur[j - 1] + 1.0,
                         prev[j - 1]
                         + _arabic_spell_sub_cost(ca, cb))
            if prev2 is not None and j > 1 \
                    and ca == b[j - 2] and a[i - 2] == cb:
                cur[j] = min(cur[j], prev2[j - 2] + 0.6)
        prev2, prev = prev, cur
    return round(prev[len(b)], 3)


def arabic_spell_candidates(word, lexicon,
                            max_candidates=None):
    """Up to 8 lexicon candidates for *word*, cheapest first,
    each {word, cost, score}; exact word excluded."""
    limit = max_candidates or ARABIC_SPELL_MAX_CANDIDATES
    rows = []
    for entry in lexicon or []:
        entry = str(entry).strip()
        if not entry or entry == word:
            continue
        if abs(len(entry) - len(word)) > 2:
            continue
        cost = arabic_spell_distance(word, entry)
        if cost <= ARABIC_SPELL_MAX_COST + 1.0:
            rows.append({"word": entry, "cost": cost,
                         "score": round(1.0 / (1.0 + cost), 4)})
    rows.sort(key=lambda r: (r["cost"], r["word"]))
    return rows[:limit]


def arabic_spell_fix(text, lexicon, protected=(),
                     margin=None, max_cost=None):
    """Really correct Arabic *text* against *lexicon*.

    A word is swapped only when its best candidate costs at
    most max_cost AND beats the runner-up by at least margin
    (a lone candidate needs no margin). Protected words and
    in-lexicon words are never touched; uncertain words stay
    verbatim and are listed. Punctuation/spacing preserved."""
    import re as _re
    margin = ARABIC_SPELL_MARGIN if margin is None else margin
    max_cost = ARABIC_SPELL_MAX_COST \
        if max_cost is None else max_cost
    lex = {str(w).strip() for w in (lexicon or [])
           if str(w).strip()}
    keep = {str(w).strip() for w in (protected or [])
            if str(w).strip()}
    parts = _re.split(r"([^\u0621-\u064A\u066E-\u06D3]+)",
                      str(text or ""))
    changes, uncertain = [], []
    words = protected_kept = 0
    word_index = -1
    for i, part in enumerate(parts):
        if not part or not _re.fullmatch(
                r"[\u0621-\u064A\u066E-\u06D3]+", part):
            continue
        word_index += 1
        words += 1
        if part in keep:
            protected_kept += 1
            continue
        if part in lex or len(part) < 3:
            continue
        cands = arabic_spell_candidates(part, lex)
        if not cands or cands[0]["cost"] > max_cost:
            uncertain.append({"index": word_index,
                              "word": part,
                              "candidates": cands[:3],
                              "reason": "no candidate in budget"})
            continue
        gap = (cands[1]["cost"] - cands[0]["cost"]
               if len(cands) > 1 else None)
        if gap is not None and gap < margin:
            uncertain.append({"index": word_index,
                              "word": part,
                              "candidates": cands[:3],
                              "reason": "margin %.2f < %.2f"
                              % (gap, margin)})
            continue
        changes.append({"index": word_index, "from": part,
                        "to": cands[0]["word"],
                        "cost": cands[0]["cost"],
                        "margin": None if gap is None
                        else round(gap, 3),
                        "candidates": cands[:3]})
        parts[i] = cands[0]["word"]
    return {"status": "completed",
            "original": str(text or ""),
            "corrected": "".join(parts),
            "changes": changes, "uncertain": uncertain,
            "words": words,
            "protected_kept": protected_kept,
            "lexicon_size": len(lex),
            "margin": margin, "max_cost": max_cost}


def _arabic_spell_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    source = d.get("source") if isinstance(d, dict) else {}
    source = source if isinstance(source, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    protected = d.get("protected") if isinstance(d, dict) else []
    protected = [str(p) for p in protected] \
        if isinstance(protected, list) else []
    changes = measured.get("changes") \
        if isinstance(measured.get("changes"), list) else []
    changes = [c for c in changes if isinstance(c, dict)]
    uncertain = measured.get("uncertain") \
        if isinstance(measured.get("uncertain"), list) else []
    words = measured.get("words")
    words = int(words) if isinstance(words, int) \
        and not isinstance(words, bool) else 0
    margin = measured.get("margin")
    margin = float(margin) if isinstance(margin, (int, float)) \
        else ARABIC_SPELL_MARGIN
    max_cost = measured.get("max_cost")
    max_cost = float(max_cost) \
        if isinstance(max_cost, (int, float)) \
        else ARABIC_SPELL_MAX_COST
    changed_share = round(len(changes) / words, 4) if words else 0.0
    costs = [float(c["cost"]) for c in changes
             if isinstance(c.get("cost"), (int, float))]
    gaps = [float(c["margin"]) for c in changes
            if isinstance(c.get("margin"), (int, float))]
    facts = {"words": words, "changed": len(changes),
             "uncertain": len(uncertain),
             "protected_kept": measured.get("protected_kept"),
             "lexicon_size": measured.get("lexicon_size"),
             "changed_share": changed_share,
             "max_cost_used": max(costs) if costs else 0.0,
             "min_margin": min(gaps) if gaps else None}
    complete = True
    if not str(film.get("name", "") or "").strip():
        add("arabic-spell-film-undeclared", "error",
            "film name not declared",
            "declare film.name", "declared")
        complete = False
    if not str(source.get("text", "") or "").strip() \
            or not isinstance(source.get("lexicon_size"), int) \
            or source.get("lexicon_size", 0) <= 0:
        add("arabic-spell-source-undeclared", "error",
            "source text/lexicon size not declared",
            "declare source.text and source.lexicon_size",
            "declared")
        complete = False
    elif measured.get("original") not in (None, source["text"]):
        add("arabic-spell-source-mismatch", "error",
            "measured original differs from declared source",
            "fix the text you declared", "declared")
    for c in changes:
        label = "%s -> %s" % (c.get("from"), c.get("to"))
        if isinstance(c.get("cost"), (int, float)) \
                and c["cost"] > max_cost:
            add("arabic-spell-cost-over-budget", "error",
                "%s costs %.2f (max %.2f)"
                % (label, c["cost"], max_cost),
                "only swap inside the cost budget", "margin")
        if isinstance(c.get("margin"), (int, float)) \
                and c["margin"] < margin:
            add("arabic-spell-margin-too-thin", "error",
                "%s margin %.2f < %.2f"
                % (label, c["margin"], margin),
                "uncertain words stay verbatim", "margin")
        if str(c.get("from")) in protected:
            add("arabic-spell-protected-changed", "error",
                "protected word %r was changed"
                % c.get("from"),
                "dialect/name words are never touched",
                "protected")
    if words and changed_share > ARABIC_SPELL_CHANGED_MAX:
        add("arabic-spell-budget-blown", "error",
            "%.0f%% of words changed (max %.0f%%)"
            % (changed_share * 100,
               ARABIC_SPELL_CHANGED_MAX * 100),
            "a rewrite is not a spelling fix", "budget")
    elif words and changed_share > ARABIC_SPELL_CHANGED_WARN:
        add("arabic-spell-budget-high", "warning",
            "%.0f%% of words changed"
            % (changed_share * 100),
            "review every swap by eye", "budget")
    # Faithful: applying listed swaps to original word tokens
    # must reproduce corrected exactly.
    import re as _re
    original = str(measured.get("original", "") or "")
    corrected = str(measured.get("corrected", "") or "")
    if original and corrected:
        parts = _re.split(r"([^\u0621-\u064A\u066E-\u06D3]+)",
                          original)
        by_index = {c.get("index"): c.get("to")
                    for c in changes}
        idx = -1
        rebuilt = []
        for part in parts:
            if part and _re.fullmatch(
                    r"[\u0621-\u064A\u066E-\u06D3]+", part):
                idx += 1
                rebuilt.append(str(by_index.get(idx, part)))
            else:
                rebuilt.append(part)
        if "".join(rebuilt) != corrected:
            add("arabic-spell-unlisted-change", "error",
                "corrected text differs beyond listed swaps",
                "every change must be listed", "faithful")
    elif not corrected:
        add("arabic-spell-no-output", "error",
            "no corrected text produced",
            "run arabic_spell_fix on the source", "faithful")
        complete = False
    if uncertain:
        add("arabic-spell-uncertain-words", "warning",
            "%d uncertain word(s) kept verbatim: %s"
            % (len(uncertain), ", ".join(
                str(u.get("word")) for u in uncertain[:4]
                if isinstance(u, dict))),
            "owner decides uncertain words", "output")
    status = measured.get("status")
    if status not in ARABIC_SPELL_STATUSES:
        add("arabic-spell-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("arabic-spell-output-failed", "error",
            "the spelling fix job failed",
            "fix the job before shipping", "output")
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _arabic_spell_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "arabic-spell-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "arabic-spell-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _arabic_spell_evaluate(d):
    raw, complete, verified, facts = \
        _arabic_spell_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _arabic_spell_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _arabic_spell_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("arabic spell bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    source = d.get("source") \
        if isinstance(d.get("source"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    return {"film": {"name": film.get("name")},
            "source": {"text": source.get("text"),
                       "lexicon_size": source.get("lexicon_size")},
            "protected": list(d.get("protected") or []),
            "measured": d.get("measured") or {},
            "accepted": accepted}


def arabic_spell_plan(d):
    """Plan the Arabic spelling margin gate for one copy text
    (tinyfix-ar model — model only, no code/weights copied).

    ``d`` is {"film": {"name"}, "source": {"text",
    "lexicon_size"}, "protected": [dialect/name words],
    "measured": <arabic_spell_fix output>, "accepted": [...]}.
    ``arabic_spell_ready`` needs zero errors AND completeness
    AND verification (margin honoured, protected untouched,
    budget kept, no unlisted change, nothing uncertain).
    """
    normalised = _arabic_spell_normalise(d)
    findings, waived, complete, verified, facts = \
        _arabic_spell_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "arabic_spell", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "arabic_spell_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "arabic_spell_verified": verified,
        "facts": facts})
    return normalised


def arabic_spell_check(plan):
    """Validate an :func:`arabic_spell_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "arabic_spell":
        raise ValueError("not an arabic_spell_plan dict")
    findings, waived, complete, verified, facts = \
        _arabic_spell_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "arabic_spell_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "arabic_spell_verified": verified,
            "facts": facts,
            "coverage": arabic_spell_coverage()}


def arabic_spell_report(plan):
    """Gate result + per-code counts for one spelling job."""
    result = arabic_spell_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = arabic_spell_text(plan)
    return result


def arabic_spell_text(plan):
    """One-line summary + one line per finding."""
    result = arabic_spell_check(plan)
    lines = ["arabic_spell: %d error(s), %d warning(s), "
             "arabic_spell_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["arabic_spell_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def arabic_spell_coverage():
    """The six spelling-margin guarantees, all enforced, plus
    honest pipeline coverage: arabic_spell_fix really corrects
    against the lexicon, this gate judges every swap."""
    return {"total": len(ARABIC_SPELL_GUARANTEES),
            "enforced": len(ARABIC_SPELL_GUARANTEES),
            "guarantees": [g[0] for g in ARABIC_SPELL_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, text, lexicon declared"},
                {"stage": "margin", "status": "covered",
                 "note": "swap only past calibrated margin"},
                {"stage": "protected", "status": "covered",
                 "note": "dialect/name words untouched"},
                {"stage": "budget", "status": "covered",
                 "note": "changed share bounded"},
                {"stage": "faithful", "status": "covered",
                 "note": "no unlisted change in output"},
                {"stage": "output", "status": "covered",
                 "note": "uncertain words reported"},
                {"stage": "correct", "status": "covered",
                 "note": "arabic_spell_fix weighted edits"},
                {"stage": "lexicon", "status": "new",
                 "note": "a full MSA lexicon is data the "
                         "owner supplies"}]}


# --- Grade-to-LUT gate (scenario-video-color-grade model) ---
# A colour grade judged on one still must apply identically to
# every frame: per-pixel ops bake into a deterministic 33^3
# .cube LUT that ffmpeg (lut3d) applies frame after frame.
# grade_lut_compile really bakes exposure/white-balance/
# contrast/saturation/CDL slope-offset-power into the lattice,
# grade_lut_parse reads a .cube back, grade_lut_apply really
# trilinear-samples it, and the gate ships the LUT only when
# the baked file reproduces the direct grade on real still
# pixels, clips little of the still, and stays monotonic.
# scenario-video-color-grade (MIT listing, STUDIED 472)
# grade-to-33^3-.cube + still-test-before-video idea as
# executable code + contract: model only, no code copied, the
# paid Scenario preset/mask route excluded.
GRADE_LUT_GUARANTEES = (
    ("declared", "film, look name and still declared"),
    ("recipe", "every grade knob inside its sane range"),
    ("lattice", "size^3 entries, .cube parses clean"),
    ("fidelity", "LUT reproduces the direct grade on pixels"),
    ("safety", "little clipping, grey ramp monotonic"),
    ("output", "compile completed, sha256 pinned"),
)
GRADE_LUT_STATUSES = ("completed", "failed")
GRADE_LUT_SIZES = (17, 33, 65)
GRADE_LUT_DEFAULT_SIZE = 33
GRADE_LUT_RANGES = {
    "exposure_ev": (-2.0, 2.0),
    "contrast": (0.5, 1.5),
    "saturation": (0.0, 2.0),
    "temperature": (-1.0, 1.0),
    "tint": (-1.0, 1.0),
}
GRADE_LUT_MEAN_ERR_WARN = 0.002
GRADE_LUT_MEAN_ERR_MAX = 0.008
GRADE_LUT_MAX_ERR_WARN = 0.02
GRADE_LUT_MAX_ERR_MAX = 0.05
GRADE_LUT_CLIP_WARN = 0.03
GRADE_LUT_CLIP_MAX = 0.12
GRADE_LUT_STEP_WARN = 0.09
GRADE_LUT_STEP_MAX = 0.16


def _grade_lut_recipe(recipe):
    recipe = recipe if isinstance(recipe, dict) else {}
    out = {"exposure_ev": 0.0, "contrast": 1.0,
           "saturation": 1.0, "temperature": 0.0, "tint": 0.0,
           "slope": [1.0, 1.0, 1.0],
           "offset": [0.0, 0.0, 0.0],
           "power": [1.0, 1.0, 1.0]}
    for key in GRADE_LUT_RANGES:
        value = recipe.get(key)
        if isinstance(value, (int, float)) \
                and not isinstance(value, bool):
            out[key] = float(value)
    for key in ("slope", "offset", "power"):
        value = recipe.get(key)
        if isinstance(value, (list, tuple)) and len(value) == 3 \
                and all(isinstance(v, (int, float))
                        and not isinstance(v, bool)
                        for v in value):
            out[key] = [float(v) for v in value]
    return out


def grade_lut_pixel(pixel, recipe):
    """Direct per-pixel grade (unclamped): exposure + white
    balance gains, contrast about mid-grey, saturation about
    Rec.709 luma, then ASC-CDL slope/offset/power."""
    r = _grade_lut_recipe(recipe)
    ev = 2.0 ** r["exposure_ev"]
    gains = (ev * (1.0 + 0.12 * r["temperature"]),
             ev * (1.0 + 0.06 * r["tint"]),
             ev * (1.0 - 0.12 * r["temperature"]))
    x = [float(pixel[i]) * gains[i] for i in range(3)]
    x = [(v - 0.5) * r["contrast"] + 0.5 for v in x]
    luma = 0.2126 * x[0] + 0.7152 * x[1] + 0.0722 * x[2]
    x = [luma + (v - luma) * r["saturation"] for v in x]
    out = []
    for i in range(3):
        v = x[i] * r["slope"][i] + r["offset"][i]
        if r["power"][i] != 1.0:
            v = (abs(v) ** r["power"][i]) \
                * (1.0 if v >= 0 else -1.0)
        out.append(v)
    return out


def grade_lut_compile(recipe, size=GRADE_LUT_DEFAULT_SIZE,
                      title="living-pen-grade"):
    """Bake *recipe* into a .cube LUT (R fastest, B slowest).

    Returns the cube text, entry count, sha256, lattice
    smoothness (largest neighbour step) and grey-ramp
    monotonicity, all measured off the baked lattice."""
    import hashlib as _hashlib
    size = int(size)
    if size not in GRADE_LUT_SIZES:
        raise ValueError("LUT size must be one of %r"
                         % (GRADE_LUT_SIZES,))
    r = _grade_lut_recipe(recipe)
    entries = []
    for bi in range(size):
        for gi in range(size):
            for ri in range(size):
                y = grade_lut_pixel(
                    (ri / (size - 1), gi / (size - 1),
                     bi / (size - 1)), r)
                entries.append([min(1.0, max(0.0, v))
                                for v in y])
    lines = ['TITLE "%s"' % str(title).replace('"', "'"),
             "LUT_3D_SIZE %d" % size,
             "DOMAIN_MIN 0.0 0.0 0.0",
             "DOMAIN_MAX 1.0 1.0 1.0"]
    lines += ["%.6f %.6f %.6f" % tuple(e) for e in entries]
    cube = "\n".join(lines) + "\n"
    max_step = 0.0
    for idx, entry in enumerate(entries):
        ri = idx % size
        if ri + 1 < size:
            nxt = entries[idx + 1]
            step = max(abs(nxt[i] - entry[i]) for i in range(3))
            max_step = max(max_step, step)
    ramp = []
    for i in range(size):
        idx = i * size * size + i * size + i
        e = entries[idx]
        ramp.append(0.2126 * e[0] + 0.7152 * e[1]
                    + 0.0722 * e[2])
    worst_drop = 0.0
    for i in range(1, size):
        worst_drop = max(worst_drop, ramp[i - 1] - ramp[i])
    return {"status": "completed", "title": str(title),
            "size": size, "recipe": r, "entries": entries,
            "entry_count": len(entries), "cube": cube,
            "sha256": _hashlib.sha256(
                cube.encode("utf-8")).hexdigest(),
            "max_step": round(max_step, 6),
            "grey_worst_drop": round(worst_drop, 6),
            "black": [round(v, 6) for v in entries[0]],
            "white": [round(v, 6) for v in entries[-1]]}


def grade_lut_parse(cube):
    """Parse .cube text back: size, title, entries, errors."""
    size, title, entries, errors = None, "", [], []
    for raw in str(cube or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        head = line.split(None, 1)[0].upper()
        if head == "TITLE":
            title = line[5:].strip().strip('"')
        elif head == "LUT_3D_SIZE":
            try:
                size = int(line.split()[1])
            except (IndexError, ValueError):
                errors.append("bad LUT_3D_SIZE line")
        elif head in ("DOMAIN_MIN", "DOMAIN_MAX",
                      "LUT_1D_SIZE", "LUT_1D_INPUT_RANGE",
                      "LUT_3D_INPUT_RANGE"):
            continue
        else:
            parts = line.split()
            try:
                if len(parts) != 3:
                    raise ValueError
                entries.append([float(p) for p in parts])
            except ValueError:
                errors.append("bad entry line %r" % line[:40])
    if size is None:
        errors.append("LUT_3D_SIZE missing")
    elif len(entries) != size ** 3:
        errors.append("entries %d != %d^3" % (len(entries), size))
    return {"size": size, "title": title,
            "entries": entries, "entry_count": len(entries),
            "errors": errors}


def grade_lut_apply(entries, size, pixels):
    """Trilinear-sample the lattice for each [r,g,b] pixel
    (0..1); returns graded pixels, clamped to 0..1."""
    size = int(size)
    out = []
    for pixel in pixels or []:
        pos = [min(1.0, max(0.0, float(pixel[i])))
               * (size - 1) for i in range(3)]
        lo = [min(size - 2, int(v)) for v in pos]
        fr = [pos[i] - lo[i] for i in range(3)]
        acc = [0.0, 0.0, 0.0]
        for db in (0, 1):
            for dg in (0, 1):
                for dr in (0, 1):
                    w = ((fr[0] if dr else 1.0 - fr[0])
                         * (fr[1] if dg else 1.0 - fr[1])
                         * (fr[2] if db else 1.0 - fr[2]))
                    idx = ((lo[2] + db) * size * size
                           + (lo[1] + dg) * size + lo[0] + dr)
                    entry = entries[idx]
                    for i in range(3):
                        acc[i] += w * float(entry[i])
        out.append([min(1.0, max(0.0, v)) for v in acc])
    return out


def grade_lut_measure(compiled, pixels):
    """Probe a compiled LUT on real still *pixels*: apply
    error vs the direct grade, clipped share, mean shift."""
    pixels = [[float(v) for v in p] for p in (pixels or [])]
    graded = grade_lut_apply(compiled["entries"],
                             compiled["size"], pixels)
    errors, clipped, shift = [], 0, 0.0
    for pixel, via_lut in zip(pixels, graded):
        direct_raw = grade_lut_pixel(pixel, compiled["recipe"])
        if any(v < 0.0 or v > 1.0 for v in direct_raw):
            clipped += 1
        direct = [min(1.0, max(0.0, v)) for v in direct_raw]
        errors.append(max(abs(via_lut[i] - direct[i])
                          for i in range(3)))
        shift += sum(abs(via_lut[i] - pixel[i])
                     for i in range(3)) / 3.0
    n = len(pixels) or 1
    return {"samples": len(pixels),
            "mean_apply_error": round(sum(errors) / n, 6),
            "max_apply_error": round(max(errors) if errors
                                     else 0.0, 6),
            "clipped_share": round(clipped / n, 6),
            "mean_shift": round(shift / n, 6)}


def _grade_lut_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    source = d.get("source") if isinstance(d, dict) else {}
    source = source if isinstance(source, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    recipe = _grade_lut_recipe(measured.get("recipe"))
    size = measured.get("size")
    size = size if isinstance(size, int) \
        and not isinstance(size, bool) else 0
    facts = {"size": size,
             "entry_count": measured.get("entry_count"),
             "samples": measured.get("samples"),
             "mean_apply_error":
                 measured.get("mean_apply_error"),
             "max_apply_error": measured.get("max_apply_error"),
             "clipped_share": measured.get("clipped_share"),
             "mean_shift": measured.get("mean_shift"),
             "max_step": measured.get("max_step"),
             "grey_worst_drop": measured.get("grey_worst_drop"),
             "sha256": measured.get("sha256")}
    complete = True
    if not str(film.get("name", "") or "").strip():
        add("grade-lut-film-undeclared", "error",
            "film name not declared",
            "declare film.name", "declared")
        complete = False
    if not str(source.get("look", "") or "").strip() \
            or not str(source.get("still", "") or "").strip():
        add("grade-lut-source-undeclared", "error",
            "look name / test still not declared",
            "declare source.look and source.still",
            "declared")
        complete = False
    for key, (low, high) in GRADE_LUT_RANGES.items():
        if not low <= recipe[key] <= high:
            add("grade-lut-recipe-out-of-range", "error",
                "%s %.3f outside %.2f..%.2f"
                % (key, recipe[key], low, high),
                "keep grade knobs in the sane range", "recipe")
    for key, low, high in (("slope", 0.5, 1.5),
                           ("offset", -0.2, 0.2),
                           ("power", 0.5, 2.0)):
        if any(not low <= v <= high for v in recipe[key]):
            add("grade-lut-recipe-out-of-range", "error",
                "CDL %s %r outside %.2f..%.2f"
                % (key, recipe[key], low, high),
                "keep CDL terms in the sane range", "recipe")
    if size not in GRADE_LUT_SIZES:
        add("grade-lut-size-invalid", "error",
            "LUT size %r is not one of %r"
            % (size, GRADE_LUT_SIZES),
            "bake at 17, 33 or 65", "lattice")
        complete = False
    elif measured.get("entry_count") != size ** 3:
        add("grade-lut-entry-count", "error",
            "entries %r != %d^3"
            % (measured.get("entry_count"), size),
            "the lattice must be complete", "lattice")
    parse_errors = measured.get("parse_errors")
    if isinstance(parse_errors, list) and parse_errors:
        add("grade-lut-parse-errors", "error",
            ".cube re-parse raised %d error(s): %s"
            % (len(parse_errors), parse_errors[0]),
            "ship a .cube ffmpeg can read", "lattice")
    samples = measured.get("samples")
    if not isinstance(samples, int) or samples <= 0:
        add("grade-lut-no-still-probe", "error",
            "no still pixels probed",
            "probe the LUT on a real still first", "fidelity")
        complete = False
    mean_err = measured.get("mean_apply_error")
    if isinstance(mean_err, (int, float)) \
            and mean_err > GRADE_LUT_MEAN_ERR_MAX:
        add("grade-lut-apply-error-high", "error",
            "mean apply error %.5f (max %.5f)"
            % (mean_err, GRADE_LUT_MEAN_ERR_MAX),
            "bake a finer lattice or soften the grade",
            "fidelity")
    elif isinstance(mean_err, (int, float)) \
            and mean_err > GRADE_LUT_MEAN_ERR_WARN:
        add("grade-lut-apply-error-warn", "warning",
            "mean apply error %.5f" % mean_err,
            "check banding on the still", "fidelity")
    max_err = measured.get("max_apply_error")
    if isinstance(max_err, (int, float)) \
            and max_err > GRADE_LUT_MAX_ERR_MAX:
        add("grade-lut-apply-peak-high", "error",
            "peak apply error %.5f (max %.5f)"
            % (max_err, GRADE_LUT_MAX_ERR_MAX),
            "a colour is landing far from the grade",
            "fidelity")
    elif isinstance(max_err, (int, float)) \
            and max_err > GRADE_LUT_MAX_ERR_WARN:
        add("grade-lut-apply-peak-warn", "warning",
            "peak apply error %.5f" % max_err,
            "inspect the worst colour on the still",
            "fidelity")
    clipped = measured.get("clipped_share")
    if isinstance(clipped, (int, float)) \
            and clipped > GRADE_LUT_CLIP_MAX:
        add("grade-lut-clipping-high", "error",
            "%.1f%% of still pixels clip (max %.0f%%)"
            % (clipped * 100, GRADE_LUT_CLIP_MAX * 100),
            "pull exposure/contrast back", "safety")
    elif isinstance(clipped, (int, float)) \
            and clipped > GRADE_LUT_CLIP_WARN:
        add("grade-lut-clipping-warn", "warning",
            "%.1f%% of still pixels clip" % (clipped * 100),
            "check highlights/shadows on the still", "safety")
    drop = measured.get("grey_worst_drop")
    if isinstance(drop, (int, float)) and drop > 0.01:
        add("grade-lut-grey-nonmonotonic", "error",
            "grey ramp drops %.4f (tones would invert)" % drop,
            "fix slope/power so greys stay ordered", "safety")
    step = measured.get("max_step")
    if isinstance(step, (int, float)) \
            and step > GRADE_LUT_STEP_MAX:
        add("grade-lut-lattice-rough", "error",
            "largest lattice step %.4f (max %.2f)"
            % (step, GRADE_LUT_STEP_MAX),
            "the grade is too steep for the lattice",
            "safety")
    elif isinstance(step, (int, float)) \
            and step > GRADE_LUT_STEP_WARN:
        add("grade-lut-lattice-rough-warn", "warning",
            "largest lattice step %.4f" % step,
            "watch for banding", "safety")
    if not str(measured.get("sha256", "") or "").strip():
        add("grade-lut-sha-missing", "error",
            "no sha256 pinned for the .cube",
            "pin the baked file hash", "output")
        complete = False
    status = measured.get("status")
    if status not in GRADE_LUT_STATUSES:
        add("grade-lut-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("grade-lut-output-failed", "error",
            "the LUT compile job failed",
            "fix the job before shipping", "output")
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _grade_lut_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "grade-lut-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "grade-lut-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _grade_lut_evaluate(d):
    raw, complete, verified, facts = \
        _grade_lut_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _grade_lut_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _grade_lut_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("grade lut bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    source = d.get("source") \
        if isinstance(d.get("source"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    measured = dict(d.get("measured") or {})
    # The cube text and lattice stay out of the plan dict;
    # the sha256 pins them.
    measured.pop("cube", None)
    measured.pop("entries", None)
    return {"film": {"name": film.get("name")},
            "source": {"look": source.get("look"),
                       "still": source.get("still")},
            "measured": measured,
            "accepted": accepted}


def grade_lut_plan(d):
    """Plan the grade-to-LUT gate for one look
    (scenario-video-color-grade model — model only, no code
    copied, paid preset route excluded).

    ``d`` is {"film": {"name"}, "source": {"look", "still"},
    "measured": <grade_lut_compile output merged with
    grade_lut_measure probe + parse_errors>, "accepted": [...]}.
    ``grade_lut_ready`` needs zero errors AND completeness AND
    verification (recipe sane, lattice complete and parseable,
    LUT reproduces the grade on the still, little clipping,
    monotonic greys, hash pinned).
    """
    normalised = _grade_lut_normalise(d)
    findings, waived, complete, verified, facts = \
        _grade_lut_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "grade_lut", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "grade_lut_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "grade_lut_verified": verified,
        "facts": facts})
    return normalised


def grade_lut_check(plan):
    """Validate a :func:`grade_lut_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "grade_lut":
        raise ValueError("not a grade_lut_plan dict")
    findings, waived, complete, verified, facts = \
        _grade_lut_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "grade_lut_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "grade_lut_verified": verified,
            "facts": facts,
            "coverage": grade_lut_coverage()}


def grade_lut_report(plan):
    """Gate result + per-code counts for one LUT job."""
    result = grade_lut_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = grade_lut_text(plan)
    return result


def grade_lut_text(plan):
    """One-line summary + one line per finding."""
    result = grade_lut_check(plan)
    lines = ["grade_lut: %d error(s), %d warning(s), "
             "grade_lut_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["grade_lut_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def grade_lut_coverage():
    """The six grade-to-LUT guarantees, all enforced, plus
    honest pipeline coverage: grade_lut_compile bakes the
    .cube, grade_lut_apply/measure prove it on a still, this
    gate judges the result before any frame renders."""
    return {"total": len(GRADE_LUT_GUARANTEES),
            "enforced": len(GRADE_LUT_GUARANTEES),
            "guarantees": [g[0] for g in GRADE_LUT_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film, look, still declared"},
                {"stage": "recipe", "status": "covered",
                 "note": "knobs and CDL in sane ranges"},
                {"stage": "lattice", "status": "covered",
                 "note": "size^3 entries, cube re-parsed"},
                {"stage": "fidelity", "status": "covered",
                 "note": "apply error vs direct grade"},
                {"stage": "safety", "status": "covered",
                 "note": "clipping + monotonic greys"},
                {"stage": "output", "status": "covered",
                 "note": "sha256 pinned, job completed"},
                {"stage": "bake", "status": "covered",
                 "note": "grade_lut_compile writes .cube"},
                {"stage": "apply", "status": "new",
                 "note": "ffmpeg lut3d applies it per frame"}]}


# --- Auto-grade gate (fullgrade model) ---
# A still shot under mixed light carries a colour cast and a
# wrong exposure before any look is applied. auto_grade_measure
# really measures the still (shades-of-grey illuminant estimate,
# median luma, percentile spread, mean saturation),
# auto_grade_correct really solves the correction recipe
# (white-balance gains as CDL slope + exposure EV + gentle
# contrast/saturation) in the exact recipe shape
# grade_lut_compile bakes, applies it to the still pixels and
# re-measures: the gate ships the correction only when the
# cast is gone, the median lands near target and little clips.
# sf-ryanyan/fullgrade (MIT listing, STUDIED 481) automatic
# light/colour correction + shades-of-grey white balance idea
# as executable code + contract: model only, no code copied.
AUTO_GRADE_GUARANTEES = (
    ("declared", "film and source still declared"),
    ("measured", "enough still pixels really measured"),
    ("correction", "recipe inside the grade-LUT sane ranges"),
    ("neutrality", "colour cast removed, not just moved"),
    ("exposure", "median luma lands near target, little clip"),
    ("output", "correction completed, recipe sha256 pinned"),
)
AUTO_GRADE_STATUSES = ("completed", "failed")
AUTO_GRADE_MIN_SAMPLES = 100
AUTO_GRADE_TARGET_MID = 0.42
AUTO_GRADE_CAST_WARN = 0.04
AUTO_GRADE_CAST_MAX = 0.08
AUTO_GRADE_MEDIAN_WARN = (0.36, 0.48)
AUTO_GRADE_MEDIAN_MAX = (0.30, 0.55)
AUTO_GRADE_CLIP_WARN = 0.03
AUTO_GRADE_CLIP_MAX = 0.12
AUTO_GRADE_EV_MAX = 1.5
AUTO_GRADE_GAIN_RANGE = (0.5, 1.5)


def _auto_grade_pixels(pixels):
    out = []
    for pixel in pixels or []:
        try:
            out.append([min(1.0, max(0.0, float(pixel[i])))
                        for i in range(3)])
        except (TypeError, ValueError, IndexError):
            continue
    return out


def _auto_grade_percentile(sorted_values, q):
    if not sorted_values:
        return 0.0
    pos = q * (len(sorted_values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi]
                                - sorted_values[lo]) * (pos - lo)


def auto_grade_measure(pixels):
    """Measure a still: shades-of-grey (Minkowski p=6)
    illuminant, channel cast, median/percentile luma and mean
    saturation, all off the real pixels."""
    pixels = _auto_grade_pixels(pixels)
    n = len(pixels)
    if n == 0:
        return {"samples": 0, "illuminant": [0.0, 0.0, 0.0],
                "cast": 0.0, "median_luma": 0.0, "p05_luma": 0.0,
                "p95_luma": 0.0, "mean_saturation": 0.0}
    norms = []
    for i in range(3):
        norms.append((sum(p[i] ** 6 for p in pixels) / n)
                     ** (1.0 / 6.0))
    grey = (norms[0] * norms[1] * norms[2]) ** (1.0 / 3.0) \
        if all(v > 0 for v in norms) else 0.0
    illuminant = [v / grey if grey else 0.0 for v in norms]
    cast = (max(illuminant) - min(illuminant)) \
        if illuminant else 0.0
    lumas = sorted(0.2126 * p[0] + 0.7152 * p[1]
                   + 0.0722 * p[2] for p in pixels)
    sats = []
    for p in pixels:
        hi, lo = max(p), min(p)
        sats.append((hi - lo) / hi if hi > 0 else 0.0)
    return {"samples": n,
            "illuminant": [round(v, 6) for v in illuminant],
            "cast": round(cast, 6),
            "median_luma": round(
                _auto_grade_percentile(lumas, 0.5), 6),
            "p05_luma": round(
                _auto_grade_percentile(lumas, 0.05), 6),
            "p95_luma": round(
                _auto_grade_percentile(lumas, 0.95), 6),
            "mean_saturation": round(sum(sats) / n, 6)}


def auto_grade_correct(pixels, target_mid=AUTO_GRADE_TARGET_MID,
                       strength=1.0):
    """Solve + apply the correction on real still *pixels*.

    White-balance gains (grey / illuminant) become the CDL
    slope, exposure EV lifts the median luma to *target_mid*,
    contrast gently opens a narrow percentile spread and
    saturation nudges toward a natural mean -- all blended by
    *strength* toward identity, clamped to the grade-LUT sane
    ranges, then re-measured on the corrected pixels. The
    returned recipe feeds grade_lut_compile unchanged."""
    import hashlib as _hashlib
    import json as _json
    import math as _math
    pixels = _auto_grade_pixels(pixels)
    before = auto_grade_measure(pixels)
    strength = min(1.0, max(0.0, float(strength)))
    target_mid = min(0.6, max(0.25, float(target_mid)))
    gains = []
    for v in before["illuminant"]:
        gain = 1.0 / v if v > 0 else 1.0
        gain = min(AUTO_GRADE_GAIN_RANGE[1],
                   max(AUTO_GRADE_GAIN_RANGE[0], gain))
        gains.append(1.0 + (gain - 1.0) * strength)
    median = before["median_luma"]
    ev = _math.log2(target_mid / median) if median > 0 else 0.0
    ev = min(AUTO_GRADE_EV_MAX,
             max(-AUTO_GRADE_EV_MAX, ev)) * strength
    spread = before["p95_luma"] - before["p05_luma"]
    contrast = 0.75 / spread if spread > 0 else 1.0
    contrast = min(1.20, max(0.90, contrast))
    contrast = 1.0 + (contrast - 1.0) * strength
    sat = before["mean_saturation"]
    saturation = 0.35 / sat if sat > 0 else 1.0
    saturation = min(1.20, max(0.85, saturation))
    saturation = 1.0 + (saturation - 1.0) * strength
    recipe = {"exposure_ev": round(ev, 6),
              "contrast": round(contrast, 6),
              "saturation": round(saturation, 6),
              "temperature": 0.0, "tint": 0.0,
              "slope": [round(g, 6) for g in gains],
              "offset": [0.0, 0.0, 0.0],
              "power": [1.0, 1.0, 1.0]}
    # Contrast/saturation move the median after EV is solved,
    # so iterate: apply, re-measure, trim EV once toward the
    # target. The shipped recipe is the iterated one.
    corrected, clipped, after = [], 0, before
    for _pass in range(2):
        corrected, clipped = [], 0
        for pixel in pixels:
            raw = grade_lut_pixel(pixel, recipe)
            if any(v < 0.0 or v > 1.0 for v in raw):
                clipped += 1
            corrected.append([min(1.0, max(0.0, v))
                              for v in raw])
        after = auto_grade_measure(corrected)
        median_after = after["median_luma"]
        if median_after <= 0 or _pass == 1:
            break
        trim = _math.log2(target_mid / median_after)
        recipe["exposure_ev"] = round(min(
            AUTO_GRADE_EV_MAX, max(-AUTO_GRADE_EV_MAX,
                                   recipe["exposure_ev"]
                                   + trim * strength)), 6)
    n = len(pixels) or 1
    return {"status": "completed" if pixels else "failed",
            "samples": len(pixels),
            "target_mid": target_mid,
            "strength": strength,
            "recipe": recipe,
            "before": before, "after": after,
            "cast_before": before["cast"],
            "cast_after": after["cast"],
            "median_before": before["median_luma"],
            "median_after": after["median_luma"],
            "clipped_share": round(clipped / n, 6),
            "sha256": _hashlib.sha256(_json.dumps(
                recipe, sort_keys=True).encode(
                    "utf-8")).hexdigest()}


def _auto_grade_raw_findings(d):
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    source = d.get("source") if isinstance(d, dict) else {}
    source = source if isinstance(source, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    recipe = _grade_lut_recipe(measured.get("recipe"))
    facts = {"samples": measured.get("samples"),
             "strength": measured.get("strength"),
             "target_mid": measured.get("target_mid"),
             "cast_before": measured.get("cast_before"),
             "cast_after": measured.get("cast_after"),
             "median_before": measured.get("median_before"),
             "median_after": measured.get("median_after"),
             "clipped_share": measured.get("clipped_share"),
             "recipe": recipe,
             "sha256": measured.get("sha256")}
    complete = True
    if not str(film.get("name", "") or "").strip():
        add("auto-grade-film-undeclared", "error",
            "film name not declared",
            "declare film.name", "declared")
        complete = False
    if not str(source.get("still", "") or "").strip():
        add("auto-grade-source-undeclared", "error",
            "source still not declared",
            "declare source.still", "declared")
        complete = False
    samples = measured.get("samples")
    if not isinstance(samples, int) \
            or samples < AUTO_GRADE_MIN_SAMPLES:
        add("auto-grade-too-few-samples", "error",
            "only %r still pixels measured (min %d)"
            % (samples, AUTO_GRADE_MIN_SAMPLES),
            "measure a real still, not a handful of pixels",
            "measured")
        complete = False
    strength = measured.get("strength")
    if not isinstance(strength, (int, float)) \
            or isinstance(strength, bool) \
            or not 0.0 < strength <= 1.0:
        add("auto-grade-strength-invalid", "error",
            "strength %r is not in (0, 1]" % (strength,),
            "blend the correction with strength in (0, 1]",
            "correction")
    for key, (low, high) in GRADE_LUT_RANGES.items():
        if not low <= recipe[key] <= high:
            add("auto-grade-recipe-out-of-range", "error",
                "%s %.3f outside %.2f..%.2f"
                % (key, recipe[key], low, high),
                "keep the correction in the sane range",
                "correction")
    if any(not AUTO_GRADE_GAIN_RANGE[0] <= v
           <= AUTO_GRADE_GAIN_RANGE[1]
           for v in recipe["slope"]):
        add("auto-grade-gain-out-of-range", "error",
            "white-balance gains %r outside %.2f..%.2f"
            % (recipe["slope"], AUTO_GRADE_GAIN_RANGE[0],
               AUTO_GRADE_GAIN_RANGE[1]),
            "a gain that large is a lighting problem, "
            "not a grade", "correction")
    cast_before = measured.get("cast_before")
    cast_after = measured.get("cast_after")
    if isinstance(cast_after, (int, float)) \
            and cast_after > AUTO_GRADE_CAST_MAX:
        add("auto-grade-cast-remains", "error",
            "cast %.3f remains after correction (max %.2f)"
            % (cast_after, AUTO_GRADE_CAST_MAX),
            "the illuminant estimate did not neutralise",
            "neutrality")
    elif isinstance(cast_after, (int, float)) \
            and cast_after > AUTO_GRADE_CAST_WARN:
        add("auto-grade-cast-warn", "warning",
            "cast %.3f remains after correction" % cast_after,
            "check skin tones on the still", "neutrality")
    if isinstance(cast_before, (int, float)) \
            and isinstance(cast_after, (int, float)) \
            and cast_before > AUTO_GRADE_CAST_WARN \
            and cast_after >= cast_before:
        add("auto-grade-cast-not-improved", "error",
            "cast %.3f -> %.3f: correction made it no better"
            % (cast_before, cast_after),
            "re-measure; do not ship a correction that "
            "does not correct", "neutrality")
    median_after = measured.get("median_after")
    if isinstance(median_after, (int, float)):
        if not AUTO_GRADE_MEDIAN_MAX[0] <= median_after \
                <= AUTO_GRADE_MEDIAN_MAX[1]:
            add("auto-grade-median-off-target", "error",
                "median luma %.3f after correction "
                "(allowed %.2f..%.2f)"
                % (median_after, AUTO_GRADE_MEDIAN_MAX[0],
                   AUTO_GRADE_MEDIAN_MAX[1]),
                "exposure did not land; re-solve EV",
                "exposure")
        elif not AUTO_GRADE_MEDIAN_WARN[0] <= median_after \
                <= AUTO_GRADE_MEDIAN_WARN[1]:
            add("auto-grade-median-warn", "warning",
                "median luma %.3f after correction"
                % median_after,
                "close to target, check the still",
                "exposure")
    clipped = measured.get("clipped_share")
    if isinstance(clipped, (int, float)) \
            and clipped > AUTO_GRADE_CLIP_MAX:
        add("auto-grade-clipping-high", "error",
            "%.1f%% of still pixels clip (max %.0f%%)"
            % (clipped * 100, AUTO_GRADE_CLIP_MAX * 100),
            "lower strength or target_mid", "exposure")
    elif isinstance(clipped, (int, float)) \
            and clipped > AUTO_GRADE_CLIP_WARN:
        add("auto-grade-clipping-warn", "warning",
            "%.1f%% of still pixels clip" % (clipped * 100),
            "check highlights/shadows on the still",
            "exposure")
    if not str(measured.get("sha256", "") or "").strip():
        add("auto-grade-sha-missing", "error",
            "no sha256 pinned for the recipe",
            "pin the correction recipe hash", "output")
        complete = False
    status = measured.get("status")
    if status not in AUTO_GRADE_STATUSES:
        add("auto-grade-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("auto-grade-output-failed", "error",
            "the auto-grade job failed",
            "fix the job before shipping", "output")
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _auto_grade_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "auto-grade-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "auto-grade-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _auto_grade_evaluate(d):
    raw, complete, verified, facts = \
        _auto_grade_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _auto_grade_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _auto_grade_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("auto grade bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    source = d.get("source") \
        if isinstance(d.get("source"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    measured = dict(d.get("measured") or {})
    return {"film": {"name": film.get("name")},
            "source": {"still": source.get("still")},
            "measured": measured,
            "accepted": accepted}


def auto_grade_plan(d):
    """Plan the auto-grade gate for one still (fullgrade
    model -- model only, no code copied).

    ``d`` is {"film": {"name"}, "source": {"still"},
    "measured": <auto_grade_correct output>,
    "accepted": [...]}. ``auto_grade_ready`` needs zero
    errors AND completeness AND verification (cast removed,
    median on target, little clipping, recipe in range and
    hash-pinned, ready to bake via grade_lut_compile).
    """
    normalised = _auto_grade_normalise(d)
    findings, waived, complete, verified, facts = \
        _auto_grade_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "auto_grade", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "auto_grade_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "auto_grade_verified": verified,
        "facts": facts})
    return normalised


def auto_grade_check(plan):
    """Validate an :func:`auto_grade_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "auto_grade":
        raise ValueError("not an auto_grade_plan dict")
    findings, waived, complete, verified, facts = \
        _auto_grade_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "auto_grade_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "auto_grade_verified": verified,
            "facts": facts,
            "coverage": auto_grade_coverage()}


def auto_grade_report(plan):
    """Gate result + per-code counts for one correction job."""
    result = auto_grade_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = auto_grade_text(plan)
    return result


def auto_grade_text(plan):
    """One-line summary + one line per finding."""
    result = auto_grade_check(plan)
    lines = ["auto_grade: %d error(s), %d warning(s), "
             "auto_grade_ready=%s — %s"
             % (result["errors"], result["warnings"],
                result["auto_grade_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def auto_grade_coverage():
    """The six auto-grade guarantees, all enforced, plus
    honest pipeline coverage: auto_grade_measure reads the
    still, auto_grade_correct solves + re-measures, this gate
    judges it, grade_lut_compile bakes the recipe."""
    return {"total": len(AUTO_GRADE_GUARANTEES),
            "enforced": len(AUTO_GRADE_GUARANTEES),
            "guarantees": [g[0] for g in AUTO_GRADE_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and still declared"},
                {"stage": "measured", "status": "covered",
                 "note": "shades-of-grey illuminant + luma"},
                {"stage": "correction", "status": "covered",
                 "note": "gains/EV/contrast/saturation solved"},
                {"stage": "neutrality", "status": "covered",
                 "note": "cast re-measured after correction"},
                {"stage": "exposure", "status": "covered",
                 "note": "median + clipping re-measured"},
                {"stage": "output", "status": "covered",
                 "note": "recipe sha256 pinned"},
                {"stage": "bake", "status": "covered",
                 "note": "recipe feeds grade_lut_compile"},
                {"stage": "look", "status": "new",
                 "note": "creative look stays the owner's"}]}


# --- Word-caption round-trip gate (lattifai-captions model) ---
# Word timings from ASR must survive export: word_caption_compile
# groups them with the existing karaoke_cues, writes real WebVTT
# with inline word timestamps plus an SRT twin, then re-parses
# the VTT and measures drift + verbatim survival. The gate ships
# only when the round-trip is faithful and readable.
# lattifai-captions (Apache-2.0, STUDIED 492) word-timed caption
# idea as executable code + contract: model only, no code copied.
WORD_CAPTION_GUARANTEES = (
    ("declared", "film and word-timing source declared"),
    ("words", "enough real word timings compiled"),
    ("cues", "cues grouped short enough to read"),
    ("timing", "word durations and order sane"),
    ("roundtrip", "VTT re-parse drift tiny, text verbatim"),
    ("output", "compile completed, VTT sha256 pinned"),
)
WORD_CAPTION_STATUSES = ("completed", "failed")
WORD_CAPTION_MIN_WORDS = 3
WORD_CAPTION_MAX_WORDS_PER_CUE = 6
WORD_CAPTION_MAX_CUE_S = 3.5
WORD_CAPTION_CPS_WARN = 17.0
WORD_CAPTION_CPS_MAX = 25.0
WORD_CAPTION_WORD_MIN_S = 0.08
WORD_CAPTION_WORD_WARN_S = 0.12
WORD_CAPTION_WORD_MAX_S = 2.0
WORD_CAPTION_DRIFT_MAX_S = 0.005


def _word_caption_stamp(seconds, comma=False):
    ms = int(round(max(0.0, float(seconds)) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    sep = "," if comma else "."
    return "%02d:%02d:%02d%s%03d" % (h, m, sec, sep, ms)


def word_caption_parse_vtt(text):
    """Parse WebVTT with inline word timestamps back to words.

    Returns {"status", "cues", "words", "parse_errors"}; each
    word is {"word", "start_s"} from its inline stamp (the cue
    start stamps the first word). Malformed stamps are recorded,
    never silently dropped."""
    import re as _re
    raw = str(text or "").replace("\r\n", "\n")
    errors, cues, words = [], [], []
    if not raw.lstrip().startswith("WEBVTT"):
        errors.append("missing WEBVTT header")
    for block in raw.split("\n\n"):
        lines = [ln.rstrip() for ln in block.split("\n")
                 if ln.strip()]
        timing = [ln for ln in lines if "-->" in ln]
        if not timing:
            continue
        try:
            start = _caption_time(timing[0].split("-->")[0])
            end = _caption_time(
                timing[0].split("-->")[1].split()[0])
        except (ValueError, IndexError):
            errors.append("bad timing line: %r" % timing[0][:60])
            continue
        body = " ".join(lines[lines.index(timing[0]) + 1:])
        cue_words, cursor = [], start
        for token in _re.split(r"(<[^>]+>)", body):
            if not token:
                continue
            if token.startswith("<"):
                stamp = token[1:-1].strip()
                try:
                    cursor = _caption_time(stamp)
                except ValueError:
                    errors.append("bad inline stamp %r" % stamp)
                continue
            for word in token.split():
                entry = {"word": word,
                         "start_s": round(cursor, 3)}
                cue_words.append(entry)
                words.append(entry)
        cues.append({"start_s": round(start, 3),
                     "end_s": round(end, 3),
                     "text": " ".join(w["word"]
                                       for w in cue_words),
                     "words": cue_words})
    return {"status": "completed", "cues": cues, "words": words,
            "parse_errors": errors}


def word_caption_compile(word_timings, max_words=6,
                         max_duration_s=3.0, max_gap_s=0.8):
    """Compile word timings to word-timed WebVTT + SRT, proven
    by re-parsing the VTT: max start drift and verbatim text
    are measured, not claimed. Reuses karaoke_cues grouping."""
    import hashlib as _hashlib
    cues = karaoke_cues(word_timings, max_words=max_words,
                        max_duration_s=max_duration_s,
                        max_gap_s=max_gap_s)
    vtt_lines, srt_lines = ["WEBVTT", ""], []
    for i, cue in enumerate(cues, 1):
        vtt_lines.append("%s --> %s" % (
            _word_caption_stamp(cue["start_s"]),
            _word_caption_stamp(cue["end_s"])))
        parts = []
        for j, w in enumerate(cue["words"]):
            if j:
                parts.append("<%s>" % _word_caption_stamp(
                    w["start_s"]))
            parts.append(w["word"])
        vtt_lines.append(" ".join(parts))
        vtt_lines.append("")
        srt_lines.append(str(i))
        srt_lines.append("%s --> %s" % (
            _word_caption_stamp(cue["start_s"], comma=True),
            _word_caption_stamp(cue["end_s"], comma=True)))
        srt_lines.append(cue["text"])
        srt_lines.append("")
    vtt = "\n".join(vtt_lines)
    srt = "\n".join(srt_lines)
    parsed = word_caption_parse_vtt(vtt)
    source = [w for cue in cues for w in cue["words"]]
    drift = 0.0
    for want, got in zip(source, parsed["words"]):
        drift = max(drift, abs(want["start_s"] - got["start_s"]))
    verbatim = ([w["word"] for w in source]
                == [w["word"] for w in parsed["words"]]
                and not parsed["parse_errors"])
    durations = [w["end_s"] - w["start_s"] for w in source]
    cps = [len(cue["text"]) / max(0.001, cue["end_s"]
                                   - cue["start_s"])
           for cue in cues]
    return {"status": "completed" if source else "failed",
            "word_count": len(source), "cue_count": len(cues),
            "max_words_per_cue": max(
                (len(c["words"]) for c in cues), default=0),
            "max_cue_s": round(max(
                (c["end_s"] - c["start_s"] for c in cues),
                default=0.0), 6),
            "max_cps": round(max(cps, default=0.0), 6),
            "min_word_s": round(min(durations, default=0.0), 6),
            "max_word_s": round(max(durations, default=0.0), 6),
            "max_drift_s": round(drift, 6),
            "verbatim": verbatim, "cues": cues,
            "vtt": vtt, "srt": srt,
            "sha256": _hashlib.sha256(
                vtt.encode("utf-8")).hexdigest()}


def _word_caption_raw_findings(d):
    import hashlib as _hashlib
    findings = []

    def add(code, severity, message, hint, guarantee):
        findings.append({"code": code, "severity": severity,
                         "message": message, "hint": hint,
                         "guarantee": guarantee})

    film = d.get("film") if isinstance(d, dict) else {}
    film = film if isinstance(film, dict) else {}
    source = d.get("source") if isinstance(d, dict) else {}
    source = source if isinstance(source, dict) else {}
    measured = d.get("measured") if isinstance(d, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    facts = {k: measured.get(k) for k in (
        "word_count", "cue_count", "max_words_per_cue",
        "max_cue_s", "max_cps", "min_word_s", "max_word_s",
        "max_drift_s", "verbatim", "sha256")}
    complete = True
    if not str(film.get("name", "") or "").strip():
        add("word-caption-film-undeclared", "error",
            "film name not declared", "declare film.name",
            "declared")
        complete = False
    if not str(source.get("timings", "") or "").strip():
        add("word-caption-source-undeclared", "error",
            "word-timing source not declared",
            "declare source.timings", "declared")
        complete = False
    words = measured.get("word_count")
    if not isinstance(words, int) \
            or words < WORD_CAPTION_MIN_WORDS:
        add("word-caption-too-few-words", "error",
            "only %r words compiled (min %d)"
            % (words, WORD_CAPTION_MIN_WORDS),
            "compile real word timings", "words")
        complete = False
    cues = measured.get("cue_count")
    if not isinstance(cues, int) or cues < 1:
        add("word-caption-no-cues", "error",
            "no caption cues compiled",
            "group words into cues", "cues")
        complete = False
    if isinstance(measured.get("max_words_per_cue"), int) \
            and measured["max_words_per_cue"] \
            > WORD_CAPTION_MAX_WORDS_PER_CUE:
        add("word-caption-cue-too-many-words", "error",
            "%d words in one cue (max %d)"
            % (measured["max_words_per_cue"],
               WORD_CAPTION_MAX_WORDS_PER_CUE),
            "split the cue", "cues")
    if isinstance(measured.get("max_cue_s"), (int, float)) \
            and measured["max_cue_s"] > WORD_CAPTION_MAX_CUE_S:
        add("word-caption-cue-too-long", "error",
            "cue lasts %.2fs (max %.1fs)"
            % (measured["max_cue_s"], WORD_CAPTION_MAX_CUE_S),
            "split long cues", "cues")
    cps = measured.get("max_cps")
    if isinstance(cps, (int, float)) and cps > WORD_CAPTION_CPS_MAX:
        add("word-caption-reading-too-fast", "error",
            "%.1f chars/s (max %.0f)" % (cps, WORD_CAPTION_CPS_MAX),
            "slow the cue or shorten the line", "cues")
    elif isinstance(cps, (int, float)) \
            and cps > WORD_CAPTION_CPS_WARN:
        add("word-caption-reading-fast", "warning",
            "%.1f chars/s is fast to read" % cps,
            "check the line on a phone", "cues")
    min_word = measured.get("min_word_s")
    if isinstance(min_word, (int, float)) \
            and min_word < WORD_CAPTION_WORD_MIN_S:
        add("word-caption-word-flash", "error",
            "shortest word %.3fs flashes by" % min_word,
            "merge or retime flashing words", "timing")
    elif isinstance(min_word, (int, float)) \
            and min_word < WORD_CAPTION_WORD_WARN_S:
        add("word-caption-word-short", "warning",
            "shortest word %.3fs is brief" % min_word,
            "check highlight legibility", "timing")
    if isinstance(measured.get("max_word_s"), (int, float)) \
            and measured["max_word_s"] > WORD_CAPTION_WORD_MAX_S:
        add("word-caption-word-held", "error",
            "longest word held %.2fs" % measured["max_word_s"],
            "a held word is a timing error", "timing")
    drift = measured.get("max_drift_s")
    if not isinstance(drift, (int, float)) \
            or drift > WORD_CAPTION_DRIFT_MAX_S:
        add("word-caption-drift-high", "error",
            "round-trip drift %r s (max %.3f)"
            % (drift, WORD_CAPTION_DRIFT_MAX_S),
            "export must not move word times", "roundtrip")
    if measured.get("verbatim") is not True:
        add("word-caption-not-verbatim", "error",
            "re-parsed text differs from the source words",
            "captions must carry the exact words", "roundtrip")
    vtt = measured.get("vtt")
    sha = str(measured.get("sha256", "") or "")
    if not sha or not isinstance(vtt, str) or _hashlib.sha256(
            vtt.encode("utf-8")).hexdigest() != sha:
        add("word-caption-sha-mismatch", "error",
            "sha256 does not pin the shipped VTT",
            "pin the exact exported file", "output")
        complete = False
    status = measured.get("status")
    if status not in WORD_CAPTION_STATUSES:
        add("word-caption-status-unknown", "error",
            "job status %r is not completed/failed" % (status,),
            "report the job status honestly", "output")
        complete = False
    elif status == "failed":
        add("word-caption-output-failed", "error",
            "the word-caption compile failed",
            "fix the compile before shipping", "output")
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    verified = complete and errors == 0 and warnings == 0
    return findings, complete, verified, facts


def _word_caption_apply_accepted(raw, accepted):
    raw_codes = {f["code"] for f in raw}
    waived, extra = [], []
    for entry in accepted or []:
        entry = entry if isinstance(entry, dict) else {}
        code = entry.get("code")
        reason = str(entry.get("reason", "") or "").strip()
        if not reason:
            extra.append({
                "code": "word-caption-accept-no-reason",
                "severity": "error",
                "message": "finding %r is accepted with no "
                           "reason" % (code,),
                "hint": "accept only with exact code + reason",
                "guarantee": "accepted"})
        elif code not in raw_codes:
            extra.append({
                "code": "word-caption-accept-unknown-code",
                "severity": "error",
                "message": "accepted code %r matches no finding"
                           % (code,),
                "hint": "accept only a finding actually raised",
                "guarantee": "accepted"})
        elif code not in waived:
            waived.append(code)
    final = [f for f in raw if f["code"] not in waived]
    return final + extra, waived


def _word_caption_evaluate(d):
    raw, complete, verified, facts = \
        _word_caption_raw_findings(d)
    accepted = d.get("accepted") if isinstance(d, dict) else []
    accepted = accepted if isinstance(accepted, list) else []
    final, waived = _word_caption_apply_accepted(raw, accepted)
    return final, waived, complete, verified, facts


def _word_caption_normalise(d):
    if not isinstance(d, dict):
        raise ValueError("word caption bundle must be a dict")
    film = d.get("film") if isinstance(d.get("film"), dict) else {}
    source = d.get("source") \
        if isinstance(d.get("source"), dict) else {}
    accepted = []
    for a in d.get("accepted", []) or []:
        a = a if isinstance(a, dict) else {}
        accepted.append({"code": a.get("code"),
                         "reason": a.get("reason")})
    measured = dict(d.get("measured") or {})
    return {"film": {"name": film.get("name")},
            "source": {"timings": source.get("timings")},
            "measured": measured,
            "accepted": accepted}


def word_caption_plan(d):
    """Plan the word-caption gate (lattifai-captions model --
    model only, no code copied). ``d`` is {"film": {"name"},
    "source": {"timings"}, "measured": <word_caption_compile
    output>, "accepted": [...]}. Ready needs zero errors AND
    completeness AND verification (round-trip faithful)."""
    normalised = _word_caption_normalise(d)
    findings, waived, complete, verified, facts = \
        _word_caption_evaluate(normalised)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    normalised.update({
        "kind": "word_caption", "findings": findings,
        "errors": errors, "warnings": warnings,
        "ok": errors == 0, "waived": waived,
        "word_caption_ready": errors == 0 and complete
        and verified,
        "complete": complete,
        "word_caption_verified": verified,
        "facts": facts})
    return normalised


def word_caption_check(plan):
    """Validate a :func:`word_caption_plan` dict; findings are
    re-derived, never trusted from the plan."""
    if not isinstance(plan, dict) \
            or plan.get("kind") != "word_caption":
        raise ValueError("not a word_caption_plan dict")
    findings, waived, complete, verified, facts = \
        _word_caption_evaluate(plan)
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings
                   if f["severity"] == "warning")
    return {"ok": errors == 0, "errors": errors,
            "warnings": warnings, "findings": findings,
            "waived": waived,
            "word_caption_ready": errors == 0 and complete
            and verified,
            "complete": complete,
            "word_caption_verified": verified,
            "facts": facts,
            "coverage": word_caption_coverage()}


def word_caption_report(plan):
    """Gate result + per-code counts for one compile job."""
    result = word_caption_check(plan)
    by_code = {}
    for f in result["findings"]:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    result["by_code"] = by_code
    result["text"] = word_caption_text(plan)
    return result


def word_caption_text(plan):
    """One-line summary + one line per finding."""
    result = word_caption_check(plan)
    lines = ["word_caption: %d error(s), %d warning(s), "
             "word_caption_ready=%s \u2014 %s"
             % (result["errors"], result["warnings"],
                result["word_caption_ready"],
                "SHIPS" if result["ok"] else "BLOCKED")]
    for f in result["findings"]:
        lines.append("[%s] %s" % (f["code"], f["message"]))
    return "\n".join(lines)


def word_caption_coverage():
    """The six word-caption guarantees, all enforced, plus
    honest pipeline coverage."""
    return {"total": len(WORD_CAPTION_GUARANTEES),
            "enforced": len(WORD_CAPTION_GUARANTEES),
            "guarantees": [g[0] for g in WORD_CAPTION_GUARANTEES],
            "pipeline": [
                {"stage": "declared", "status": "covered",
                 "note": "film and timings declared"},
                {"stage": "words", "status": "covered",
                 "note": "karaoke_cues groups real timings"},
                {"stage": "cues", "status": "covered",
                 "note": "cue size/duration/reading speed"},
                {"stage": "timing", "status": "covered",
                 "note": "word duration bounds"},
                {"stage": "roundtrip", "status": "covered",
                 "note": "VTT re-parsed, drift + verbatim"},
                {"stage": "output", "status": "covered",
                 "note": "VTT sha256 pinned"},
                {"stage": "render", "status": "new",
                 "note": "player highlight stays downstream"}]}


def check_storyboard(board, layers=(), shot_tests=None,
                     frozen_signatures=None, fps=30, cinema_plans=None,
                     what_if=False, live_lyrics=None, lyric_gap_plan=None,
                     promo=None, mj_prompt=None, explainer_rubric=None,
                     studio_review=None, diagram_layout=None,
                     state_replay=None, whiteboard_ops=None,
                     remake_workflow=None, director_beats=None,
                     critic=None, render_oracle=None,
                     kinetic_words=None, arabic_copy=None,
                     enhanced_lrc=None, whiteboard_paint=None,
                     arabic_shaping=None, shot_frame_contract=None,
                     surface_detail=None, gait=None,
                     picture_sound=None, effort_budget=None,
                     arabic_kinetic=None, rtl_caption=None,
                     tashkeel=None, checkin=None,
                     lyric_align=None, motion_principles=None,
                     six_beat=None, style_crosswalk=None,
                     camera_moves=None, project_truth=None,
                     lyric_story=None, publish_gate=None,
                     motif_review=None, ship_gate=None,
                     export_check=None,
                     two_view_agreement=None,
                     style_kit_review=None,
                     determinism=None,
                     segment_sync=None,
                     two_gate_approval=None,
                     seek_t_contract=None,
                     cartoon_timing=None,
                     lip_sync=None,
                     expression_sheet=None,
                     avatar_package=None,
                     viseme_track=None,
                     project_bible=None,
                     audio_health=None,
                     word_alignment=None,
                     loudnorm_job=None,
                     tiled_upscale=None,
                     palette=None,
                     stitch=None,
                     svg_export=None,
                     texture_atlas=None,
                     arap=None,
                     morph=None, shot_sheet=None,
                     sprite_manifest=None, font_qa=None,
                     caption_qa=None, arabic_spell=None,
                     grade_lut=None, auto_grade=None,
                     word_caption=None):
    """Check a storyboard (+ optional layers); findings sorted by time.

    ``board`` is a :class:`film_pipeline.Storyboard`; ``layers`` is an
    iterable of :class:`Layer`. ``shot_tests`` maps shot_id to a
    ``(subject, action, understanding)`` triple (or dict with those
    keys) for the three-question test. ``frozen_signatures`` maps
    shot_id to a per-frame signature list for frozen-frame detection.
    ``fps`` converts frozen frames to seconds. ``cinema_plans`` maps
    shot_id to a :func:`cinema_shot_plan` dict; when given, the
    cinema house rules are checked for that shot alongside the other
    rules. ``what_if`` runs the 11-point What If storyboard
    self-check (:func:`what_if_stills_check`) as well.
    ``live_lyrics`` is a :func:`film_typography.live_lyrics_plan`
    dict; when given, the live-lyrics scroll rules are checked too.
    ``lyric_gap_plan`` is a :func:`film_pipeline.gap_treatment_plan`
    dict; when given, every instrumental gap's treatment is checked
    (class matches length, long gaps record their inherited question,
    drivers, cues, mechanism and motif, timeline tiles within half a
    frame). ``promo`` is a :func:`promo_writing.promo_post_plan`
    dict (or a raw post text string); when given, the promo-post
    copywriting rules are checked too. ``mj_prompt`` is a
    :func:`mj_prompt.mj_prompt_plan` dict (or a raw prompt text
    string); when given, the Midjourney prompt-craft rules are
    checked too. ``explainer_rubric`` is a
    :func:`explainer_rubric_plan` dict; when given, the 9-dimension
    explainer quality rubric gates shipping (any dimension below
    2/5, or a mix outside -16 to -14 LUFS, blocks the film).
    ``studio_review`` is a :func:`studio_review_plan` dict; when
    given, the Studio review loop gates shipping: every blocker
    (a note decided fix/re-render, a failed contact-sheet check, a
    fresh-context point below 3/5, a vh-catalogue failure, or a mix
    outside -16 to -14 LUFS) becomes a finding.
    ``diagram_layout`` is a :func:`film_pipeline.rel_layout_plan`
    dict; when given, the relative-position diagram findings gate
    shipping: every error (overlap, overflow, zero-length edge,
    or -- with ``crossings='strict'`` -- a crossing) becomes a
    finding, warnings included as warnings.
    ``state_replay`` is a :func:`film_pipeline.state_replay_plan`
    dict; when given, the state-machine replay rules gate shipping:
    the last step must be the full picture (every state visited),
    every guard must cite its source, and no caption may run over
    25 words.
    ``whiteboard_ops`` is a :func:`whiteboard_doodle.wb_ops_parse`
    dict; when given, the figure-agrees-with-text gate applies: every
    label must sit on the figure it names (within 20 px, warn to
    35 px, fail beyond), and every anchor/erase must name an id that
    exists.
    ``remake_workflow`` is a :func:`film_pipeline.remake_workflow_plan`
    dict; when given, the reference-to-remake rules gate shipping:
    every remake shot must start within 0.5 s of its reference
    moment, and every change must be marked in the breakdown.
    ``director_beats`` is a
    :func:`film_pipeline.director_beats_plan` dict; when given, the
    director-beats rules gate shipping: a new beat every 0.8-2.2 s,
    and every join carries the thing being watched.
    ``critic`` is a :func:`critic_plan` dict; when given, the
    independent-critic gate applies: the film ships only when every
    one of the 8 criteria scores >= 8/10, and the 3 worst scores
    name the next fix round.
    ``render_oracle`` is a :func:`render_oracle_plan` dict; when
    given, the render-oracle gate applies: the rendered frame ships
    only when all 9 invariants pass (framing, camera clearance,
    wall clipping, hero occlusion, exposure median, black level,
    blown highlights, NaN/Inf freedom, convergence).
    ``kinetic_words`` is a
    :func:`film_pipeline.kinetic_word_plan` dict; when given, the
    kinetic-type rules gate shipping: every word does what it says,
    and every freeze holds a full second.
    ``arabic_copy`` is a
    :func:`film_typography.arabic_copy_plan` dict; when given, the
    Arabic copy rules gate shipping: the lyric source carries no
    tatweel, no pre-shaped glyphs, no letter-spacing on Arabic,
    one digit style per line, whole-line-or-no tashkeel, and every
    line stays on screen long enough to read.
    ``enhanced_lrc`` is a
    :func:`beat_sync.enhanced_lrc_plan` dict; when given, the
    word-timed LRC rules gate shipping: word times come from the
    file (never an even split), every word lasts at least 0.10 s,
    and the final word has an end time.
    ``whiteboard_paint`` is a
    :func:`whiteboard_doodle.whiteboard_paint_plan` dict; when given,
    the whiteboard painting-order rules gate shipping: characters
    paint before props and background, one Lab-space colour group at
    a time, ink lines split groups, and the hand's route is the
    shorter walk.
    ``arabic_shaping`` is a
    :func:`film_typography.arabic_shaping_conformance_plan` dict;
    when given, the Arabic shaping conformance rules gate shipping:
    every probe word shapes to its hand-verified presentation forms,
    lam-alef fuses into its ligature, tashkeel survives shaping,
    shaping twice is a no-op, and every line breaks where the wrap
    rules say it must.
    ``shot_frame_contract`` is a dict with a ``plan`` (a
    :func:`film_pipeline.shot_frame_contract_plan` dict) and a
    callable ``draw`` (``t -> uint8 RGB array``), plus an optional
    callable ``cold_draw``; when given, the shot's frame(t) contract
    gates shipping: every probe frame is a uint8 RGB array at the
    shot's declared geometry, and the same ``t`` always draws the
    same picture, in any order and on a fresh draw.
    ``surface_detail`` is a dict with a ``plan`` (a
    :func:`film_pipeline.surface_detail_bible_plan` dict) and an
    optional ``swatches`` dict of surface name -> RGB triple sampled
    from the rendered frame; when given, the surface detail bible
    gates shipping: every bible surface must be rendered, its
    sampled colour within tolerance of its base colour, and no
    rendered surface may be missing from the bible.
    ``gait`` is a dict with a ``plan`` (a
    :func:`film_character.gait_solver_plan` dict) and optional
    ``samples`` (a list of :func:`film_character.gait_solve` dicts);
    when given, the gait-solved walk gates shipping: no foot below
    the ground, hip between 75% and 100% of the leg, knee flex in
    (0, 150], foot pitch within +/-45 deg, and hip-to-foot reach
    within the leg.
    ``picture_sound`` is a dict with a ``plan`` (a
    :func:`film_audio.picture_sound_delay_plan` dict) and optional
    ``cues`` (a list of ``{name, heard_time_s, pan?, level_db?}``
    dicts); when given, the picture-derived sound gates shipping:
    every cue is heard at picture time + distance / 343 m/s, panned
    by its lateral offset and levelled by the inverse square, within
    one frame, 0.05 pan and 1.0 dB.
    ``effort_budget`` is a dict with a ``plan`` (a
    :func:`film_pipeline.effort_budget_plan` dict); when given, the
    render-effort budget gates shipping: the shot must cost no more
    CU than its budget, every element kind must be priced, and a
    shot at or past the warn fraction is flagged before it tips over.
    ``arabic_kinetic`` is a dict with a ``plan`` (a
    :func:`film_typography.arabic_kinetic_plan` dict); when given,
    the Arabic word-level kinetic type gates shipping: every word
    animates whole (never split into letters), slides enter from the
    reading-start side, every word stays readable, punctuation stays
    attached to its word, and words stay in logical order.
    ``rtl_caption`` is a dict with a ``plan`` (a
    :func:`film_typography.rtl_caption_plan` dict); when given, the
    RTL caption rules gate shipping: no bidi controls, no split
    words, lines within the 42-char limit, punctuation attached to
    its word, and the rendered text must be the shaped visual
    string — a raw logical dump or a shuffled render blocks
    shipping before export.
    ``tashkeel`` is a dict with a ``plan`` (a
    :func:`film_typography.tashkeel_plan` dict); when given, the
    tashkeel rules gate shipping: every diacritic sits on its own
    Arabic base letter in canonical order (shadda first, then the
    vowel), at most one vocalisation and one shadda per base, and
    every mark is in the 14-mark table — a leading mark, a double
    vocalisation, a vowel before its shadda, an unknown mark, or a
    mark on a non-letter blocks shipping before export.
    ``checkin`` is a dict with a ``plan`` (a
    :func:`checkin_plan` dict); when given, the three-check-in
    contract gates shipping: story, look and storyboard must all
    be approved in that order, the story beat table must be
    numbered 1..N with a title per beat and every cited fact in
    the approved list, the look gate needs at least 2 style frames
    each thumbs-upped, and every beat needs a key frame naming its
    sound and its transition — a pending, rejected or
    changes-requested gate, an out-of-order approval, or any
    missing evidence blocks shipping before a frame is animated.
    ``lyric_align`` is a dict with a ``plan`` (a
    :func:`film_typography.lyric_align_plan` dict); when given,
    the align-then-render contract gates shipping: every word's
    timing declares its source ("aligned" or "placed"), placed
    words are listed in the placed report and fill steadily across
    the line instead of word by word, placed timings are never an
    even split, and word spans never overlap or run zero-length —
    an undeclared source, an unreported placed word, or a placed
    word filling word by word blocks shipping before render.
    ``motion_principles`` is a dict with a ``plan`` (a
    :func:`motion_tracks.motion_principles_plan` dict); when given,
    the 12 principles of animation gate shipping: an impact move
    declares volume-preserving squash, a big move is preceded by an
    anticipation counter-move, each beat has exactly one focus, the
    method is declared, trailing parts follow through, main moves
    ease in and out on arcs, a secondary action never competes with
    the focus, timing fits the mass, and the appeal note is written
    down — any violated principle blocks shipping before a frame is
    animated.
    ``six_beat`` is a dict with a ``plan`` (a
    :func:`film_pipeline.six_beat_plan` dict); when given, the
    six-beat story template gates shipping: all six beats are
    present exactly once in order, every beat names its action,
    come-in starts at 0.0 s and aftermath ends at the film's
    duration, sequential beats abut, result-grows overlaps the main
    action and aftermath overlaps the leave, and the main action is
    at least as long as its lead-in beats — a missing beat, a gap
    or a dead seam blocks shipping before a frame is animated.
    ``style_crosswalk`` is a dict with a ``plan`` (a
    :func:`film_styles.style_crosswalk_plan` dict); when given, the
    39-style crosswalk gates shipping: every style the film uses
    is one of the 39 catalogue slugs, each appears once, the one
    primary style is declared and listed, and every *new* style
    (one the Pen has no renderer for) carries a recipe note saying
    how the Pen will draw it — an unknown style, a duplicate, a
    missing primary, or a new style without a recipe blocks
    shipping before a frame is animated.
    ``camera_moves`` is a dict with a ``plan`` (a
    :func:`film_camera.camera_moves_plan` dict); when given, the
    17-move + 10-transition catalogue gates shipping: every move
    is one of the 17 kinds with its parameters in range and inside
    its shot, two scale moves / two focus moves / a freeze-frame
    never overlap, and every transition is one of the 10 kinds
    lasting 0.1-2.0 s and leading into a next shot — an unknown
    move or transition, an out-of-range parameter, an overlapping
    conflict, or a transition out of the last shot blocks shipping
    before a frame is animated.
    ``project_truth`` is a dict with a ``plan`` (a
    :func:`film_pipeline.project_truth_plan` dict); when given, the
    single-source-of-truth manifest gates shipping: the manifest
    names its project and version, every shot has a unique id, a
    positive span, a source and a known kind, shots abut, generated
    shots name a template and layers, agent edits name their
    version and a snapshot at or after it, snapshots increase and
    the latest matches the project version and the current hash,
    text words sit inside their shot in order, and the export
    declares its format and loudness — a missing name, a duplicate
    shot, an unsnapshotted agent edit, a stale snapshot, a hash
    mismatch, or an undeclared export blocks shipping before a
    frame is rendered from the manifest.
    ``lyric_story`` is a dict with a ``plan`` (a
    :func:`film_typography.lyric_story_plan` dict); when given, the
    lyric story contract gates shipping: every word has an id and
    its own start/end inside its chunk, in order, never
    overlapping, highlights and squiggles name real words, events
    are known kinds inside their chunk, zoom windows sit inside
    the film and never overlap, typing follows each word's own
    timing (never an even spread), the preset is one of the 15
    and style overrides use only known keys — and the final render
    waits for the look gate: 6 stills, an 8 s preview, approved.
    A word without its own times, an unknown highlight, an even
    typing spread, or a final render without an approved look
    blocks shipping before a frame is typed.
    ``publish_gate`` is a dict with a ``plan`` (a
    :func:`film_publish_gate_plan` dict); when given, the publish
    gate applies: the master declares its container, resolution,
    fps and duration, audio tracks are present with loudness in
    -16..-14 LUFS, every asset names a licence, spoken words have
    captions inside the film, a human approved the final render,
    and every blocked finding from the other gates is fixed or
    waived with a reason — ``publish_ready`` is true only when
    there are no errors AND the human review passed. A missing
    title, a bad aspect, no audio, an unlicensed asset, words
    without captions, or a publish without a human review blocks
    publishing.
    ``motif_review`` is a dict with a ``plan`` (a
    :func:`motif_review_plan` dict); when given, the motif review
    gate applies: every overlay is a declared motif with a known
    kind, a span inside the film and a deterministic render, a
    custom motif ships only with a written recipe, agent edits
    start from a restore checkpoint and every change names its
    kind, span and detail, the timeline diff is approved or
    reverted before shipping, no open or outdated tack ships, and
    a human approved the motif render and the diff — ``ship_ready``
    is true only when there are no errors AND the human review
    passed. An unknown motif kind, a non-deterministic motif, a
    diff without a checkpoint, an undecided diff, an open tack, or
    a ship without a human review blocks shipping.
    ``ship_gate`` is a dict with a ``plan`` (a
    :func:`ship_gate_plan` dict); when given, the ship delivery
    gate applies: the delivered file is measured from the actual
    MP4 (duration, canvas, fps and audio match the declaration),
    measured loudness sits inside -16..-14 LUFS, every narration
    cue is covered with measured coverage at least 0.95, frames
    are returned from the actual MP4 and a human looked at them,
    the delivery is a new immutable version built after the latest
    change, and a remaining finding is accepted only with its
    exact code and a reason — ``ship_ready`` is true only when
    there are no errors AND the human approved the frames. A
    declared value that does not match the measurement, a stale
    render, a version that does not increase, an overwritten
    earlier delivery, or a ship without a human looking at the
    frames blocks shipping.
    ``export_check`` is a dict with a ``plan`` (a
    :func:`export_check_plan` dict); when given, the export check
    gate applies: measured audio and video durations agree within
    0.10 s, no black frames sit inside the film, measured loudness
    sits inside -16..-14 LUFS with true peak at most -1 dBTP,
    every declared SFX is really in the measured mix, the film
    file is newer than every input it was built from, the SHA-256
    recorded beside the film matches the file's, the per-beat
    check sheet holds the first and last frame of every beat and
    was read before reporting done, and a human approved the
    sheet — ``export_ready`` is true only when there are no
    errors AND the human approved the sheet. Taste issues (a long
    opening hold, too many generated shots, an episode too close
    to the previous ones) are listed as warnings and never block.
    ``two_view_agreement`` is a dict with a ``plan`` (a
    :func:`two_view_agreement_plan` dict); when given, the
    two-view agreement gate applies: the front and side readings
    of a character motion must draw the same joint angles (every
    bone's worst per-frame disagreement at most 10 deg, warning
    above 5 deg), the whole-clip RMS disagreement must sit at
    most 3 deg, the worst bone is named, a motion that failed the
    check is accepted only after it was regenerated, and a human
    approved the review film — ``motion_ready`` is true only when
    there are no errors AND the human approved the review film.
    ``style_kit_review`` is a dict with a ``plan`` (a
    :func:`style_kit_review_plan` dict); when given, the
    style-kit review gate applies: the film's declared style kit
    must be a known Pen kit with typography and motion rules,
    every colour measured in the render must sit in the kit
    palette within 12 RGB units, every text role must use the
    kit font, the measured motion must follow the kit rules, the
    critique must name what to change per rule with every
    unfixed note retried, and the learning loop must record what
    changed — ``style_kit_ready`` is true only when there are no
    errors AND the human approved the critique.
    ``determinism`` is a dict with a ``plan`` (a
    :func:`determinism_plan` dict); when given, the determinism
    contract gate applies: every input that can change a pixel
    must sit in the content-hashed closure, every random draw
    must be seeded from the declared seed, time must come from a
    rational frame clock, two renders of the same closure must
    produce identical SHA-256 frame hashes, the environment must
    be pinned, and the render's closure hash must match the
    current inputs — ``determinism_ready`` is true only when
    there are no errors AND two renders were verified identical.
    ``segment_sync`` is a dict with a ``plan`` (a
    :func:`segment_sync_plan` dict); when given, the
    segment-duration sync gate applies: every narration segment
    must be declared with a name and a positive duration, the
    declared durations must sum to the measured audio duration
    within 0.10 s, every segment must carry a measured duration
    matching its declared duration within 0.05 s, the segments
    must cover the whole audio with no gaps and no overlaps from
    0 to the audio end, and the scene must signal done with its
    last frame reaching the audio end — ``segment_sync_ready``
    is true only when there are no errors AND the scene
    signalled done.
    ``two_gate_approval`` is a dict with a ``plan`` (a
    :func:`two_gate_approval_plan` dict); when given, the
    two-gate approval gate applies: an intent record must be
    approved by a named human before any render starts, a 720p
    preview must carry a recorded human verdict before the final
    render, the final is 720p unless 1080p was justified in
    writing, a rejected preview never proceeds to a final render
    and a changes-requested preview is re-rendered with every
    requested change addressed — ``two_gate_ready`` is true only
    when there are no errors AND the intent is approved AND the
    preview verdict is approved.
    ``seek_t_contract`` is a dict with a ``plan`` (a
    :func:`seek_t_contract_plan` dict); when given, the seek(t)
    contract gate applies: every frame must be a pure function
    of its time (seek(a, b, a) returns identical pixels), every
    random draw is seeded from the declared seed, no frame-diff
    spike or single-frame flash above the threshold appears
    except at a declared cut, a looping scene's seam matches in
    position AND velocity, fonts and assets are loaded before
    the first frame, and fps is declared with the frame count
    equal to duration x fps — ``seek_t_ready`` is true only
    when there are no errors AND the seek(a, b, a) proof holds
    AND the scene is ready.
    ``cartoon_timing`` is a dict with a ``plan`` (a
    :func:`cartoon_timing_plan` dict); when given, the cartoon
    timing gate applies: a timing grid (ones, twos, threes or
    mixed) is declared with fps, duration and a frame count
    equal to duration x fps, every key pose time lands on a
    grid step, every hold lasts a whole number of steps and at
    least one step, every smear lasts exactly one step and sits
    strictly between two keys, every consecutive key pair
    declares a spacing with a valid ease, and every move
    travelling at least 0.4 of the frame declares an
    anticipation beat — ``cartoon_timing_ready`` is true only
    when there are no errors AND at least one key pose is
    declared.
    ``lip_sync`` is a dict with a ``plan`` (a
    :func:`lip_sync_plan` dict); when given, the lip-sync
    gate applies: every mouth segment uses a declared viseme
    and the track covers the whole scene, the mouth shape
    over each spoken vowel matches that vowel (a -> open,
    e/i -> wide, o/u -> round), every mouth-shape change
    lands on a phoneme boundary, the mouth is closed during
    silence, no single mouth shape is held past the
    frozen-mouth limit, and every blink is a short morph
    spaced from the next blink — ``lip_sync_ready`` is true
    only when there are no errors AND at least one vowel and
    at least one mouth segment are declared.
    ``expression_sheet`` is a dict with a ``plan`` (an
    :func:`expression_sheet_plan` dict); when given, the
    expression-sheet gate applies: all seven sheets are
    present, each once, the eye and mouth anchors sit at the
    same place on every sheet, every vowel mouth differs from
    the closed mouth and from every other vowel mouth, each
    vowel mouth falls inside its vowel's (open, width) box
    and the closed mouth is shut, the eyes-closed sheet's
    eyes are shut and every other sheet's eyes are open, and
    every vowel the track needs has a sheet and every sheet
    is used — ``expression_sheet_ready`` is true only when
    there are no errors AND all seven sheets are present AND
    the track uses at least one sheet.
    ``avatar_package`` is a dict with a ``plan`` (an
    :func:`avatar_package_plan` dict); when given, the
    avatar-package gate applies: the package declares a name,
    a supported version and the purupuru format, all six
    expression PNGs are present, each once, every PNG shares
    the declared canvas size, front-hair and back-hair are
    present with files declared, every face landmark is
    declared inside the canvas and in face order, and every
    declared expression is used, every used expression is
    declared, and the package references no file outside
    itself — ``avatar_package_ready`` is true only when there
    are no errors AND all six expressions are present AND the
    film uses at least one expression.
    ``viseme_track`` is a dict with a ``plan`` (a
    :func:`viseme_track_plan` dict); when given, the
    viseme-track gate applies: every channel names one of the
    fifteen Oculus/Meta visemes, each once, every weight is
    in 0..1 and every time inside the scene, the keyframes on
    every channel run in strictly increasing time, the track
    declares its film, character and duration, has at least
    one channel, and every channel spans the whole scene, no
    channel jumps faster than the Cohen-Massaro slope limit,
    and no keyframe is redundant by RDP thinning —
    ``viseme_track_ready`` is true only when there are no
    errors AND the film, character and duration are declared
    AND at least one channel spans the scene AND at least one
    keyframe moves a mouth.
    ``project_bible`` is a dict with a ``plan`` (a
    :func:`project_bible_plan` dict); when given, the
    project-bible gate applies: the film declares all nine
    journey stages, in order, each once, with a valid status,
    the screenplay, Visual Bible and storyboard are approved
    separately, never all three at once, and nothing generates
    before all three approvals, every character and location
    declares a real anchor, every shot has a unique id naming
    a declared character and location, every continuity
    decision names a declared shot, every open issue names a
    shot, the Bible declares the next safe step, and a
    copyable checkpoint resumes the project in another chat
    or agent — ``project_bible_ready`` is true only when
    there are no errors AND the film, the nine stages in
    order, an anchored character, a shot and the checkpoint
    text are declared AND the checkpoint is copyable with a
    next safe step.
    ``audio_health`` is a dict with a ``plan`` (an
    :func:`audio_health_plan` dict); when given, the
    audio-health gate applies: the film and mix are declared
    with a real duration, sample rate and channel count, the
    integrated loudness sits in the -16 to -14 LUFS publish
    band, the true peak stays at or below -1.5 dBTP with no
    sample clipping, there is no DC offset and no long silence
    inside the mix, stereo channels stay balanced within 3
    dB, and the bounce matches the mix loudness within 0.5 LU
    with its own peak in bounds — ``audio_health_ready`` is
    true only when there are no errors AND the film, the mix
    and the loudness and true-peak measurements are declared
    AND the bounce is proven.
    ``word_alignment`` is a dict with a ``plan`` (a
    :func:`word_alignment_plan` dict); when given, the
    word-alignment gate applies: the film, transcript, audio
    duration, language and aligner are declared, every
    transcript word is aligned exactly once in order with the
    same text, every token sits inside the audio without
    overlapping its neighbour, every token carries a
    confidence with the mean over the publish line, no
    silence gap inside the speech runs long, and the speech
    span covers the audio — ``word_alignment_ready`` is true
    only when there are no errors AND the alignment is
    complete AND coverage is exact AND the mean confidence
    clears 0.90.
    ``loudnorm_job`` is a dict with a ``plan`` (a
    :func:`loudnorm_job_plan` dict); when given, the
    loudnorm-job gate applies: the film, source and EBU
    R128 target are declared, the first pass measured the
    input, skip/linear/dynamic is the honest decision for
    that measurement, the gain is target minus measured,
    the shipped output was re-measured on target (or a
    skip shipped the input unchanged), and the status
    matches the mode — ``loudnorm_job_ready`` is true only
    when there are no errors AND the job is complete AND
    the output is verified.
    ``tiled_upscale`` is a dict with a ``plan`` (a
    :func:`tiled_upscale_plan` dict); when given, the
    tiled-upscale gate applies: the film, source and model
    are declared, the output is exactly source x scale,
    the measured tiles are the ceil-division count, the
    tile pad is sane, the seams were measured invisible,
    no pixel is uncovered, and the job completed —
    ``tiled_upscale_ready`` is true only when there are
    no errors AND the job is complete AND the output is
    verified.
    ``palette`` is a dict with a ``plan`` (a
    :func:`palette_plan` dict); when given, the palette
    gate applies: film and palette declared, background/
    text/accent present, shares sum to 1, every pair
    distinct in OKLab, text and accent clear contrast on
    the background, lightness spread reads as hierarchy,
    and measured frame shares match the declared palette
    — ``palette_ready`` is true only when there are no
    errors AND the palette is complete AND verified.
    ``stitch`` is a dict with a ``plan`` (a
    :func:`stitch_plan` dict); when given, the panorama
    stitch gate applies: sources placed inside the plate
    with real overlap, measured seam reprojection and
    difference, exact union coverage — ``stitch_ready``
    is true only when there are no errors AND the stitch
    is complete AND verified.
    ``svg_export`` is a dict with a ``plan`` (a
    :func:`svg_export_plan` dict); when given, the SVG
    export gate applies: plugins named, real savings,
    viewBox/referenced ids/texts preserved, measured
    render difference — ``svg_export_ready`` is true
    only when there are no errors AND the export is
    complete AND verified.
    ``texture_atlas`` is a dict with a ``plan`` (a
    :func:`texture_atlas_plan` dict); when given, the
    texture-atlas gate applies: every sprite placed once
    at its real size, inside the atlas, padding honoured,
    occupancy real — ``texture_atlas_ready`` is true only
    when there are no errors AND the atlas is complete
    AND verified.
    Returns a list of :class:`Finding`.
    """
    times = _shot_times(board)
    findings = []
    for shot in board.shots:
        start_s, end_s = times[shot.shot_id]
        findings.extend(_check_shot(board, shot, start_s, end_s, layers,
                                    shot_tests=shot_tests,
                                    frozen_signatures=frozen_signatures,
                                    fps=fps))
        if cinema_plans and shot.shot_id in cinema_plans:
            shot_layers = [ly for ly in layers
                           if _cinema_get(ly, "shot_id") == shot.shot_id]
            findings.extend(cinema_house_check(
                cinema_plans[shot.shot_id], shot_layers))
    if what_if:
        result = what_if_stills_check(board)
        first = times[board.shots[0].shot_id] if board.shots else (0.0, 0.0)
        for check in result["checks"]:
            node = check["shot_id"]
            span = times.get(node, first) if node else first
            findings.append(Finding(
                "what_if_stills", check["level"], span[0], span[1], node,
                "point %d: %s" % (check["point"], check["message"]),
                check["hint"]))
    if live_lyrics is not None:
        duration = float(live_lyrics.get("duration_s", 0.0))
        for message in live_lyrics_check(live_lyrics):
            findings.append(Finding(
                "live_lyrics_scroll", "error", 0.0, duration, "",
                message, "fix the scroll plan in film_typography"))
    if lyric_gap_plan is not None:
        from film_pipeline import gap_treatment_check
        for violation in gap_treatment_check(lyric_gap_plan):
            findings.append(Finding(
                "lyric_gap_treatment", "error",
                violation["start_seconds"], violation["end_seconds"], "",
                "gap %d: %s" % (violation["gap_index"],
                                violation["message"]),
                "fix the gap treatment plan in film_pipeline"))
    if promo is not None:
        from promo_writing import promo_post_check
        for finding in promo_post_check(promo):
            findings.append(Finding(
                "promo_post", finding["severity"], 0.0, 0.0, "",
                "%s: %s" % (finding["rule"], finding["message"]),
                finding["hint"]))
    if mj_prompt is not None:
        from mj_prompt import mj_prompt_check
        for finding in mj_prompt_check(mj_prompt):
            findings.append(Finding(
                "mj_prompt", finding["severity"], 0.0, 0.0, "",
                "%s: %s" % (finding["rule"], finding["message"]),
                finding["hint"]))
    if explainer_rubric is not None:
        for blocker in explainer_rubric_check(explainer_rubric)["blockers"]:
            findings.append(Finding(
                "explainer_rubric", "error", 0.0, 0.0, "",
                "%s: %s" % (blocker["dimension"], blocker["message"]),
                blocker["hint"]))
    if studio_review is not None:
        for blocker in studio_review_check(studio_review)["blockers"]:
            findings.append(Finding(
                "studio_review", "error",
                blocker["time_s"], blocker["time_s"], "",
                "%s: %s" % (blocker["title"], blocker["message"]),
                blocker["hint"]))
    if diagram_layout is not None:
        from film_pipeline import rel_layout_check
        for finding in rel_layout_check(diagram_layout)["findings"]:
            findings.append(Finding(
                "diagram_layout", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the diagram statements in film_pipeline"))
    if state_replay is not None:
        from film_pipeline import state_replay_check
        for finding in state_replay_check(state_replay)["findings"]:
            findings.append(Finding(
                "state_replay", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the replay in film_pipeline"))
    if whiteboard_ops is not None:
        from whiteboard_doodle import wb_ops_check
        for finding in wb_ops_check(whiteboard_ops)["findings"]:
            findings.append(Finding(
                "whiteboard_ops", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the label anchor in whiteboard_doodle"))
    if remake_workflow is not None:
        from film_pipeline import remake_workflow_check
        for finding in remake_workflow_check(
                remake_workflow)["findings"]:
            findings.append(Finding(
                "remake_workflow", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the remake in film_pipeline"))
    if director_beats is not None:
        from film_pipeline import director_beats_check
        for finding in director_beats_check(
                director_beats)["findings"]:
            findings.append(Finding(
                "director_beats", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the beats in film_pipeline"))
    if critic is not None:
        for finding in critic_check(critic)["findings"]:
            findings.append(Finding(
                "critic", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the critic scores in film_check"))
    if render_oracle is not None:
        for finding in render_oracle_check(render_oracle)["findings"]:
            findings.append(Finding(
                "render_oracle", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the render and re-run the oracle in film_check"))
    if kinetic_words is not None:
        from film_pipeline import kinetic_word_check
        for finding in kinetic_word_check(
                kinetic_words)["findings"]:
            findings.append(Finding(
                "kinetic_words", finding["severity"], 0.0, 0.0, "",
                finding["message"],
                finding["ways"][0] if finding["ways"] else
                "fix the kinetic words in film_pipeline"))
    if arabic_copy is not None:
        from film_typography import arabic_copy_check
        for finding in arabic_copy_check(arabic_copy)["findings"]:
            where = ("line %d" % finding["line"]
                     if finding["line"] is not None else "plan")
            findings.append(Finding(
                "arabic_copy", finding["severity"], 0.0, 0.0, "",
                "%s [%s]: %s" % (where, finding["code"],
                                 finding["message"]),
                finding["hint"]))
    if enhanced_lrc is not None:
        from beat_sync import enhanced_lrc_check
        for finding in enhanced_lrc_check(enhanced_lrc)["findings"]:
            findings.append(Finding(
                "enhanced_lrc", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if whiteboard_paint is not None:
        from whiteboard_doodle import whiteboard_paint_check
        for finding in whiteboard_paint_check(
                whiteboard_paint)["findings"]:
            findings.append(Finding(
                "whiteboard_paint", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if arabic_shaping is not None:
        from film_typography import arabic_shaping_conformance_check
        for finding in arabic_shaping_conformance_check(
                arabic_shaping)["findings"]:
            findings.append(Finding(
                "arabic_shaping", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if shot_frame_contract is not None:
        from film_pipeline import shot_frame_contract_check
        bundle = shot_frame_contract
        if not isinstance(bundle, dict) or "plan" not in bundle \
                or not callable(bundle.get("draw")):
            raise ValueError(
                "shot_frame_contract must be a dict with a plan and "
                "a callable draw")
        for finding in shot_frame_contract_check(
                bundle["plan"], bundle["draw"],
                bundle.get("cold_draw"))["findings"]:
            findings.append(Finding(
                "shot_frame_contract", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if surface_detail is not None:
        from film_pipeline import surface_detail_bible_check
        bundle = surface_detail
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "surface_detail must be a dict with a plan and "
                "optional swatches")
        for finding in surface_detail_bible_check(
                bundle["plan"], bundle.get("swatches"))["findings"]:
            findings.append(Finding(
                "surface_detail", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if gait is not None:
        from film_character import gait_solver_check
        bundle = gait
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "gait must be a dict with a plan and optional "
                "samples")
        for finding in gait_solver_check(
                bundle["plan"], bundle.get("samples"))["findings"]:
            findings.append(Finding(
                "gait", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if picture_sound is not None:
        from film_audio import picture_sound_delay_check
        bundle = picture_sound
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "picture_sound must be a dict with a plan and "
                "optional cues")
        for finding in picture_sound_delay_check(
                bundle["plan"], bundle.get("cues"))["findings"]:
            findings.append(Finding(
                "picture_sound", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if effort_budget is not None:
        from film_pipeline import effort_budget_check
        bundle = effort_budget
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "effort_budget must be a dict with a plan")
        for finding in effort_budget_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "effort_budget", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if arabic_kinetic is not None:
        from film_typography import arabic_kinetic_check
        bundle = arabic_kinetic
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "arabic_kinetic must be a dict with a plan")
        for finding in arabic_kinetic_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "arabic_kinetic", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if rtl_caption is not None:
        from film_typography import rtl_caption_check
        bundle = rtl_caption
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "rtl_caption must be a dict with a plan")
        for finding in rtl_caption_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "rtl_caption", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if tashkeel is not None:
        from film_typography import tashkeel_check
        bundle = tashkeel
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "tashkeel must be a dict with a plan")
        for finding in tashkeel_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "tashkeel", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if checkin is not None:
        bundle = checkin
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "checkin must be a dict with a plan")
        for finding in checkin_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "checkin", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if lyric_align is not None:
        from film_typography import lyric_align_check
        bundle = lyric_align
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "lyric_align must be a dict with a plan")
        for finding in lyric_align_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "lyric_align", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if motion_principles is not None:
        from motion_tracks import motion_principles_check
        bundle = motion_principles
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "motion_principles must be a dict with a plan")
        for finding in motion_principles_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "motion_principles", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if six_beat is not None:
        from film_pipeline import six_beat_check
        bundle = six_beat
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "six_beat must be a dict with a plan")
        for finding in six_beat_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "six_beat", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if style_crosswalk is not None:
        from film_styles import style_crosswalk_check
        bundle = style_crosswalk
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "style_crosswalk must be a dict with a plan")
        for finding in style_crosswalk_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "style_crosswalk", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if camera_moves is not None:
        from film_camera import camera_moves_check
        bundle = camera_moves
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "camera_moves must be a dict with a plan")
        for finding in camera_moves_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "camera_moves", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if project_truth is not None:
        from film_pipeline import project_truth_check
        bundle = project_truth
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "project_truth must be a dict with a plan")
        for finding in project_truth_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "project_truth", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if lyric_story is not None:
        from film_typography import lyric_story_check
        bundle = lyric_story
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "lyric_story must be a dict with a plan")
        for finding in lyric_story_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "lyric_story", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if publish_gate is not None:
        bundle = publish_gate
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "publish_gate must be a dict with a plan")
        for finding in film_publish_gate_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "publish_gate", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if motif_review is not None:
        bundle = motif_review
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "motif_review must be a dict with a plan")
        for finding in motif_review_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "motif_review", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if ship_gate is not None:
        bundle = ship_gate
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "ship_gate must be a dict with a plan")
        for finding in ship_gate_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "ship_gate", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if export_check is not None:
        bundle = export_check
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "export_check must be a dict with a plan")
        for finding in export_check_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "export_check", finding["severity"], 0.0, 0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if two_view_agreement is not None:
        bundle = two_view_agreement
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "two_view_agreement must be a dict with a plan")
        for finding in two_view_agreement_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "two_view_agreement", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if style_kit_review is not None:
        bundle = style_kit_review
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "style_kit_review must be a dict with a plan")
        for finding in style_kit_review_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "style_kit_review", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if determinism is not None:
        bundle = determinism
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "determinism must be a dict with a plan")
        for finding in determinism_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "determinism", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if segment_sync is not None:
        bundle = segment_sync
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "segment_sync must be a dict with a plan")
        for finding in segment_sync_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "segment_sync", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if two_gate_approval is not None:
        bundle = two_gate_approval
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "two_gate_approval must be a dict with a plan")
        for finding in two_gate_approval_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "two_gate_approval", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if seek_t_contract is not None:
        bundle = seek_t_contract
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "seek_t_contract must be a dict with a plan")
        for finding in seek_t_contract_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "seek_t_contract", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if cartoon_timing is not None:
        bundle = cartoon_timing
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "cartoon_timing must be a dict with a plan")
        for finding in cartoon_timing_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "cartoon_timing", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if lip_sync is not None:
        bundle = lip_sync
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "lip_sync must be a dict with a plan")
        for finding in lip_sync_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "lip_sync", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if expression_sheet is not None:
        bundle = expression_sheet
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "expression_sheet must be a dict with a plan")
        for finding in expression_sheet_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "expression_sheet", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if avatar_package is not None:
        bundle = avatar_package
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "avatar_package must be a dict with a plan")
        for finding in avatar_package_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "avatar_package", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if viseme_track is not None:
        bundle = viseme_track
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "viseme_track must be a dict with a plan")
        for finding in viseme_track_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "viseme_track", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if project_bible is not None:
        bundle = project_bible
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "project_bible must be a dict with a plan")
        for finding in project_bible_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "project_bible", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if audio_health is not None:
        bundle = audio_health
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "audio_health must be a dict with a plan")
        for finding in audio_health_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "audio_health", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if word_alignment is not None:
        bundle = word_alignment
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "word_alignment must be a dict with a plan")
        for finding in word_alignment_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "word_alignment", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if loudnorm_job is not None:
        bundle = loudnorm_job
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "loudnorm_job must be a dict with a plan")
        for finding in loudnorm_job_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "loudnorm_job", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if tiled_upscale is not None:
        bundle = tiled_upscale
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "tiled_upscale must be a dict with a plan")
        for finding in tiled_upscale_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "tiled_upscale", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if palette is not None:
        bundle = palette
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "palette must be a dict with a plan")
        for finding in palette_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "palette", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if stitch is not None:
        bundle = stitch
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "stitch must be a dict with a plan")
        for finding in stitch_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "stitch", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if svg_export is not None:
        bundle = svg_export
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "svg_export must be a dict with a plan")
        for finding in svg_export_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "svg_export", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if texture_atlas is not None:
        bundle = texture_atlas
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "texture_atlas must be a dict with a plan")
        for finding in texture_atlas_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "texture_atlas", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if arap is not None:
        bundle = arap
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "arap must be a dict with a plan")
        for finding in arap_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "arap", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if morph is not None:
        bundle = morph
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "morph must be a dict with a plan")
        for finding in morph_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "morph", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if shot_sheet is not None:
        bundle = shot_sheet
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "shot_sheet must be a dict with a plan")
        for finding in shot_sheet_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "shot_sheet", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"], finding["message"]),
                finding["hint"]))
    if sprite_manifest is not None:
        bundle = sprite_manifest
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "sprite_manifest must be a dict with a plan")
        for finding in sprite_manifest_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "sprite_manifest", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if font_qa is not None:
        bundle = font_qa
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "font_qa must be a dict with a plan")
        for finding in font_qa_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "font_qa", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if caption_qa is not None:
        bundle = caption_qa
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "caption_qa must be a dict with a plan")
        for finding in caption_qa_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "caption_qa", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if arabic_spell is not None:
        bundle = arabic_spell
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "arabic_spell must be a dict with a plan")
        for finding in arabic_spell_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "arabic_spell", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if grade_lut is not None:
        bundle = grade_lut
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "grade_lut must be a dict with a plan")
        for finding in grade_lut_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "grade_lut", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if auto_grade is not None:
        bundle = auto_grade
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "auto_grade must be a dict with a plan")
        for finding in auto_grade_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "auto_grade", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    if word_caption is not None:
        bundle = word_caption
        if not isinstance(bundle, dict) or "plan" not in bundle:
            raise ValueError(
                "word_caption must be a dict with a plan")
        for finding in word_caption_check(
                bundle["plan"])["findings"]:
            findings.append(Finding(
                "word_caption", finding["severity"], 0.0,
                0.0, "",
                "[%s]: %s" % (finding["code"],
                               finding["message"]),
                finding["hint"]))
    findings.sort(key=lambda f: (f.start_s, f.rule, f.node))
    return findings


def check_report(board, layers=(), shot_tests=None,
                 frozen_signatures=None, fps=30, cinema_plans=None,
                 what_if=False, live_lyrics=None, lyric_gap_plan=None,
                 promo=None, mj_prompt=None,
                 explainer_rubric=None, studio_review=None,
                 diagram_layout=None, state_replay=None,
                 whiteboard_ops=None, remake_workflow=None,
                 director_beats=None, critic=None,
                 render_oracle=None, kinetic_words=None,
                 arabic_copy=None, enhanced_lrc=None,
                 whiteboard_paint=None, arabic_shaping=None,
                 shot_frame_contract=None,
                 surface_detail=None, gait=None,
                 picture_sound=None, effort_budget=None,
                 arabic_kinetic=None, rtl_caption=None,
                 tashkeel=None, checkin=None,
                 lyric_align=None, motion_principles=None,
                 six_beat=None, style_crosswalk=None,
                 camera_moves=None, project_truth=None,
                 lyric_story=None, publish_gate=None,
                 motif_review=None, ship_gate=None,
                 export_check=None,
                 two_view_agreement=None,
                 style_kit_review=None,
                 determinism=None,
                 segment_sync=None,
                 two_gate_approval=None,
                 seek_t_contract=None,
                 cartoon_timing=None,
                 lip_sync=None,
                 expression_sheet=None,
                 avatar_package=None,
                 viseme_track=None,
                 project_bible=None,
                 audio_health=None,
                 word_alignment=None,
                 loudnorm_job=None,
                 tiled_upscale=None,
                 palette=None,
                 stitch=None,
                 svg_export=None,
                 texture_atlas=None,
                 arap=None,
                 morph=None, shot_sheet=None,
                 sprite_manifest=None, font_qa=None,
                 caption_qa=None, arabic_spell=None,
                     grade_lut=None, auto_grade=None,
                     word_caption=None) -> dict:
    """Full QA report: pass/fail, counts, and findings as plain dicts."""
    findings = check_storyboard(board, layers, shot_tests=shot_tests,
                                frozen_signatures=frozen_signatures, fps=fps,
                                cinema_plans=cinema_plans, what_if=what_if,
                                live_lyrics=live_lyrics,
                                lyric_gap_plan=lyric_gap_plan,
                                promo=promo, mj_prompt=mj_prompt,
                                explainer_rubric=explainer_rubric,
                                studio_review=studio_review,
                                diagram_layout=diagram_layout,
                                state_replay=state_replay,
                                whiteboard_ops=whiteboard_ops,
                                remake_workflow=remake_workflow,
                                director_beats=director_beats,
                                critic=critic,
                                render_oracle=render_oracle,
                                kinetic_words=kinetic_words,
                                arabic_copy=arabic_copy,
                                enhanced_lrc=enhanced_lrc,
                                whiteboard_paint=whiteboard_paint,
                                arabic_shaping=arabic_shaping,
                                shot_frame_contract=shot_frame_contract,
                                surface_detail=surface_detail,
                                gait=gait,
                                picture_sound=picture_sound,
                                effort_budget=effort_budget,
                                arabic_kinetic=arabic_kinetic,
                                rtl_caption=rtl_caption,
                                tashkeel=tashkeel,
                                checkin=checkin,
                                lyric_align=lyric_align,
                                motion_principles=motion_principles,
                                six_beat=six_beat,
                                style_crosswalk=style_crosswalk,
                                camera_moves=camera_moves,
                                project_truth=project_truth,
                                lyric_story=lyric_story,
                                publish_gate=publish_gate,
                                motif_review=motif_review,
                                ship_gate=ship_gate,
                                export_check=export_check,
                                two_view_agreement=two_view_agreement,
                                style_kit_review=style_kit_review,
                                determinism=determinism,
                                segment_sync=segment_sync,
                                two_gate_approval=two_gate_approval,
                                seek_t_contract=seek_t_contract,
                                cartoon_timing=cartoon_timing,
                                lip_sync=lip_sync,
                                expression_sheet=expression_sheet,
                                avatar_package=avatar_package,
                                viseme_track=viseme_track,
                                project_bible=project_bible,
                                audio_health=audio_health,
                                word_alignment=word_alignment,
                                loudnorm_job=loudnorm_job,
                                tiled_upscale=tiled_upscale,
                                palette=palette,
                                stitch=stitch,
                                svg_export=svg_export,
                                texture_atlas=texture_atlas,
                                arap=arap,
                                morph=morph, shot_sheet=shot_sheet,
                                sprite_manifest=sprite_manifest,
                                font_qa=font_qa,
                                caption_qa=caption_qa,
                                arabic_spell=arabic_spell,
                                grade_lut=grade_lut,
                                auto_grade=auto_grade,
                                word_caption=word_caption)
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    return {
        "title": getattr(board, "title", ""),
        "passed": errors == 0,
        "errors": errors,
        "warnings": warnings,
        "findings": [f.as_dict() for f in findings],
    }


# --- beat contact-sheet plan (motion-director model, from scratch) -------
def beat_frame_plan(bpm, duration_s, fps=30, offset_s=0.0, max_frames=64):
    """Frame indices to grab for a beat contact sheet: one per beat.

    Beat k lands at ``offset_s + k*60/bpm``; its frame is the nearest
    frame index, clamped to ``[0, ceil(duration_s*fps)-1]`` and
    de-duplicated (fast tempos at low fps collapse onto one frame).
    When more than *max_frames* beats fit, beats are thinned evenly
    (every n-th) so the sheet still spans the whole clip. Returns
    ``[{beat, time_s, frame}]``; bad inputs raise ValueError.
    """
    bpm=float(bpm); duration_s=float(duration_s); fps=float(fps)
    if bpm<=0 or duration_s<=0 or fps<=0 or max_frames<1:
        raise ValueError("bpm, duration_s, fps > 0 and max_frames >= 1 required")
    last_frame=max(0,int(np.ceil(duration_s*fps))-1)
    beats=[]; k=0
    while True:
        t=float(offset_s)+k*60.0/bpm
        if t>duration_s:
            break
        if t>=0:
            beats.append((k,t))
        k+=1
    if len(beats)>max_frames:
        step=int(np.ceil(len(beats)/max_frames))
        beats=beats[::step]
    out=[]; seen=set()
    for k,t in beats:
        frame=min(last_frame,max(0,int(round(t*fps))))
        if frame in seen:
            continue
        seen.add(frame)
        out.append({"beat":k,"time_s":round(t,6),"frame":frame})
    return out


# --- flash audit (agentvfx model, from scratch; WCAG 2.3.1 style) -------
FLASH_MAX_PER_SECOND = 3
FLASH_MIN_LUMINANCE_CHANGE = 0.10

def _flash_times(series, fps, min_change):
    """Times completing an opposing pair of large transitions.

    A transition is a frame-to-frame change of at least *min_change*
    whose darker endpoint is below 0.80 (WCAG general-flash shape).
    Two consecutive transitions in opposite directions form one flash,
    timestamped at the second transition; pairing is greedy and
    non-overlapping so a steady strobe counts floor(n/2) flashes.
    """
    transitions = []  # (time_s, direction)
    for i in range(1, len(series)):
        delta = series[i] - series[i - 1]
        if abs(delta) >= min_change and min(series[i], series[i - 1]) < 0.80:
            transitions.append((i / fps, 1 if delta > 0 else -1))
    times = []
    i = 0
    while i + 1 < len(transitions):
        if transitions[i][1] != transitions[i + 1][1]:
            times.append(transitions[i + 1][0])
            i += 2
        else:
            i += 1
    return times

def _max_in_window(times, window_s=1.0):
    best = 0
    for i, t in enumerate(times):
        count = sum(1 for u in times[i:] if u - t < window_s)
        best = max(best, count)
    return best

def flash_audit(luminances, fps=30, reds=None,
                max_per_second=FLASH_MAX_PER_SECOND,
                min_change=FLASH_MIN_LUMINANCE_CHANGE):
    """Photosensitivity flash audit over per-frame mean luminance.

    *luminances* are 0..1 per frame; optional *reds* is a same-length
    0..1 saturated-red dominance series audited the same way. Returns
    ``{passed, general_flashes, red_flashes, max_general_per_second,
    max_red_per_second, limit}`` where passed means no 1-second window
    holds more than *max_per_second* flashes of either kind. This is a
    screening approximation of WCAG 2.3.1, not a medical certification.
    """
    lum = [float(v) for v in luminances]
    fps = float(fps)
    if fps <= 0 or max_per_second < 0 or min_change <= 0:
        raise ValueError("fps/min_change > 0 and max_per_second >= 0 required")
    if any(not 0.0 <= v <= 1.0 for v in lum):
        raise ValueError("luminances must be within 0..1")
    red_series = []
    if reds is not None:
        red_series = [float(v) for v in reds]
        if len(red_series) != len(lum):
            raise ValueError("reds must match luminances in length")
        if any(not 0.0 <= v <= 1.0 for v in red_series):
            raise ValueError("reds must be within 0..1")
    general = _flash_times(lum, fps, min_change)
    red = _flash_times(red_series, fps, min_change) if red_series else []
    max_g = _max_in_window(general)
    max_r = _max_in_window(red)
    return {"passed": max_g <= max_per_second and max_r <= max_per_second,
            "general_flashes": len(general), "red_flashes": len(red),
            "max_general_per_second": max_g,
            "max_red_per_second": max_r,
            "limit": max_per_second}


# --- karaoke caption plan (motion-video-styles model, from scratch) -----
def karaoke_cues(word_timings, max_words=6, max_duration_s=3.0,
                 max_gap_s=0.8):
    """Group word timings into karaoke caption cues.

    *word_timings* is an iterable of ``(word, start_s, end_s)`` (e.g.
    faster-whisper word timestamps). A new cue starts when the current
    one reaches *max_words*, would exceed *max_duration_s*, or the gap
    since the previous word exceeds *max_gap_s* (a breath / scene cue).
    Returns cues ``{start_s, end_s, text, words:[{word,start_s,end_s}]}``
    so a renderer can highlight the active word frame-exactly and an
    .srt export can reuse the same cue boundaries.
    """
    if max_words < 1 or max_duration_s <= 0 or max_gap_s < 0:
        raise ValueError("max_words>=1, max_duration_s>0, max_gap_s>=0")
    words = []
    for item in word_timings:
        word, start, end = item
        word = str(word).strip()
        start, end = float(start), float(end)
        if not word or start < 0 or end < start:
            raise ValueError("each word needs text and 0<=start<=end")
        if words and start < words[-1]["start_s"]:
            raise ValueError("word timings must be in start order")
        words.append({"word": word, "start_s": start, "end_s": end})
    cues, current = [], []
    for w in words:
        if current and (len(current) >= max_words
                        or w["end_s"] - current[0]["start_s"] > max_duration_s
                        or w["start_s"] - current[-1]["end_s"] > max_gap_s):
            cues.append(current); current = []
        current.append(w)
    if current:
        cues.append(current)
    return [{"start_s": c[0]["start_s"], "end_s": c[-1]["end_s"],
             "text": " ".join(w["word"] for w in c), "words": c}
            for c in cues]

def karaoke_active(cues, t):
    """Return ``(cue_index, word_index)`` active at time *t*, else None.

    A word is active on [start_s, end_s); during a short intra-cue gap
    the previous word stays highlighted, so the highlight never flickers
    off between words of one spoken phrase.
    """
    t = float(t)
    for ci, cue in enumerate(cues):
        if cue["start_s"] <= t < cue["end_s"] or (
                t == cue["end_s"] and ci == len(cues) - 1):
            wi = 0
            for i, w in enumerate(cue["words"]):
                if w["start_s"] <= t:
                    wi = i
            return (ci, wi)
    return None


# --- targeted re-render plan (vawe model, from scratch) ----------------
def rerender_plan(named, duration_s, fps=30, pad_s=0.25):
    """Plan re-rendering only the seconds a critique named.

    *named* is an iterable of seconds (float) or ``(start_s, end_s)``
    ranges a review flagged. Each is padded by *pad_s* on both sides,
    clamped to ``[0, duration_s]``, merged when overlapping/touching,
    and converted to half-open frame ranges ``[start_frame, end_frame)``
    (frames 0..N-1, never frame N). Returns ``{ranges, frames,
    total_frames, saved_fraction}`` so a deterministic seek renderer
    re-renders just the fixed seconds instead of the whole film.
    """
    duration_s, fps, pad_s = float(duration_s), float(fps), float(pad_s)
    if duration_s <= 0 or fps <= 0 or pad_s < 0:
        raise ValueError("duration_s/fps > 0 and pad_s >= 0 required")
    total = int(round(duration_s * fps))
    spans = []
    for item in named:
        if isinstance(item, (tuple, list)):
            start, end = float(item[0]), float(item[1])
        else:
            start = end = float(item)
        if end < start:
            raise ValueError("range end must be >= start")
        spans.append((max(0.0, start - pad_s),
                      min(duration_s, end + pad_s)))
    spans = [s for s in spans if s[1] > s[0] or duration_s > 0]
    spans.sort()
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    ranges, frames = [], 0
    for start, end in merged:
        sf = min(total, int(start * fps))
        ef = min(total, max(sf, int(round(end * fps))))
        if ef > sf:
            ranges.append({"start_s": start, "end_s": end,
                           "start_frame": sf, "end_frame": ef})
            frames += ef - sf
    return {"ranges": ranges, "frames": frames, "total_frames": total,
            "saved_fraction": (1.0 - frames / total) if total else 0.0}

# --- shutter sub-frame plan (motion-render-pro model, from scratch) ---
def shutter_subframe_plan(displacements_px, fps=30, shutter=0.5,
                          max_step_px=8.0, tiers=(1, 8, 16, 32)):
    """Plan true motion blur: how many sub-frames each output frame needs.

    *displacements_px* is the fastest element's travel per output frame
    (px/frame). Averaging sub-frames across a centred shutter (default
    180 degrees = 0.5 of the frame interval) only looks smooth when the
    step between sub-frames is small, so each frame gets the smallest
    tier in *tiers* whose sub-step ``travel*shutter/tier`` is at most
    *max_step_px* -- still frames stay at 1 (sharp, cheap), only fast
    whips pay for 16-32. Returns per-frame ``{frame, subframes,
    times_s}`` (centred sample times, never outside the frame), plus
    ``total_subframes`` and ``saved_fraction`` vs rendering every frame
    at the top tier, for announcing render cost before it starts.
    """
    fps, shutter, max_step_px = float(fps), float(shutter), float(max_step_px)
    if fps <= 0 or not 0 < shutter <= 1 or max_step_px <= 0:
        raise ValueError("fps>0, 0<shutter<=1, max_step_px>0 required")
    tiers = tuple(int(t) for t in tiers)
    if not tiers or any(t <= 0 for t in tiers) or list(tiers) != sorted(set(tiers)):
        raise ValueError("tiers must be increasing positive ints")
    frames = []
    for i, d in enumerate(displacements_px):
        d = float(d)
        if d < 0:
            raise ValueError("displacements must be >= 0")
        n = next((t for t in tiers if d * shutter / t <= max_step_px), tiers[-1])
        centre = (i + 0.5) / fps
        span = shutter / fps
        times = [centre] if n == 1 else [
            centre - span / 2 + span * k / (n - 1) for k in range(n)]
        frames.append({"frame": i, "subframes": n, "times_s": times})
    total = sum(f["subframes"] for f in frames)
    worst = len(frames) * tiers[-1]
    return {"frames": frames, "total_subframes": total,
            "saved_fraction": (1.0 - total / worst) if worst else 0.0}


# --- cue/mark audit (motion-studio model, from scratch) ---
def cue_mark_audit(marks, beats, cues, fps=30, allowed_silent=()):
    """Audit sound cues against named marks and beat boundaries.

    *marks* maps name->time_s (or is an iterable of times); *beats* are
    dicts with start/end (or (start,end) pairs); *cues* are times or
    dicts with t. A cue more than one frame from every mark and beat
    boundary is an orphan (anticipation sounds need their own mark);
    a beat start with no cue within one frame is a silent cut, unless
    its start time is in *allowed_silent* (deliberate, noted in the
    shot list). Moving a mark moves cut, motion and sound together,
    so this audit is what keeps the eyes-closed test honest.
    """
    fps = float(fps)
    if fps <= 0:
        raise ValueError("fps>0 required")
    tol = 1.0 / fps
    mark_times = [float(v) for v in (marks.values() if hasattr(marks, "values") else marks)]
    beat_list = []
    for b in beats:
        if isinstance(b, dict):
            beat_list.append((float(b["start"]), float(b["end"])))
        else:
            beat_list.append((float(b[0]), float(b[1])))
    cue_times = [float(c["t"] if isinstance(c, dict) else c) for c in cues]
    if any(t < 0 for t in mark_times + cue_times) or any(e < s for s, e in beat_list):
        raise ValueError("times must be >=0 and beat end >= start")
    anchors = mark_times + [t for s, e in beat_list for t in (s, e)]
    orphans = [t for t in cue_times if not anchors or min(abs(t - a) for a in anchors) > tol]
    allowed = [float(t) for t in allowed_silent]
    silent = [s for s, e in beat_list
              if not any(abs(c - s) <= tol for c in cue_times)
              and not any(abs(a - s) <= tol for a in allowed)]
    return {"orphan_cues": orphans, "silent_cuts": silent,
            "ok": not orphans and not silent}


# --- cinema (cinema-skill port, 2026-12-08) ------------------------------
# The cinema skill is a creator's method: agree on a picture first,
# build to that picture, prove it with one frame, then render. It is
# Blender + Higgsfield (GPT Image 2.6 reference frames, Cycles 4K) —
# neither runs on this VM — so only its portable core is ported here:
# the Step-3 shot brief and the house rules as machine checks. All
# own implementation from the published rules; no code copied (the
# source skill contains no code at all). No Blender or Higgsfield
# dependency is added. Adapted to the local pipeline: 9:16 (1080x1920)
# or 16:9 (1920x1080), 30 fps, code-only render at the local demo
# scale (540x960). The skill's shots are silent; the local pipeline
# keeps its audio handling untouched.

CINEMA_CAMERA_KINDS = ("push-in", "push_in", "drift", "orbit", "pan",
                       "tilt", "zoom", "dolly", "tracking")
CINEMA_ORBIT_MIN_DEG = 10.0   # orbit sweep: 10-40 degrees
CINEMA_ORBIT_MAX_DEG = 40.0
CINEMA_GRAIN_MAX = 0.05       # "very little grain"
CINEMA_BLOOM_FLAT_MODES = ("flat", "uniform")
# Shot-kind durations (seconds) from the cinema skill: widgets 3 s,
# cinematic shots 4-6 s, slow reveals 8 s. The check warns outside
# a half-second tolerance band around each.
CINEMA_DURATION_RANGES = {
    "widget": (2.5, 3.5),
    "cinematic": (4.0, 6.0),
    "slow_reveal": (7.0, 9.0),
}
CINEMA_KINDS = tuple(CINEMA_DURATION_RANGES)
CINEMA_REVEAL_ACTIONS = ("reveal", "appear", "pop-in", "pop_in",
                         "fade-in", "fade_in", "slide-in", "slide_in",
                         "rise", "unfold", "draw-on", "draw_on")


def _cinema_get(obj, key, default=None):
    """Read ``key`` from a dict or an object (Layer or plain)."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _cinema_num(value, what):
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{what} must be a number, got {value!r}")
    if out != out:  # NaN
        raise ValueError(f"{what} must not be NaN")
    return out


def cinema_shot_plan(name, duration_s, design="", moves=(), lighting=None,
                     finish=None, labels=(), assets=(), output="",
                     kind="cinematic", fps=30, width=1080, height=1920):
    """Build a validated cinema shot brief (cinema skill, Step 3).

    The brief is the contract for the whole build — Shot / Design /
    Animation / Lighting / Finish / Assets / Output — written before
    anything is rendered, so there is one cheap place to correct
    course. ``moves`` is a list of dicts with ``element``,
    ``action``, ``start_s`` and ``end_s``; at least one move must be
    a camera move (the camera always moves, slowly). ``labels`` are
    on-screen text/callout boxes with ``x``/``y``/``w``/``h`` and
    optional ``x_end``/``y_end`` (where the box ends up after the
    camera move) and ``face_camera``. ``lighting`` takes ``key``,
    ``rim``, ``fill``, ``practicals`` and ``haze`` (0..1).
    ``finish`` takes ``grain`` (0..1), ``bloom`` (``"edge"``,
    ``"thin"``, ``"flat"``, ``"uniform"`` or ``"off"``),
    ``vignette`` (0..1) and ``grade``.

    Adapted to the local pipeline: 9:16 (1080x1920) or 16:9
    (1920x1080), 30 fps, code-only render (no Blender, no
    Higgsfield). Raises ``ValueError`` on a brief that cannot be
    built (empty name/design, no moves, no camera move, unknown move
    kind, times outside the shot, out-of-range numbers). Quality
    issues (no key light, no haze, heavy grain, flat bloom) are
    *not* rejected here — :func:`cinema_house_check` flags them.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("shot name must be a non-empty string")
    if kind not in CINEMA_DURATION_RANGES:
        raise ValueError(f"unknown shot kind: {kind!r} "
                         f"(expected one of {sorted(CINEMA_DURATION_RANGES)})")
    duration = _cinema_num(duration_s, "duration_s")
    if duration <= 0:
        raise ValueError("duration_s must be positive")
    fps_i = int(fps)
    if fps_i <= 0 or float(fps) != float(fps_i):
        raise ValueError("fps must be a positive integer")
    w = _cinema_num(width, "width")
    h = _cinema_num(height, "height")
    if w <= 0 or h <= 0:
        raise ValueError("width and height must be positive")
    if not isinstance(design, str) or not design.strip():
        raise ValueError("design must be a non-empty string: say what "
                         "is in frame, where, and all on-screen text")
    move_list = []
    for i, move in enumerate(moves):
        if not isinstance(move, dict):
            raise ValueError(f"move {i} must be a dict")
        element = move.get("element")
        action = move.get("action")
        if not isinstance(element, str) or not element.strip():
            raise ValueError(f"move {i} needs a non-empty 'element'")
        if not isinstance(action, str) or not action.strip():
            raise ValueError(f"move {i} needs a non-empty 'action'")
        start = _cinema_num(move.get("start_s", 0.0), f"move {i} start_s")
        end = _cinema_num(move.get("end_s", duration),
                          f"move {i} end_s")
        if start < 0 or end <= start or end > duration:
            raise ValueError(f"move {i} times must satisfy "
                             f"0 <= start < end <= {duration} "
                             f"(got {start}-{end})")
        if element == "camera" and action not in CINEMA_CAMERA_KINDS:
            raise ValueError(f"move {i}: unknown camera kind "
                             f"{action!r} (expected one of "
                             f"{sorted(CINEMA_CAMERA_KINDS)})")
        if "angle_deg" in move:
            angle = _cinema_num(move["angle_deg"], f"move {i} angle_deg")
            if angle <= 0 or angle > 180:
                raise ValueError(f"move {i}: angle_deg must be in "
                                 f"(0, 180] (got {angle})")
        move_list.append(dict(move, element=element, action=action,
                              start_s=start, end_s=end))
    if not move_list:
        raise ValueError("a shot needs at least one move")
    if not any(m["element"] == "camera" for m in move_list):
        raise ValueError("a shot needs a camera move: the camera always "
                         "moves, slowly (push-in, drift or orbit)")
    light = dict(lighting) if lighting is not None else {}
    if not isinstance(light, dict):
        raise ValueError("lighting must be a dict")
    if "haze" in light:
        haze = _cinema_num(light["haze"], "lighting haze")
        if haze < 0 or haze > 1:
            raise ValueError("lighting haze must be in [0, 1]")
        light["haze"] = haze
    fin = dict(finish) if finish is not None else {}
    if not isinstance(fin, dict):
        raise ValueError("finish must be a dict")
    grain = _cinema_num(fin.get("grain", 0.0), "finish grain")
    if grain < 0 or grain > 1:
        raise ValueError("finish grain must be in [0, 1]")
    vignette = _cinema_num(fin.get("vignette", 0.35), "finish vignette")
    if vignette < 0 or vignette > 1:
        raise ValueError("finish vignette must be in [0, 1]")
    fin = dict(fin, grain=grain, vignette=vignette,
               bloom=str(fin.get("bloom", "edge")),
               grade=str(fin.get("grade", "")))
    label_list = []
    for i, label in enumerate(labels):
        if not isinstance(label, dict):
            raise ValueError(f"label {i} must be a dict")
        box = {}
        for key in ("x", "y", "w", "h"):
            if key not in label:
                raise ValueError(f"label {i} needs {key!r}")
            box[key] = _cinema_num(label[key], f"label {i} {key}")
        if box["w"] <= 0 or box["h"] <= 0:
            raise ValueError(f"label {i}: w and h must be positive")
        for key in ("x_end", "y_end"):
            if key in label:
                box[key] = _cinema_num(label[key], f"label {i} {key}")
        box["text"] = str(label.get("text", ""))
        box["role"] = str(label.get("role", "label"))
        box["face_camera"] = bool(label.get("face_camera", True))
        box["layer_id"] = str(label.get("layer_id", f"label-{i}"))
        label_list.append(box)
    asset_list = [str(a) for a in assets]
    return {
        "name": str(name).strip(),
        "kind": kind,
        "duration_s": duration,
        "fps": fps_i,
        "frames": int(round(duration * fps_i)),
        "width": w,
        "height": h,
        "design": str(design).strip(),
        "moves": move_list,
        "lighting": light,
        "finish": fin,
        "labels": label_list,
        "assets": asset_list,
        "output": str(output),
        "source": "cinema-skill (port: code-only, no Blender/Higgsfield)",
    }


def cinema_brief_text(plan):
    """Render a shot brief in the cinema skill's Step-3 layout.

    One cheap place to correct course before anything is built:
    Shot / Design / Animation / Lighting / Finish / Assets / Output.
    """
    p = dict(plan)
    moves = p.get("moves", [])
    light = p.get("lighting", {}) or {}
    fin = p.get("finish", {}) or {}
    lines = [
        f"Shot: {p.get('name')}, {p.get('duration_s')} s "
        f"({p.get('frames')} frames), "
        f"{p.get('width', 0):.0f}x{p.get('height', 0):.0f}, "
        f"{p.get('fps')} fps, code-only",
        f"Design: {p.get('design', '')}",
        "Animation:",
    ]
    for m in moves:
        lines.append(f"- {m.get('element')}: {m.get('action')} "
                     f"{m.get('start_s')}-{m.get('end_s')}s")
    light_bits = []
    for key in ("key", "rim", "fill", "practicals"):
        if light.get(key):
            light_bits.append(f"{key} {light[key]}")
    if light.get("haze") is not None:
        light_bits.append(f"haze {light['haze']}")
    lines.append("Lighting: " + (", ".join(light_bits) or "—"))
    lines.append(f"Finish: grade {fin.get('grade', '') or '—'}, "
                 f"bloom {fin.get('bloom', 'edge')}, "
                 f"grain {fin.get('grain', 0.0)}, "
                 f"vignette {fin.get('vignette', 0.35)}")
    lines.append("Assets: " + (", ".join(p.get("assets", [])) or "—"))
    lines.append(f"Output: {p.get('output', '') or '—'}")
    return "\n".join(lines)


def _cinema_probe_box(box, duration, probe):
    """Box position at probe time (linear drift start -> end)."""
    x0 = float(box["x"])
    y0 = float(box["y"])
    x1 = float(box.get("x_end", x0))
    y1 = float(box.get("y_end", y0))
    f = 0.0 if duration <= 0 else min(1.0, max(0.0, probe / duration))
    return (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f,
            float(box["w"]), float(box["h"]))


def cinema_house_check(plan, layers=()):
    """Check a cinema shot plan against the skill's house rules.

    ``plan`` is a :func:`cinema_shot_plan` dict (a plain dict with the
    same keys works). ``layers`` are extra :class:`Layer` objects or
    dicts (already filtered to this shot by the caller). Returns a
    list of :class:`Finding` sorted by (start_s, rule, node) — the
    same shape as :func:`check_storyboard`, so the checks slot into
    the existing QA path. A plan that passes every rule is ready for
    its one test frame (cinema Step 5) before the full render.
    """
    p = dict(plan)
    duration = float(p.get("duration_s", 0) or 0)
    width = float(p.get("width", 0) or 0)
    height = float(p.get("height", 0) or 0)
    name = str(p.get("name", "shot"))
    moves = list(p.get("moves", []) or [])
    light = dict(p.get("lighting", {}) or {})
    fin = dict(p.get("finish", {}) or {})
    findings = []

    def add(rule, severity, start, end, node, message, hint):
        findings.append(Finding(rule, severity, float(start), float(end),
                                str(node), message, hint))

    # cinema_duration: the shot kind's range (widget 3 s, cinematic
    # 4-6 s, slow reveal 8 s).
    kind = str(p.get("kind", "cinematic"))
    if kind in CINEMA_DURATION_RANGES:
        lo, hi = CINEMA_DURATION_RANGES[kind]
        if duration < lo or duration > hi:
            add("cinema_duration", "warning", 0.0, duration, name,
                f"{kind} shot lasts {duration:.1f}s, outside the "
                f"{lo}-{hi}s range",
                "Cut or lengthen the shot to its kind's range, or "
                "relabel the kind.")

    # cinema_camera_move: the camera always moves, slowly; orbits
    # sweep 10-40 degrees.
    camera_moves = [m for m in moves
                    if isinstance(m, dict) and m.get("element") == "camera"]
    if not camera_moves:
        add("cinema_camera_move", "error", 0.0, duration, name,
            "no camera move: a still camera reads as a slideshow",
            "Add a slow push-in, drift or orbit of 10-40 degrees.")
    for m in camera_moves:
        action = str(m.get("action", ""))
        if action not in CINEMA_CAMERA_KINDS:
            add("cinema_camera_move", "error",
                float(m.get("start_s", 0) or 0),
                float(m.get("end_s", duration) or duration), name,
                f"unknown camera kind {action!r}",
                "Use one of: " + ", ".join(sorted(CINEMA_CAMERA_KINDS))
                + ".")
        if action == "orbit" and "angle_deg" in m:
            angle = float(m["angle_deg"])
            if angle < CINEMA_ORBIT_MIN_DEG or angle > CINEMA_ORBIT_MAX_DEG:
                add("cinema_camera_move", "warning",
                    float(m.get("start_s", 0) or 0),
                    float(m.get("end_s", duration) or duration), name,
                    f"orbit sweeps {angle:.0f} deg, outside the 10-40 "
                    f"deg range",
                    "Narrow the orbit to 10-40 degrees: enough for "
                    "parallax, not so much the labels drift away.")

    # cinema_parallax: at least two depth layers moving at different
    # rates, or the camera move has nothing to separate. Depths come
    # from the camera move's parallax_depths, else from the layers.
    depths = []
    for m in camera_moves:
        depths.extend(float(d) for d in (m.get("parallax_depths") or ()))
    if not depths:
        for ly in layers:
            d = _cinema_get(ly, "depth", None)
            if d is not None:
                depths.append(float(d))
    if camera_moves and len(set(depths)) < 2:
        add("cinema_parallax", "warning", 0.0, duration, name,
            "fewer than two depth layers: nothing shifts against "
            "anything, so the move has no parallax",
            "Give foreground and background different depths "
            "(e.g. 0.3 and 1.0) so they move at different rates.")

    # cinema_text_in_frame: text stays steady, readable and fully
    # inside the frame for the whole camera move — checked at the
    # start, middle and end probes (the orbit-drift bug: a callout
    # that starts in frame and drifts off the edge).
    boxes = []
    for i, label in enumerate(p.get("labels", []) or []):
        boxes.append((str(label.get("layer_id", f"label-{i}")), dict(label)))
    for ly in layers:
        if str(_cinema_get(ly, "kind", "")) != "text":
            continue
        box = {
            "x": float(_cinema_get(ly, "x", 0) or 0),
            "y": float(_cinema_get(ly, "y", 0) or 0),
            "w": float(_cinema_get(ly, "w", 0) or 0),
            "h": float(_cinema_get(ly, "h", 0) or 0),
        }
        for key in ("x_end", "y_end"):
            v = _cinema_get(ly, key, None)
            if v is not None:
                box[key] = float(v)
        boxes.append((str(_cinema_get(ly, "layer_id", "layer")), box))
    for node, box in boxes:
        for probe in (0.0, duration / 2.0, duration):
            bx, by, bw, bh = _cinema_probe_box(box, duration, probe)
            if (bx < 0 or by < 0 or bx + bw > width or by + bh > height):
                add("cinema_text_in_frame", "error", probe, probe, node,
                    f"text box ({bx:.0f},{by:.0f} {bw:.0f}x{bh:.0f}) "
                    f"leaves the {width:.0f}x{height:.0f} frame at "
                    f"t={probe:.1f}s",
                    "Keep the text inside the frame at the start, "
                    "middle and end of the camera move.")
                break

    # cinema_one_idea: one idea per shot — elements are revealed one
    # after another, never all at once.
    reveals = [m for m in moves
               if isinstance(m, dict)
               and str(m.get("action", "")) in CINEMA_REVEAL_ACTIONS
               and m.get("element") != "camera"]
    if len(reveals) >= 2:
        starts = [float(m.get("start_s", 0) or 0) for m in reveals]
        if len(set(starts)) == 1:
            add("cinema_one_idea", "warning", starts[0], starts[0], name,
                f"{len(reveals)} elements revealed at the same time "
                f"(t={starts[0]:.1f}s)",
                "Reveal elements one after another, staggered in time.")
        elif sum(1 for s in starts if s == 0.0) > 1:
            add("cinema_one_idea", "warning", 0.0, 0.0, name,
                "more than one element revealed at t=0",
                "Hold all but one element back; reveal the rest one "
                "after another.")

    # cinema_light / cinema_light_haze: a key light, a rim or fill to
    # shape the shot, and haze/mist for the subject to sit in.
    if not light.get("key"):
        add("cinema_light", "error", 0.0, duration, name,
            "no key light: the shot has no clear light direction",
            "Name the key light (and its direction) in the brief.")
    elif not light.get("rim") and not light.get("fill"):
        add("cinema_light", "warning", 0.0, duration, name,
            "key light only: no rim or fill to shape the subject",
            "Add a rim or a little fill so the subject does not go "
            "flat.")
    haze = light.get("haze")
    if haze is None or float(haze) <= 0:
        add("cinema_light_haze", "warning", 0.0, duration, name,
            "no haze/mist: the subject floats on nothing",
            "Add a little haze (0.1-0.3) so the subject sits in "
            "something and light beams read.")

    # cinema_grain: very little grain — heavy grain was the first
    # mistake made and the first one fixed.
    grain = float(fin.get("grain", 0.0) or 0.0)
    if grain > CINEMA_GRAIN_MAX:
        add("cinema_grain", "warning", 0.0, duration, name,
            f"finish grain {grain:.2f} is above the {CINEMA_GRAIN_MAX} "
            f"maximum",
            "Keep grain very low and let the denoiser do its job.")

    # cinema_bloom: soft bloom on bright elements as a thin bright
    # edge — a flat, uniform glow looks cheap.
    if str(fin.get("bloom", "edge")) in CINEMA_BLOOM_FLAT_MODES:
        add("cinema_bloom", "warning", 0.0, duration, name,
            f"bloom mode {fin.get('bloom')!r} is a flat uniform glow",
            "Use a thin bright edge with layered haze falling off "
            "instead.")

    # cinema_label_square: callout labels stay square to the camera
    # during orbits (a label that turns away cannot be read).
    for node, box in boxes:
        role = str(_cinema_get(box, "role", "") or "")
        callout = role == "callout" or bool(_cinema_get(box, "callout", False))
        face = _cinema_get(box, "face_camera", True)
        if callout and face is False:
            add("cinema_label_square", "warning", 0.0, duration, node,
                "callout label is not square to the camera",
                "Keep callout labels square to the camera for the "
                "whole orbit so they stay readable.")

    findings.sort(key=lambda f: (f.start_s, f.rule, f.node))
    return findings


def cinema_check_report(plan, layers=()):
    """Full cinema QA report: pass/fail, counts, findings as dicts."""
    findings = cinema_house_check(plan, layers)
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    return {
        "name": str(dict(plan).get("name", "shot")),
        "passed": errors == 0,
        "errors": errors,
        "warnings": warnings,
        "findings": [f.as_dict() for f in findings],
    }
