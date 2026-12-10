"""Demo: cinema house checks — the cinema-skill port in film_check.

Run:  python3 demo_film_check.py
Out:  film_demo_out/cinema_house_check_report.json,
      film_demo_out/cinema_test_frame_sheet.png,
      film_demo_out/cinema_test_frame.mp4

A good case-file shot (0 findings) vs a deliberately bad one (every
cinema rule fires), plus a rendered start/middle/end test frame —
cinema Step 5: prove it with one frame before the full render. All
code-only, deterministic, 540x960 demo scale.
"""
import copy
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from film_check import (
    cinema_brief_text,
    cinema_check_report,
    cinema_house_check,
    cinema_shot_plan,
    check_report,
    critic_check,
    critic_plan,
    critic_report,
    critic_text,
    checkin_check,
    checkin_plan,
    checkin_report,
    checkin_text,
    film_publish_gate_check,
    film_publish_gate_coverage,
    film_publish_gate_plan,
    film_publish_gate_report,
    film_publish_gate_text,
    FILM_PUBLISH_GATE_GUARANTEES,
    motif_review_check,
    motif_review_coverage,
    motif_review_plan,
    motif_review_report,
    motif_review_text,
    MOTIF_REVIEW_GUARANTEES,
    ship_gate_check,
    ship_gate_coverage,
    ship_gate_plan,
    ship_gate_report,
    ship_gate_text,
    SHIP_GATE_GUARANTEES,
    export_check_check,
    export_check_coverage,
    export_check_plan,
    export_check_report,
    export_check_text,
    EXPORT_CHECK_GUARANTEES,
    EXPORT_AV_MAX_DRIFT_S,
    EXPORT_TRUE_PEAK_MAX_DBTP,
    EXPORT_OPENING_HOLD_MAX_S,
    EXPORT_GENERATED_MAX_SHARE,
    EXPORT_PREVIOUS_SIMILARITY_MAX,
    two_view_agreement_check,
    two_view_agreement_coverage,
    two_view_agreement_plan,
    two_view_agreement_report,
    two_view_agreement_text,
    TWO_VIEW_AGREEMENT_GUARANTEES,
    TWO_VIEW_WARN_DEG,
    TWO_VIEW_MAX_DEG,
    TWO_VIEW_RMS_MAX_DEG,
    style_kit_review_check,
    style_kit_review_coverage,
    style_kit_review_plan,
    style_kit_review_report,
    style_kit_review_text,
    STYLE_KIT_REVIEW_GUARANTEES,
    STYLE_KIT_COLOUR_TOL,
    determinism_check,
    determinism_coverage,
    determinism_plan,
    determinism_report,
    determinism_text,
    DETERMINISM_GUARANTEES,
    DETERMINISM_FRAME_HASH_ALGO,
    segment_sync_check,
    segment_sync_coverage,
    segment_sync_plan,
    segment_sync_report,
    segment_sync_text,
    SEGMENT_SYNC_GUARANTEES,
    SEGMENT_SYNC_TOTAL_TOL_S,
    SEGMENT_SYNC_SEGMENT_TOL_S,
    SEGMENT_SYNC_SEGMENT_WARN_S,
    two_gate_approval_check,
    two_gate_approval_coverage,
    two_gate_approval_plan,
    two_gate_approval_report,
    two_gate_approval_text,
    TWO_GATE_APPROVAL_GUARANTEES,
    TWO_GATE_PREVIEW_HEIGHT,
    TWO_GATE_FINAL_HEIGHTS,
    TWO_GATE_VERDICTS,
    seek_t_contract_check,
    seek_t_contract_coverage,
    seek_t_contract_plan,
    seek_t_contract_report,
    seek_t_contract_text,
    SEEK_T_GUARANTEES,
    SEEK_T_POP_TOL,
    SEEK_T_POP_WARN,
    SEEK_T_SEAM_VEL_TOL,
    SEEK_T_FORBIDDEN_SOURCES,
    cartoon_timing_check,
    cartoon_timing_coverage,
    cartoon_timing_plan,
    cartoon_timing_report,
    cartoon_timing_text,
    CARTOON_TIMING_GUARANTEES,
    CARTOON_TIMING_GRIDS,
    CARTOON_TIMING_GRID_STEPS,
    CARTOON_TIMING_EASES,
    CARTOON_TIMING_ANTICIPATION_DIST,
    CARTOON_TIMING_STILL_HOLD_WARN_S,
    lip_sync_check,
    lip_sync_coverage,
    lip_sync_plan,
    lip_sync_report,
    lip_sync_text,
    LIP_SYNC_GUARANTEES,
    LIP_SYNC_VISEMES,
    LIP_SYNC_VOWEL_VISEME,
    LIP_SYNC_ARABIC_VOWEL,
    expression_sheet_check,
    expression_sheet_coverage,
    expression_sheet_plan,
    expression_sheet_report,
    expression_sheet_text,
    avatar_package_check,
    avatar_package_coverage,
    avatar_package_plan,
    avatar_package_report,
    avatar_package_text,
    AVATAR_PACKAGE_EXPRESSIONS,
    AVATAR_PACKAGE_GUARANTEES,
    AVATAR_PACKAGE_LANDMARKS,
    viseme_track_check,
    viseme_track_coverage,
    viseme_track_plan,
    viseme_track_report,
    viseme_track_text,
    VISEME_TRACK_GUARANTEES,
    VISEME_TRACK_VISEMES,
    VISEME_TRACK_FPS,
    VISEME_TRACK_MAX_SLOPE,
    VISEME_TRACK_SLOPE_WARN,
    VISEME_TRACK_RDP_TOL,
    VISEME_TRACK_RDP_WARN,
    VISEME_TRACK_SPAN_TOL_S,
    VISEME_TRACK_UNUSED_MAX,
    project_bible_check,
    project_bible_coverage,
    project_bible_plan,
    project_bible_report,
    project_bible_text,
    PROJECT_BIBLE_GUARANTEES,
    PROJECT_BIBLE_STAGES,
    PROJECT_BIBLE_APPROVAL_STAGES,
    PROJECT_BIBLE_ANCHOR_MIN,
    audio_health_check,
    audio_health_coverage,
    audio_health_plan,
    audio_health_report,
    audio_health_text,
    AUDIO_HEALTH_GUARANTEES,
    AUDIO_HEALTH_LUFS,
    AUDIO_HEALTH_TRUE_PEAK_MAX_DB,
    AUDIO_HEALTH_BOUNCE_LUFS_TOL,
    word_alignment_check,
    word_alignment_coverage,
    word_alignment_plan,
    word_alignment_report,
    word_alignment_text,
    WORD_ALIGNMENT_GUARANTEES,
    loudnorm_job_check,
    loudnorm_job_coverage,
    loudnorm_job_plan,
    loudnorm_job_report,
    loudnorm_job_text,
    LOUDNORM_JOB_GUARANTEES,
    tiled_upscale_check,
    tiled_upscale_coverage,
    tiled_upscale_plan,
    tiled_upscale_report,
    tiled_upscale_text,
    TILED_UPSCALE_GUARANTEES,
    palette_check,
    palette_coverage,
    palette_plan,
    palette_report,
    palette_text,
    PALETTE_GUARANTEES,
    stitch_check,
    stitch_coverage,
    stitch_plan,
    stitch_report,
    stitch_text,
    STITCH_GUARANTEES,
    svg_export_check,
    svg_export_coverage,
    svg_export_plan,
    svg_export_report,
    svg_export_text,
    SVG_EXPORT_GUARANTEES,
    texture_atlas_check,
    texture_atlas_pack,
    texture_atlas_plan,
    texture_atlas_report,
    texture_atlas_text,
    TEXTURE_ATLAS_GUARANTEES,
    arap_check,
    arap_deform,
    arap_grid_mesh,
    arap_plan,
    arap_report,
    arap_text,
    ARAP_GUARANTEES,
    morph_check,
    morph_plan,
    morph_report,
    morph_resample,
    morph_shapes,
    morph_text,
    MORPH_GUARANTEES,
    shot_sheet_check,
    shot_sheet_plan,
    shot_sheet_report,
    shot_sheet_schedule,
    shot_sheet_text,
    SHOT_SHEET_GUARANTEES,
    sprite_manifest_check,
    sprite_manifest_compile,
    sprite_manifest_plan,
    sprite_manifest_report,
    sprite_manifest_text,
    SPRITE_MANIFEST_GUARANTEES,
    font_qa_check,
    font_qa_plan,
    font_qa_probe,
    font_qa_report,
    font_qa_text,
    FONT_QA_GUARANTEES,
    caption_qa_check,
    caption_qa_parse,
    caption_qa_plan,
    caption_qa_report,
    caption_qa_text,
    CAPTION_QA_GUARANTEES,
    arabic_spell_check,
    arabic_spell_fix,
    arabic_spell_plan,
    arabic_spell_report,
    arabic_spell_text,
    ARABIC_SPELL_GUARANTEES,
    grade_lut_apply,
    grade_lut_check,
    grade_lut_compile,
    grade_lut_measure,
    grade_lut_parse,
    grade_lut_plan,
    grade_lut_report,
    grade_lut_text,
    GRADE_LUT_GUARANTEES,
    grade_lut_pixel,
    auto_grade_check,
    auto_grade_correct,
    auto_grade_plan,
    auto_grade_report,
    auto_grade_text,
    AUTO_GRADE_GUARANTEES,
    word_caption_check,
    word_caption_compile,
    word_caption_parse_vtt,
    word_caption_plan,
    word_caption_report,
    word_caption_text,
    WORD_CAPTION_GUARANTEES,
    vad_check,
    vad_plan,
    vad_report,
    vad_segment,
    vad_text,
    VAD_GUARANTEES,
    lyric_anchor_align,
    lyric_anchor_check,
    lyric_anchor_plan,
    lyric_anchor_report,
    lyric_anchor_text,
    LYRIC_ANCHOR_GUARANTEES,
    text_on_path_layout,
    text_path_plan,
    text_path_check,
    text_path_report,
    text_path_text,
    TEXT_PATH_GUARANTEES,
    kinetic_text_sample,
    kinetic_text_plan,
    kinetic_text_check,
    kinetic_text_report,
    kinetic_text_text,
    KINETIC_TEXT_GUARANTEES,
    arabic_fold,
    arabic_fold_search,
    arabic_fold_plan,
    arabic_fold_check,
    arabic_fold_report,
    arabic_fold_text,
    ARABIC_FOLD_GUARANTEES,
    penfill_hatch,
    penfill_plan,
    penfill_check,
    penfill_report,
    penfill_text,
    PENFILL_GUARANTEES,
    caption_doc_render,
    wordcaps_plan,
    wordcaps_check,
    wordcaps_report,
    wordcaps_text,
    speech_runtime_compile,
    rawi_plan,
    rawi_check,
    rawi_report,
    rawi_text,
    RAWI_GUARANTEES,
    font_stack_resolve,
    fontstack_plan,
    fontstack_check,
    fontstack_report,
    fontstack_text,
    FONTSTACK_GUARANTEES,
    arabic_phoneme_timing,
    phoneme_plan,
    phoneme_check,
    phoneme_report,
    phoneme_text,
    PHONEME_GUARANTEES,
    caption_doc_build,
    caption_doc_retime,
    handtime_plan,
    handtime_check,
    handtime_report,
    handtime_text,
    HANDTIME_GUARANTEES,
    codeswitch_spans,
    codeswitch_plan,
    codeswitch_check,
    codeswitch_report,
    codeswitch_text,
    CODESWITCH_GUARANTEES,
    notation_convert,
    notation_plan,
    notation_check,
    notation_report,
    notation_text,
    NOTATION_GUARANTEES,
    cue_segment,
    cueseg_plan,
    cueseg_check,
    cueseg_report,
    cueseg_text,
    CUESEG_GUARANTEES,
    tashkeel_gate_apply,
    diactag_plan,
    diactag_check,
    diactag_report,
    diactag_text,
    DIACTAG_GUARANTEES,
    av_sync_measure,
    avsync_plan,
    avsync_check,
    avsync_report,
    avsync_text,
    AVSYNC_GUARANTEES,
    arabic_dedupe_index,
    foldkey_plan,
    foldkey_check,
    foldkey_report,
    foldkey_text,
    FOLDKEY_GUARANTEES,
    shaping_oracle_measure,
    shapeoracle_plan,
    shapeoracle_check,
    shapeoracle_report,
    shapeoracle_text,
    SHAPEORACLE_GUARANTEES,
    sketch_png,
    sketch_proof,
    doodla_plan,
    doodla_check,
    doodla_report,
    doodla_text,
    DOODLA_GUARANTEES,
    retake_splice,
    retake_wav_bytes,
    retake_plan,
    retake_check,
    retake_report,
    retake_text,
    RETAKE_GUARANTEES,
    glyphmorph_frames,
    glyphmorph_png_bytes,
    glyphmorph_plan,
    glyphmorph_check,
    glyphmorph_report,
    glyphmorph_text,
    GLYPHMORPH_GUARANTEES,
    stroke_ir_compile,
    stroke_ir_png_bytes,
    strokeir_plan,
    strokeir_check,
    strokeir_report,
    strokeir_text,
    STROKEIR_GUARANTEES,
    key_library_build,
    key_library_inbetween,
    key_library_mirror,
    key_library_png_bytes,
    keylib_plan,
    keylib_check,
    keylib_report,
    keylib_text,
    KEYLIB_GUARANTEES,
    presence_align_compile,
    presence_png_bytes,
    fusealign_plan,
    fusealign_check,
    fusealign_report,
    fusealign_text,
    FUSEALIGN_GUARANTEES,
    codeswitch_caption_route,
    darija_png_bytes,
    darija_plan,
    darija_check,
    darija_report,
    darija_text,
    DARIJA_GUARANTEES,
    trim_snap_to_words,
    snapwords_png_bytes,
    snapwords_plan,
    snapwords_check,
    snapwords_report,
    snapwords_text,
    SNAPWORDS_GUARANTEES,
    pgrid_compile,
    pgrid_png_bytes,
    pgrid_plan,
    pgrid_check,
    pgrid_report,
    pgrid_text,
    PGRID_GUARANTEES,
    subalign_compile,
    subalign_png_bytes,
    subalign_plan,
    subalign_check,
    subalign_report,
    subalign_text,
    SUBALIGN_GUARANTEES,
    phonepost_compile,
    phonepost_png_bytes,
    phonepost_plan,
    phonepost_check,
    phonepost_report,
    phonepost_text,
    PHONEPOST_GUARANTEES,
    g2p_lattice_compile,
    g2p_png_bytes,
    g2p_plan,
    g2p_check,
    g2p_report,
    g2p_text,
    G2P_GUARANTEES,
    ctc_decode_compile,
    ctc_png_bytes,
    ctc_plan,
    ctc_check,
    ctc_report,
    ctc_text,
    CTC_GUARANTEES,
    jais_asr_compile,
    jais_png_bytes,
    jais_plan,
    jais_check,
    jais_report,
    jais_text,
    JAIS_GUARANTEES,
    cohere_asr_compile,
    cohere_png_bytes,
    cohere_plan,
    cohere_check,
    cohere_report,
    cohere_text,
    COHERE_GUARANTEES,
    dead_code_audit,
    deadcode_png_bytes,
    deadcode_plan,
    deadcode_check,
    deadcode_report,
    deadcode_text,
    DEADCODE_GUARANTEES,
    tinyvoca_compile,
    tinyvoca_png_bytes,
    tinyvoca_plan,
    tinyvoca_check,
    tinyvoca_report,
    tinyvoca_text,
    TINYVOCA_GUARANTEES,
    metro_decode_compile,
    metro_png_bytes,
    metro_plan,
    metro_check,
    metro_report,
    metro_text,
    METRO_GUARANTEES,
    egwhisper_compile,
    egwhisper_png_bytes,
    egwhisper_plan,
    egwhisper_check,
    egwhisper_report,
    egwhisper_text,
    EGWHISPER_GUARANTEES,
    inklayer_compile,
    inklayer_rollback,
    inklayer_undo,
    inklayer_png_bytes,
    inklayer_plan,
    inklayer_check,
    inklayer_report,
    inklayer_text,
    INKLAYER_GUARANTEES,
    cosprite_compile,
    cosprite_undo,
    cosprite_rollback,
    cosprite_png_bytes,
    cosprite_plan,
    cosprite_check,
    cosprite_report,
    cosprite_text,
    COSPRITE_GUARANTEES,
    paintback_compile,
    paintback_png_bytes,
    paintback_plan,
    paintback_check,
    paintback_report,
    paintback_text,
    PAINTBACK_GUARANTEES,
    brushstudio_compile,
    brushstudio_png_bytes,
    brushstudio_svg_text,
    brushstudio_plan,
    brushstudio_check,
    brushstudio_report,
    brushstudio_text,
    BRUSHSTUDIO_GUARANTEES,
    poseguide_compile,
    poseguide_png_bytes,
    poseguide_svg_text,
    poseguide_plan,
    poseguide_check,
    poseguide_report,
    poseguide_text,
    POSEGUIDE_GUARANTEES,
    scatter_compile,
    scatter_png_bytes,
    scatter_svg_text,
    scatter_plan,
    scatter_check,
    scatter_report,
    scatter_text,
    SCATTER_GUARANTEES,
    feedback_compile,
    feedback_png_bytes,
    feedback_svg_text,
    feedback_plan,
    feedback_check,
    feedback_report,
    feedback_text,
    FEEDBACK_GUARANTEES,
    particles_compile,
    particles_png_bytes,
    particles_svg_text,
    particles_plan,
    particles_check,
    particles_report,
    particles_text,
    PARTICLES_GUARANTEES,
    snaplook_compile,
    snaplook_png_bytes,
    snaplook_svg_text,
    snaplook_plan,
    snaplook_check,
    snaplook_report,
    snaplook_text,
    SNAPLOOK_GUARANTEES,
    readback_compile,
    readback_png_bytes,
    readback_svg_text,
    readback_plan,
    readback_check,
    readback_report,
    readback_text,
    READBACK_GUARANTEES,
    gridinspect_compile,
    gridinspect_png_bytes,
    gridinspect_svg_text,
    gridinspect_plan,
    gridinspect_check,
    gridinspect_report,
    gridinspect_text,
    GRIDINSPECT_GUARANTEES,
    flowdesc_compile,
    flowdesc_png_bytes,
    flowdesc_svg_text,
    flowdesc_plan,
    flowdesc_check,
    flowdesc_report,
    flowdesc_text,
    FLOWDESC_GUARANTEES,
    coordgrid_compile,
    coordgrid_png_bytes,
    coordgrid_svg_text,
    coordgrid_plan,
    coordgrid_check,
    coordgrid_report,
    coordgrid_text,
    COORDGRID_GUARANTEES,
    WORDCAPS_GUARANTEES,
    EXPRESSION_SHEET_GUARANTEES,
    EXPRESSION_SHEET_NAMES,
    EXPRESSION_SHEET_VOWEL_BOXES,
    EXPRESSION_SHEET_ALIGN_TOL,
    EXPRESSION_SHEET_DISTINCT_TOL,
    render_oracle_check,
    render_oracle_plan,
    render_oracle_report,
    render_oracle_text,
    render_oracle_telemetry,
    RENDER_ORACLE_INVARIANTS,
    explainer_rubric_check,
    explainer_rubric_plan,
    explainer_rubric_report,
    explainer_rubric_text,
    EXPLAINER_RUBRIC_DIMENSIONS,
    studio_review_check,
    studio_review_plan,
    studio_review_report,
    studio_review_review_md,
    studio_review_text,
    STUDIO_REVIEW_CONTACT_SHEET,
    STUDIO_REVIEW_FRESH_POINTS,
    Layer,
)
from beat_sync import (enhanced_lrc_check, enhanced_lrc_plan,
                       enhanced_lrc_report, enhanced_lrc_text)
from whiteboard_doodle import (whiteboard_paint_check,
                               whiteboard_paint_frame,
                               whiteboard_paint_plan,
                               whiteboard_paint_report,
                               whiteboard_paint_text)
from film_typography import (arabic_copy_check, arabic_copy_plan,
                             arabic_copy_report, arabic_copy_text,
                             ARABIC_KINETIC_FORBIDDEN_MOTIONS,
                             ARABIC_KINETIC_MIN_WORD_S,
                             arabic_kinetic_check, arabic_kinetic_plan,
                             arabic_kinetic_report, arabic_kinetic_text,
                             lyric_align_check, lyric_align_plan,
                             lyric_align_report, lyric_align_text,
                             lyric_fill_frame,
                             lyric_story_check, lyric_story_plan,
                             lyric_story_report, lyric_story_text,
                             ARABIC_SHAPING_LINE_BREAK_PROBES,
                             ARABIC_SHAPING_WORD_PROBES,
                             arabic_shaping_conformance_check,
                             arabic_shaping_conformance_plan,
                             arabic_shaping_conformance_report,
                             arabic_shaping_conformance_text,
                             rtl_caption_check, rtl_caption_ffmpeg_text,
                             rtl_caption_plan, rtl_caption_report,
                             rtl_caption_text, tashkeel_check,
                             tashkeel_plan, tashkeel_report,
                             tashkeel_text)
from motion_tracks import (MOTION_PRINCIPLES,
                           motion_principles_check,
                           motion_principles_plan,
                           motion_principles_report,
                           motion_principles_text)
from film_styles import (ANIMATION_STYLES_39,
                         style_crosswalk_check, style_crosswalk_plan,
                         style_crosswalk_report, style_crosswalk_text)
from film_camera import (CAMERA_MOVES_17, SCENE_TRANSITIONS_10,
                         camera_moves_check, camera_moves_plan,
                         camera_moves_report, camera_moves_text)
from film_character import (gait_solver_check, gait_solver_plan,
                            gait_solver_report, gait_solver_text,
                            gait_solve)
from film_audio import (picture_sound_delay_check,
                        picture_sound_delay_plan,
                        picture_sound_delay_report,
                        picture_sound_delay_text)
from film_export import VERTICAL_9_16, frames_to_mp4
from film_pipeline import (shot_sheet_plan as compile_shot_sheet,
                           director_beats_check, director_beats_frame,
                           director_beats_plan, director_beats_report,
                           director_beats_text,
                           effort_budget_check, effort_budget_plan,
                           effort_budget_report, effort_budget_text,
                           kinetic_word_check, kinetic_word_frame,
                           kinetic_word_plan, kinetic_word_report,
                           kinetic_word_text, make_shot, make_storyboard,
                           project_truth_check, project_truth_plan,
                           project_truth_report, project_truth_text,
                           rel_layout_check,
                           rel_layout_plan, rel_layout_report,
                           rel_layout_text, remake_workflow_check,
                           remake_workflow_frame, remake_workflow_plan,
                           remake_workflow_report, remake_workflow_text,
                           shot_frame_contract_check,
                           shot_frame_contract_plan,
                           shot_frame_contract_report,
                           shot_frame_contract_text,
                           six_beat_check, six_beat_plan,
                           six_beat_report, six_beat_text, SIX_BEATS,
                           surface_detail_bible_check,
                           surface_detail_bible_plan,
                           surface_detail_bible_report,
                           surface_detail_bible_text,
                           TWO_CHARACTER_SURFACES,
                           state_replay_check,
                           state_replay_frame, state_replay_plan,
                           state_replay_report, state_replay_text)

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "film_demo_out")
W, H = 540, 960


def good_plan():
    """A case-file desk shot that passes every cinema house rule."""
    return cinema_shot_plan(
        "case-file-desk", 5.0,
        design="A detective's desk from above: case file open, three "
               "photos in a row, two callout labels pointing at the "
               "evidence, warm lamp light from the left.",
        moves=[
            {"element": "camera", "action": "push-in", "start_s": 0.0,
             "end_s": 5.0, "parallax_depths": [0.3, 1.0]},
            {"element": "photo-1", "action": "reveal", "start_s": 0.5,
             "end_s": 1.0},
            {"element": "photo-2", "action": "reveal", "start_s": 1.5,
             "end_s": 2.0},
            {"element": "photo-3", "action": "reveal", "start_s": 2.5,
             "end_s": 3.0},
            {"element": "label-1", "action": "fade-in", "start_s": 3.0,
             "end_s": 3.5},
            {"element": "label-2", "action": "fade-in", "start_s": 3.5,
             "end_s": 4.0},
        ],
        lighting={"key": "warm lamp left", "rim": "cool window right",
                  "haze": 0.25},
        finish={"grain": 0.02, "bloom": "edge", "vignette": 0.35,
                "grade": "warm sepia"},
        labels=[
            {"layer_id": "callout-1", "text": "PHOTO A", "x": 60, "y": 700,
             "w": 150, "h": 44, "x_end": 70, "y_end": 690,
             "role": "callout", "face_camera": True},
            {"layer_id": "callout-2", "text": "PHOTO B", "x": 330, "y": 700,
             "w": 150, "h": 44, "x_end": 320, "y_end": 690,
             "role": "callout", "face_camera": True},
        ],
        assets=["desk photo", "case file page"],
        output="film_demo_out/cinema_test_frame.mp4",
    )


def bad_plan():
    """A shot that breaks every cinema house rule at once."""
    return cinema_shot_plan(
        "broken-shot", 2.0,
        design="A desk with everything thrown on at once, flat light.",
        moves=[
            {"element": "camera", "action": "orbit", "start_s": 0.0,
             "end_s": 2.0, "angle_deg": 60},
            {"element": "photo-1", "action": "reveal", "start_s": 0.0,
             "end_s": 0.5},
            {"element": "photo-2", "action": "reveal", "start_s": 0.0,
             "end_s": 0.5},
            {"element": "label-1", "action": "fade-in", "start_s": 0.0,
             "end_s": 0.5},
        ],
        lighting={"fill": "flat ceiling light", "haze": 0.0},
        finish={"grain": 0.3, "bloom": "flat", "vignette": 0.0,
                "grade": "cold"},
        labels=[
            {"layer_id": "callout-drift", "text": "OFF FRAME", "x": 400,
             "y": 800, "w": 150, "h": 44, "x_end": 1000, "y_end": 800,
             "role": "callout", "face_camera": False},
        ],
        assets=[],
        output="",
    )


def _draw_probe_frame(plan, t):
    """One test frame at time t: desk, revealed photos, callouts."""
    img = Image.new("RGB", (W, H), (74, 52, 32))
    d = ImageDraw.Draw(img)
    # Desk + case file page.
    d.rectangle([40, 180, 500, 660], fill=(214, 196, 160),
                outline=(120, 100, 70), width=3)
    d.rectangle([60, 200, 480, 300], fill=(238, 228, 205))
    for i, photo in enumerate(("photo-1", "photo-2", "photo-3")):
        move = next(m for m in plan["moves"] if m["element"] == photo)
        if t < move["start_s"]:
            continue
        x0 = 70 + i * 140
        d.rectangle([x0, 340, x0 + 120, 460], fill=(40, 60, 90),
                    outline=(245, 240, 220), width=3)
        d.ellipse([x0 + 40, 380, x0 + 80, 420], fill=(220, 200, 140))
    # Callout labels, linearly drifted to their end position.
    duration = plan["duration_s"]
    for label in plan["labels"]:
        move = next((m for m in plan["moves"]
                     if m["element"] == label["layer_id"]
                     or m["element"] == "label-" + label["layer_id"][-1]),
                    None)
        if move is not None and t < move["start_s"]:
            continue
        f = 0.0 if duration <= 0 else min(1.0, max(0.0, t / duration))
        x = label["x"] + (label.get("x_end", label["x"]) - label["x"]) * f
        y = label["y"] + (label.get("y_end", label["y"]) - label["y"]) * f
        d.line([x + 75, y, x + 75, y - 40], fill=(255, 255, 255), width=2)
        d.rectangle([x, y, x + label["w"], y + label["h"]],
                    fill=(20, 20, 20), outline=(255, 215, 0), width=2)
        d.text((x + 8, y + 12), label["text"], fill=(255, 240, 200))
    d.text((20, 900), f"t={t:.1f}s  {plan['name']}", fill=(255, 255, 255))
    return np.asarray(img, dtype=np.uint8)


def good_rubric():
    """A reference-level explainer rubric: every dimension 3/5, mix
    -14 LUFS, true peak -1.5 dB — the film ships."""
    scores = {k: 3 for k, _, _, _ in EXPLAINER_RUBRIC_DIMENSIONS}
    return explainer_rubric_plan(scores, loudness_lufs=-14.0,
                                 true_peak_db=-1.5)


def bad_rubric():
    """A rubric that does not ship: unsourced facts, an empty opening
    (cueing 0), and a mix 4 LUFS too hot — each failure names its fix."""
    scores = {k: 3 for k, _, _, _ in EXPLAINER_RUBRIC_DIMENSIONS}
    scores["facts"] = 1
    scores["cueing"] = 0
    return explainer_rubric_plan(
        scores,
        notes={
            "facts": "the 40% claim has no source or date — add it or "
                     "cut the number",
            "cueing": "the first 1.5 s the frame is empty — the title "
                      "must appear at the scene start",
        },
        loudness_lufs=-10.0, true_peak_db=-1.5)


def _rubric_row_color(score):
    if score >= 3:
        return (46, 160, 67)
    if score == 2:
        return (191, 135, 0)
    return (190, 40, 40)


def _draw_rubric_sheet(good, bad):
    """One 540x960 sheet: the good rubric's 9 rows, then the bad one's."""
    sheet = Image.new("RGB", (W, H), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    y = 12
    d.text((16, y), "Explainer rubric - 9 dimensions, pass >= 2/5",
           fill=(20, 20, 20))
    y += 30
    for label, plan in (("GOOD - ships", good), ("BAD - does not ship", bad)):
        result = explainer_rubric_check(plan)
        d.text((16, y), label, fill=(20, 20, 20))
        d.text((400, y), "SHIPS" if result["ships"] else "BLOCKED",
               fill=(46, 160, 67) if result["ships"] else (190, 40, 40))
        y += 28
        for key, title, _, _ in EXPLAINER_RUBRIC_DIMENSIONS:
            score = result["scores"][key]
            level = result["levels"][key]
            d.text((16, y), title[:18], fill=(40, 40, 40))
            d.rectangle([200, y + 4, 380, y + 16], outline=(120, 120, 120))
            fill_w = int(180 * score / 5)
            if fill_w:
                d.rectangle([200, y + 4, 200 + fill_w, y + 16],
                            fill=_rubric_row_color(score))
            d.text((390, y), "%d/5 %s" % (score, level), fill=(40, 40, 40))
            y += 40
        y += 8
    d.text((16, y), "Mix: good -14.0 LUFS / bad -10.0 LUFS (out of band)",
           fill=(40, 40, 40))
    return sheet


def good_review():
    """A review that ships: clean contact sheet, fresh 4/5, no notes,
    no machine-check failures, mix -14 LUFS."""
    checklist = {k: "pass" for k, _, _ in STUDIO_REVIEW_CONTACT_SHEET}
    fresh = {k: 4 for k, _, _ in STUDIO_REVIEW_FRESH_POINTS}
    return studio_review_plan(
        8.0, checklist=checklist, fresh_scores=fresh,
        subtitles=[{"text": "the case file", "start_s": 1.0,
                    "end_s": 2.0}],
        colour_tags=[{"tag": "accent", "colour": "#7a1f2b"}],
        palette=["#7a1f2b", "#f5efe0"],
        loudness_lufs=-14.0, true_peak_db=-1.5)


def bad_review():
    """A review that forces a re-render: a frozen span, a flash, a
    subtitle too short to read, a wrong colour tag, a failed hook
    check, a dragging pace, and a blocker note decided re-render."""
    checklist = {k: "pass" for k, _, _ in STUDIO_REVIEW_CONTACT_SHEET}
    checklist["hook_first_3s"] = "fail"
    fresh = {k: 4 for k, _, _ in STUDIO_REVIEW_FRESH_POINTS}
    fresh["pacing"] = 1
    return studio_review_plan(
        8.0,
        notes=[{"time_s": 2.5, "shot": "s1",
                "text": "the label drifts off frame",
                "severity": "blocker", "decision": "re-render"}],
        checklist=checklist,
        checklist_notes={"hook_first_3s": "the title appears at 4 s — "
                                          "move it to 0.5 s"},
        fresh_scores=fresh,
        fresh_notes={"pacing": "the middle shot drags for 2 s — cut "
                              "it to 1 s"},
        frozen_spans=[(4.0, 5.5)],
        flashes=[3.0],
        subtitles=[{"text": "short", "start_s": 1.0, "end_s": 1.4}],
        colour_tags=[{"tag": "accent", "colour": "#ff0000"}],
        palette=["#7a1f2b", "#f5efe0"],
        loudness_lufs=-14.0, true_peak_db=-1.5)


def _review_row_color(result):
    if result == "pass":
        return (46, 160, 67)
    if result == "na":
        return (120, 120, 120)
    return (190, 40, 40)


def _draw_review_sheet(good, bad):
    """One 540x960 sheet: the good review's contact sheet, then the
    bad one's verdict and failures (ASCII hyphens only — the default
    font drops the em-dash glyph)."""
    sheet = Image.new("RGB", (W, H), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    y = 12
    d.text((16, y), "Studio review - 20-point contact sheet",
           fill=(20, 20, 20))
    y += 30
    for label, plan in (("GOOD - ships", good), ("BAD - re-render", bad)):
        result = studio_review_check(plan)
        d.text((16, y), label, fill=(20, 20, 20))
        d.text((400, y), result["verdict"].upper(),
               fill=(46, 160, 67) if result["ships"] else (190, 40, 40))
        y += 28
        for key, title, _ in STUDIO_REVIEW_CONTACT_SHEET:
            value = result["checklist"][key]
            d.text((16, y), title[:22], fill=(40, 40, 40))
            d.rectangle([230, y + 4, 380, y + 16], outline=(120, 120, 120))
            if value == "pass":
                d.rectangle([230, y + 4, 380, y + 16],
                            fill=_review_row_color(value))
            d.text((390, y), value, fill=(40, 40, 40))
            y += 20
        y += 4
    d.text((16, y), "Bad review: 1 frozen span, 1 flash, 1 short "
                    "subtitle, 1 wrong tag",
           fill=(40, 40, 40))
    return sheet


def good_layout():
    """A lyric-video pipeline diagram that draws exactly as written."""
    return rel_layout_plan(
        'node idea "Idea"\n'
        'node words "Words" right of idea (gap: tight)\n'
        'node frames "Frames" right of words\n'
        'node video "Video" below frames (gap: wide)\n'
        'edge idea -> words "reads"\n'
        'edge words -> frames "draws"\n'
        'edge frames -> video "renders"\n'
        'canvas 60 x 20')


def bad_layout():
    """Two nodes placed on the same spot: overlap + text + edge hits."""
    return rel_layout_plan(
        'node a "Alpha"\n'
        'node b "Beta" right of a (gap: none)\n'
        'node c "Gamma" right of a (gap: none)\n'
        'edge a -> b\n'
        'edge b -> c\n'
        'canvas 40 x 20')


def _replay_states():
    return [{"id": s, "label": s} for s in
            ("queued", "fetching", "beats", "frames", "captions", "mux",
             "qa", "published")]


def _replay_events():
    return [
        {"from": "queued", "to": "fetching",
         "what": "the job is fetched",
         "why": "the queue hands it to a worker",
         "guard": "queue.ts:112", "token": "job"},
        {"from": "fetching", "to": "beats",
         "what": "beats are detected",
         "why": "the cut needs the tempo first",
         "guard": "beat_sync.py:88", "token": "job"},
        {"from": "beats", "to": "frames",
         "what": "frames are drawn",
         "why": "every beat gets its picture",
         "guard": "film_pipeline.py:214", "token": "clip"},
        {"from": "frames", "to": "captions",
         "what": "captions are timed",
         "why": "words must land on the beat",
         "guard": "beat_sync.py:301", "token": "clip"},
        {"from": "captions", "to": "mux",
         "what": "sound is muxed",
         "why": "the reel needs its voice",
         "guard": "film_export.py:167", "token": "reel"},
        {"from": "mux", "to": "qa",
         "what": "the reel is checked",
         "why": "a bad frame must not ship",
         "guard": "film_check.py:240", "token": "reel"},
        {"from": "qa", "to": "published",
         "what": "the reel ships",
         "why": "every check passed",
         "guard": "film_check.py:512", "token": "reel"},
    ]


def good_replay():
    """A lyric-video render queue that replays clean, 7 events."""
    return state_replay_plan(_replay_states(), _replay_events())


def bad_replay():
    """One state never visited, one uncited guard, one long caption."""
    states = _replay_states()
    states.append({"id": "archive", "label": "archive"})
    events = _replay_events()
    events[1]["guard"] = "when ready"  # cites nothing
    events[5]["what"] = ("the reel is checked again and again and "
                         "again and again and again and again and "
                         "again and again and again")
    return state_replay_plan(states, events)


def _replay_node_xy(plan, nid, ox, oy):
    """Grid position of a state in chain order: snake, 4 per row.

    Row 0 runs left to right, row 1 right to left, so every chain
    edge joins neighbouring cells instead of cutting across the panel.
    """
    i = list(plan["order"]).index(nid)
    row, k = divmod(i, 4)
    col = k if row % 2 == 0 else 3 - k
    return ox + 24 + col * 128, oy + 48 + row * 96


def _replay_clip(text, limit=68):
    """Truncate at a word boundary so no caption is cut mid-word."""
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit)
    return text[:cut if cut > 0 else limit] + " ..."


def _draw_replay_sheet(good, bad):
    """Final frame of both replays + their captions (540 px panels)."""
    panel_w, panel_h = 540, 480
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - 7 events, opens complete"),
             (bad, "BAD - 1 error, 2 warnings"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = state_replay_check(plan)
        unvisited = {f["where"].split()[-1]
                     for f in result["findings"]
                     if f["kind"] == "not-full-picture"}
        final = state_replay_frame(plan, plan["total_s"])
        lit = set()
        for n in final["lit_events"]:
            lit.add(plan["events"][n - 1]["from"])
            lit.add(plan["events"][n - 1]["to"])
        for ev in plan["events"]:
            x1, y1 = _replay_node_xy(plan, ev["from"], ox, 0)
            x2, y2 = _replay_node_xy(plan, ev["to"], ox, 0)
            cx1, cy1 = x1 + 56, y1 + 24
            cx2, cy2 = x2 + 56, y2 + 24
            colour = (46, 160, 67) if ev["n"] in final["lit_events"] \
                else (150, 150, 150)
            d.line([cx1, cy1, cx2, cy2], fill=colour, width=3)
            mx, my = (cx1 + cx2) / 2, (cy1 + cy2) / 2
            d.ellipse([mx - 5, my - 5, mx + 5, my + 5],
                      fill=(46, 160, 67))
        for nid in plan["order"]:
            x, y = _replay_node_xy(plan, nid, ox, 0)
            bad_node = nid in unvisited
            outline = (200, 40, 40) if bad_node else (
                (46, 160, 67) if nid in lit else (30, 30, 90))
            d.rectangle([x, y, x + 112, y + 48], outline=outline,
                        width=3)
            d.text((x + 8, y + 16), nid[:14], fill=(20, 20, 20))
        rows = (len(plan["order"]) + 3) // 4
        y = 48 + (rows - 1) * 96 + 48 + 16
        for ev in plan["events"]:
            d.text((ox + 16, y),
                   _replay_clip(f"{ev['n']}. {ev['caption']}"),
                   fill=(40, 40, 40))
            y += 16
        y += 8
        if result["findings"]:
            for f in result["findings"]:
                d.text((ox + 16, y), _replay_clip(f["message"], 72),
                       fill=(190, 40, 40))
                y += 16
        else:
            d.text((ox + 16, y),
                   "No findings: opens complete, every step one "
                   "cited claim.", fill=(46, 160, 67))
    return sheet


def _remake_reference():
    return [{"id": "hook", "duration_s": 3.0, "action": "logo slams in"},
            {"id": "demo", "duration_s": 5.0,
             "action": "pen draws a rose"},
            {"id": "cta", "duration_s": 2.0, "action": "follow card"}]


def _remake_good_shots():
    return [{"id": "r1", "ref_id": "hook", "duration_s": 3.0,
             "action": "logo slams in", "replace": []},
            {"id": "r2", "ref_id": "demo", "duration_s": 5.0,
             "action": "pen draws a rose, brand red",
             "replace": ["media", "caption"]},
            {"id": "r3", "ref_id": "cta", "duration_s": 2.0,
             "action": "follow card", "replace": ["story"]}]


def _remake_bad_shots():
    return [{"id": "r1", "ref_id": "hook", "duration_s": 4.0,
             "action": "logo slams in", "replace": []},
            {"id": "r2", "ref_id": "demo", "duration_s": 6.5,
             "action": "pen draws a rose", "replace": []},
            {"id": "r3", "ref_id": "cta", "duration_s": 2.0,
             "action": "follow card, new line", "replace": []}]


def good_remake():
    """A remake that matches the reference cut for cut, 3 shots."""
    return remake_workflow_plan(_remake_reference(),
                                _remake_good_shots(),
                                brand_kit={"ink": "#7A1F2B"})


def bad_remake():
    """The hook runs long, so the demo and the CTA drift off the
    reference moments; the CTA changes its line without marking it."""
    return remake_workflow_plan(_remake_reference(),
                                _remake_bad_shots())


def _draw_remake_sheet(good, bad):
    """Reference bars over remake bars: drift shows as a red offset."""
    panel_w, panel_h = 540, 480
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - cuts match at the same moment"),
             (bad, "BAD - 2 errors, 2 warnings"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = remake_workflow_check(plan)
        scale = max(plan["total_s"], plan["ref_total_s"])
        x0 = ox + 24
        w_px = 480.0 / scale
        d.text((ox + 16, 40), "REFERENCE", fill=(90, 90, 90))
        for row in plan["reference"]:
            x = x0 + row["start_s"] * w_px
            w = row["duration_s"] * w_px
            d.rectangle([x, 56, x + w, 84], outline=(30, 30, 90),
                        width=2)
            d.text((x + 4, 62), row["id"][:10], fill=(20, 20, 20))
        d.text((ox + 16, 96), "REMAKE", fill=(90, 90, 90))
        for row in plan["remake"]:
            x = x0 + row["start_s"] * w_px
            w = row["duration_s"] * w_px
            drifted = abs(row["start_delta_s"]) > 0.5
            outline = (200, 40, 40) if drifted else (46, 160, 67)
            d.rectangle([x, 112, x + w, 140], outline=outline, width=2)
            d.text((x + 4, 118), row["id"][:10], fill=(20, 20, 20))
            if drifted:
                rx = x0 + row["ref_start_s"] * w_px
                d.line([rx, 84, x, 112], fill=(200, 40, 40), width=2)
        y = 160
        for row in plan["compare"]:
            replaced = ", ".join(row["replace"]) or "keep"
            d.text((ox + 16, y),
                   _replay_clip(
                       f"{row['id']} <- {row['ref_id']}: "
                       f"{row['start_delta_s']:+.2f} s start, "
                       f"{row['duration_delta_s']:+.2f} s [{replaced}]"),
                   fill=(40, 40, 40))
            y += 16
        y += 8
        if result["findings"]:
            for f in result["findings"]:
                d.text((ox + 16, y), _replay_clip(f["message"], 72),
                       fill=(190, 40, 40))
                y += 16
        else:
            d.text((ox + 16, y),
                   "No findings: every cut matches and every change "
                   "is marked.", fill=(46, 160, 67))
    return sheet


def _draw_layout_sheet(good, bad):
    """Side-by-side render of the good and bad diagrams (12 px/unit)."""
    panel_w, panel_h = 540, 400
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(((good, "GOOD - draws as written"),
                                       (bad, "BAD - 3 errors"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = rel_layout_check(plan)
        bad_nodes = {nid for nid, n in plan["nodes"].items()
                     if any(f["line"] == n["line"] and f["kind"] in
                            ("node-overlap", "text-overlap",
                             "node-overflow")
                            for f in result["findings"])}
        mx, my = ox + 24, 48
        for edge in plan["edges"]:
            d.line([mx + edge["x1"] * 12, my + edge["y1"] * 12,
                    mx + edge["x2"] * 12, my + edge["y2"] * 12],
                   fill=(90, 90, 90), width=2)
            if edge["label"]:
                d.text([mx + (edge["x1"] + edge["x2"]) * 6 - 12,
                        my + (edge["y1"] + edge["y2"]) * 6 - 8],
                       edge["label"], fill=(90, 90, 90))
        for nid in plan["order"]:
            n = plan["nodes"][nid]
            x0, y0 = mx + n["x_px"], my + n["y_px"]
            x1, y1 = x0 + n["w_px"], y0 + n["h_px"]
            bad_node = nid in bad_nodes
            outline = (200, 40, 40) if bad_node else (30, 30, 90)
            if n["shape"] == "diamond":
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                d.polygon([(cx, y0), (x1, cy), (cx, y1), (x0, cy)],
                          outline=outline, width=3)
            elif n["shape"] == "circle":
                d.ellipse([x0, y0, x1, y1], outline=outline, width=3)
            elif n["shape"] == "triangle":
                d.polygon([(x0, y1), (x1, y1), ((x0 + x1) / 2, y0)],
                          outline=outline, width=3)
            else:
                d.rectangle([x0, y0, x1, y1], outline=outline, width=3)
            d.text((x0 + 6, (y0 + y1) / 2 - 6), n["label"],
                   fill=(30, 30, 30))
        fy = panel_h - 28
        for f in result["findings"][:3]:
            d.text((ox + 16, fy), f["message"][:76], fill=(200, 40, 40))
            fy -= 16
    return sheet


def _beats_story():
    return {"who": "a tired commuter", "wants": "one tap to book",
            "turn": "the button becomes the trip",
            "payoff": "home by dinner"}


def _beats_good_shots():
    return [{"id": "b1", "duration_s": 1.2, "subject": "phone",
             "job": "reveal", "carries": "phone"},
            {"id": "b2", "duration_s": 1.8, "subject": "phone",
             "job": "type", "carries": "button"},
            {"id": "b3", "duration_s": 1.5, "subject": "button",
             "job": "morph", "carries": "progress bar"},
            {"id": "b4", "duration_s": 2.0, "subject": "progress bar",
             "job": "zoom", "carries": "ticket"},
            {"id": "b5", "duration_s": 1.6, "subject": "ticket",
             "job": "turn", "carries": ""}]


def _beats_bad_shots():
    return [{"id": "b1", "duration_s": 0.5, "subject": "phone",
             "job": "reveal", "carries": "phone"},
            {"id": "b2", "duration_s": 2.6, "subject": "phone",
             "job": "hold", "carries": "logo"},
            {"id": "b3", "duration_s": 1.4, "subject": "ticket",
             "job": "zoom", "carries": ""}]


def good_beats():
    """Five beats, a new one every 0.8-2.2 s, every join carries its
    subject: the button becomes the progress bar."""
    return director_beats_plan(_beats_story(), _beats_good_shots(),
                               world="city-night")


def bad_beats():
    """The hook is too short, the second beat holds too long and drops
    the button for a logo, and the film has only one pass each."""
    return director_beats_plan(_beats_story(), _beats_bad_shots(),
                               motion_passes=1, polish_passes=1)


def good_critic():
    """A critic round where every criterion scores 8-10: ships."""
    return critic_plan(
        {"readability": 9, "collision": 9, "label_alignment": 10,
         "text_contrast": 9, "safe_zones": 8, "edge_cuts": 10,
         "seam_continuity": 9, "motion_alive": 9},
        evidence={"safe_zones": "phone-size frame: all text inside "
                                "the 9:16 safe box"})


def bad_critic():
    """A critic round where 4 criteria score below 8: the worst 3
    (motion alive 4, collision 5, edge cuts 6) are the next fix
    round; safe zones 7 is the fourth blocker."""
    return critic_plan(
        {"readability": 9, "collision": 5, "label_alignment": 8,
         "text_contrast": 9, "safe_zones": 7, "edge_cuts": 6,
         "seam_continuity": 10, "motion_alive": 4},
        evidence={"collision": "logo overlaps the ticket on the "
                               "contact sheet",
                  "motion_alive": "2.1 s frozen stretch at 4.0 s"},
        round_no=2)


def good_oracle():
    """A rendered hero frame where all 9 oracle invariants pass."""
    return render_oracle_plan(
        {"hero_in_frame": 1.0, "min_clearance_m": 0.42,
         "clipped_faces": 0, "hero_visible": 0.98,
         "y_p50": 0.41, "black_pct": 1.2, "blown_pct": 0.3,
         "nan_pixels": 0, "inf_pixels": 0,
         "sample_variance": 0.0011},
        frame="hero.png")


def good_kinetic():
    """An Arabic lyric line where every word does what it says:
    يسقط falls, ويدور spins, ويكبر grows, ويتوقف freezes a full
    second before the last word."""
    return kinetic_word_plan([{
        "line": "يسقط المطر ويدور الفلك ويكبر الحلم ويتوقف الزمن",
        "words": [{"w": "يسقط", "start": 0.0, "end": 0.6},
                  {"w": "المطر", "start": 0.6, "end": 1.2},
                  {"w": "ويدور", "start": 1.2, "end": 1.8},
                  {"w": "الفلك", "start": 1.8, "end": 2.4},
                  {"w": "ويكبر", "start": 2.4, "end": 3.0},
                  {"w": "الحلم", "start": 3.0, "end": 3.6},
                  {"w": "ويتوقف", "start": 3.6, "end": 4.2},
                  {"w": "الزمن", "start": 5.2, "end": 5.8}]}])


def bad_kinetic():
    """Three errors: a 0.4 s freeze (not a full second), a spin in
    0.12 s (too fast to read), a repeat in 0.30 s (no room for two
    pulses)."""
    return kinetic_word_plan([{
        "line": "توقف يدور يتكرر",
        "words": [{"w": "توقف", "start": 0.0, "end": 0.5,
                   "hold_s": 0.4},
                  {"w": "يدور", "start": 0.9, "end": 1.02},
                  {"w": "يتكرر", "start": 1.02, "end": 1.32}]}])


def good_arabic_copy():
    """Two clean Arabic lyric lines: no tatweel in the source, one
    digit style, no tashkeel anywhere, on screen long enough to read."""
    return arabic_copy_plan([
        {"text": "يا حبيبي يا نور عيني", "duration_s": 3.0},
        {"text": "الدنيا بتحلو معاك", "duration_s": 2.5}])


def good_enhanced_lrc():
    """Word-timed LRC: every word carries its own timestamp, the
    durations differ (real transcription, not an even split), and a
    lone timestamp line closes the last word."""
    return enhanced_lrc_plan(
        "[ti:Test enhanced]\n"
        "[00:01.00]<00:01.00>يا <00:01.50>حبيبي <00:02.10>يا "
        "<00:02.60>نور\n"
        "[00:03.50]<00:03.50>الدنيا <00:03.90>بتحلو <00:04.60>معاك\n"
        "[00:05.20]\n")


def bad_enhanced_lrc():
    """Even-split fakery (every word exactly 0.5 s) and no closing
    line, so the last word stays open: 1 error, 1 warning."""
    return enhanced_lrc_plan(
        "[00:01.00]<00:01.00>يا <00:01.50>حبيبي <00:02.00>يا\n"
        "[00:02.50]<00:02.50>نور <00:03.00>عيني <00:03.50>يا\n")


def _paint_regions():
    """One illustration in six regions: the two characters in reds
    (one Lab cluster, ink-bounded), a blue book, sky and grass."""
    return [
        {"id": "face", "kind": "character", "color": (200, 60, 60),
         "center": [400, 300], "area": 90000, "ink_boundary": True},
        {"id": "scarf", "kind": "character", "color": (180, 50, 60),
         "center": [1200, 300], "area": 60000, "ink_boundary": True},
        {"id": "braid", "kind": "character", "color": (195, 55, 55),
         "center": [450, 320], "area": 50000, "ink_boundary": True},
        {"id": "book", "kind": "prop", "color": (40, 90, 200),
         "center": [900, 300], "area": 40000, "ink_boundary": False},
        {"id": "sky", "kind": "background", "color": (135, 206, 235),
         "center": [300, 700], "area": 200000, "ink_boundary": False},
        {"id": "grass", "kind": "background", "color": (90, 180, 90),
         "center": [1100, 700], "area": 180000, "ink_boundary": False},
    ]


def good_whiteboard_paint():
    """Characters first in one Lab group (face/braid/scarf), the
    hand's route refined from a zigzag to the short walk (saves
    ~746 px), background clusters left to right."""
    return whiteboard_paint_plan(_paint_regions(), duration_s=10.0)


def bad_whiteboard_paint():
    """The same plan with the grass painted first, the braid's ink
    side flipped inside the character group, and the background
    clusters right-to-left: 2 errors, 1 warning."""
    plan = json.loads(json.dumps(good_whiteboard_paint()))
    plan["groups"] = [plan["groups"][3], plan["groups"][0],
                      plan["groups"][1], plan["groups"][2]]
    plan["groups"][1]["regions"][1]["ink_boundary"] = False
    return plan


def bad_arabic_copy():
    """4 errors, 4 warnings: a tatweel typed in the source, a line
    that leaves after 0.5 s, a pre-shaped glyph, 2 px letter-spacing
    on Arabic; mixed digits, a Western comma, a repeated word, and
    one vocalised word among three."""
    return arabic_copy_plan([
        {"text": "يا حبيبـي يا نور عيني", "duration_s": 0.5},
        {"text": "سنة ٢٠٢٦, كانت 2026 جميلة جميلة"},
        {"text": "بِسم الله الرحمن"},
        {"text": "ﭐلسلام عليكم"},
    ], letter_spacing_px=2.0)


def good_arabic_shaping():
    """The fixed conformance set: 11 hand-verified probe words and
    4 hand-computed wraps -- every probe passes, the shaper ships."""
    return arabic_shaping_conformance_plan()


def good_arabic_kinetic():
    """A dua line, four whole words: rise, pop, fade, and a single
    highlight on محمد -- every word holds >= 0.35 s, 0 findings."""
    plan = arabic_kinetic_plan([{"text": "اللهم صل على محمد", "words": [
        {"word": "اللهم", "start_s": 0.0, "end_s": 1.0,
         "motion": "rise"},
        {"word": "صل", "start_s": 1.0, "end_s": 1.8, "motion": "pop"},
        {"word": "على", "start_s": 1.8, "end_s": 2.6, "motion": "fade"},
        {"word": "محمد", "start_s": 2.6, "end_s": 3.6,
         "motion": "highlight", "highlight": True}]}])
    return {"plan": plan}


def bad_arabic_kinetic():
    """One line, five errors: a letter-split, an Arabic slide from
    the left, a 0.2 s word, an orphan ؟, and two words whose logical
    order was swapped after planning."""
    plan = arabic_kinetic_plan([{"text": "يا رب اغفر ؟", "words": [
        {"word": "يا", "start_s": 0.0, "end_s": 0.9,
         "motion": "letter-split"},
        {"word": "رب", "start_s": 0.9, "end_s": 1.7,
         "motion": "slide", "direction": "left"},
        {"word": "اغفر", "start_s": 1.7, "end_s": 1.9, "motion": "pop"},
        {"word": "؟", "start_s": 1.9, "end_s": 2.6, "motion": "fade"}]}])
    words = plan["lines"][0]["words"]
    words[1]["logical_index"], words[2]["logical_index"] = 2, 1
    return {"plan": plan}


def good_rtl_caption():
    """A dua line burned as shaped visual text: the render matches
    the expected visual order word for word, 0 findings."""
    text = "اللهم صل على محمد"
    plan = rtl_caption_plan(
        [{"text": text,
          "rendered_text": rtl_caption_ffmpeg_text(text)}])
    return {"plan": plan}


def bad_rtl_caption():
    """Five lines, five errors: a raw logical dump (unshaped
    export), an orphan ؟, a 60-char line, a shuffled render (order
    mismatch), and a bidi control character."""
    mixed = "هل جربت تطبيق TikTok اليوم؟"
    plan = rtl_caption_plan([
        {"text": mixed, "rendered_text": mixed},
        {"text": "يا رب اغفر ؟"},
        {"text": "هذا سطر طويل جدا جدا جدا جدا جدا جدا جدا جدا جدا جدا"},
        {"text": mixed,
         "rendered_text": "هل جربت TikTok تطبيق اليوم؟"},
        {"text": "السلام عليكم\u200f"}])
    return {"plan": plan}


def good_tashkeel():
    """A fully vocalised dua line in canonical mark order (shadda
    first, then the vowel): 15 marks, 4 shadda+vowel ligatures
    (U+FC60 x3, U+FC62 x1), 0 findings, SHIPS. Written with explicit
    escapes because a typed literal easily lands the vowel before
    its shadda — which is exactly what the check catches."""
    text = ("الل\u0651\u064eه\u064fم\u0651\u064e "
            "ص\u064eل\u0651\u0650 "
            "ع\u064eل\u064eى "
            "م\u064fح\u064eم\u0651\u064eد\u064d")
    plan = tashkeel_plan([{"text": text}])
    return {"plan": plan}


def bad_tashkeel():
    """Six lines, six errors: a mark at a word start, two vowels on
    one base, a vowel before its shadda, an unlisted combining mark
    (U+0659 ZWARAKAY), two shaddas on one base, and a mark on a
    Latin letter."""
    plan = tashkeel_plan([
        {"text": "\u064bالسلام"},
        {"text": "م\u064f\u0650حمد"},
        {"text": "م\u064e\u0651"},
        {"text": "م\u0659"},
        {"text": "م\u0651\u0651"},
        {"text": "A\u064e"}])
    return {"plan": plan}


def good_checkin():
    """A dua reel approved the cheap way: 3 beats, every cited fact
    in the approved list, 2 thumbs-upped style frames, one key
    frame per beat naming its sound and transition, all three
    gates approved in order — 0 findings, SHIPS."""
    plan = checkin_plan(
        beats=[
            {"beat": 1, "title": "dawn over the two characters",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 2, "title": "the dua line appears word by word",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 3, "title": "closing frame with @elkosif",
             "facts": ["handle: @elkosif"]}],
        approved_facts=["dua: اللهم صل على محمد",
                        "handle: @elkosif"],
        look_frames=[{"frame": "dawn cut-paper", "approved": True},
                     {"frame": "dua line gold on ink", "approved": True}],
        keyframes=[
            {"beat": 1, "sound": "dawn ambience",
             "transition": "fade in"},
            {"beat": 2, "sound": "recitation",
             "transition": "word-by-word reveal"},
            {"beat": 3, "sound": "soft outro",
             "transition": "fade out"}],
        decisions={"story": "approved", "look": "approved",
                   "storyboard": "approved"})
    return {"plan": plan}


def bad_checkin():
    """Nine errors: the beat table skips 3, beat 2 has no title,
    beat 4 cites an unchecked fact; the look gate is approved with
    a single frame that has no thumbs-up; the storyboard gate is
    approved with beat 4 key-frameless, beat 2 soundless, beat 1
    transition-less, and a key frame for beat 9, which does not
    exist."""
    plan = checkin_plan(
        beats=[
            {"beat": 1, "title": "dawn over the two characters",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 2, "title": "",
             "facts": ["dua: اللهم صل على محمد"]},
            {"beat": 4, "title": "closing frame with @elkosif",
             "facts": ["the moon is made of cheese"]}],
        approved_facts=["dua: اللهم صل على محمد",
                        "handle: @elkosif"],
        look_frames=[{"frame": "dawn cut-paper", "approved": False}],
        keyframes=[
            {"beat": 1, "sound": "dawn ambience",
             "transition": ""},
            {"beat": 2, "sound": "", "transition": "cut"},
            {"beat": 9, "sound": "recitation",
             "transition": "fade out"}],
        decisions={"story": "approved", "look": "approved",
                   "storyboard": "approved"})
    return {"plan": plan}


def good_lyric_align():
    """A dua lyric that ships: line 0 is four aligned words with
    varied sung spans; line 1 mixes one aligned word with one
    placed word that is honestly reported and fills steadily —
    0 findings, SHIPS."""
    plan = lyric_align_plan([
        {"text": "اللهم صل على محمد", "words": [
            {"word": "اللهم", "start_s": 0.0, "end_s": 0.9,
             "source": "aligned"},
            {"word": "صل", "start_s": 0.9, "end_s": 1.6,
             "source": "aligned"},
            {"word": "على", "start_s": 1.6, "end_s": 2.2,
             "source": "aligned"},
            {"word": "محمد", "start_s": 2.2, "end_s": 3.3,
             "source": "aligned"}]},
        {"text": "يا رب", "words": [
            {"word": "يا", "start_s": 0.0, "end_s": 0.5,
             "source": "aligned"},
            {"word": "رب", "start_s": 0.5, "end_s": 1.4,
             "source": "placed"}]}])
    return {"plan": plan}


def bad_lyric_align():
    """Five errors + one warning: line 0 hides a placed word behind
    a per-word fill, places two words on one even-split duration,
    leaves a word sourceless, gives a word zero duration and
    overlaps the next one; line 1 is all placed (warning)."""
    plan = lyric_align_plan([
        {"text": "اللهم صل على محمد رسول الله", "words": [
            {"word": "اللهم", "start_s": 0.0, "end_s": 0.9,
             "source": "aligned"},
            {"word": "صل", "start_s": 0.9, "end_s": 1.7,
             "source": "placed", "fill": "word"},
            {"word": "على", "start_s": 1.7, "end_s": 2.5,
             "source": "placed"},
            {"word": "محمد", "start_s": 2.5, "end_s": 3.4},
            {"word": "رسول", "start_s": 3.4, "end_s": 3.4,
             "source": "aligned"},
            {"word": "الله", "start_s": 3.2, "end_s": 4.0,
             "source": "aligned"}]},
        {"text": "يا رب", "words": [
            {"word": "يا", "start_s": 0.0, "end_s": 0.5,
             "source": "placed"},
            {"word": "رب", "start_s": 0.5, "end_s": 1.4,
             "source": "placed"}]}])
    return {"plan": plan}


def good_motion_principles():
    """A two-beat leap that ships: the leap anticipates and arcs,
    the landing squashes volume-preserving with follow-through,
    the scarf is a secondary action that never competes — 0
    findings, SHIPS."""
    plan = motion_principles_plan([
        {"name": "leap", "beat": 1, "focus": True, "kind": "move",
         "dx": 120, "dy": -80, "duration_s": 0.6, "mass": 1.0,
         "ease": "ease-out", "path": "arc", "anticipation_s": 0.15,
         "method": "pose-to-pose", "exaggeration": 1.3},
        {"name": "land", "beat": 2, "focus": True, "kind": "impact",
         "duration_s": 0.3, "mass": 1.0, "ease": "ease-in-out",
         "path": "arc", "anticipation_s": 0.1,
         "method": "pose-to-pose", "squash": (1.25, 0.8),
         "trailing": True, "follow_lag_s": 0.12},
        {"name": "scarf", "beat": 2, "secondary": True, "kind": "move",
         "dx": 30, "duration_s": 0.4, "mass": 0.3, "ease": "ease-out",
         "path": "arc", "anticipation_s": 0.05,
         "method": "straight-ahead", "trailing": True,
         "follow_lag_s": 0.2}],
        appeal_note="the braid flies, the landing is soft")
    return {"plan": plan}


def bad_motion_principles():
    """Thirteen errors + one warning: a big jump with no
    anticipation, no method, linear ease on a straight path and a
    0.05 s duration; a landing that doubles the volume; a heavy move
    faster than a light one over the same distance; two focuses in
    beat 1; and no appeal note."""
    plan = motion_principles_plan([
        {"name": "jump", "beat": 1, "focus": True, "kind": "move",
         "dx": 150, "duration_s": 0.05, "mass": 1.0, "ease": "linear",
         "path": "straight"},
        {"name": "land", "beat": 1, "focus": True, "kind": "impact",
         "duration_s": 0.5, "mass": 2.0, "ease": "ease-in-out",
         "path": "arc", "squash": (1.5, 1.5)},
        {"name": "heavy", "beat": 2, "focus": True, "kind": "move",
         "dx": 150, "duration_s": 0.2, "mass": 3.0,
         "ease": "ease-in-out", "path": "arc"},
        {"name": "light", "beat": 2, "kind": "move", "dx": 150,
         "duration_s": 0.6, "mass": 0.5, "ease": "ease-in-out",
         "path": "arc", "method": "pose-to-pose"}])
    return {"plan": plan}


def good_six_beat():
    """A six-second dua short that ships: light comes in, the
    calligraphy gets ready, the dua line is written, the light
    grows while the writing runs, the scene dims and leaves, and a
    gentle glow remains to the end — 0 findings, SHIPS."""
    plan = six_beat_plan([
        {"id": "come-in", "start_s": 0.0, "end_s": 0.8,
         "action": "a soft light slides in from the right"},
        {"id": "get-ready", "start_s": 0.8, "end_s": 1.4,
         "action": "the calligraphy settles in the centre"},
        {"id": "main-action", "start_s": 1.4, "end_s": 3.2,
         "action": "the dua line is written word by word"},
        {"id": "result-grows", "start_s": 1.5, "end_s": 3.3,
         "action": "the light around the words grows"},
        {"id": "finish-leave", "start_s": 3.2, "end_s": 4.2,
         "action": "the scene dims and slides away"},
        {"id": "aftermath", "start_s": 3.5, "end_s": 6.0,
         "action": "a gentle glow remains on the dark screen"}],
        6.0)
    return {"plan": plan}


def bad_six_beat():
    """Seven errors + one warning: come-in starts late, get-ready
    names no action, the main action is shorter than its lead-in,
    the result never overlaps the action, finish-leave starts after
    a dead gap, the aftermath is missing, and an unknown seventh
    beat flashes past in 0.1 s."""
    plan = six_beat_plan([
        {"id": "come-in", "start_s": 0.2, "end_s": 0.8,
         "action": "a soft light slides in"},
        {"id": "get-ready", "start_s": 0.8, "end_s": 1.4,
         "action": ""},
        {"id": "main-action", "start_s": 1.4, "end_s": 1.9,
         "action": "the dua line is written"},
        {"id": "result-grows", "start_s": 2.5, "end_s": 3.0,
         "action": "the light grows"},
        {"id": "finish-leave", "start_s": 2.0, "end_s": 3.0,
         "action": "the scene slides away"},
        {"id": "twist", "start_s": 3.0, "end_s": 3.1,
         "action": "a twist"}],
        5.0)
    return {"plan": plan}


def good_style_crosswalk():
    """A dua short in chalkboard with a watercolour accent: both
    styles are covered by the Pen and the primary is declared —
    0 findings, SHIPS."""
    plan = style_crosswalk_plan(
        ["chalkboard", "watercolour"], primary="chalkboard")
    return {"plan": plan}


def bad_style_crosswalk():
    """Four errors: an unknown style, a duplicated new style with
    no recipe note, and no primary declared."""
    plan = style_crosswalk_plan(
        ["chalkboard", "hologram-hud", "hologram-hud", "no-such-style"],
        primary=None)
    return {"plan": plan}


def warn_style_crosswalk():
    """One warning, still ships: the primary is a new style with a
    written recipe, so the look is a promise, not a renderer."""
    plan = style_crosswalk_plan(
        ["hologram-hud"], primary="hologram-hud",
        recipes={"hologram-hud": "thin cyan lines on a dark plate, "
                                 "glow via film_lighting"})
    return {"plan": plan}


def good_camera_moves():
    """A two-shot dua line: a slow push-in with a breathing handheld
    over the first shot, then a rack-focus handing the eye from the
    foreground to the subject — all rendered moves, 0 findings, SHIPS.
    """
    plan = camera_moves_plan([
        {"id": "s1", "duration_s": 4.0, "moves": [
            {"kind": "camera-push", "start_s": 0.0, "end_s": 4.0,
             "params": {"zoom": 0.12}},
            {"kind": "handheld", "start_s": 0.0, "end_s": 4.0,
             "params": {"amplitude_px": 3.0}}]},
        {"id": "s2", "duration_s": 3.0, "moves": [
            {"kind": "rack-focus", "start_s": 0.0, "end_s": 3.0,
             "params": {"from_layer": "foreground",
                        "to_layer": "subject", "max_blur": 14.0}}]},
    ])
    return {"plan": plan}


def bad_camera_moves():
    """Seven errors: an unknown move, two overlapping scale moves, a
    dutch-tilt past its angle range, a freeze-frame overlapping a
    moving move, an unknown transition lasting 3 s, and a transition
    out of the last shot — plus two warnings (recipe-only move, a
    shot with no move at all). BLOCKED."""
    plan = camera_moves_plan([
        {"id": "a", "duration_s": 4.0, "moves": [
            {"kind": "no-such-move", "start_s": 0.0, "end_s": 1.0},
            {"kind": "camera-push", "start_s": 0.5, "end_s": 1.5,
             "params": {"zoom": 0.2}},
            {"kind": "snap-zoom", "start_s": 1.0, "end_s": 2.0,
             "params": {"factor": 1.5}},
            {"kind": "dutch-tilt", "start_s": 2.0, "end_s": 3.0,
             "params": {"angle_deg": 45.0}},
            {"kind": "freeze-frame", "start_s": 2.5, "end_s": 3.5}],
         "transition_out": {"kind": "no-such-transition",
                            "duration_s": 3.0}},
        {"id": "b", "duration_s": 2.0, "moves": [],
         "transition_out": {"kind": "whip", "duration_s": 0.5}},
    ])
    return {"plan": plan}


def warn_camera_moves():
    """Two warnings, still ships: a dolly-zoom (partial render — the
    counter-parallax is not wired) and a whip transition (recipe
    only)."""
    plan = camera_moves_plan([
        {"id": "s1", "duration_s": 3.0, "moves": [
            {"kind": "dolly-zoom", "start_s": 0.0, "end_s": 3.0,
             "params": {"zoom": 1.5, "counter": 0.5}}],
         "transition_out": {"kind": "whip", "duration_s": 0.5}},
        {"id": "s2", "duration_s": 2.0, "moves": [
            {"kind": "camera-push", "start_s": 0.0, "end_s": 2.0}]},
    ])
    return {"plan": plan}


def good_project_truth():
    """A two-shot dua manifest: a video shot plus an agent-edited
    generated title (template + layers, snapshotted at its edit
    version), one text clip with per-word times inside its shot,
    snapshots that increase to the project version with the current
    hash, export at -14 LUFS. 0 findings, SHIPS."""
    plan = project_truth_plan({
        "name": "dua-rajab", "version": 2,
        "current_sha256": "b" * 64,
        "shots": [
            {"id": "s1", "start_s": 0.0, "duration_s": 4.0,
             "source": "dua.mp4", "kind": "video",
             "edited_by": "human"},
            {"id": "s2", "start_s": 4.0, "duration_s": 3.0,
             "source": "title", "kind": "generated",
             "edited_by": "agent", "edited_version": 2,
             "template": "title",
             "layers": ["background", "graphics", "text"]}],
        "text_clips": [{"id": "t1", "shot_id": "s1", "words": [
            {"text": "اللهم", "start_s": 0.0, "end_s": 1.0},
            {"text": "صل", "start_s": 1.0, "end_s": 2.0}]}],
        "snapshots": [
            {"version": 1, "timestamp": "2026-12-09T10:00:00Z",
             "sha256": "a" * 64},
            {"version": 2, "timestamp": "2026-12-09T10:05:00Z",
             "sha256": "b" * 64}],
        "export": {"format": "mp4", "loudness_lufs": -14.0}})
    return {"plan": plan}


def bad_project_truth():
    """Eighteen errors: no name, version 0, a duplicate shot id, an
    agent edit with no snapshot at its version, a generated shot with
    no template and no layers, a shot with no source and an unknown
    kind, an overlap and a gap, a text clip on an unknown shot with a
    zero-length word, a non-hex snapshot hash, snapshots that do not
    increase, a stale snapshot, a hash mismatch, and an export with no
    format and no loudness. BLOCKED."""
    plan = project_truth_plan({
        "name": "", "version": 0, "current_sha256": "a" * 64,
        "shots": [
            {"id": "a", "start_s": 0.0, "duration_s": 4.0,
             "source": "dua.mp4", "kind": "video",
             "edited_by": "agent", "edited_version": 5},
            {"id": "a", "start_s": 3.0, "duration_s": 2.0,
             "source": "gen", "kind": "generated",
             "edited_by": "human"},
            {"id": "c", "start_s": 6.0, "duration_s": 2.0,
             "source": "", "kind": "hologram",
             "edited_by": "human"}],
        "text_clips": [{"id": "t1", "shot_id": "zzz", "words": [
            {"text": "x", "start_s": 0.0, "end_s": 0.0}]}],
        "snapshots": [
            {"version": 1, "timestamp": "2026-12-09T10:00:00Z",
             "sha256": "not-a-hash"},
            {"version": 1, "timestamp": "2026-12-09T10:05:00Z",
             "sha256": "c" * 64}],
        "export": {"format": ""}})
    return {"plan": plan}


def warn_project_truth():
    """Two warnings, still ships: a text clip that honestly declares
    it has no per-word times, and an export loudness of -13 LUFS
    (outside the -16..-14 LUFS band; the mix itself is checked by the
    explainer rubric at export)."""
    plan = project_truth_plan({
        "name": "dua-rajab", "version": 1,
        "current_sha256": "a" * 64,
        "shots": [{"id": "s1", "start_s": 0.0, "duration_s": 4.0,
                   "source": "dua.mp4", "kind": "video",
                   "edited_by": "human"}],
        "text_clips": [{"id": "t1", "shot_id": "s1", "words": [],
                        "no_word_times": True}],
        "snapshots": [{"version": 1,
                       "timestamp": "2026-12-09T10:00:00Z",
                       "sha256": "a" * 64}],
        "export": {"format": "mp4", "loudness_lufs": -13.0}})
    return {"plan": plan}


def good_lyric_story():
    """A two-chunk dua lyric story in the vscode-dark preset: every
    word has its own start/end inside its chunk, one highlight and
    one squiggle name real words, one glitch event sits inside its
    chunk, one zoom-out window sits inside the film, the style
    override uses a known key, and the final render passes the look
    gate — 6 stills, an 8 s preview, approved. 0 findings, SHIPS."""
    plan = lyric_story_plan({
        "title": "dua-rajab", "duration_s": 6.0,
        "preset": "vscode-dark",
        "chunks": [
            {"id": "c1", "start_s": 0.0, "end_s": 3.0, "words": [
                {"id": "w1", "text": "اللهم", "start_s": 0.0,
                 "end_s": 1.0},
                {"id": "w2", "text": "صل", "start_s": 1.0,
                 "end_s": 2.0}],
             "highlights": ["w2"], "squiggles": ["w1"],
             "events": [{"kind": "glitch", "at_s": 1.5}],
             "zoom_outs": [{"start_s": 2.0, "end_s": 2.8}]},
            {"id": "c2", "start_s": 3.0, "end_s": 6.0, "words": [
                {"id": "w3", "text": "على", "start_s": 3.0,
                 "end_s": 4.0},
                {"id": "w4", "text": "محمد", "start_s": 4.0,
                 "end_s": 5.0}]}],
        "style": {"text_color": "#ffffff"},
        "look": {"stills": [0.5, 1.5, 2.5, 3.5, 4.5, 5.5],
                 "preview_s": 8.0, "approved": True},
        "final_render": True})
    return {"plan": plan}


def bad_lyric_story():
    """Seventeen errors: no title, an unknown preset, overlapping
    words, a zero-length word, a word with no id, a highlight and a
    squiggle naming words that do not exist, an unknown event kind
    and an event outside its chunk, a zoom window outside the film
    and a second one overlapping it, even typing spread, a chunk
    with no words overlapping the previous chunk, a chunk ending
    past the film, an unknown style key, and a final render with
    no look sheet at all. BLOCKED."""
    plan = lyric_story_plan({
        "title": "", "duration_s": 6.0, "preset": "neon",
        "chunks": [
            {"id": "c1", "start_s": 0.0, "end_s": 3.0, "words": [
                {"id": "w1", "text": "اللهم", "start_s": 0.0,
                 "end_s": 1.0},
                {"id": "w2", "text": "صل", "start_s": 0.8,
                 "end_s": 2.0},
                {"id": "w3", "text": "على", "start_s": 2.0,
                 "end_s": 2.0},
                {"text": "محمد", "start_s": 2.2, "end_s": 2.8}],
             "highlights": ["wX"], "squiggles": ["wY"],
             "events": [{"kind": "explode", "at_s": 1.0},
                        {"kind": "glitch", "at_s": 9.0}],
             "zoom_outs": [{"start_s": 5.0, "end_s": 7.0},
                           {"start_s": 5.5, "end_s": 5.9}],
             "typing": "even"},
            {"id": "c2", "start_s": 2.5, "end_s": 4.0, "words": []},
            {"id": "c3", "start_s": 5.0, "end_s": 7.0, "words": [
                {"id": "w9", "text": "آمين", "start_s": 5.0,
                 "end_s": 5.5}]}],
        "style": {"font_family_x": "x"},
        "final_render": True})
    return {"plan": plan}


def warn_lyric_story():
    """Three warnings, still ships: no preset declared (defaults to
    vscode-dark), one word lasts 0.05 s (too fast to type and read),
    and the look sheet is not rendered yet — the final render has
    not been requested, so the look gate is still ahead."""
    plan = lyric_story_plan({
        "title": "dua-rajab", "duration_s": 6.0,
        "chunks": [
            {"id": "c1", "start_s": 0.0, "end_s": 3.0, "words": [
                {"id": "w1", "text": "اللهم", "start_s": 0.0,
                 "end_s": 1.0},
                {"id": "w2", "text": "صل", "start_s": 1.0,
                 "end_s": 1.05}]}],
        "final_render": False})
    return {"plan": plan}


def good_film_publish_gate():
    """A publish-ready dua reel: 1080x1920 @ 30 fps mp4, 8.0 s, one
    voiceover track at -14 LUFS, the reference audio licensed with
    its source named, captions for the spoken words, and a human
    visual review approved by the director. 0 findings,
    publish_ready=True, SHIPS."""
    plan = film_publish_gate_plan({
        "title": "dua-rajab", "duration_s": 8.0,
        "width": 1080, "height": 1920, "fps": 30,
        "container": "mp4",
        "audio_tracks": [{"kind": "voiceover",
                          "loudness_lufs": -14.0}],
        "assets": [{"name": "dua.mp3", "kind": "reference-audio",
                    "licence": "reference-audio",
                    "source": "tiktok @oaun.11"}],
        "has_words": True,
        "captions": [{"start_s": 0.0, "end_s": 8.0}],
        "visual_review": {"approved": True,
                          "reviewer": "director"},
        "other_gate_findings": [], "waivers": [],
        "publish": True})
    return {"plan": plan}


def bad_film_publish_gate():
    """Twelve errors + one warning: no title, zero duration, a
    1000x1000 master (neither 9:16 nor 16:9), 29 fps, a mov
    container, no audio tracks, an unlicensed asset, a second asset
    with no licence at all, a reference-audio asset with no source,
    spoken words with no captions, a publish requested with no
    human visual review, and an unresolved finding from another
    gate — plus a waiver for a code no gate raised. BLOCKED."""
    plan = film_publish_gate_plan({
        "title": "", "duration_s": 0,
        "width": 1000, "height": 1000, "fps": 29,
        "container": "mov",
        "audio_tracks": [],
        "assets": [{"name": "song.mp3", "licence": "unlicensed"},
                   {"name": "ref.mp4", "kind": "reference-audio"}],
        "has_words": True, "captions": [],
        "visual_review": None,
        "other_gate_findings": [
            {"code": "lyric-story-word-overlap",
             "severity": "error"}],
        "waivers": [{"code": "other-code", "reason": "x"}],
        "publish": True})
    return {"plan": plan}


def warn_film_publish_gate():
    """Two warnings, still ships: the voiceover sits at -13 LUFS
    (outside -16..-14) and the approved visual review names no
    reviewer — while the one blocked finding from another gate is
    waived with a reason. publish_ready=True."""
    plan = film_publish_gate_plan({
        "title": "dua-rajab", "duration_s": 8.0,
        "width": 1080, "height": 1920, "fps": 30,
        "container": "mp4",
        "audio_tracks": [{"kind": "voiceover",
                          "loudness_lufs": -13.0}],
        "assets": [{"name": "dua.mp3", "kind": "reference-audio",
                    "licence": "reference-audio",
                    "source": "tiktok @oaun.11"}],
        "has_words": True,
        "captions": [{"start_s": 0.0, "end_s": 8.0}],
        "visual_review": {"approved": True},
        "other_gate_findings": [{"code": "x", "severity": "error"}],
        "waivers": [{"code": "x",
                     "reason": "approved by director"}],
        "publish": False})
    return {"plan": plan}


def good_motif_review():
    """A ship-ready dua reel: a deterministic lower third 0-3 s
    and a countdown 5-8 s, a checkpointed diff with two listed
    changes approved by the director, one resolved tack, and a
    human review approved by the director. 0 findings,
    ship_ready=True, SHIPS."""
    plan = motif_review_plan({
        "duration_s": 8.0,
        "motifs": [{"name": "title", "kind": "lower_third",
                    "start_s": 0.0, "end_s": 3.0,
                    "deterministic": True},
                   {"name": "count", "kind": "countdown",
                    "start_s": 5.0, "end_s": 8.0,
                    "deterministic": True}],
        "diff": {"checkpoint": True,
                 "changes": [{"kind": "modified", "start_s": 0.0,
                              "end_s": 3.0,
                              "detail": "retimed lower third"},
                             {"kind": "added", "start_s": 5.0,
                              "end_s": 8.0,
                              "detail": "added countdown"}],
                 "decision": "approved",
                 "reviewer": "director"},
        "tacks": [{"text": "font size?", "start_s": 2.0,
                   "end_s": 4.0, "status": "resolved"}],
        "review": {"approved": True, "reviewer": "director"},
        "ship": True})
    return {"plan": plan}


def bad_motif_review():
    """Seventeen errors + one warning: an unknown motif kind, a
    duplicated motif name with a zero-length span, a countdown
    that runs past the film and is not deterministic, a custom
    motif with no recipe, a diff with no checkpoint, a change of
    unknown kind, a zero-length change, a change past the film, a
    change with no detail, an undecided diff, an open tack, an
    outdated tack, an answered tack with a reversed span, a tack
    of unknown status, and a ship requested with no human review.
    BLOCKED."""
    plan = motif_review_plan({
        "duration_s": 8.0,
        "motifs": [{"name": "title", "kind": "sparkle",
                    "start_s": 0.0, "end_s": 2.0,
                    "deterministic": True},
                   {"name": "title", "kind": "lower_third",
                    "start_s": 1.0, "end_s": 1.0,
                    "deterministic": True},
                   {"name": "count", "kind": "countdown",
                    "start_s": 9.0, "end_s": 12.0,
                    "deterministic": False},
                   {"name": "fx", "kind": "custom",
                    "start_s": 0.0, "end_s": 1.0,
                    "deterministic": True}],
        "diff": {"checkpoint": False,
                 "changes": [{"kind": "moved", "start_s": 0.0,
                              "end_s": 1.0, "detail": "slide left"},
                             {"kind": "added", "start_s": 2.0,
                              "end_s": 2.0, "detail": "new title"},
                             {"kind": "removed", "start_s": 7.0,
                              "end_s": 9.0, "detail": "old stamp"},
                             {"kind": "modified", "start_s": 0.0,
                              "end_s": 1.0}],
                 "decision": None},
        "tacks": [{"text": "which font?", "start_s": 0.0,
                   "end_s": 1.0, "status": "open"},
                  {"text": "ok?", "start_s": 1.0, "end_s": 2.0,
                   "status": "resolved", "outdated": True},
                  {"text": "timing?", "start_s": 3.0, "end_s": 2.0,
                   "status": "answered"},
                  {"text": "hmm", "start_s": 0.0, "end_s": 1.0,
                   "status": "waiting"}],
        "review": None,
        "ship": True})
    return {"plan": plan}


def warn_motif_review():
    """Two warnings, still ships: the diff was approved but names
    no reviewer, and one tack is answered but not resolved — while
    the custom motif carries its written recipe.
    ship_ready=True."""
    plan = motif_review_plan({
        "duration_s": 8.0,
        "motifs": [{"name": "title", "kind": "lower_third",
                    "start_s": 0.0, "end_s": 3.0,
                    "deterministic": True},
                   {"name": "burst", "kind": "custom",
                    "start_s": 4.0, "end_s": 5.0,
                    "deterministic": True,
                    "recipe": "code: 12-frame gold star burst"}],
        "diff": {"checkpoint": True,
                 "changes": [{"kind": "modified", "start_s": 0.0,
                              "end_s": 3.0,
                              "detail": "retimed lower third"}],
                 "decision": "approved",
                 "reviewer": ""},
        "tacks": [{"text": "font size?", "start_s": 2.0,
                   "end_s": 4.0, "status": "answered"}],
        "review": {"approved": True, "reviewer": "director"},
        "ship": True})
    return {"plan": plan}

def good_ship_gate():
    """A ship-ready dua reel v3: the measured file matches the
    declaration (8.0 s, 1080x1920 @ 30 fps, audio, -14.5 LUFS),
    all three narration cues are covered, frames from the actual
    MP4 were approved by the director, v3 follows v2 and the
    render (5) is the latest change (5). 0 findings,
    ship_ready=True, SHIPS."""
    plan = ship_gate_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "declared": {"duration_s": 8.0, "width": 1080,
                              "height": 1920, "fps": 30},
                 "measured": {"duration_s": 8.0, "width": 1080,
                              "height": 1920, "fps": 30,
                              "has_audio": True,
                              "loudness_lufs": -14.5,
                              "narration_coverage": 1.0}},
        "narration": {"cues": [{"text": "اللهم", "start_s": 0.0,
                                "end_s": 2.0, "covered": True},
                               {"text": "اغفر", "start_s": 2.0,
                                "end_s": 4.0, "covered": True},
                               {"text": "لنا", "start_s": 4.0,
                                "end_s": 6.0, "covered": True}]},
        "frames": {"returned": True,
                   "review": {"status": "approved",
                              "reviewer": "director"}},
        "version": {"number": 3, "previous": 2,
                    "render_version": 5,
                    "latest_change_version": 5,
                    "overwrites_previous": False},
        "accepted": [],
        "ship": True})
    return {"plan": plan}


def bad_ship_gate():
    """Twelve errors: the declared duration and width do not
    match the measured file, the measured file has no audio, one
    narration cue is uncovered and coverage is 0.50, no frames
    were returned from the actual MP4, no human looked at them,
    the render (3) predates the latest change (5), the version
    does not increase, the delivery overwrites the previous one,
    and the two acceptances are invalid — one with no reason, one
    with a code that matches no finding. BLOCKED."""
    plan = ship_gate_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "declared": {"duration_s": 8.0, "width": 1080,
                              "height": 1920, "fps": 30},
                 "measured": {"duration_s": 7.5, "width": 720,
                              "height": 1920, "fps": 30,
                              "has_audio": False,
                              "narration_coverage": 0.5}},
        "narration": {"cues": [{"text": "اللهم", "start_s": 0.0,
                                "end_s": 2.0, "covered": False},
                               {"text": "اغفر", "start_s": 2.0,
                                "end_s": 4.0, "covered": True}]},
        "frames": {"returned": False, "review": None},
        "version": {"number": 2, "previous": 2,
                    "render_version": 3,
                    "latest_change_version": 5,
                    "overwrites_previous": True},
        "accepted": [{"code": "ship-stale-render", "reason": ""},
                     {"code": "ship-nonexistent",
                      "reason": "ok"}],
        "ship": True})
    return {"plan": plan}


def warn_ship_gate():
    """One warning, still ships: the measured loudness is -16.2
    LUFS (outside -16..-14) but it was accepted with its exact
    code and a reason, and the visual review was approved without
    naming a reviewer. ship_ready=True."""
    plan = ship_gate_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "declared": {"duration_s": 8.0, "width": 1080,
                              "height": 1920, "fps": 30},
                 "measured": {"duration_s": 8.0, "width": 1080,
                              "height": 1920, "fps": 30,
                              "has_audio": True,
                              "loudness_lufs": -16.2,
                              "narration_coverage": 1.0}},
        "narration": {"cues": [{"text": "اللهم", "start_s": 0.0,
                                "end_s": 2.0, "covered": True},
                               {"text": "اغفر", "start_s": 2.0,
                                "end_s": 4.0, "covered": True},
                               {"text": "لنا", "start_s": 4.0,
                                "end_s": 6.0, "covered": True}]},
        "frames": {"returned": True,
                   "review": {"status": "approved",
                              "reviewer": ""}},
        "version": {"number": 3, "previous": 2,
                    "render_version": 5,
                    "latest_change_version": 5,
                    "overwrites_previous": False},
        "accepted": [{"code": "ship-loudness-out-of-range",
                      "reason": "quiet master, director "
                      "approved"}],
        "ship": True})
    return {"plan": plan}

def good_export_check():
    """A checked dua reel v3 export: audio and video both 8.0 s,
    no black frames inside, -14.5 LUFS with -2.0 dBTP peak, the
    chime SFX really in the mix, the film (mtime 2000) newer than
    its input (1500), the recorded SHA-256 matching the file, both
    beats with first and last frames in the sheet, the sheet read
    and approved by the director, taste clean. 0 findings,
    export_ready=True, SHIPS."""
    plan = export_check_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "measured": {
                     "duration_s": 8.0,
                     "audio_duration_s": 8.0,
                     "video_duration_s": 8.0,
                     "black_frames_interior": 0,
                     "black_frames_total": 0,
                     "loudness_lufs": -14.5,
                     "true_peak_dbtp": -2.0,
                     "sfx_declared": ["chime"],
                     "sfx_present": ["chime"],
                     "sha256": "a" * 64,
                     "recorded_sha256": "a" * 64,
                     "mtime": 2000,
                     "inputs": [{"path": "scene.py",
                                 "mtime": 1500}]}},
        "beats": [{"id": "b1", "start_s": 0.0, "end_s": 4.0,
                   "first_frame": True, "last_frame": True},
                  {"id": "b2", "start_s": 4.0, "end_s": 8.0,
                   "first_frame": True, "last_frame": True}],
        "sheet": {"read": True, "unconfirmed": [],
                  "review": {"status": "approved",
                             "reviewer": "director"}},
        "taste": {"opening_hold_s": 3.0, "generated_share": 0.2,
                  "previous_similarity": 0.4},
        "accepted": [],
        "upload": True})
    return {"plan": plan}


def bad_export_check():
    """Thirteen errors + three warnings: audio 8.0 s vs video
    7.4 s, 3 black frames inside, -13.0 LUFS with -0.2 dBTP peak,
    the whoosh SFX missing from the mix, the film (mtime 1000)
    older than its input (1500), the recorded SHA-256 not matching
    the file, beat b2 missing its last frame and b3 its first, the
    sheet unread and unapproved while uploading, and two invalid
    acceptances — one with no reason, one with a code that matches
    no finding. The three taste warnings (6.5 s opening hold, 0.7
    generated share, 0.9 similarity) never block. BLOCKED."""
    plan = export_check_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "measured": {
                     "duration_s": 8.0,
                     "audio_duration_s": 8.0,
                     "video_duration_s": 7.4,
                     "black_frames_interior": 3,
                     "black_frames_total": 3,
                     "loudness_lufs": -13.0,
                     "true_peak_dbtp": -0.2,
                     "sfx_declared": ["chime", "whoosh"],
                     "sfx_present": ["chime"],
                     "sha256": "a" * 64,
                     "recorded_sha256": "b" * 64,
                     "mtime": 1000,
                     "inputs": [{"path": "scene.py",
                                 "mtime": 1500}]}},
        "beats": [{"id": "b1", "start_s": 0.0, "end_s": 3.0,
                   "first_frame": True, "last_frame": True},
                  {"id": "b2", "start_s": 3.0, "end_s": 6.0,
                   "first_frame": True, "last_frame": False},
                  {"id": "b3", "start_s": 6.0, "end_s": 8.0,
                   "first_frame": False, "last_frame": True}],
        "sheet": {"read": False, "unconfirmed": [],
                  "review": None},
        "taste": {"opening_hold_s": 6.5, "generated_share": 0.7,
                  "previous_similarity": 0.9},
        "accepted": [{"code": "export-black-frames",
                      "reason": ""},
                     {"code": "export-nonexistent",
                      "reason": "ok"}],
        "upload": True})
    return {"plan": plan}


def warn_export_check():
    """Two warnings, still ships: the measured loudness is -16.2
    LUFS (outside -16..-14) but it was accepted with its exact
    code and a reason, the beat sheet was approved without naming
    a reviewer, and the opening holds one picture for 6.0 s — a
    taste warning that never blocks. export_ready=True."""
    plan = export_check_plan({
        "file": {"path": "dua-reel-v3.mp4", "container": "mp4",
                 "measured": {
                     "duration_s": 8.0,
                     "audio_duration_s": 8.0,
                     "video_duration_s": 8.0,
                     "black_frames_interior": 0,
                     "black_frames_total": 0,
                     "loudness_lufs": -16.2,
                     "true_peak_dbtp": -2.0,
                     "sfx_declared": ["chime"],
                     "sfx_present": ["chime"],
                     "sha256": "a" * 64,
                     "recorded_sha256": "a" * 64,
                     "mtime": 2000,
                     "inputs": [{"path": "scene.py",
                                 "mtime": 1500}]}},
        "beats": [{"id": "b1", "start_s": 0.0, "end_s": 4.0,
                   "first_frame": True, "last_frame": True},
                  {"id": "b2", "start_s": 4.0, "end_s": 8.0,
                   "first_frame": True, "last_frame": True}],
        "sheet": {"read": True, "unconfirmed": [],
                  "review": {"status": "approved",
                             "reviewer": ""}},
        "taste": {"opening_hold_s": 6.0, "generated_share": 0.2,
                  "previous_similarity": 0.4},
        "accepted": [{"code": "export-loudness-out-of-range",
                      "reason": "quiet master, director "
                      "approved"}],
        "upload": True})
    return {"plan": plan}


def good_two_view_agreement():
    """A wolf gallop read from both cameras: front and side agree
    within 2 deg on every bone, whole-clip RMS 1.55 deg, the
    review film approved by the director. 0 findings,
    motion_ready=True, SHIPS."""
    plan = two_view_agreement_plan({
        "motion": {"name": "wolf-gallop", "duration_s": 5.0,
                   "fps": 30,
                   "views": {
                       "front": {"frames": 5,
                                 "bones": {
                                     "hip": [0, 10, 20, 30, 40],
                                     "knee": [0, 5, 10, 15, 20],
                                     "ankle": [0, 2, 4, 6, 8]}},
                       "side": {"frames": 5,
                                "bones": {
                                    "hip": [2, 11, 22, 31, 42],
                                    "knee": [1, 7, 11, 17, 21],
                                    "ankle": [2, 3, 5, 8, 9]}}}},
        "review": {"film": "two-view-review.mp4",
                   "status": "approved", "reviewer": "director"},
        "previous": {},
        "accepted": []})
    return {"plan": plan}


def bad_two_view_agreement():
    """Nine errors + one warning: front has 5 frames but side has
    4, the side reads an extra tail bone, the hip disagrees by
    12 deg and the knee by 21 deg, the whole-clip RMS is 14.26
    deg, no review film exists, the motion failed the check and
    was not regenerated, and two invalid acceptances — one with
    no reason, one with a code that matches no finding. The ankle
    disagrees by 6 deg — a warning, never a block. BLOCKED."""
    plan = two_view_agreement_plan({
        "motion": {"name": "wolf-gallop", "duration_s": 5.0,
                   "fps": 30,
                   "views": {
                       "front": {"frames": 5,
                                 "bones": {
                                     "hip": [0, 10, 20, 30, 40],
                                     "knee": [0, 5, 10, 15, 20],
                                     "ankle": [0, 2, 4, 6, 8]}},
                       "side": {"frames": 4,
                                "bones": {
                                    "hip": [12, 21, 32, 42],
                                    "knee": [21, 26, 31, 36],
                                    "ankle": [6, 7, 10, 11],
                                    "tail": [0, 0, 0, 0]}}}},
        "review": None,
        "previous": {"decision": "fail", "regenerated": False},
        "accepted": [{"code": "two-view-bone-disagreement",
                      "reason": ""},
                     {"code": "two-view-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_two_view_agreement():
    """Two warnings, still ships: the hip disagrees by 6 deg on
    one frame (warn above 5 deg, error above 10) while the
    whole-clip RMS stays at 2.03 deg, and the review film is
    approved without naming a reviewer. motion_ready=True."""
    plan = two_view_agreement_plan({
        "motion": {"name": "wolf-gallop", "duration_s": 5.0,
                   "fps": 30,
                   "views": {
                       "front": {"frames": 5,
                                 "bones": {
                                     "hip": [0, 10, 20, 30, 40],
                                     "knee": [0, 5, 10, 15, 20],
                                     "ankle": [0, 2, 4, 6, 8]}},
                       "side": {"frames": 5,
                                "bones": {
                                    "hip": [6, 11, 21, 31, 41],
                                    "knee": [1, 7, 11, 17, 21],
                                    "ankle": [2, 3, 5, 8, 9]}}}},
        "review": {"film": "two-view-review.mp4",
                   "status": "approved", "reviewer": ""},
        "previous": {},
        "accepted": []})
    return {"plan": plan}


def good_style_kit_review():
    """A dua reel rendered in the riso kit: all four measured
    colours sit in the kit palette (three inks + paper), both text
    roles use the kit fonts, the measured motion follows the kit
    rules (ease-in-out, max speed 0.8 under the 1.0 cap, line
    weight 3), the critique is approved by the director, and the
    learning loop records the gold change since riso-v2. 0
    findings, style_kit_ready=True, SHIPS."""
    plan = style_kit_review_plan({
        "film": {"name": "dua-reel-v3", "duration_s": 30.0},
        "kit": {"style": "riso", "line_weight": 3, "seed": 7,
                "typography": {"title": "Amiri",
                               "body": "Noto Naskh Arabic"},
                "motion": {"easing": "ease-in-out",
                           "max_speed": 1.0}},
        "measured": {
            "colours": [{"rgb": [200, 40, 90], "share": 0.4},
                        {"rgb": [0, 120, 140], "share": 0.3},
                        {"rgb": [235, 170, 0], "share": 0.2},
                        {"rgb": [250, 246, 235], "share": 0.1}],
            "fonts": {"title": "Amiri",
                      "body": "Noto Naskh Arabic"},
            "motion": {"easing": "ease-in-out", "max_speed": 0.8},
            "line_weight": 3},
        "critique": {
            "notes": [{"rule": "palette",
                       "change": "gold warmed", "fixed": True},
                      {"rule": "motion",
                       "change": "easing eased", "fixed": True}],
            "status": "approved", "reviewer": "director"},
        "learning": {"previous_kit": "riso-v2",
                     "changed": ["gold warmed"], "retried": []},
        "previous": {},
        "accepted": []})
    return {"plan": plan}


def bad_style_kit_review():
    """Twelve errors: no film name, two measured colours outside
    the riso palette (pure red and pure green), the body role
    rendered in Arial instead of Noto Naskh Arabic, linear easing
    instead of ease-in-out, max speed 1.6 above the 1.0 cap, line
    weight 5 instead of 3, no critique, no learning loop record,
    the kit failed the review and was not regenerated, and two
    invalid acceptances — one with no reason, one with a code
    that matches no finding. BLOCKED."""
    plan = style_kit_review_plan({
        "film": {"name": "", "duration_s": 30.0},
        "kit": {"style": "riso", "line_weight": 3, "seed": 7,
                "typography": {"title": "Amiri",
                               "body": "Noto Naskh Arabic"},
                "motion": {"easing": "ease-in-out",
                           "max_speed": 1.0}},
        "measured": {
            "colours": [{"rgb": [200, 40, 90], "share": 0.5},
                        {"rgb": [255, 0, 0], "share": 0.3},
                        {"rgb": [0, 255, 0], "share": 0.2}],
            "fonts": {"title": "Amiri", "body": "Arial"},
            "motion": {"easing": "linear", "max_speed": 1.6},
            "line_weight": 5},
        "critique": None,
        "learning": None,
        "previous": {"decision": "fail", "regenerated": False},
        "accepted": [{"code": "style-kit-wrong-font",
                      "reason": ""},
                     {"code": "style-kit-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_style_kit_review():
    """Two warnings, still ships: the critique is approved without
    naming a reviewer, and the learning loop records no changes
    since riso-v2. style_kit_ready=True."""
    bundle = good_style_kit_review()
    plan = bundle["plan"]
    plan["critique"] = {
        "notes": [{"rule": "palette", "change": "gold warmed",
                   "fixed": True}],
        "status": "approved", "reviewer": ""}
    plan["learning"] = {"previous_kit": "riso-v2",
                        "changed": [], "retried": []}
    plan = style_kit_review_plan(plan)
    return {"plan": plan}

def good_determinism():
    """A dua reel rendered twice from the same closure: both
    renders carry identical SHA-256 frame hashes, the closure
    lists its script and font with hashes, the seed is declared
    with zero unseeded draws, the clock is rational at 30 fps,
    the environment is pinned with versions, and the render's
    closure hash matches the current inputs. 0 findings,
    determinism_ready=True, SHIPS."""
    plan = determinism_plan({
        "film": {"name": "dua-reel-v3", "duration_s": 30.0},
        "closure": {
            "inputs": [
                {"path": "script.py",
                 "sha256": "9f86d081884c7d659a2feaa0c55ad015a3b"
                           "f4f1b2b0b822cd15d6c15b0f00a08"},
                {"path": "font.ttf",
                 "sha256": "a" * 64}],
            "hash": "b" * 64},
        "seed": 7,
        "random": {"seeded": True, "unseeded_draws": 0},
        "clock": {"kind": "rational", "fps": 30},
        "renders": [
            {"label": "a",
             "frame_hashes": ["frame-0-a", "frame-1-a",
                              "frame-2-a"]},
            {"label": "b",
             "frame_hashes": ["frame-0-a", "frame-1-a",
                              "frame-2-a"]}],
        "env": {"pinned": True,
                "tools": [{"name": "ffmpeg", "version": "8.1.2"},
                          {"name": "python", "version": "3.12"}]},
        "render_closure_hash": "b" * 64,
        "accepted": []})
    return {"plan": plan}


def bad_determinism():
    """Twelve errors: no film name, two closure inputs with no
    SHA-256, no seed declared, an unseeded random source with
    three unseeded draws, a wall clock instead of a rational
    frame clock, two renders that disagree at frame 1, an
    unpinned environment, a render whose closure hash does not
    match the current inputs, and two invalid acceptances — one
    with no reason, one with a code that matches no finding.
    BLOCKED."""
    plan = determinism_plan({
        "film": {"name": "", "duration_s": 30.0},
        "closure": {
            "inputs": [{"path": "script.py", "sha256": None},
                       {"path": "font.ttf"}],
            "hash": "a" * 64},
        "seed": None,
        "random": {"seeded": False, "unseeded_draws": 3},
        "clock": {"kind": "wall", "fps": 30},
        "renders": [
            {"label": "a",
             "frame_hashes": ["frame-0-a", "frame-1-a",
                              "frame-2-a"]},
            {"label": "b",
             "frame_hashes": ["frame-0-a", "frame-1-x",
                              "frame-2-a"]}],
        "env": {"pinned": False, "tools": []},
        "render_closure_hash": "c" * 64,
        "accepted": [{"code": "determinism-wrong-clock",
                      "reason": ""},
                     {"code": "determinism-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_determinism():
    """Two warnings, still ships: repeatability was verified on
    sampled frames only, and ffmpeg is pinned with no version
    recorded. determinism_ready=True."""
    bundle = good_determinism()
    plan = bundle["plan"]
    plan["renders"] = [
        dict(r, sampled=True) for r in plan["renders"]]
    plan["env"] = {"pinned": True,
                   "tools": [{"name": "ffmpeg", "version": ""},
                             {"name": "python",
                              "version": "3.12"}]}
    plan = determinism_plan(plan)
    return {"plan": plan}

def good_segment_sync():
    """A dua reel in three segments, each declared and measured
    at 10.0 s, covering the 30.0 s of narration with no gaps and
    no overlaps, the scene signalling done with its last frame
    at 30.0 s. 0 findings, segment_sync_ready=True, SHIPS."""
    plan = segment_sync_plan({
        "film": {"name": "dua-reel-v3", "duration_s": 30.0},
        "fps": 30,
        "segments": [
            {"name": "intro", "start_s": 0.0,
             "duration_s": 10.0, "measured_s": 10.0},
            {"name": "verse", "start_s": 10.0,
             "duration_s": 10.0, "measured_s": 10.0},
            {"name": "outro", "start_s": 20.0,
             "duration_s": 10.0, "measured_s": 10.0}],
        "done": True, "last_frame_s": 30.0,
        "accepted": []})
    return {"plan": plan}


def bad_segment_sync():
    """Twelve errors: no film name, the intro drifts by 0.30 s
    and the verse by 1.00 s, the outro carries no measured
    duration, the segments sum to 27.0 s against 30.0 s of
    audio, the verse starts 0.50 s before the intro ends, 1.50 s
    of audio sit uncovered between the verse and the outro, the
    last segment ends at 28.0 s, the scene never signalled done,
    the last frame sits at 26.0 s, and two invalid acceptances —
    one with no reason, one with a code that matches no finding.
    BLOCKED."""
    plan = segment_sync_plan({
        "film": {"name": "", "duration_s": 30.0},
        "fps": 30,
        "segments": [
            {"name": "intro", "start_s": 0.0,
             "duration_s": 5.0, "measured_s": 5.3},
            {"name": "verse", "start_s": 4.5,
             "duration_s": 10.0, "measured_s": 9.0},
            {"name": "outro", "start_s": 16.0,
             "duration_s": 12.0, "measured_s": None}],
        "done": False, "last_frame_s": 26.0,
        "accepted": [{"code": "segment_sync-wrong-code",
                      "reason": ""},
                     {"code": "segment_sync-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_segment_sync():
    """Two warnings, still ships: the intro drifts by 0.03 s
    (inside the 0.05 s error band, above the 0.02 s watch
    band) and the middle segment has no name.
    segment_sync_ready=True."""
    bundle = good_segment_sync()
    plan = bundle["plan"]
    plan["segments"] = [
        dict(s, measured_s=10.03) if s["name"] == "intro"
        else dict(s, name="") if s["name"] == "verse" else s
        for s in plan["segments"]]
    plan = segment_sync_plan(plan)
    return {"plan": plan}

def good_two_gate_approval():
    """A dua reel approved twice: the intent approved by Mina at
    0.0 s, a 720p preview rendered at 10.0 s and approved by Mina
    at 12.0 s, the 720p final rendered at 20.0 s. 0 findings,
    two_gate_ready=True, SHIPS."""
    plan = two_gate_approval_plan({
        "film": {"name": "dua-reel-v3"},
        "intent": {"approved": True, "reviewer": "mina",
                   "approved_at": 0.0},
        "preview": {"height": 720, "rendered_at": 10.0,
                    "verdict": "approved", "reviewer": "mina",
                    "verdict_at": 12.0, "changes_requested": []},
        "final": {"height": 720, "rendered_at": 20.0,
                  "justification_1080": "",
                  "changes_addressed": []},
        "accepted": []})
    return {"plan": plan}


def bad_two_gate_approval():
    """Eight errors + two warnings: no film name, the approved
    intent names no reviewer and was approved at 5.0 s, after
    the preview started at 2.0 s, the preview is 1080p with no
    named reviewer, the final is 1080p with no justification,
    the preview asked for two changes and the final addresses
    only one, the final was rendered at 2.5 s, before the
    preview verdict at 3.0 s, and two invalid acceptances — one
    with no reason, one with a code that matches no finding.
    BLOCKED."""
    plan = two_gate_approval_plan({
        "film": {"name": ""},
        "intent": {"approved": True, "reviewer": "",
                   "approved_at": 5.0},
        "preview": {"height": 1080, "rendered_at": 2.0,
                    "verdict": "changes_requested",
                    "reviewer": "", "verdict_at": 3.0,
                    "changes_requested": ["fix the opening "
                                          "title",
                                          "slow the pan"]},
        "final": {"height": 1080, "rendered_at": 2.5,
                  "justification_1080": "",
                  "changes_addressed": ["fix the opening "
                                        "title"]},
        "accepted": [{"code": "two_gate-wrong-code",
                      "reason": ""},
                     {"code": "two_gate-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_two_gate_approval():
    """Two warnings, still ships: the approved intent names no
    reviewer, and the approved preview verdict names no
    reviewer either. two_gate_ready=True."""
    bundle = good_two_gate_approval()
    plan = bundle["plan"]
    plan["intent"] = dict(plan["intent"], reviewer="")
    plan["preview"] = dict(plan["preview"], reviewer="")
    plan = two_gate_approval_plan(plan)
    return {"plan": plan}


def _seek_t_probe_frame(t, duration=4.0):
    """One 64x64 frame from a pure function of t: a red disc
    whose centre rides a sine of t — no state, no clock, no
    random, so seek(a, b, a) must return identical pixels."""
    img = Image.new("RGB", (64, 64), (245, 243, 238))
    draw = ImageDraw.Draw(img)
    x = 12 + int(40 * (0.5 + 0.5 * float(np.sin(
        2 * np.pi * t / duration))))
    draw.ellipse([x - 8, 24, x + 8, 40], fill=(190, 40, 40))
    return img


def good_seek_t_contract():
    """A dua reel drawn by a pure seek(t): the re-seek proof is
    measured, not declared — seek(1.0, 2.5, 1.0) on the real
    sine-riding disc returns identical pixels for the two 1.0 s
    frames and a different frame at 2.5 s. Seed 7, no forbidden
    sources, ready with fonts loaded, 30 fps, 4.0 s, 120 frames,
    one cut at 2.0 s where a 0.9 diff is allowed, loop seam
    0.01 with matching velocity. 0 findings, seek_t_ready=True,
    SHIPS."""
    a, b = 1.0, 2.5
    hash_a = hashlib.sha256(
        _seek_t_probe_frame(a).tobytes()).hexdigest()
    hash_b = hashlib.sha256(
        _seek_t_probe_frame(b).tobytes()).hexdigest()
    hash_a2 = hashlib.sha256(
        _seek_t_probe_frame(a).tobytes()).hexdigest()
    plan = seek_t_contract_plan({
        "film": {"name": "dua-reel-v3"},
        "scene": {"seed": 7, "fps": 30, "duration": 4.0,
                  "frame_count": 120, "ready": True,
                  "fonts_loaded": True, "forbidden_sources": [],
                  "loop": True, "cuts": [2.0]},
        "pure": {"a": a, "b": b,
                 "identical": hash_a == hash_a2
                 and hash_a != hash_b},
        "pops": [{"t": 2.0, "diff": 0.9, "on_beat": True}],
        "flashes": [],
        "loop_seam": {"pos_diff": 0.01, "vel_in": 1.0,
                      "vel_out": 1.0},
        "accepted": []})
    return {"plan": plan}


def bad_seek_t_contract():
    """Fourteen errors + one warning: no film name, no seed, the
    source uses Math.random and Date, the scene is not ready and
    its fonts are not loaded, 119 frames instead of 120, a cut
    declared at 5.0 s outside the 4.0 s scene, the re-seek proof
    fails, a 0.42 spike at 1.2 s off beat, a flash at 3.1 s, a
    loop seam that jumps 0.45 in position and from velocity 1.0
    to 0.5, and two invalid acceptances — one with no reason,
    one with a code that matches no finding. BLOCKED."""
    plan = seek_t_contract_plan({
        "film": {"name": ""},
        "scene": {"seed": None, "fps": 30, "duration": 4.0,
                  "frame_count": 119, "ready": False,
                  "fonts_loaded": False,
                  "forbidden_sources": ["Math.random", "Date"],
                  "loop": True, "cuts": [2.0, 5.0]},
        "pure": {"a": 1.0, "b": 2.5, "identical": False},
        "pops": [{"t": 1.2, "diff": 0.42, "on_beat": False},
                 {"t": 2.0, "diff": 0.9, "on_beat": True}],
        "flashes": [{"t": 3.1}],
        "loop_seam": {"pos_diff": 0.45, "vel_in": 1.0,
                      "vel_out": 0.5},
        "accepted": [{"code": "seek-t-wrong-code",
                      "reason": ""},
                     {"code": "seek-t-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_seek_t_contract():
    """Two warnings, still ships: the fonts are not loaded, and
    a visible frame step of 0.20 at 1.0 s sits in the warn band
    (above 0.15, below the 0.30 spike line). seek_t_ready=True."""
    bundle = good_seek_t_contract()
    plan = bundle["plan"]
    plan["scene"] = dict(plan["scene"], fonts_loaded=False)
    plan["pops"] = list(plan["pops"]) + [
        {"t": 1.0, "diff": 0.20, "on_beat": True}]
    plan = seek_t_contract_plan(plan)
    return {"plan": plan}


def _cartoon_timing_probe_frame(frame):
    """One 64x64 frame from a cartoon-timed draw: a red disc whose
    centre steps only every second frame (twos at 24 fps) — the
    pose changes on frames 2, 4, 6, ... and never between."""
    img = Image.new("RGB", (64, 64), (245, 243, 238))
    draw = ImageDraw.Draw(img)
    x = 12 + int(frame) // 2
    draw.ellipse([x - 8, 24, x + 8, 40], fill=(190, 40, 40))
    return img


def good_cartoon_timing():
    """A 4 s shot timed on twos, measured not declared: a probe
    render draws a disc that steps only every second frame, and
    the change frames are read back off the rendered frames —
    47 key poses, every one on a grid step, a hold of two whole
    steps, a smear of one step between two keys (the probe's
    pose at 0.25 s is the smear itself, so 0.25 s is no key),
    an ease on every key pair, and the big move opening with an
    anticipation beat. 0 findings, cartoon_timing_ready=True,
    SHIPS."""
    fps = 24
    frames = 96
    hashes = [hashlib.sha256(
        _cartoon_timing_probe_frame(f).tobytes()).hexdigest()
        for f in range(frames)]
    change_frames = [f for f in range(1, frames)
                     if hashes[f] != hashes[f - 1]]
    key_times = [0.0] + [f / fps for f in change_frames
                         if f != 6]
    eases = ["ease-out", "ease-in-out", "ease-in", "linear",
             "snap"]
    plan = cartoon_timing_plan({
        "film": {"name": "dua-reel-v3"},
        "scene": {"grid": "twos", "fps": fps, "duration": 4.0,
                  "frame_count": frames},
        "keys": [{"t": t, "pose": "pose-%d" % i}
                 for i, t in enumerate(key_times)],
        "holds": [{"start": 8 / fps, "duration": 4 / fps,
                   "moving": True}],
        "smears": [{"t": 6 / fps, "duration": 2 / fps}],
        "spacings": [{"from": key_times[i],
                      "to": key_times[i + 1],
                      "ease": eases[i % len(eases)]}
                     for i in range(len(key_times) - 1)],
        "moves": [{"from": 0.5, "to": 1.0, "distance": 0.6,
                   "anticipation": True,
                   "anticipation_t": 10 / fps},
                  {"from": 1.0, "to": 26 / fps, "distance": 0.2,
                   "anticipation": False}],
        "accepted": []})
    return {"plan": plan, "change_frames": change_frames}


def bad_cartoon_timing():
    """Twelve errors + one warning: no film name, 95 frames
    instead of 96, a key at 0.54 s off the twos grid, a hold of
    0.10 s that is not a whole number of steps, a hold of 0.04 s
    shorter than one step, a smear of two steps, a smear at
    4.5 s outside the 4.0 s scene, a spacing with the ease
    "bounce", a missing spacing, a big move with no
    anticipation beat, and two invalid acceptances — one with no
    reason, one with a code that matches no finding — plus a
    warning for an anticipation beat with no time. BLOCKED."""
    plan = cartoon_timing_plan({
        "film": {"name": ""},
        "scene": {"grid": "twos", "fps": 24, "duration": 4.0,
                  "frame_count": 95},
        "keys": [{"t": 0.0, "pose": "idle"},
                 {"t": 0.5, "pose": "crouch"},
                 {"t": 0.54, "pose": "off"},
                 {"t": 1.0, "pose": "apex"}],
        "holds": [{"start": 0.5, "duration": 0.10,
                   "moving": False},
                  {"start": 1.0, "duration": 0.04,
                   "moving": False}],
        "smears": [{"t": 0.75, "duration": 0.1667},
                   {"t": 4.5, "duration": 0.0833}],
        "spacings": [{"from": 0.0, "to": 0.5,
                      "ease": "ease-out"},
                     {"from": 0.5, "to": 0.54, "ease": "bounce"}],
        "moves": [{"from": 0.0, "to": 0.5, "distance": 0.7,
                   "anticipation": False},
                  {"from": 0.5, "to": 1.0, "distance": 0.5,
                   "anticipation": True}],
        "accepted": [{"code": "cartoon-timing-wrong-code",
                      "reason": ""},
                     {"code": "cartoon-timing-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_cartoon_timing():
    """Two warnings, still ships: a still hold runs 2.5 s, and
    the big move's anticipation beat names no time.
    cartoon_timing_ready=True."""
    bundle = good_cartoon_timing()
    plan = bundle["plan"]
    plan["holds"] = list(plan["holds"]) + [
        {"start": 1.0, "duration": 2.5, "moving": False}]
    moves = [dict(m) for m in plan["moves"]]
    moves[0] = dict(moves[0], anticipation_t=None)
    plan["moves"] = moves
    plan = cartoon_timing_plan(plan)
    return {"plan": plan}


def _lip_sync_probe_letter_viseme(ch):
    """A written letter -> viseme (the same table
    characters_v23.viseme_track uses): b/m/p + Arabic ب/م
    close the mouth, f/v/s/z + Arabic fricatives show teeth,
    o/u/w + و round it, e/i/y + ي widen it, anything else
    opens it."""
    c = ch.casefold()
    if c in set("bmpبم"):
        return "closed"
    if c in set("fvszفثذسزصش"):
        return "teeth"
    if c in set("ouwqوؤضظ"):
        return "round"
    if c in set("eiyjيىئجچ"):
        return "wide"
    return "open"


def _lip_sync_probe_vowel(ch):
    """The vowel a letter carries, normalised to a/i/u/e/o
    (Arabic long vowels and harakat included); None for a
    consonant."""
    c = ch.casefold()
    if c in LIP_SYNC_ARABIC_VOWEL:
        return LIP_SYNC_ARABIC_VOWEL[c]
    if c in LIP_SYNC_VOWEL_VISEME:
        return c
    return None


def _lip_sync_probe_track(words, duration):
    """Mouth segments + vowel intervals + silence gaps, all
    generated from the spoken words — never hand-declared:
    letters share each word's span evenly (the
    characters_v23 viseme_track convention), repeated visemes
    merge, and everything outside a word is closed. The gate
    then checks this generated track against its own vowel ->
    viseme table, so a wrong probe rule is caught by the
    gate, not hidden by it."""
    mouth, vowels, silence = [], [], []
    cursor = 0.0
    for w in words:
        word, start, end = w["word"], w["start"], w["end"]
        if start > cursor:
            silence.append({"start": cursor, "end": start})
            mouth.append({"start": cursor, "end": start,
                          "viseme": "closed"})
        letters = [c for c in word if c.isalpha()]
        step = (end - start) / len(letters)
        for k, ch in enumerate(letters):
            a = start + k * step
            b = end if k == len(letters) - 1 \
                else start + (k + 1) * step
            v = _lip_sync_probe_letter_viseme(ch)
            if mouth and mouth[-1]["viseme"] == v \
                    and abs(mouth[-1]["end"] - a) < 1e-9:
                mouth[-1]["end"] = b
            else:
                mouth.append({"start": a, "end": b, "viseme": v})
            vw = _lip_sync_probe_vowel(ch)
            if vw is not None:
                vowels.append({"start": a, "end": b, "vowel": vw})
        cursor = end
    if duration > cursor:
        silence.append({"start": cursor, "end": duration})
        mouth.append({"start": cursor, "end": duration,
                      "viseme": "closed"})
    return mouth, vowels, silence


def good_lip_sync():
    """A 1.6 s dua line — مرحبا + hello — whose mouth track,
    vowel intervals and silence gaps are all generated from
    the words by the probe above: 10 mouth segments, 3 vowels
    (a at 0.60-0.70 s, e at 0.98-1.06 s, o at 1.22-1.30 s),
    every change on a letter boundary, the mouth closed in
    every silence gap, no shape held past 0.30 s, one 0.12 s
    blink. 0 findings, lip_sync_ready=True, SHIPS."""
    words = [{"word": "مرحبا", "start": 0.20, "end": 0.70},
             {"word": "hello", "start": 0.90, "end": 1.30}]
    mouth, vowels, silence = _lip_sync_probe_track(words, 1.6)
    plan = lip_sync_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl",
                      "visemes": list(LIP_SYNC_VISEMES)},
        "scene": {"fps": 24, "duration": 1.6, "frame_count": 38},
        "words": words,
        "vowels": vowels,
        "mouth": mouth,
        "silence": silence,
        "blinks": [{"start": 0.45, "end": 0.57}],
        "accepted": []})
    return {"plan": plan, "words": words}


def bad_lip_sync():
    """Twelve errors + one warning: no film name, 37 frames
    instead of 38, an unknown vowel "x", the vowels a and e
    both mouthed as "round", the mouth open through the first
    silence gap and round through the second, a "smile"
    viseme that is not in the declared set, one mouth shape
    held 0.86 s, a blink outside the 1.6 s scene, and two
    invalid acceptances — one with no reason, one with a code
    that matches no finding — plus a warning for two blinks
    0.03 s apart. BLOCKED."""
    plan = lip_sync_plan({
        "film": {"name": ""},
        "character": {"name": "girl",
                      "visemes": list(LIP_SYNC_VISEMES)},
        "scene": {"fps": 24, "duration": 1.6, "frame_count": 37},
        "words": [{"word": "مرحبا", "start": 0.20, "end": 0.70},
                  {"word": "hello", "start": 0.90, "end": 1.30}],
        "vowels": [{"start": 0.60, "end": 0.70, "vowel": "a"},
                   {"start": 0.98, "end": 1.06, "vowel": "e"},
                   {"start": 1.22, "end": 1.30, "vowel": "x"}],
        "mouth": [{"start": 0.0, "end": 0.20, "viseme": "open"},
                  {"start": 0.20, "end": 1.06, "viseme": "round"},
                  {"start": 1.06, "end": 1.30, "viseme": "smile"},
                  {"start": 1.30, "end": 1.60, "viseme": "closed"}],
        "silence": [{"start": 0.0, "end": 0.20},
                    {"start": 0.70, "end": 0.90},
                    {"start": 1.30, "end": 1.60}],
        "blinks": [{"start": 0.40, "end": 0.52},
                   {"start": 0.55, "end": 0.67},
                   {"start": 1.70, "end": 1.82}],
        "accepted": [{"code": "lip-sync-wrong-code",
                      "reason": ""},
                     {"code": "lip-sync-nonexistent",
                      "reason": "ok"}]})
    return {"plan": plan}


def warn_lip_sync():
    """Two warnings, still ships: the closing mouth shape is
    held 0.70 s (past the 0.6 s warn line, under the 0.8 s
    limit), and two blinks land 0.03 s apart.
    lip_sync_ready=True."""
    words = [{"word": "مرحبا", "start": 0.20, "end": 0.70},
             {"word": "hello", "start": 0.90, "end": 1.30}]
    mouth, vowels, silence = _lip_sync_probe_track(words, 2.0)
    plan = lip_sync_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl",
                      "visemes": list(LIP_SYNC_VISEMES)},
        "scene": {"fps": 24, "duration": 2.0, "frame_count": 48},
        "words": words,
        "vowels": vowels,
        "mouth": mouth,
        "silence": silence,
        "blinks": [{"start": 0.45, "end": 0.57},
                   {"start": 0.60, "end": 0.72}],
        "accepted": []})
    return {"plan": plan}


_EXPRESSION_SHEET_BASE = {"eye_x": 0.42, "eye_y": 0.30,
                          "mouth_x": 0.50, "mouth_y": 0.62}


def _expression_sheet_probe():
    """The seven expression sheets, generated from the vowel
    boxes — never hand-declared: each vowel mouth takes its
    box's centre, the closed mouth is shut, the eyes-closed
    sheet's eyes are shut and every other sheet's eyes are
    open, and every sheet shares the same anchors. The gate
    then checks these generated sheets against its own box
    table, so a wrong probe centre is caught by the gate, not
    hidden by it."""
    sheets = [{"name": "eyes_closed", "eye_open": 0.0,
               "mouth_open": 0.0, "mouth_width": 0.45,
               **_EXPRESSION_SHEET_BASE},
              {"name": "mouth_closed", "eye_open": 1.0,
               "mouth_open": 0.0, "mouth_width": 0.45,
               **_EXPRESSION_SHEET_BASE}]
    for v in ("a", "e", "i", "o", "u"):
        lo_o, hi_o, lo_w, hi_w = \
            EXPRESSION_SHEET_VOWEL_BOXES[v]
        sheets.append({"name": "mouth_" + v, "eye_open": 1.0,
                       "mouth_open": (lo_o + hi_o) / 2.0,
                       "mouth_width": (lo_w + hi_w) / 2.0,
                       **_EXPRESSION_SHEET_BASE})
    return sheets


def good_expression_sheet():
    """Seven sheets from the probe: every vowel mouth at its
    box centre, the closed mouth shut, the eyes-closed
    sheet's eyes shut and every other sheet's eyes open, all
    anchors shared, and the track uses all seven sheets for
    the vowels a/e/o. 0 findings,
    expression_sheet_ready=True, SHIPS."""
    sheets = _expression_sheet_probe()
    plan = expression_sheet_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "sheets": sheets,
        "vowels": [{"vowel": "a"}, {"vowel": "e"},
                   {"vowel": "o"}],
        "used": list(EXPRESSION_SHEET_NAMES),
        "accepted": []})
    return {"plan": plan}


def bad_expression_sheet():
    """Twelve errors + one warning: no film name, the mouth_o
    sheet missing, an unknown "mouth_smile" sheet, the
    mouth_e anchors drifted 0.04, the mouth_i and mouth_e
    mouths identical, the mouth_a mouth too closed for a, the
    mouth_u mouth too wide for u, the mouth-closed sheet's
    mouth open 0.30, the eyes-closed sheet's eyes open 0.60,
    the mouth_a sheet's eyes open only 0.40, the track
    needing the missing o vowel and an unknown "x" vowel —
    plus a warning for the mouth_u sheet never being used.
    BLOCKED."""
    sheets = _expression_sheet_probe()
    by = {s["name"]: s for s in sheets}
    by["mouth_e"]["eye_x"] = 0.46
    by["mouth_a"]["mouth_open"] = 0.50
    by["mouth_a"]["mouth_width"] = 0.55
    by["mouth_a"]["eye_open"] = 0.40
    by["mouth_u"]["mouth_width"] = 0.85
    by["mouth_e"]["mouth_open"] = 0.45
    by["mouth_e"]["mouth_width"] = 0.85
    by["mouth_i"]["mouth_open"] = 0.45
    by["mouth_i"]["mouth_width"] = 0.85
    by["mouth_closed"]["mouth_open"] = 0.30
    by["eyes_closed"]["eye_open"] = 0.60
    sheets = [s for s in sheets if s["name"] != "mouth_o"]
    sheets.append({"name": "mouth_smile", "eye_open": 1.0,
                   "mouth_open": 0.5, "mouth_width": 0.5,
                   **_EXPRESSION_SHEET_BASE})
    plan = expression_sheet_plan({
        "film": {"name": ""},
        "character": {"name": "girl"},
        "sheets": sheets,
        "vowels": [{"vowel": "a"}, {"vowel": "e"},
                   {"vowel": "o"}, {"vowel": "x"}],
        "used": ["eyes_closed", "mouth_closed", "mouth_a",
                 "mouth_i", "mouth_e"],
        "accepted": []})
    return {"plan": plan}


def warn_expression_sheet():
    """Two warnings, still ships: the mouth_o mouth sits 0.02
    from its vowel box edge, and the mouth_u sheet is never
    used by the track. expression_sheet_ready=True."""
    sheets = _expression_sheet_probe()
    by = {s["name"]: s for s in sheets}
    by["mouth_o"]["mouth_open"] = 0.78
    plan = expression_sheet_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "sheets": sheets,
        "vowels": [{"vowel": "a"}, {"vowel": "e"},
                   {"vowel": "o"}],
        "used": ["eyes_closed", "mouth_closed", "mouth_a",
                 "mouth_i", "mouth_e", "mouth_o"],
        "accepted": []})
    return {"plan": plan}


_AVATAR_PACKAGE_CANVAS = {"width": 512, "height": 768}
_AVATAR_PACKAGE_BASE = {"face_centre": [0.50, 0.42],
                        "eye_left": [0.38, 0.40],
                        "eye_right": [0.62, 0.40],
                        "nose": [0.50, 0.52],
                        "mouth": [0.50, 0.64],
                        "chin": [0.50, 0.80],
                        "neck_pivot": [0.50, 0.92],
                        "hair_strands": 8}


def _avatar_package_probe():
    """The six expression PNGs + front/back hair, generated
    from the canvas — never hand-declared: every PNG shares
    the 512 x 768 canvas, the face landmarks sit in face
    order, and the film uses all six expressions. The gate
    then checks this generated package against its own
    canvas table, so a wrong probe size is caught by the
    gate, not hidden by it."""
    return {
        "film": {"name": "dua-reel-v3"},
        "package": {"name": "girl-v1", "version": "1",
                    "format": "purupuru"},
        "character": {"name": "girl"},
        "canvas": dict(_AVATAR_PACKAGE_CANVAS),
        "expressions": [{"name": n, "file": "assets/%s.png" % n,
                         "width": 512, "height": 768}
                        for n in AVATAR_PACKAGE_EXPRESSIONS],
        "hair": {"front": {"file": "assets/front-hair.png",
                           "width": 512, "height": 768},
                 "back": {"file": "assets/back-hair.png",
                          "width": 512, "height": 768}},
        "items": [{"name": "body",
                   "file": "assets/body.png"},
                  {"name": "ribbon",
                   "file": "assets/ribbon.png"}],
        "settings": dict(_AVATAR_PACKAGE_BASE),
        "used": list(AVATAR_PACKAGE_EXPRESSIONS),
        "external": [],
        "accepted": []}


def good_avatar_package():
    """Six expressions + hair + items from the probe: every
    PNG on the 512 x 768 canvas, the landmarks in face order,
    and the film uses all six expressions. 0 findings,
    avatar_package_ready=True, SHIPS."""
    plan = avatar_package_plan(_avatar_package_probe())
    return {"plan": plan}


def bad_avatar_package():
    """Twelve errors + one warning: no film name, the
    eyes-closed-mouth-open expression missing, an unknown
    "eyes-open-mouth-smile" expression, the
    eyes-open-mouth-closed expression twice, the
    eyes-open-mouth-half PNG 500 wide on a 512 canvas, the
    front-hair PNG with no file, the back-hair PNG 700 tall
    on a 768 canvas, the nose landmark missing, the left eye
    at y 1.20, the neck pivot above the chin, the film using
    an unknown "eyes-open-mouth-grin" expression and the
    package referencing a file outside itself — plus a
    warning for the eyes-closed-mouth-half expression never
    being used. BLOCKED."""
    d = copy.deepcopy(_avatar_package_probe())
    d["film"] = {"name": ""}
    d["expressions"] = [e for e in d["expressions"]
                        if e["name"] != "eyes-closed-mouth-open"]
    d["expressions"].append({"name": "eyes-open-mouth-smile",
                            "file": "assets/smile.png",
                            "width": 512, "height": 768})
    d["expressions"].append(dict(d["expressions"][0]))
    by = {e["name"]: e for e in d["expressions"]}
    by["eyes-open-mouth-half"]["width"] = 500
    d["hair"]["front"]["file"] = ""
    d["hair"]["back"]["height"] = 700
    del d["settings"]["nose"]
    d["settings"]["eye_left"] = [0.38, 1.20]
    d["settings"]["neck_pivot"] = [0.50, 0.70]
    d["used"] = ["eyes-open-mouth-closed", "eyes-open-mouth-half",
                 "eyes-open-mouth-open", "eyes-closed-mouth-closed",
                 "eyes-open-mouth-grin"]
    d["external"] = ["C:/avatars/other.png"]
    plan = avatar_package_plan(d)
    return {"plan": plan}


def warn_avatar_package():
    """Two warnings, still ships: the ribbon item declares no
    file, and the eyes-closed-mouth-half expression is never
    used by the film. avatar_package_ready=True."""
    d = copy.deepcopy(_avatar_package_probe())
    d["items"][1]["file"] = ""
    d["used"] = [u for u in d["used"]
                 if u != "eyes-closed-mouth-half"]
    plan = avatar_package_plan(d)
    return {"plan": plan}


# A written letter -> Oculus/Meta viseme (the OpenFaceFX
# phoneme -> viseme table, trimmed to the letters the probe
# speaks): lips-together letters close on PP, the rolled r
# on RR, open vowels and h on aa, e/i/o/u on their vowels,
# l/t/d/n on DD.
_VISEME_TRACK_LETTER_VISEME = {
    "م": "PP", "ب": "PP", "ف": "FF", "ث": "TH",
    "ت": "DD", "د": "DD", "ن": "DD", "ل": "DD",
    "ك": "kk", "ق": "kk", "ج": "CH", "ش": "CH",
    "س": "SS", "ز": "SS", "ر": "RR",
    "ا": "aa", "ه": "aa", "ح": "aa", "ع": "aa",
    "e": "E", "i": "I", "o": "O", "u": "U",
    "h": "aa", "l": "DD",
}


def _viseme_track_probe():
    """The seven viseme channels, generated from the spoken
    words — never hand-declared: each letter takes its viseme
    from the letter table, letters share each word's span
    evenly, each cue ramps 0 -> 0.9 -> 0 over four frames at
    60 fps, and the sil channel opens at the edges and shuts
    while speech runs. The gate then checks this generated
    track against its own viseme table, so a wrong probe rule
    is caught by the gate, not hidden by it."""
    words = [("مرحبا", 0.0, 0.8), ("hello", 0.8, 1.6)]
    cues = {}
    for word, start, end in words:
        letters = [c for c in word if c.isalpha()]
        step = (end - start) / len(letters)
        for i, ch in enumerate(letters):
            viseme = _VISEME_TRACK_LETTER_VISEME.get(ch)
            if viseme is None:
                continue
            cues.setdefault(viseme, []).append(
                start + (i + 0.5) * step)
    channels = []
    for viseme, times in sorted(cues.items()):
        keys = [[0.0, 0.0]]
        for t in times:
            keys.append([round(t - 0.08, 6), 0.0])
            keys.append([round(t, 6), 0.9])
            keys.append([round(t + 0.08, 6), 0.0])
        keys.append([1.6, 0.0])
        merged = []
        for t, v in keys:
            if merged and abs(merged[-1][0] - t) < 1e-9:
                merged[-1][1] = max(merged[-1][1], v)
            else:
                merged.append([t, v])
        channels.append({"viseme": viseme, "keyframes": merged})
    channels.append({"viseme": "sil", "keyframes": [
        [0.0, 1.0], [0.3, 0.0], [1.3, 0.0], [1.6, 1.0]]})
    channels.sort(key=lambda c: c["viseme"])
    return channels


def good_viseme_track():
    """Seven channels from the probe: every channel spans
    the 1.6 s scene, every weight in 0..1, keyframes in
    order, every ramp over four frames, no keyframe
    redundant. 0 findings, viseme_track_ready=True, SHIPS."""
    plan = viseme_track_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "duration": 1.6,
        "channels": _viseme_track_probe(),
        "accepted": []})
    return {"plan": plan}


def bad_viseme_track():
    """Twelve errors + one warning: no film name, no
    character name, an unknown "XX" channel, a duplicated
    "aa" channel, the sil weight 1.5, a DD keyframe at 2.0 s
    — past the 1.6 s scene, the RR keyframes out of order,
    the E channel starting at 0.4 s, the O channel ending at
    1.52 s, a PP ramp of 0 -> 0.9 in 0.02 s, a redundant E
    keyframe, and an empty "I" channel — plus a warning for
    a U ramp close to the slope limit. BLOCKED."""
    channels = _viseme_track_probe()
    by = {c["viseme"]: c for c in channels}
    by["sil"]["keyframes"][-1][1] = 1.5
    by["DD"]["keyframes"][-1][0] = 2.0
    rr = by["RR"]["keyframes"]
    rr[1], rr[2] = rr[2], rr[1]
    by["E"]["keyframes"][0][0] = 0.4
    by["E"]["keyframes"].insert(1, [0.68, 0.0])
    by["O"]["keyframes"] = by["O"]["keyframes"][:-1]
    by["PP"]["keyframes"][1][0] = 0.02
    channels.append({"viseme": "XX", "keyframes":
                     [[0.0, 0.5], [1.6, 0.5]]})
    channels.append({"viseme": "aa", "keyframes":
                     [list(k) for k in by["aa"]["keyframes"]]})
    channels.append({"viseme": "I", "keyframes": []})
    channels.append({"viseme": "U", "keyframes":
                     [[0.0, 0.0], [0.75, 0.0], [0.82, 0.9],
                      [1.6, 0.0]]})
    plan = viseme_track_plan({
        "film": {"name": ""},
        "character": {"name": ""},
        "duration": 1.6,
        "channels": channels,
        "accepted": []})
    return {"plan": plan}


def warn_viseme_track():
    """Two warnings, still ships: the O ramp runs at 12.9/s —
    close to the 15/s coarticulation limit — and an E
    keyframe sits 0.03 from its neighbours' line, nearly
    redundant. viseme_track_ready=True."""
    channels = _viseme_track_probe()
    by = {c["viseme"]: c for c in channels}
    by["O"]["keyframes"][1][0] = 1.45
    by["E"]["keyframes"].insert(1, [0.5, 0.03])
    plan = viseme_track_plan({
        "film": {"name": "dua-reel-v3"},
        "character": {"name": "girl"},
        "duration": 1.6,
        "channels": channels,
        "accepted": []})
    return {"plan": plan}


def _project_bible_probe():
    """The nine stages, the three approvals and the Bible for
    the dua-reel-v3 film, generated from the shot spec — never
    hand-declared: each shot takes its character and location
    from the spec, the stages run the nine-stage journey with
    the first four done and the rest waiting, the screenplay,
    Visual Bible and storyboard each carry their own approval
    at revision 1, and the checkpoint text is built from the
    approvals. The gate then checks this generated Bible
    against its own stage and anchor tables, so a wrong probe
    rule is caught by the gate, not hidden by it."""
    shots = [("S01", "girl", "home"), ("S02", "boy", "mosque"),
             ("S03", "girl", "home")]
    statuses = {"discovery": "done", "screenplay": "done",
                "visual_bible": "done", "storyboard": "done",
                "sound": "in_progress", "setup": "pending",
                "generate": "pending", "review": "pending",
                "deliver": "pending"}
    stages = [{"stage": slug, "status": statuses[slug]}
              for slug in PROJECT_BIBLE_STAGES]
    approvals = [{"stage": slug, "approved": True, "revision": 1}
                 for slug in PROJECT_BIBLE_APPROVAL_STAGES]
    characters = [
        {"name": "girl",
         "anchor": "long brown braid, burgundy coat, red "
         "boots"},
        {"name": "boy",
         "anchor": "curly brown hair, black glasses, maroon "
         "scarf, grey coat"}]
    locations = [
        {"name": "home",
         "anchor": "the girl's room, morning light"},
        {"name": "mosque",
         "anchor": "mosque courtyard at dawn"}]
    return {
        "film": {"name": "dua-reel-v3"},
        "stages": stages,
        "approvals": approvals,
        "bible": {
            "characters": characters,
            "locations": locations,
            "shots": [{"id": shot, "character": character,
                       "location": location}
                      for shot, character, location in shots],
            "continuity": [
                {"shot": "S01",
                 "decision": "the braid stays over the right "
                 "shoulder in every shot"}],
            "issues": [
                {"text": "check the mosque minaret against "
                 "the reference",
                 "shot": "S02", "open": True}],
            "next_step": "approve the sound direction, then "
            "set up the generator"},
        "checkpoint": {
            "text": "dua-reel-v3 — screenplay rev 1, Visual "
            "Bible rev 1, storyboard rev 1 approved; next: "
            "sound direction",
            "copies": True},
        "accepted": []}


def good_project_bible():
    """Nine stages in order, three separate approvals at
    revision 1, two anchored characters, two anchored
    locations, three shots, one continuity decision, one open
    issue pinned to a shot, a next safe step and a copyable
    checkpoint. 0 findings, project_bible_ready=True, SHIPS."""
    plan = project_bible_plan(_project_bible_probe())
    return {"plan": plan}


def bad_project_bible():
    """Twelve errors + one warning: no film name, the sound
    stage missing, deliver before review, an unknown "colour"
    stage, the discovery stage twice, the screenplay done
    with no approval, generate done before the approvals,
    the boy with no anchor, shot S03 naming an undeclared
    "elder", shot S02 twice, a continuity decision naming
    shot S09, and no checkpoint text — plus a warning for a
    checkpoint not marked copyable. BLOCKED."""
    d = _project_bible_probe()
    d["film"] = {"name": ""}
    stages = [dict(s) for s in d["stages"]
              if s["stage"] != "sound"]
    stages[6], stages[7] = stages[7], stages[6]
    stages.append({"stage": "colour", "status": "done"})
    stages.append({"stage": "discovery", "status": "done"})
    d["stages"] = [{"stage": s["stage"], "status": "done"}
                   for s in stages]
    d["approvals"] = [a for a in d["approvals"]
                      if a["stage"] != "screenplay"]
    d["bible"]["characters"][1]["anchor"] = ""
    d["bible"]["shots"][2]["character"] = "elder"
    d["bible"]["shots"].append(
        {"id": "S02", "character": "boy",
         "location": "mosque"})
    d["bible"]["continuity"] = [
        {"shot": "S09",
         "decision": "the braid stays over the right "
         "shoulder"}]
    d["checkpoint"] = {"text": "", "copies": False}
    plan = project_bible_plan(d)
    return {"plan": plan}


def warn_project_bible():
    """Two warnings, still ships: the home anchor is "at
    home" — a 7-character stub — and the open issue names no
    shot. project_bible_ready=True."""
    d = _project_bible_probe()
    d["bible"]["locations"][0]["anchor"] = "at home"
    d["bible"]["issues"][0]["shot"] = None
    plan = project_bible_plan(d)
    return {"plan": plan}


def _audio_health_measure(amplitude_l, amplitude_r, sr=48000,
                          duration_s=2.0):
    """Synthesise a stereo sine mix and measure it: render the
    samples, then derive loudness, true peak, clipped count, DC
    offset, longest silence and stereo balance from the samples
    themselves — never hand-declared. Loudness is an RMS-based
    estimate with the standard +0.7 dB K-weighting offset for a
    midband tone, not a full BS.1770 meter; the gate judges the
    declared number. A 50 ms fade at each end keeps the tone
    from starting or ending on a click."""
    n = int(sr * duration_s)
    fade = int(0.05 * sr)
    left = []
    right = []
    for i in range(n):
        t = i / sr
        ramp = min(1.0, i / fade, (n - 1 - i) / fade)
        wave = math.sin(2.0 * math.pi * 440.0 * t)
        left.append(amplitude_l * ramp * wave)
        right.append(amplitude_r * ramp * wave)

    def _stats(samples):
        total = len(samples)
        mean = sum(samples) / total
        rms = math.sqrt(sum(v * v for v in samples) / total)
        peak = max(abs(v) for v in samples)
        clipped = sum(1 for v in samples if abs(v) >= 0.999)
        longest = 0
        run = 0
        for v in samples:
            if abs(v) < 0.001:
                run += 1
                longest = max(longest, run)
            else:
                run = 0
        return {"rms": rms, "peak": peak, "clipped": clipped,
                "mean": mean,
                "longest_silence_s": longest / sr}

    left_stats = _stats(left)
    right_stats = _stats(right)
    loudness = 20.0 * math.log10(left_stats["rms"]) + 0.7
    peak_db = 20.0 * math.log10(
        max(left_stats["peak"], right_stats["peak"]))
    balance = abs(20.0 * math.log10(left_stats["rms"])
                  - 20.0 * math.log10(right_stats["rms"]))
    return {"duration_s": duration_s, "sample_rate": sr,
            "channels": 2,
            "loudness_lufs": round(loudness, 2),
            "true_peak_db": round(peak_db, 2),
            "clipped_samples":
                left_stats["clipped"] + right_stats["clipped"],
            "total_samples": n,
            "dc_offset": round(
                abs((left_stats["mean"]
                     + right_stats["mean"]) / 2.0), 6),
            "longest_silence_s": round(
                max(left_stats["longest_silence_s"],
                    right_stats["longest_silence_s"]), 4),
            "stereo_balance_db": round(balance, 2)}


def _audio_health_probe():
    """The dua-reel-v3 mix, measured off a synthesised stereo
    tone: a 2.0 s 48 kHz mix at -15.04 LUFS with a -12.58 dB
    true peak, nothing clipping, no DC offset, a 0.0003 s
    silence and the channels 0.45 dB apart — plus a bounce
    re-measured from the same mix at 98% level, -15.21 LUFS,
    0.17 LU away. The gate then checks these measured numbers
    against its own loudness and peak tables, so a wrong probe
    rule is caught by the gate, not hidden by it."""
    mix = _audio_health_measure(0.235, 0.2232)
    bounce = _audio_health_measure(0.235 * 0.98, 0.2232 * 0.98)
    return {
        "film": {"name": "dua-reel-v3"},
        "mix": {"name": "dua-reel-v3 mix",
                "duration_s": mix["duration_s"],
                "sample_rate": mix["sample_rate"],
                "channels": mix["channels"]},
        "measurements": {
            "loudness_lufs": mix["loudness_lufs"],
            "true_peak_db": mix["true_peak_db"],
            "clipped_samples": mix["clipped_samples"],
            "total_samples": mix["total_samples"],
            "dc_offset": mix["dc_offset"],
            "longest_silence_s": mix["longest_silence_s"],
            "stereo_balance_db": mix["stereo_balance_db"]},
        "bounce": {"loudness_lufs": bounce["loudness_lufs"],
                   "true_peak_db": bounce["true_peak_db"]},
        "accepted": []}


def good_audio_health():
    """A measured-healthy mix: -15.04 LUFS in the publish
    band, true peak -12.58 dB, nothing clipping, no DC
    offset, no silence, channels 0.45 dB apart, and a bounce
    0.17 LU away. 0 findings, audio_health_ready=True,
    SHIPS."""
    plan = audio_health_plan(_audio_health_probe())
    return {"plan": plan}


def bad_audio_health():
    """Eight errors: loudness -11.2 LUFS outside the band,
    true peak -0.3 dB over the ceiling, 412 clipped samples,
    DC offset 0.03, a 6.5 s silence, channels 5.2 dB apart,
    and a bounce 1.8 LU away with its own peak over.
    BLOCKED."""
    d = _audio_health_probe()
    d["measurements"]["loudness_lufs"] = -11.2
    d["measurements"]["true_peak_db"] = -0.3
    d["measurements"]["clipped_samples"] = 412
    d["measurements"]["dc_offset"] = 0.03
    d["measurements"]["longest_silence_s"] = 6.5
    d["measurements"]["stereo_balance_db"] = 5.2
    d["bounce"] = {"loudness_lufs": -13.0, "true_peak_db": -0.8}
    plan = audio_health_plan(d)
    return {"plan": plan}


def warn_audio_health():
    """Two warnings, still ships: no bounce is declared, and
    a 3.0 s silence sits past the 2.0 s warning line.
    audio_health_ready=False — nothing proves the shipped
    file matches the mix."""
    d = _audio_health_probe()
    d["measurements"]["longest_silence_s"] = 3.0
    d["bounce"] = {}
    plan = audio_health_plan(d)
    return {"plan": plan}


def _word_alignment_probe():
    """The dua-reel-v3 line, aligned by an energy probe: one
    tone burst per transcript word at 16 kHz (word lengths
    from the words themselves, 0.18 s gaps, seeded noise),
    detected back by 10 ms frame energy. Each token's span
    and confidence come from the samples — confidence is the
    segment RMS against the noise floor — so the gate checks
    measured timings, not hand-declared ones. An energy
    aligner over synthetic bursts, not a speech model."""
    words = "اللهم ارزقنا نورا وهداية وسكينة".split()
    sr = 16000
    lead, gap, trail = 0.30, 0.18, 0.40
    durs = [0.22 + 0.045 * len(w) for w in words]
    total = lead + sum(durs) + gap * (len(words) - 1) + trail
    n = int(round(total * sr))
    rng = np.random.default_rng(7)
    x = rng.normal(0, 0.004, n)
    t = lead
    for i, dur in enumerate(durs):
        a, b = int(t * sr), int((t + dur) * sr)
        tt = np.arange(b - a) / sr
        env = np.sin(np.pi * np.arange(b - a) / (b - a)) ** 0.5
        x[a:b] += 0.5 * env * np.sin(
            2 * np.pi * (180 + 40 * i) * tt)
        t += dur + gap
    frame = sr // 100
    nf = n // frame
    rms = np.sqrt((x[:nf * frame].reshape(nf, frame) ** 2)
                  .mean(axis=1))
    on = rms > 0.08
    segs = []
    i = 0
    while i < nf:
        if on[i]:
            j = i
            while j < nf and on[j]:
                j += 1
            segs.append((i, j))
            i = j
        else:
            i += 1
    assert len(segs) == len(words), segs
    noise = float(np.median(rms[~on]))
    tokens = []
    for word, (a, b) in zip(words, segs):
        seg_rms = float(np.sqrt(
            (x[a * frame:b * frame] ** 2).mean()))
        conf = min(0.99, seg_rms / (seg_rms + 3 * noise))
        tokens.append({"text": word,
                       "start_s": round(a / 100, 3),
                       "end_s": round(b / 100, 3),
                       "confidence": round(conf, 3)})
    return {
        "film": {"name": "dua-reel-v3"},
        "transcript": " ".join(words),
        "language": "ar",
        "audio": {"duration_s": round(total, 3)},
        "aligner": {"name": "energy-probe",
                    "sample_rate": sr},
        "tokens": tokens,
        "accepted": []}


def good_word_alignment():
    """A measured alignment: 5 Arabic words aligned by the
    energy probe, mean confidence 0.96, no gaps past the
    line, speech covering the audio. 0 findings,
    word_alignment_ready=True, SHIPS."""
    plan = word_alignment_plan(_word_alignment_probe())
    return {"plan": plan}


def bad_word_alignment():
    """Eight errors and one warning: no language, an 8000 Hz
    aligner rate, a token starting before the audio, a token
    whose text is not the transcript word, an overlap, a
    confidence of 1.4, a 6 s silence gap, and a last token
    ending past the audio — plus one token at 0.42
    confidence. BLOCKED."""
    d = _word_alignment_probe()
    d["language"] = ""
    d["aligner"]["sample_rate"] = 8000
    d["tokens"][0]["start_s"] = -0.2
    d["tokens"][0]["confidence"] = 0.42
    d["tokens"][1]["text"] = "اعطنا"
    d["tokens"][2]["start_s"] = round(
        d["tokens"][1]["end_s"] - 0.1, 3)
    d["tokens"][3]["confidence"] = 1.4
    start = round(d["tokens"][3]["end_s"] + 6.0, 3)
    d["tokens"][4]["start_s"] = start
    d["tokens"][4]["end_s"] = round(start + 0.48, 3)
    plan = word_alignment_plan(d)
    return {"plan": plan}


def warn_word_alignment():
    """Two warnings, still ships: a 3.0 s silence gap before
    the last word, and one token at 0.45 confidence dragging
    the mean to 0.86 — under the 0.90 ready line, so
    word_alignment_ready=False."""
    d = _word_alignment_probe()
    shift = 2.81
    d["tokens"][4]["start_s"] = round(
        d["tokens"][4]["start_s"] + shift, 3)
    d["tokens"][4]["end_s"] = round(
        d["tokens"][4]["end_s"] + shift, 3)
    d["audio"]["duration_s"] = round(
        d["audio"]["duration_s"] + shift, 3)
    d["tokens"][1]["confidence"] = 0.45
    plan = word_alignment_plan(d)
    return {"plan": plan}


def _loudnorm_job_probe():
    """A quiet dua-reel-v3 mix, measured and normalised by a
    probe: a 4 s stereo tone with a slow swell at 48 kHz,
    loudness from RMS with the +0.7 dB K-weighting offset
    (the audio-health probe's estimate, not a full BS.1770
    meter), loudness range from 400 ms segment loudness,
    then the linear gain applied to the samples and the
    output re-measured. Every number in the job record
    comes from the samples."""
    sr = 48000
    n = 4 * sr
    t = np.arange(n) / sr
    env = 0.75 + 0.25 * np.sin(2 * np.pi * 0.25 * t)
    mono = 0.12 * env * np.sin(2 * np.pi * 220 * t)
    x = np.stack([mono, 0.92 * mono], axis=1)

    def measure(samples):
        rms = float(np.sqrt((samples ** 2).mean()))
        loud = 20 * np.log10(rms) + 0.7
        peak = 20 * np.log10(float(np.abs(samples).max()))
        seg = sr * 2 // 5
        count = len(samples) // seg
        seg_loud = []
        for i in range(count):
            part = samples[i * seg:(i + 1) * seg]
            seg_loud.append(
                20 * np.log10(float(np.sqrt(
                    (part ** 2).mean()))) + 0.7)
        lra = float(np.percentile(seg_loud, 95)
                    - np.percentile(seg_loud, 10))
        return loud, peak, lra

    input_i, input_tp, input_lra = measure(x)
    target_lufs, target_tp = -14.0, -1.5
    gain = round(target_lufs - input_i, 2)
    y = x * (10 ** (gain / 20))
    out_lufs, out_tp, _ = measure(y)
    return {
        "film": {"name": "dua-reel-v3"},
        "source": {"name": "dua_mix.wav", "duration_s": 4.0,
                   "sample_rate": sr, "channels": 2},
        "target": {"lufs": target_lufs,
                   "true_peak_db": target_tp, "lra": 11.0},
        "measured": {"input_i": round(input_i, 2),
                     "input_tp": round(input_tp, 2),
                     "input_lra": round(input_lra, 2),
                     "input_thresh": round(input_i - 10, 2)},
        "decision": {"mode": "linear", "gain_db": gain,
                     "reason": ""},
        "output": {"name": "dua_mix_norm.wav",
                   "measured_lufs": round(out_lufs, 2),
                   "true_peak_db": round(out_tp, 2)},
        "status": "normalized",
        "accepted": []}


def good_loudnorm_job():
    """A measured linear job: quiet mix measured by the
    probe, linear gain to -14 LUFS, output re-measured on
    target. 0 findings, loudnorm_job_ready=True, SHIPS."""
    plan = loudnorm_job_plan(_loudnorm_job_probe())
    return {"plan": plan}


def bad_loudnorm_job():
    """Seven errors: an 8000 Hz six-channel source, a
    -0.5 dBTP ceiling with no codec headroom, a skip
    claimed for an input nowhere near target, a 3 dB
    gain on that skip, a shipped output that is not the
    input, and a status that says normalized. BLOCKED."""
    d = _loudnorm_job_probe()
    d["source"]["sample_rate"] = 8000
    d["source"]["channels"] = 6
    d["target"]["true_peak_db"] = -0.5
    d["decision"] = {"mode": "skip", "gain_db": 3.0,
                     "reason": ""}
    d["output"] = {"name": "dua_mix_norm.wav",
                   "measured_lufs": -10.0,
                   "true_peak_db": -1.0}
    plan = loudnorm_job_plan(d)
    return {"plan": plan}


def warn_loudnorm_job():
    """Two warnings, still ships: dynamic mode although
    linear keeps the peak in bounds, and an output 0.7 LU
    off target — past the 0.5 verified line, so
    loudnorm_job_ready=False."""
    d = _loudnorm_job_probe()
    d["decision"] = {"mode": "dynamic",
                     "gain_db": d["decision"]["gain_db"],
                     "reason": "operator habit"}
    d["output"]["measured_lufs"] = round(
        d["target"]["lufs"] - 0.7, 2)
    plan = loudnorm_job_plan(d)
    return {"plan": plan}


def _tiled_upscale_probe():
    """A 180x240 frame upscaled x2 in 64px tiles with a
    10px pad, measured by a probe: a synthesised gradient
    frame with a disc, a diagonal and a box is upscaled
    whole and tile by tile (each tile borrows its pad
    from the neighbours, then only its core is pasted),
    the seam difference is measured on the tile-boundary
    lines against the whole-frame upscale, and coverage
    is counted pixel by pixel. Every number in the job
    record comes from the pixels. Lanczos, not a neural
    model — the contract is what is being proven."""
    width, height, scale, tile, pad = 180, 240, 2, 64, 10
    xs = np.linspace(30, 220, width)[None, :].repeat(height, 0)
    ys = np.linspace(200, 40, height)[:, None].repeat(width, 1)
    arr = np.stack([xs, ys, (xs + ys) / 2], axis=2)
    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    draw.ellipse([50, 70, 130, 150], fill=(220, 60, 60))
    draw.line([0, height, width, 0], fill=(255, 255, 0),
              width=3)
    draw.rectangle([120, 180, 170, 225], outline=(0, 0, 0),
                   width=3)
    whole = img.resize((width * scale, height * scale),
                       Image.LANCZOS)
    out = Image.new("RGB", (width * scale, height * scale))
    cover = np.zeros((height * scale, width * scale), bool)
    tiles = 0
    for ty in range(0, height, tile):
        for tx in range(0, width, tile):
            tiles += 1
            cx1, cy1 = min(tx + tile, width), min(ty + tile,
                                                  height)
            ex0, ey0 = max(tx - pad, 0), max(ty - pad, 0)
            ex1 = min(cx1 + pad, width)
            ey1 = min(cy1 + pad, height)
            crop = img.crop((ex0, ey0, ex1, ey1)).resize(
                ((ex1 - ex0) * scale, (ey1 - ey0) * scale),
                Image.LANCZOS)
            core = crop.crop(((tx - ex0) * scale,
                              (ty - ey0) * scale,
                              (cx1 - ex0) * scale,
                              (cy1 - ey0) * scale))
            out.paste(core, (tx * scale, ty * scale))
            cover[ty * scale:cy1 * scale,
                  tx * scale:cx1 * scale] = True
    diff = np.abs(np.asarray(out, dtype=int)
                  - np.asarray(whole, dtype=int))
    seam = 0
    for bx in range(tile, width, tile):
        seam = max(seam, int(diff[:, bx * scale].max()))
    for by in range(tile, height, tile):
        seam = max(seam, int(diff[by * scale].max()))
    return {
        "film": {"name": "dua-reel-v3"},
        "source": {"name": "frame_0001.png", "width": width,
                   "height": height},
        "model": {"name": "lanczos-probe", "scale": scale},
        "tiling": {"tile": tile, "tile_pad": pad,
                   "pre_pad": 0},
        "output": {"name": "frame_0001_x2.png",
                   "width": width * scale,
                   "height": height * scale},
        "measured": {"tiles": tiles,
                     "seam_max": float(seam),
                     "uncovered_pixels": int((~cover).sum())},
        "status": "completed", "accepted": []}


def good_tiled_upscale():
    """A measured tiled job: 12 tiles, pad 10, seams
    measured invisible, no pixel uncovered. 0 findings,
    tiled_upscale_ready=True, SHIPS."""
    plan = tiled_upscale_plan(_tiled_upscale_probe())
    return {"plan": plan}


def bad_tiled_upscale():
    """Seven errors: no model named, output not source x
    scale, a pad over half the tile, 9 tiles measured
    where 12 are needed, a broken seam, 120 uncovered
    pixels, and a failed status. BLOCKED."""
    d = _tiled_upscale_probe()
    d["model"]["name"] = ""
    d["output"]["width"] = 300
    d["tiling"]["tile_pad"] = 40
    d["measured"] = {"tiles": 9, "seam_max": 24.0,
                     "uncovered_pixels": 120}
    d["status"] = "failed"
    plan = tiled_upscale_plan(d)
    return {"plan": plan}


def warn_tiled_upscale():
    """Two warnings, still ships: a 4px pad and a seam
    difference of 4.0 — past the invisible line, so
    tiled_upscale_ready=False."""
    d = _tiled_upscale_probe()
    d["tiling"]["tile_pad"] = 4
    d["measured"]["seam_max"] = 4.0
    plan = tiled_upscale_plan(d)
    return {"plan": plan}

def _palette_probe():
    """A night-gold palette measured off a synthesised
    frame: horizontal bands painted in exactly the
    declared shares (ink 55%, cream/ember/sea 15% each
    on a 200x200 frame), then counted pixel by pixel.
    Every measured share comes from the pixels."""
    colors = [
        {"name": "ink", "hex": "#101820",
         "role": "background", "share": 0.55},
        {"name": "cream", "hex": "#F5EFE0",
         "role": "text", "share": 0.15},
        {"name": "ember", "hex": "#E67E22",
         "role": "accent", "share": 0.15},
        {"name": "sea", "hex": "#2E86AB",
         "role": "secondary", "share": 0.15}]
    width = height = 200
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    y = 0
    for c in colors:
        rows = int(round(c["share"] * height))
        rgb = tuple(int(c["hex"][i:i + 2], 16)
                    for i in (1, 3, 5))
        draw.rectangle([0, y, width, y + rows], fill=rgb)
        y += rows
    arr = np.asarray(img).reshape(-1, 3)
    measured = {}
    for c in colors:
        rgb = np.array([int(c["hex"][i:i + 2], 16)
                        for i in (1, 3, 5)])
        measured[c["name"]] = float(
            (arr == rgb).all(axis=1).mean())
    return {"film": {"name": "dua-reel-v3"},
            "palette": {"name": "night-gold",
                        "colors": colors},
            "measured": measured, "accepted": []}


def good_palette():
    """Measured night-gold: closest OKLab pair 0.28,
    text 15.6:1, accent 6.3:1, spread 0.75, measured
    shares exact. 0 findings, palette_ready=True."""
    return {"plan": palette_plan(_palette_probe())}


def bad_palette():
    """Seven errors: no palette name, an unknown role,
    shares summing to 0.8, ink/soot 0.013 apart in
    OKLab, text 1.6:1, accent 1.0:1, flat lightness
    spread 0.13. BLOCKED."""
    d = {"film": {"name": "dua-reel-v3"},
         "palette": {"name": "", "colors": [
             {"name": "ink", "hex": "#202020",
              "role": "background", "share": 0.4},
             {"name": "grey", "hex": "#404040",
              "role": "text", "share": 0.2},
             {"name": "soot", "hex": "#232323",
              "role": "accent", "share": 0.1},
             {"name": "mud", "hex": "#303030",
              "role": "glow", "share": 0.1}]},
         "measured": {"ink": 0.4, "grey": 0.2,
                      "soot": 0.1, "mud": 0.1},
         "accepted": []}
    return {"plan": palette_plan(d)}


def warn_palette():
    """Two warnings, still ships: ink measures 4 points
    under its declared share and ember 4 over — drift,
    so palette_ready=False."""
    d = _palette_probe()
    d["measured"] = dict(d["measured"], ink=0.51,
                         ember=0.19)
    return {"plan": palette_plan(d)}


def _draw_palette_sheet(good, bad):
    """Swatches with role/share, one checklist row per
    guarantee, the OKLab/contrast facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - OKLab distinct, readable, SHIPS"),
             (bad, "BAD - 7 palette errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = palette_check(plan)
        y = 44
        d.text((ox + 16, y),
               _replay_clip("film: %s, palette: %s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               plan["palette"]["name"]
                               or "unnamed"), 62),
               fill=(40, 40, 40))
        y += 28
        for c in plan["palette"]["colors"]:
            try:
                rgb = tuple(int(c["hex"][k:k + 2], 16)
                            for k in (1, 3, 5))
            except (TypeError, ValueError):
                rgb = (128, 128, 128)
            d.rectangle([ox + 16, y, ox + 76, y + 26],
                        fill=rgb, outline=(90, 90, 90))
            d.text((ox + 86, y + 4),
                   _replay_clip(
                       "%s %s %s share %s measured %s"
                       % (c["name"], c["hex"], c["role"],
                          c["share"],
                          plan["measured"].get(c["name"])),
                       58), fill=(40, 40, 40))
            y += 34
        y += 6
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in PALETTE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("closest OKLab pair: %s"
                            % (facts["closest_pair"],), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip("contrast text %.2f accent %.2f, "
                            "spread %.3f"
                            % (facts["contrasts"].get(
                                "text", 0),
                               facts["contrasts"].get(
                                   "accent", 0),
                               facts["lightness_spread"]
                               or 0), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "palette_ready=%s" % result["palette_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet


def _stitch_probe():
    """A rooftop plate stitched from three overlapping
    crops of a synthesised 1200x400 panorama: each source
    is a 600px crop, consecutive crops overlap 300px
    (50%), the plate is rebuilt by linear blending across
    each overlap, and the seam difference is measured
    pixel by pixel against the original plate."""
    width, height = 1200, 400
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for x in range(width):
        t = x / width
        draw.line([(x, 0), (x, height)],
                  fill=(int(16 + 60 * t), int(24 + 40 * t),
                        int(40 + 90 * (1 - t))))
    draw.ellipse([180, 60, 300, 180], fill=(230, 126, 34))
    draw.rectangle([520, 220, 760, 360], fill=(245, 239, 224))
    draw.ellipse([900, 80, 1060, 240], fill=(46, 134, 171))
    original = np.asarray(img).astype(float)
    places = [("left", 0), ("mid", 300), ("right", 600)]
    canvas = np.zeros_like(original)
    weight = np.zeros((height, width))
    for name, x0 in places:
        crop = original[:, x0:x0 + 600]
        ramp = np.ones(600)
        ramp[:64] = np.linspace(0, 1, 64)
        ramp[-64:] = np.linspace(1, 0, 64)
        if x0 == 0:
            ramp[:64] = 1
        if x0 == 600:
            ramp[-64:] = 1
        canvas[:, x0:x0 + 600] += crop * ramp[None, :, None]
        weight[:, x0:x0 + 600] += ramp[None, :]
    canvas = canvas / np.maximum(weight, 1e-9)[:, :, None]
    seams = []
    for (n1, x1), (n2, x2) in zip(places, places[1:]):
        band = slice(x2, x1 + 600)
        diff = float(np.abs(canvas[:, band]
                            - original[:, band]).mean())
        seams.append({"between": [n1, n2],
                      "reproj_error_px": 0.0,
                      "seam_diff": diff,
                      "blend_width_px": 64})
    return {"film": {"name": "dua-reel-v3"},
            "panorama": {"name": "rooftop-plate",
                         "width": width, "height": height},
            "sources": [{"name": name, "x": x0, "y": 0,
                         "width": 600, "height": height}
                        for name, x0 in places],
            "seams": seams,
            "measured": {"status": "completed"},
            "accepted": []}


def good_stitch():
    """Three crops, 50% overlap, seam difference measured
    off the real blend (~0), coverage 100%.
    0 findings, stitch_ready=True."""
    return {"plan": stitch_plan(_stitch_probe())}


def bad_stitch():
    """Seven errors: no panorama name, a source leaving
    the plate, 13.3% overlap, 5 px reprojection error,
    seam difference 20, 2 px blend, failed job. BLOCKED."""
    d = {"film": {"name": "dua-reel-v3"},
         "panorama": {"name": "", "width": 1000,
                      "height": 400},
         "sources": [
             {"name": "left", "x": 0, "y": 0,
              "width": 600, "height": 400},
             {"name": "right", "x": 520, "y": 0,
              "width": 600, "height": 400}],
         "seams": [{"between": ["left", "right"],
                    "reproj_error_px": 5.0,
                    "seam_diff": 20.0,
                    "blend_width_px": 2}],
         "measured": {"status": "failed"},
         "accepted": []}
    return {"plan": stitch_plan(d)}


def warn_stitch():
    """Two warnings, still ships: 21.9% overlap and a
    seam difference of 6 — past the invisible lines, so
    stitch_ready=False."""
    d = _stitch_probe()
    d["sources"] = [
        {"name": "left", "x": 0, "y": 0,
         "width": 700, "height": 400},
        {"name": "right", "x": 560, "y": 0,
         "width": 640, "height": 400}]
    d["seams"] = [{"between": ["left", "right"],
                   "reproj_error_px": 0.5,
                   "seam_diff": 6.0,
                   "blend_width_px": 64}]
    return {"plan": stitch_plan(d)}


def _draw_stitch_sheet(good, bad):
    """Source placements on the plate, one checklist row
    per guarantee, the coverage/overlap/seam facts, then
    findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - measured seams, SHIPS"),
             (bad, "BAD - 7 stitch errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = stitch_check(plan)
        y = 44
        pano = plan["panorama"]
        d.text((ox + 16, y),
               _replay_clip("film: %s, panorama: %s %sx%s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               pano["name"] or "unnamed",
                               pano["width"], pano["height"]),
                            62),
               fill=(40, 40, 40))
        y += 28
        scale = (panel_w - 32) / max(pano["width"] or 1, 1)
        plate_h = max(40, int((pano["height"] or 0) * scale))
        d.rectangle([ox + 16, y, ox + panel_w - 16,
                     y + plate_h], outline=(90, 90, 90))
        colours = [(230, 126, 34), (46, 134, 171),
                   (46, 160, 67), (190, 40, 40)]
        for j, s in enumerate(plan["sources"]):
            x0 = ox + 16 + int((s["x"] or 0) * scale)
            x1 = ox + 16 + int(((s["x"] or 0)
                                + (s["width"] or 0)) * scale)
            d.rectangle([x0, y + 4 + j * 14,
                         min(x1, ox + panel_w - 16),
                         y + 16 + j * 14],
                        fill=colours[j % len(colours)])
            d.text((x0 + 4, y + 5 + j * 14),
                   str(s["name"]), fill=(255, 255, 255))
        y += plate_h + 12
        for s in plan["seams"]:
            d.text((ox + 16, y),
                   _replay_clip(
                       "seam %s reproj %s diff %s blend %s"
                       % ("/".join(s["between"]),
                          s["reproj_error_px"],
                          round(s["seam_diff"], 3)
                          if isinstance(s["seam_diff"],
                                        (int, float))
                          else s["seam_diff"],
                          s["blend_width_px"]), 62),
                   fill=(40, 40, 40))
            y += 22
        y += 6
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in STITCH_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("coverage %s, min overlap %s"
                            % (facts["coverage"],
                               facts["min_overlap"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip("worst reproj %s, worst seam "
                            "diff %s, min blend %s"
                            % (facts["worst_reproj_px"],
                               facts["worst_seam_diff"],
                               facts["min_blend_px"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "stitch_ready=%s" % result["stitch_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet


def _svg_export_probe():
    """A dua-reel ornament SVG optimised for real: comments,
    editor metadata and pretty-print whitespace stripped by
    regex (the removeComments / removeMetadata /
    cleanupAttrs idea), then bytes, element count, ids,
    referenced ids, texts and viewBox measured off both
    versions. Geometry attributes are untouched, so the
    rendered difference is 0 by construction -- the path
    data is byte-identical before and after."""
    import re as _re
    before_svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!-- exported from the ornament editor, do not edit -->\n'
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 200 200" width="200" height="200">\n'
        '  <metadata>\n'
        '    <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/'
        '22-rdf-syntax-ns#">\n'
        '      <rdf:Description rdf:about="">\n'
        '        <dc:title xmlns:dc="http://purl.org/dc/'
        'elements/1.1/">rooftop ornament</dc:title>\n'
        '      </rdf:Description>\n'
        '    </rdf:RDF>\n'
        '  </metadata>\n'
        '  <defs>\n'
        '    <linearGradient id="gold" x1="0" y1="0" '
        'x2="1" y2="1">\n'
        '      <stop offset="0" stop-color="#f2c14e"/>\n'
        '      <stop offset="1" stop-color="#b8860b"/>\n'
        '    </linearGradient>\n'
        '  </defs>\n'
        '  <!-- the crescent -->\n'
        '  <path id="crescent" fill="url(#gold)" '
        'd="M100 20 A80 80 0 1 0 100 180 A64 64 0 1 1 '
        '100 20 Z"/>\n'
        '  <circle id="star" cx="140" cy="60" r="10" '
        'fill="#f2c14e"/>\n'
        '  <circle cx="40" cy="40" r="3" fill="#f2c14e"/>\n'
        '  <circle cx="70" cy="30" r="2" fill="#f2c14e"/>\n'
        '  <circle cx="160" cy="110" r="3" fill="#f2c14e"/>\n'
        '  <circle cx="30" cy="120" r="2" fill="#f2c14e"/>\n'
        '  <circle cx="120" cy="150" r="2" fill="#f2c14e"/>\n'
        '  <circle cx="170" cy="160" r="3" fill="#f2c14e"/>\n'
        '  <text id="caption" x="100" y="195" '
        'text-anchor="middle">dua</text>\n'
        '</svg>\n')
    after_svg = _re.sub(r"<!--.*?-->", "", before_svg,
                        flags=_re.S)
    after_svg = _re.sub(r"<metadata>.*?</metadata>", "",
                        after_svg, flags=_re.S)
    after_svg = _re.sub(r"<\?xml.*?\?>", "", after_svg)
    after_svg = _re.sub(r">\s+<", "><", after_svg).strip()

    def measure(svg_text):
        return {
            "bytes": len(svg_text.encode("utf-8")),
            "elements": len(_re.findall(r"<[a-zA-Z]", svg_text)),
            "view_box": _re.search(
                r'viewBox="([^"]+)"', svg_text).group(1),
            "ids": _re.findall(r'id="([^"]+)"', svg_text),
            "referenced_ids": _re.findall(
                r"url\(#([^)]+)\)", svg_text),
            "texts": _re.findall(
                r"<text[^>]*>([^<]+)</text>", svg_text)}

    before = measure(before_svg)
    after = measure(after_svg)
    path_before = _re.search(r'd="([^"]+)"', before_svg).group(1)
    path_after = _re.search(r'd="([^"]+)"', after_svg).group(1)
    assert path_before == path_after
    return {"film": {"name": "dua-reel-v3"},
            "svg": {"name": "rooftop-ornament",
                    "view_box": before["view_box"]},
            "plugins": ["removeDoctype", "removeXMLProcInst",
                        "removeComments", "removeMetadata",
                        "cleanupAttrs"],
            "before": before, "after": after,
            "measured": {"render_diff": 0.0,
                         "status": "completed"},
            "accepted": []}


def good_svg_export():
    """Real regex optimisation, savings measured off both
    strings, viewBox/ids/texts preserved, render diff 0.
    0 findings, svg_export_ready=True."""
    return {"plan": svg_export_plan(_svg_export_probe())}


def bad_svg_export():
    """Seven errors: no SVG name, no plugins named, file
    grew, viewBox changed, referenced gradient id gone,
    caption text eaten, render difference 9. BLOCKED."""
    d = _svg_export_probe()
    d["svg"]["name"] = ""
    d["plugins"] = []
    d["after"] = dict(d["after"],
                      bytes=d["before"]["bytes"] + 50,
                      view_box="0 0 100 100",
                      ids=["crescent", "star", "caption"],
                      texts=[])
    d["measured"] = {"render_diff": 9.0,
                     "status": "completed"}
    return {"plan": svg_export_plan(d)}


def warn_svg_export():
    """Two warnings, still ships: only 7% saved and a
    rendered difference of 2 — past the invisible lines,
    so svg_export_ready=False."""
    d = _svg_export_probe()
    d["after"] = dict(
        d["after"],
        bytes=int(d["before"]["bytes"] * 0.93))
    d["measured"] = {"render_diff": 2.0,
                     "status": "completed"}
    return {"plan": svg_export_plan(d)}


def _draw_svg_export_sheet(good, bad):
    """Before/after byte bars, one checklist row per
    guarantee, the savings/preservation facts, then
    findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - measured savings, SHIPS"),
             (bad, "BAD - 7 svg-export errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = svg_export_check(plan)
        y = 44
        d.text((ox + 16, y),
               _replay_clip("film: %s, svg: %s viewBox %s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               plan["svg"]["name"]
                               or "unnamed",
                               plan["svg"]["view_box"]),
                            62),
               fill=(40, 40, 40))
        y += 28
        d.text((ox + 16, y),
               _replay_clip("plugins: %s"
                            % (", ".join(plan["plugins"])
                               or "none"), 62),
               fill=(40, 40, 40))
        y += 28
        biggest = max(plan["before"]["bytes"] or 1,
                      plan["after"]["bytes"] or 1)
        for label, side, colour in (
                ("before", plan["before"], (120, 120, 120)),
                ("after", plan["after"], (46, 134, 171))):
            bar_w = int((panel_w - 140)
                        * (side["bytes"] or 0) / biggest)
            d.text((ox + 16, y), label, fill=(40, 40, 40))
            d.rectangle([ox + 80, y, ox + 80 + bar_w, y + 16],
                        fill=colour)
            d.text((ox + 86 + bar_w, y),
                   "%s B" % side["bytes"], fill=(40, 40, 40))
            y += 24
        y += 6
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in SVG_EXPORT_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("savings %s, bytes saved %s"
                            % (round(facts["savings_fraction"],
                                     3)
                               if facts["savings_fraction"]
                               is not None else None,
                               facts["bytes_saved"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip("render diff %s, missing ids %s, "
                            "plugins %s"
                            % (facts["render_diff"],
                               facts["missing_referenced_ids"],
                               facts["plugin_count"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "svg_export_ready=%s"
               % result["svg_export_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet



def bad_arabic_shaping():
    """The same set with two lies planted: سلام is expected to shape
    to a single form, and the 20-char wrap is expected to take three
    lines: 2 errors, joining-form + line-break-count."""
    words = [dict(p, forms=set(p["forms"]))
             for p in ARABIC_SHAPING_WORD_PROBES]
    words[0] = dict(words[0], forms=frozenset({0xFEB3}))
    breaks = [dict(p, lines=list(p["lines"]))
              for p in ARABIC_SHAPING_LINE_BREAK_PROBES]
    breaks[0] = dict(breaks[0],
                     lines=["السلام عليكم ورحمة", "الله", "وبركاته"])
    return arabic_shaping_conformance_plan(word_probes=words,
                                           line_break_probes=breaks)


def _shot_frame_good_draw(t):
    """A sunrise disc over a gradient: a pure function of ``t`` --
    the same ``t`` always draws the same 160x90 frame."""
    width, height = 160, 90
    x = np.arange(width, dtype=np.float64)
    grad = np.tile((20.0 + 180.0 * x / (width - 1)).astype(np.uint8),
                   (height, 1))
    frame = np.stack([grad, (grad * 0.6).astype(np.uint8),
                      (255 - grad).astype(np.uint8)], axis=2)
    cx = 20.0 + 120.0 * (float(t) / 2.0)
    yy, xx = np.mgrid[0:height, 0:width]
    disc = (xx - cx) ** 2 + (yy - 45.0) ** 2 <= 18.0 ** 2
    frame[disc] = (220, 60, 60)
    return frame


def _make_bad_shot_draw():
    """A draw that breaks the contract twice: frames are 80 rows
    tall instead of the declared 90, and every call returns a
    different flat grey (a call counter, not ``t``). The counter
    makes the failure deterministic across runs -- the sequence of
    values is fixed by the call order, so the proof artifacts are
    byte-identical in every tree."""
    calls = [0]

    def draw(t):
        calls[0] += 1
        return np.full((80, 160, 3), calls[0] % 256, dtype=np.uint8)

    return draw


def good_shot_frame_contract():
    """The sunrise-disc shot under its contract: 160x90 at 30 fps,
    2.0 s, 5 probes -- every probe passes, the shot ships."""
    plan = shot_frame_contract_plan("sunrise-disc", 2.0, fps=30,
                                    width=160, height=90, probes=5,
                                    seed=0, draw_name="sunrise_disc")
    return {"plan": plan, "draw": _shot_frame_good_draw,
            "cold_draw": lambda t: _shot_frame_good_draw(t)}


def bad_shot_frame_contract():
    """The same contract with a draw that returns 80-row frames and
    a different grey on every call: 5 frame-geometry errors + 4
    frame-nondeterministic errors (G1/G2/G3/G4)."""
    plan = shot_frame_contract_plan("sunrise-disc", 2.0, fps=30,
                                    width=160, height=90, probes=5,
                                    seed=0, draw_name="sunrise_disc")
    return {"plan": plan, "draw": _make_bad_shot_draw(),
            "cold_draw": _make_bad_shot_draw()}


def good_surface_detail_bible():
    """The two characters under their detail bible: 6 surfaces, each
    with base colour, texture pass and edge treatment, and swatches
    sampled from the render that match the bible exactly."""
    plan = surface_detail_bible_plan("two-characters",
                                     TWO_CHARACTER_SURFACES)
    swatches = {s["name"]: tuple(s["base"])
                for s in TWO_CHARACTER_SURFACES}
    return {"plan": plan, "swatches": swatches}


def bad_surface_detail_bible():
    """The same bible with a render that forgot the red boots, dyed
    the maroon scarf bright red, and drew an unlisted background:
    2 errors + 1 warning."""
    plan = surface_detail_bible_plan("two-characters",
                                     TWO_CHARACTER_SURFACES)
    swatches = {s["name"]: tuple(s["base"])
                for s in TWO_CHARACTER_SURFACES}
    del swatches["girl-boots"]
    swatches["boy-scarf"] = (255, 0, 0)
    swatches["background"] = (245, 243, 238)
    return {"plan": plan, "swatches": swatches}


def good_gait():
    """A gait-solved walk: leg 100, stride 60, 2 steps/s -- the
    solver samples 41 phases and every one passes."""
    return {"plan": gait_solver_plan()}


def bad_gait():
    """The same walk with a broken solver's output: one sample's
    foot under the floor, one foot pitched -60 deg, one knee locked
    at 0 deg flex: 3 errors."""
    plan = gait_solver_plan()
    samples = [gait_solve(plan, ph)
               for ph in (0.0, 0.25, 0.5, 0.75)]
    bad = copy.deepcopy(samples)
    foot = bad[0]["legs"]["left"]["foot"]
    bad[0]["legs"]["left"]["foot"] = (foot[0], -5.0)
    bad[1]["legs"]["left"]["pitch_deg"] = -60.0
    bad[2]["legs"]["left"]["knee_flex_deg"] = 0.0
    return {"plan": plan, "samples": bad}


def _picture_sound_events():
    """Two Austerlitz events: a cannon seen firing 343 m away
    (heard exactly 1.000 s later) and a gallop 68.6 m away, 34.3 m
    to the side (heard 0.200 s later, panned halfway right)."""
    return [
        {"name": "cannon", "distance_m": 343.0, "picture_time_s": 2.0,
         "lateral_m": 0.0, "level_db": 0.0},
        {"name": "gallop", "distance_m": 68.6, "picture_time_s": 1.0,
         "lateral_m": 34.3, "level_db": -6.0},
    ]


def _picture_sound_cues(plan):
    """Cues placed exactly where the picture says: heard time, pan
    and level all copied from the plan's derived values."""
    return [{"name": event["name"],
             "heard_time_s": event["heard_time_s"],
             "pan": event["pan"],
             "level_db": event["heard_level_db"]}
            for event in plan["events"]]


def good_picture_sound():
    """Picture-derived sound placed right: the cannon's bang lands
    1.000 s after its flash, the gallop 0.200 s after its picture,
    both panned and levelled by the distance -- 0 findings."""
    plan = picture_sound_delay_plan(_picture_sound_events())
    return {"plan": plan, "cues": _picture_sound_cues(plan)}


def bad_picture_sound():
    """The same picture with a wrong mix: the cannon is heard 0.5 s
    early (on the flash, not a second later), the gallop has no cue
    at all, and a stray 'thunder' cue names no planned event:
    3 errors."""
    plan = picture_sound_delay_plan(_picture_sound_events())
    cues = [{"name": "cannon", "heard_time_s": 2.5, "pan": 0.0,
             "level_db": -50.7},
            {"name": "thunder", "heard_time_s": 0.5}]
    return {"plan": plan, "cues": cues}


def _effort_budget_elements():
    """The two characters + background + one lyric line + a moving
    camera, 4 s at 1080x1920: (2x3 + 1 + 1 + 1) x 4 = 36 CU."""
    return [{"kind": "character", "count": 2},
            {"kind": "background"},
            {"kind": "text"},
            {"kind": "camera"}]


def good_effort_budget():
    """A two-character dua shot priced at 36 CU of a 100 CU budget
    (36%) -- 0 findings, SHIPS."""
    plan = effort_budget_plan("two-characters-dua",
                              _effort_budget_elements(), duration=4.0)
    return {"plan": plan}


def bad_effort_budget():
    """A 10 s crowd finale: 3 characters + 2 effects + 4 text lines
    + camera = 180 CU against 100 (80% over), plus an unpriced
    'hologram' element counted at 0 CU: 2 errors, BLOCKED."""
    plan = effort_budget_plan(
        "crowd-finale",
        [{"kind": "character", "count": 3},
         {"kind": "effect", "count": 2},
         {"kind": "text", "count": 4},
         {"kind": "camera"},
         {"kind": "hologram"}],
        duration=10.0)
    return {"plan": plan}


def bad_oracle():
    """A rendered hero frame where 4 invariants fail: the hero is
    cut at the frame edge, a pipe blocks 38% of the hero, the
    highlights are blown, and the render never converged."""
    return render_oracle_plan(
        {"hero_in_frame": 0.93, "min_clearance_m": 0.42,
         "clipped_faces": 0, "hero_visible": 0.62,
         "occluder": "pipe",
         "y_p50": 0.41, "black_pct": 1.2, "blown_pct": 12.5,
         "nan_pixels": 0, "inf_pixels": 0,
         "sample_variance": 0.009},
        frame="hero.png")


def _draw_oracle_sheet(good, bad):
    """Telemetry table: 9 invariants per oracle run, green pass,
    red fail with the measured value that missed the line."""
    panel_w, panel_h = 540, 400
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - 9/9 invariants pass, SHIPS"),
             (bad, "BAD - 4 fail: framing, occlusion, blown, "
                   "convergence"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = render_oracle_check(plan)
        for n, (key, t, _) in enumerate(RENDER_ORACLE_INVARIANTS):
            ok = key not in result["failed"]
            y = 40 + n * 28
            colour = (46, 160, 67) if ok else (190, 40, 40)
            d.text((ox + 16, y), t, fill=(40, 40, 40))
            d.rectangle([ox + 170, y + 2, ox + 170 + 200, y + 12],
                        outline=(180, 180, 180))
            d.rectangle([ox + 170, y + 2,
                         ox + 170 + (200 if ok else 60), y + 12],
                        fill=colour)
            d.text((ox + 380, y), "PASS" if ok else "FAIL", fill=colour)
        y = 40 + 9 * 28 + 8
        d.text((ox + 16, y),
               _replay_clip(render_oracle_telemetry(plan), 78),
               fill=(40, 40, 40))
        y += 16
        if result["findings"]:
            for f in result["findings"]:
                d.text((ox + 16, y), _replay_clip(f["message"], 78),
                       fill=(190, 40, 40))
                y += 16
        else:
            d.text((ox + 16, y),
                   "No findings: the oracle refuses to fly blind "
                   "and the frame is clean.",
                   fill=(46, 160, 67))
    return sheet


_BEAT_COLOURS = ((122, 31, 43), (31, 90, 122), (46, 125, 50),
                 (176, 124, 31), (90, 60, 140), (31, 122, 110))


_KINETIC_COLOURS = {"fall": (31, 90, 122), "rise": (46, 125, 50),
                    "spin": (90, 60, 140), "grow": (176, 124, 31),
                    "freeze": (122, 31, 43), "hold": (120, 120, 120),
                    "shake": (176, 60, 90), "repeat": (31, 122, 110),
                    "stretch": (60, 90, 176), "squash": (140, 90, 31),
                    "fly": (31, 140, 140), "sink": (60, 60, 120),
                    "glow": (200, 160, 40), "drift": (90, 140, 90)}


def _kinetic_font(px):
    """Amiri Bold with RAQM shaping for Arabic word labels; None
    when no Arabic font is on this machine (labels fall back to the
    motion name only)."""
    path = None
    try:
        from living_pen.calligraphy import find_font
        path = find_font()
    except Exception:
        path = None
    if path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        for cand in (os.path.join(here, "fonts", "Amiri-Bold.ttf"),
                     "/usr/share/fonts/truetype/amiri/Amiri-Bold.ttf"):
            if os.path.exists(cand):
                path = cand
                break
    if path is None:
        return None
    try:
        return ImageFont.truetype(path, px,
                                  layout_engine=ImageFont.Layout.RAQM)
    except (OSError, AttributeError):
        return None


def _draw_mixed(d, x, y, text, font_ar, fill):
    """Draw one line that mixes Latin (default font) and Arabic
    (Amiri + RAQM) runs. An Arabic word drawn with the default font
    renders as boxes, so each run gets its own font; Arabic runs sit
    2 px higher to share the Latin baseline."""
    run, arabic = "", False
    cx = x
    for ch in text:
        is_ar = "\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f"
        if not run:
            arabic, run = is_ar, ch
        elif is_ar == arabic:
            run += ch
        else:
            _draw_mixed_run(d, cx, y, run, arabic, font_ar, fill)
            cx += _mixed_run_width(d, run, arabic, font_ar)
            arabic, run = is_ar, ch
    if run:
        _draw_mixed_run(d, cx, y, run, arabic, font_ar, fill)
    return cx


def _draw_mixed_run(d, x, y, run, arabic, font_ar, fill):
    # Measured: drawing an Arabic run at (x, y) with the RAQM font
    # puts its ink at [x, x + textlength]; the anchor is the left
    # edge, so no shift is needed.
    if arabic and font_ar is not None:
        d.text((x, y - 2), run, font=font_ar, fill=fill)
    elif arabic:
        d.text((x, y), "[...]", fill=fill)
    else:
        d.text((x, y), run, fill=fill)


def _mixed_run_width(d, run, arabic, font_ar):
    if arabic and font_ar is not None:
        return d.textlength(run, font=font_ar)
    if arabic:
        return d.textlength("[...]")
    return d.textlength(run)


def _draw_kinetic_sheet(good, bad):
    """Word timelines: one bar per word, coloured by its motion, the
    freeze hold as an outline extension; the word itself in Amiri,
    plus three sampled frames with their transforms."""
    panel_w, panel_h = 540, 400
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font = _kinetic_font(20)
    # Mixed Latin/Arabic lines use a smaller Amiri so the tall
    # Arabic glyphs do not crowd the 18 px line spacing.
    font_small = _kinetic_font(16)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - every word does what it says"),
             (bad, "BAD - 3 errors: short freeze, fast spin, "
                   "short repeat"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = kinetic_word_check(plan)
        total = plan["total_s"]
        y = 44
        for row in plan["words"]:
            x1 = ox + 200 + int(280 * row["start"] / total)
            x2 = ox + 200 + int(280 * row["end"] / total)
            colour = _KINETIC_COLOURS.get(row["motion"], (120, 120, 120))
            d.rectangle([x1, y, max(x2, x1 + 4), y + 14], fill=colour)
            if row["hold_s"]:
                hx2 = ox + 200 + int(280 * (row["end"] + row["hold_s"])
                                     / total)
                d.rectangle([x2, y, max(hx2, x2 + 4), y + 14],
                            outline=colour, width=2)
            if font is not None:
                d.text((ox + 16, y - 2), row["w"], font=font,
                       fill=(30, 30, 30))
            d.text((ox + 118, y), row["motion"], fill=(40, 40, 40))
            d.text((ox + 486, y),
                   f"{row['start']:.1f}-{row['end']:.1f}s",
                   fill=(40, 40, 40))
            y += 26
        y += 4
        for frac in (0.05, 0.3, 0.8):
            t = round(total * frac, 2)
            frame = kinetic_word_frame(plan, t)
            tr = frame["transform"]
            _draw_mixed(d, ox + 16, y, _replay_clip(
                f"t={t:.2f}s {frame['word'] or '(none)'} "
                f"[{frame['motion']}] "
                f"sy={tr['scale_y']} rot={tr['rotation_deg']} "
                f"oy={tr['offset_y']} op={tr['opacity']}"
                + (" FROZEN" if frame["frozen"] else ""), 78),
                font_small, (40, 40, 40))
            y += 18
        y += 4
        if result["findings"]:
            for f in result["findings"]:
                _draw_mixed(d, ox + 16, y,
                            _replay_clip(f["message"], 78),
                            font_small, (190, 40, 40))
                y += 18
        else:
            d.text((ox + 16, y),
                   "No findings: every word does what it says, and "
                   "every freeze holds a full second.",
                   fill=(46, 160, 67))
    return sheet


def _draw_arabic_copy_sheet(good, bad):
    """Source lines with their findings: errors red, warnings amber,
    the plan-level letter-spacing finding under the bad panel."""
    panel_w, panel_h = 540, 400
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - clean Arabic source, SHIPS"),
             (bad, "BAD - 4 errors, 4 warnings"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = arabic_copy_check(plan)
        y = 44
        # 26 px pitch: 16 px Amiri glyphs are ~30 px tall with
        # ascenders/descenders, so 18 px rows overlap the line above.
        for row in plan["lines"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("L%d: %s" % (row["index"], row["text"]),
                                     78), font_small, (30, 30, 30))
            y += 26
            for f in row["findings"]:
                colour = (190, 40, 40) if f["severity"] == "error" \
                    else (176, 124, 31)
                _draw_mixed(d, ox + 32, y,
                            _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                         72), font_small, colour)
                y += 26
        for f in result["findings"]:
            if f["line"] is None:
                _draw_mixed(d, ox + 16, y,
                            _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                         78), font_small, (190, 40, 40))
                y += 26
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: the source is clean, the render shapes it.",
                   fill=(46, 160, 67))
    return sheet


def _draw_enhanced_lrc_sheet(good, bad):
    """Each line as a word-timing track: blocks sized by duration,
    then the findings. Even-split blocks are all the same width."""
    panel_w, panel_h = 540, 400
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - real word times, last word closed"),
             (bad, "BAD - even split 0.5 s, last word open"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        tmax = max((w[2] for w in plan["word_times"]), default=1.0)
        track_x, track_w = ox + 16, panel_w - 32
        y = 44
        for li, line in enumerate(plan["lines"]):
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("L%d: %s" % (li + 1, line["text"]),
                                     78),
                        font_small, (30, 30, 30))
            y += 26
            for n, w in enumerate(line["words"]):
                x0 = track_x + (w["start"] / tmax) * track_w
                x1 = track_x + ((w["end"] or w["start"]) / tmax) * track_w
                colour = (46, 160, 67) if i == 0 else (190, 40, 40)
                if n % 2:
                    colour = tuple(int(c * 0.75) for c in colour)
                d.rectangle([x0, y, max(x1, x0 + 3), y + 18],
                            fill=colour)
            d.text((track_x, y + 22),
                   "%.2fs - %.2fs" % (line["start"],
                                      line["end"] or tmax),
                   fill=(90, 90, 90))
            y += 52
        result = enhanced_lrc_check(plan)
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, colour)
            y += 26
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: word times are real, the karaoke is true.",
                   fill=(46, 160, 67))
    return sheet


def _draw_whiteboard_paint_sheet(good, bad):
    """Each group as a row of colour swatches in paint order, then
    the travel totals and the findings. A flipped order shows the
    grass first and the findings underneath."""
    panel_w, panel_h = 540, 420
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - characters first, route refined"),
             (bad, "BAD - grass first, ink split, bg reversed"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        y = 44
        for g in plan["groups"]:
            d.text((ox + 16, y),
                   "%s %s - %d region(s), %.1f s" % (
                       g["id"], g["kind"], len(g["regions"]),
                       g["duration_s"]),
                   fill=(40, 40, 40))
            y += 22
            x = ox + 16
            for r in g["regions"]:
                d.rectangle([x, y, x + 44, y + 24],
                            fill=tuple(r["color"]), outline=(30, 30, 30))
                d.text((x, y + 28), r["id"], fill=(40, 40, 40))
                x += 90
            y += 46
        d.text((ox + 16, y),
               "travel %.0f px (saved %.0f px) - draw %.1f s + hold %.1f s"
               % (plan["travel_px"], plan["travel_saved_px"],
                  plan["draw_s"], plan["hold_s"]),
               fill=(40, 40, 40))
        y += 20
        result = whiteboard_paint_check(plan)
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]), 72),
                   fill=colour)
            y += 20
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: characters first, one Lab group each, "
                   "the short walk.",
                   fill=(46, 160, 67))
    return sheet


def _draw_arabic_shaping_sheet(good, bad):
    """Probe words with the forms they shaped to, wraps with their
    line counts, then the findings. A wrong expected form shows red
    against the green pass rows."""
    panel_w, panel_h = 540, 560
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - 15/15 probes pass, SHIPS"),
             (bad, "BAD - wrong form + wrong break count"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = arabic_shaping_conformance_check(plan)
        y = 44
        passed_words = sum(1 for r in plan["word_probes"] if r["passed"])
        d.text((ox + 16, y),
               "%d/%d word probes pass"
               % (passed_words, len(plan["word_probes"])),
               fill=(40, 40, 40))
        y += 22
        for row in plan["word_probes"]:
            mark = "OK" if row["passed"] else "FAIL"
            colour = (46, 160, 67) if row["passed"] else (190, 40, 40)
            _draw_mixed(d, ox + 16, y,
                        "%s %s -> %s"
                        % (mark, row["word"],
                           " ".join(row["actual_forms"])),
                        font_small, colour)
            y += 22
        passed_breaks = sum(1 for r in plan["line_break_probes"]
                            if r["passed"])
        d.text((ox + 16, y),
               "%d/%d line-break probes pass"
               % (passed_breaks, len(plan["line_break_probes"])),
               fill=(40, 40, 40))
        y += 22
        for row in plan["line_break_probes"]:
            mark = "OK" if row["passed"] else "FAIL"
            colour = (46, 160, 67) if row["passed"] else (190, 40, 40)
            d.text((ox + 16, y),
                   "%s @%dch -> %d line(s) (expected %d)"
                   % (mark, row["max_chars"], len(row["actual_lines"]),
                      len(row["expected_lines"])),
                   fill=colour)
            y += 22
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 26
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: forms, ligatures, tashkeel and wraps "
                   "all conform.",
                   fill=(46, 160, 67))
    return sheet


def _draw_arabic_kinetic_sheet(good, bad):
    """Word timeline bars: each word is one unbroken bar with its
    motion; a letter-split word shatters into one bar per letter,
    a wrong-side slide points left, an orphan punctuation mark
    floats alone. Findings listed under the bad panel."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    x0, x1 = 16, panel_w - 16
    t_max = 4.0

    def tx(t):
        return x0 + (x1 - x0) * t / t_max

    for i, (bundle, title) in enumerate(
            ((good, "GOOD - 4 words, whole-word motion, SHIPS"),
             (bad, "BAD - letter-split + wrong slide + short word + "
                   "orphan ? + reordered"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = arabic_kinetic_check(plan)
        y = 44
        for line in plan["lines"]:
            for row in line["words"]:
                word = row["word"]
                motion = row["motion"]
                failed = (motion in ARABIC_KINETIC_FORBIDDEN_MOTIONS
                          or row["script"] == "punct"
                          or row["duration_s"]
                          < ARABIC_KINETIC_MIN_WORD_S
                          or (motion == "slide"
                              and row["script"] == "arabic"
                              and row["direction"] != "right"))
                colour = (190, 40, 40) if failed else (46, 160, 67)
                _draw_mixed(d, ox + 16, y,
                            "W%d %s - %s %.2f-%.2fs"
                            % (row["index"], word, motion,
                               row["start_s"], row["end_s"]),
                            font_small, colour)
                y += 20
                bx0, bx1 = tx(row["start_s"]), tx(row["end_s"])
                if motion in ARABIC_KINETIC_FORBIDDEN_MOTIONS:
                    # Shattered: one bar per letter, not one per word.
                    n = max(1, len(word))
                    step = (bx1 - bx0) / n
                    for k in range(n):
                        d.rectangle([ox + bx0 + k * step + 1, y,
                                     ox + bx0 + (k + 1) * step - 1,
                                     y + 12], fill=colour)
                else:
                    d.rectangle([ox + bx0, y, ox + bx1, y + 12],
                                fill=colour)
                    if row["highlight"]:
                        d.rectangle([ox + bx0, y, ox + bx1, y + 12],
                                    outline=(255, 200, 60), width=2)
                y += 22
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 26
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: whole words, right-side slides, "
                   "readable holds.",
                   fill=(46, 160, 67))
    return sheet


def _draw_rtl_caption_sheet(good, bad):
    """Logical vs visual word order: the good panel lists each
    line's words in the order they appear on screen (right-to-left
    runs, Latin runs kept in order); the bad panel lists the five
    findings — the raw dump, the orphan ؟, the long line, the
    shuffled render and the bidi control."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - shaped visual text, order matches, SHIPS"),
             (bad, "BAD - raw dump + orphan ? + long line + shuffle "
                   "+ bidi control"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = rtl_caption_check(plan)
        y = 44
        for line in plan["lines"]:
            _draw_mixed(d, ox + 16, y,
                        "L%d %s" % (line["index"], line["text"]),
                        font_small, (40, 40, 40))
            y += 20
            visual = " <- ".join(line["visual_words"])
            _draw_mixed(d, ox + 16, y, "visual: " + visual,
                        font_small, (46, 160, 67))
            y += 20
            if line["rendered_text"] is not None:
                _draw_mixed(d, ox + 16, y,
                            "rendered: " + str(line["rendered_text"]),
                            font_small, (40, 40, 40))
                y += 20
            y += 6
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 26
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: shaped, ordered, within the line "
                   "limit.",
                   fill=(46, 160, 67))
    return sheet


def _draw_tashkeel_sheet(good, bad):
    """Per word, the marks on each base letter and the shadda+vowel
    ligatures the line carries; the bad panel lists the six findings
    — a leading mark, a double vocalisation, a vowel before its
    shadda, an unknown mark, a double shadda, and a mark on a Latin
    letter."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - 15 marks, 4 ligatures, SHIPS"),
             (bad, "BAD - one of each mark error (6)"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = tashkeel_check(plan)
        y = 44
        for line in plan["lines"]:
            _draw_mixed(d, ox + 16, y,
                        "L%d %s" % (line["index"], line["text"]),
                        font_small, (40, 40, 40))
            y += 20
            if i == 0:
                # Good panel: one row per word, bases with marks only.
                for word in line["words"]:
                    marked = [b for b in word["bases"] if b["marks"]]
                    if not marked:
                        continue
                    marks = "; ".join(
                        "%s: %s" % (b["char"] or "?",
                                    ", ".join(b["marks"]))
                        for b in marked)
                    _draw_mixed(d, ox + 16, y,
                                _replay_clip("  %s -> %s"
                                             % (word["word"], marks),
                                             72),
                                font_small, (40, 40, 40))
                    y += 20
                if line["ligatures"]:
                    counts = {}
                    for lig in line["ligatures"]:
                        counts[lig["ligature_cp"]] = \
                            counts.get(lig["ligature_cp"], 0) + 1
                    ligs = ", ".join(
                        "%s x%d" % (cp, n)
                        for cp, n in sorted(counts.items()))
                    d.text((ox + 16, y),
                           "  ligatures: " + ligs,
                           fill=(46, 160, 67))
                    y += 20
            else:
                # Bad panel: one compact marks row per line.
                marked = [b for w in line["words"]
                          for b in w["bases"] if b["marks"]]
                marks = "; ".join(
                    "%s: %s" % (b["char"] or "?",
                                ", ".join(b["marks"]))
                    for b in marked)
                if marks:
                    _draw_mixed(d, ox + 16, y,
                                _replay_clip("  " + marks, 72),
                                font_small, (40, 40, 40))
                    y += 20
            y += 2
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: every mark on its base, shadda "
                   "first.",
                   fill=(46, 160, 67))
    return sheet


def _draw_checkin_sheet(good, bad):
    """One row per gate (decision + evidence) and the findings. The
    good piece approved story, look and storyboard in order; the
    bad piece skips beat 3, leaves beat 2 untitled, cites an
    unchecked fact, approves the look on one unapproved frame, and
    approves a storyboard with a missing, a soundless and a
    transition-less key frame plus one for a beat that does not
    exist."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - 3 gates approved in order, SHIPS"),
             (bad, "BAD - 9 check-in errors"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = checkin_check(plan)
        y = 44
        for gate in ("story", "look", "storyboard"):
            decision = plan["decisions"].get(gate, "pending")
            if gate == "story":
                evidence = "%d beats, %d approved fact(s)" % (
                    len(plan["beats"]), len(plan["approved_facts"]))
            elif gate == "look":
                evidence = "%d frame(s), %d thumbs-up" % (
                    len(plan["look_frames"]),
                    sum(1 for f in plan["look_frames"]
                        if f["approved"]))
            else:
                evidence = "%d key frame(s)" % len(plan["keyframes"])
            d.text((ox + 16, y),
                   "%s %s -- %s" % (gate.upper(), decision, evidence),
                   fill=(40, 40, 40))
            y += 20
        y += 4
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: cheap things approved before "
                   "animating.",
                   fill=(46, 160, 67))
    return sheet


def _draw_lyric_align_sheet(good, bad):
    """Fill bars at t=1.0 s for the good lyric (aligned words fill
    and lift, the placed word fills steadily and never lifts) and
    the findings for the bad one. The good line's first word is
    already lifted, the second is mid-fill, the rest are waiting;
    the bad line plants five errors and one all-placed warning."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - aligned fill + lift, placed steady, SHIPS"),
             (bad, "BAD - 5 lyric-align errors + 1 warning"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = lyric_align_check(plan)
        y = 44
        if i == 0:
            for line_index in range(len(plan["lines"])):
                frame = lyric_fill_frame(plan, line_index, 1.0)
                d.text((ox + 16, y),
                       "line %d at t=1.0 s" % line_index,
                       fill=(40, 40, 40))
                y += 22
                for w in frame["words"]:
                    _draw_mixed(d, ox + 16, y, w["word"], font_small,
                                (30, 30, 30))
                    bar_x = ox + 130
                    d.rectangle([bar_x, y + 2, bar_x + 200, y + 14],
                                outline=(120, 120, 120))
                    d.rectangle([bar_x, y + 2,
                                 bar_x + int(200 * w["fill"]), y + 14],
                                fill=(46, 160, 67))
                    d.text((bar_x + 210, y),
                           "%.2f lift %.0f %s"
                           % (w["fill"], w["lift_px"], w["state"]),
                           fill=(40, 40, 40))
                    y += 22
                y += 6
            _draw_mixed(d, ox + 16, y,
                        "placed (reported): %s"
                        % ", ".join(p["word"] for p in plan["placed"]),
                        font_small, (40, 40, 40))
            y += 22
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: every timing declares its source.",
                   fill=(46, 160, 67))
    return sheet


def _draw_motion_principles_sheet(good, bad):
    """The 12 principles with a tick for the good leap (all
    honoured), and the findings for the bad one. The good panel
    lists each principle by its short name; the bad panel plants
    thirteen errors and one warning."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - 12 principles honoured, SHIPS"),
             (bad, "BAD - 13 principle errors + 1 warning"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = motion_principles_check(plan)
        y = 44
        if i == 0:
            for p in MOTION_PRINCIPLES:
                d.text((ox + 16, y),
                       "OK  %s" % p["name"], fill=(46, 160, 67))
                y += 22
            y += 6
            d.text((ox + 16, y),
                   "appeal: %s" % plan["appeal_note"],
                   fill=(40, 40, 40))
            y += 22
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: all 12 principles honoured.",
                   fill=(46, 160, 67))
    return sheet


def _draw_six_beat_sheet(good, bad):
    """The six beats as a timeline: the good dua short lists each
    beat with its window and action (result overlaps the action,
    aftermath overlaps the leave); the bad panel plants seven
    errors and one warning."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - six beats, SHIPS"),
             (bad, "BAD - 7 six-beat errors + 1 warning"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = six_beat_check(plan)
        y = 44
        if i == 0:
            duration = plan["duration"]
            for b in SIX_BEATS:
                beat = next(x for x in plan["beats"]
                            if x["id"] == b["id"])
                x0 = ox + 16 + int(380 * beat["start_s"] / duration)
                x1 = ox + 16 + int(380 * beat["end_s"] / duration)
                d.rectangle([x0, y, max(x1, x0 + 4), y + 14],
                            fill=(46, 160, 67))
                d.text((ox + 16, y + 20),
                       "%s %.1f-%.1f s: %s"
                       % (b["id"], beat["start_s"], beat["end_s"],
                          beat["action"]),
                       fill=(40, 40, 40))
                y += 44
            y += 2
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: all six beats in place.",
                   fill=(46, 160, 67))
    return sheet


_CROSSWALK_STATUS_FILL = {
    "covered": (46, 160, 67), "partial": (180, 140, 20),
    "new": (190, 40, 40), "unknown": (120, 120, 120),
}


def _draw_style_crosswalk_sheet(good, bad):
    """The film's styles with their crosswalk status (green covered,
    amber partial, red new, grey unknown) plus the catalogue totals
    and the findings. The good dua short uses chalkboard +
    watercolour, both covered; the bad panel plants four errors."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - chalkboard + watercolour, SHIPS"),
             (bad, "BAD - 4 style-crosswalk errors"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = style_crosswalk_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "catalogue: %d covered / %d partial / %d new of %d"
               % (coverage["covered"], coverage["partial"],
                  coverage["new"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y), "film styles:", fill=(40, 40, 40))
        y += 24
        for slug in plan["styles"]:
            entry = ANIMATION_STYLES_39.get(slug)
            status = entry["status"] if entry is not None else "unknown"
            fill = _CROSSWALK_STATUS_FILL[status]
            d.rectangle([ox + 16, y + 3, ox + 28, y + 15], fill=fill)
            d.text((ox + 36, y),
                   "%s -- %s" % (slug, status),
                   fill=(40, 40, 40))
            y += 22
        y += 6
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: every style is in the catalogue.",
                   fill=(46, 160, 67))
    return sheet


_CAMERA_MOVE_STATUS_FILL = {
    "rendered": (46, 160, 67), "partial": (180, 140, 20),
    "recipe": (190, 40, 40), "unknown": (120, 120, 120),
}


def _draw_camera_moves_sheet(good, bad):
    """Each shot's moves as a timeline bar with its catalogue status
    (green rendered, amber partial, red recipe, grey unknown) plus
    the transition out, then the findings. The good dua line uses a
    push-in + handheld and a rack-focus; the bad panel plants seven
    errors and two warnings."""
    panel_w, panel_h = 540, 520
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - push-in + handheld, rack-focus, SHIPS"),
             (bad, "BAD - 7 camera-move errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = camera_moves_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "catalogue: %d rendered / %d partial / %d recipe of %d"
               % (coverage["rendered"], coverage["partial"],
                  coverage["recipe"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        for shot in plan["shots"]:
            d.text((ox + 16, y),
                   "shot %s (%.1f s):" % (shot["id"],
                                          shot["duration_s"]),
                   fill=(40, 40, 40))
            y += 22
            for move in shot["moves"]:
                entry = CAMERA_MOVES_17.get(move["kind"])
                status = entry["status"] if entry is not None \
                    else "unknown"
                fill = _CAMERA_MOVE_STATUS_FILL[status]
                d.rectangle([ox + 16, y + 3, ox + 28, y + 15],
                            fill=fill)
                d.text((ox + 36, y),
                       "%s %.1f-%.1f s -- %s"
                       % (move["kind"], move["start_s"],
                          move["end_s"], status),
                       fill=(40, 40, 40))
                y += 22
            if not shot["moves"]:
                d.text((ox + 36, y), "(no move -- static shot)",
                       fill=(120, 120, 120))
                y += 22
            if shot["transition_out"] is not None:
                trans = shot["transition_out"]
                tentry = SCENE_TRANSITIONS_10.get(trans["kind"])
                tstatus = tentry["status"] if tentry is not None \
                    else "unknown"
                d.rectangle([ox + 16, y + 3, ox + 28, y + 15],
                            fill=_CAMERA_MOVE_STATUS_FILL[tstatus])
                d.text((ox + 36, y),
                       "-> %s %.1f s -- %s"
                       % (trans["kind"], trans["duration_s"], tstatus),
                       fill=(40, 40, 40))
                y += 22
        y += 6
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: every move renders.",
                   fill=(46, 160, 67))
    return sheet


def _draw_project_truth_sheet(good, bad):
    """Each manifest's shots as a timeline bar, its snapshots with
    version + hash prefix, its text clips and export, then the
    findings. The good dua manifest ships clean; the bad panel plants
    eighteen errors. Panel height 780 fits all eighteen findings plus
    the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - snapshotted manifest, SHIPS"),
             (bad, "BAD - 18 project-truth errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = project_truth_check(plan)
        coverage = result["coverage"]
        proj = result["project"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               "project %r v%s" % (proj["name"], proj["version"]),
               fill=(40, 40, 40))
        y += 26
        total = sum(s["duration_s"] for s in proj["shots"]) or 1.0
        x0, bar_w = ox + 16, 400
        for shot in proj["shots"]:
            x = x0 + bar_w * shot["start_s"] / total
            w = max(4.0, bar_w * shot["duration_s"] / total)
            d.rectangle([x, y + 3, x + w, y + 15],
                        fill=(90, 140, 200))
            d.text((ox + 16, y + 22),
                   "shot %s (%.1f-%.1f s) %s -- %s"
                   % (shot["id"], shot["start_s"],
                      shot["start_s"] + shot["duration_s"],
                      shot["kind"], shot["source"] or "(no source)"),
                   fill=(40, 40, 40))
            y += 48
        for snap in proj["snapshots"]:
            d.text((ox + 16, y),
                   "snapshot v%s %s -- %s"
                   % (snap["version"], snap["sha256"][:8],
                      snap["timestamp"]),
                   fill=(40, 40, 40))
            y += 22
        for t in proj["text_clips"]:
            d.text((ox + 16, y),
                   "text %s on shot %s: %d word(s)%s"
                   % (t["id"], t["shot_id"], len(t["words"]),
                      " (no word times declared)"
                      if t["no_word_times"] else ""),
                   fill=(40, 40, 40))
            y += 22
        export = proj["export"]
        d.text((ox + 16, y),
               "export: %s at %s LUFS"
               % (export.get("format") or "(no format)",
                  export.get("loudness_lufs", "(no loudness)")),
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the manifest is the truth.",
                   fill=(46, 160, 67))
    return sheet


def _draw_lyric_story_sheet(good, bad):
    """Each chunk as a timeline bar with its words, highlights (gold
    dot) and squiggles (red mark), its events and zoom windows, the
    look stills, then the findings. The good dua story ships clean;
    the bad panel plants seventeen errors. Panel height 840 fits all
    seventeen findings plus the summary line."""
    panel_w, panel_h = 540, 840
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - lyric story + approved look, SHIPS"),
             (bad, "BAD - 17 lyric-story errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = lyric_story_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               "story %r -- %s, %.1f s"
               % (plan["title"] or "(no title)",
                  plan["preset"] or "(no preset)",
                  plan["duration_s"]),
               fill=(40, 40, 40))
        y += 26
        total = plan["duration_s"] or 1.0
        x0, bar_w = ox + 16, 400
        for chunk in plan["chunks"]:
            cstart = chunk["start_s"] or 0.0
            cend = chunk["end_s"] or 0.0
            x = x0 + bar_w * cstart / total
            w = max(4.0, bar_w * (cend - cstart) / total)
            d.rectangle([x, y + 3, x + w, y + 15],
                        fill=(90, 140, 200))
            for word in chunk["words"]:
                ws = word["start_s"]
                we = word["end_s"]
                if ws is None or we is None:
                    continue
                wx = x0 + bar_w * ws / total
                ww = max(3.0, bar_w * (we - ws) / total)
                d.rectangle([wx, y + 18, wx + ww, y + 26],
                            fill=(60, 180, 120))
                if word["id"] in (chunk["highlights"] or []):
                    d.ellipse([wx + ww / 2 - 3, y + 28,
                               wx + ww / 2 + 3, y + 34],
                              fill=(200, 160, 20))
                if word["id"] in (chunk["squiggles"] or []):
                    d.line([wx, y + 36, wx + ww, y + 36],
                           fill=(190, 40, 40), width=2)
            d.text((ox + 16, y + 40),
                   "chunk %s (%.1f-%.1f s): %d word(s), %s typing"
                   % (chunk["id"], cstart, cend,
                      len(chunk["words"]), chunk["typing"]),
                   fill=(40, 40, 40))
            y += 62
            for ev in chunk["events"]:
                d.text((ox + 16, y),
                       "event %s at %s s"
                       % (ev["kind"], ev["at_s"]),
                       fill=(40, 40, 40))
                y += 22
            for z in chunk["zoom_outs"]:
                d.text((ox + 16, y),
                       "zoom-out %s-%s s"
                       % (z["start_s"], z["end_s"]),
                       fill=(40, 40, 40))
                y += 22
        look = plan["look"]
        if look is None:
            d.text((ox + 16, y), "look: not rendered yet",
                   fill=(40, 40, 40))
        else:
            d.text((ox + 16, y),
                   "look: %d still(s) %s, preview %s s, %s"
                   % (len(look["stills"]),
                      [t for t in look["stills"]],
                      look["preview_s"],
                      "approved" if look["approved"]
                      else "NOT approved"),
                   fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the story is typed and looked.",
                   fill=(46, 160, 67))
    return sheet


def _draw_film_publish_gate_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the master, audio,
    assets, captions and visual-review lines, then the findings.
    The good dua reel ships clean; the bad panel plants twelve
    errors and one warning. Panel height 700 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 700
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - publish-ready dua reel, SHIPS"),
             (bad, "BAD - 12 publish errors + 1 warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = film_publish_gate_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               "%s -- %sx%s @ %s fps, %s, %.1f s"
               % (plan["title"] or "(no title)",
                  plan["width"], plan["height"], plan["fps"],
                  plan["container"], plan["duration_s"]),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in FILM_PUBLISH_GATE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        tracks = plan["audio_tracks"]
        d.text((ox + 16, y),
               "audio: %d track(s)%s"
               % (len(tracks),
                  "".join(" %s %.1f LUFS" % (t["kind"],
                                             t["loudness_lufs"])
                          for t in tracks
                          if t["loudness_lufs"] is not None)),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "assets: %d (%s)"
               % (len(plan["assets"]),
                  ", ".join("%s:%s" % (a["name"], a["licence"])
                            for a in plan["assets"]) or "none"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "captions: %d, words=%s"
               % (len(plan["captions"]), plan["has_words"]),
               fill=(40, 40, 40))
        y += 22
        review = plan["visual_review"]
        d.text((ox + 16, y),
               "visual review: %s"
               % ("approved by %s" % review["reviewer"]
                  if review and review["approved"]
                  and review["reviewer"]
                  else "approved" if review and review["approved"]
                  else "not approved" if review
                  else "none"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "publish_ready=%s" % result["publish_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the film is ready to publish.",
                   fill=(46, 160, 67))
    return sheet


def _draw_motif_review_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the motifs, diff,
    tacks and review lines, then the findings. The good dua reel
    ships clean; the bad panel plants seventeen errors and one
    warning. Panel height 780 fits all eighteen findings plus
    the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - motif-ready dua reel, SHIPS"),
             (bad, "BAD - 17 motif errors + 1 warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = motif_review_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               "%.1f s, %d motif(s), %d tack(s)"
               % (plan["duration_s"], len(plan["motifs"]),
                  len(plan["tacks"])),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in MOTIF_REVIEW_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "motifs: %s"
                   % (", ".join("%s:%s" % (m["name"], m["kind"])
                                for m in plan["motifs"]) or "none"),
                   62),
               fill=(40, 40, 40))
        y += 22
        diff = plan["diff"]
        d.text((ox + 16, y),
               "diff: checkpoint=%s, %d change(s), decision=%s"
               % (bool(diff and diff["checkpoint"]),
                  len(diff["changes"]) if diff else 0,
                  diff["decision"] if diff else "none"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "tacks: %s"
                   % (", ".join("%s:%s" % (t["text"], t["status"])
                                for t in plan["tacks"]) or "none"),
                   62),
               fill=(40, 40, 40))
        y += 22
        review = plan["review"]
        d.text((ox + 16, y),
               "review: %s"
               % ("approved by %s" % review["reviewer"]
                  if review and review["approved"]
                  and review["reviewer"]
                  else "approved" if review and review["approved"]
                  else "not approved" if review
                  else "none"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "ship_ready=%s" % result["ship_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the motifs and the diff are "
                   "reviewed.",
                   fill=(46, 160, 67))
    return sheet

def _draw_ship_gate_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the file, measured,
    narration, frames, version and accepted lines, then the
    findings. The good dua reel v3 ships clean; the bad panel
    plants twelve errors. Panel height 700 fits all twelve
    findings plus the summary line."""
    panel_w, panel_h = 540, 700
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - measured dua reel v3, SHIPS"),
             (bad, "BAD - 12 ship errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = ship_gate_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        measured = plan["file"]["measured"]
        d.text((ox + 16, y),
               "%.1f s, %dx%d @ %d fps, v%s"
               % (measured["duration_s"], measured["width"],
                  measured["height"], measured["fps"],
                  plan["version"]["number"]),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in SHIP_GATE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "file: %s (%s)"
                   % (plan["file"]["path"],
                      plan["file"]["container"] or "mp4"),
                   62),
               fill=(40, 40, 40))
        y += 22
        loudness = measured["loudness_lufs"]
        d.text((ox + 16, y),
               _replay_clip(
                   "measured: %.1f s, %dx%d @ %d fps, audio %s, "
                   "%s LUFS"
                   % (measured["duration_s"], measured["width"],
                      measured["height"], measured["fps"],
                      "yes" if measured["has_audio"] else "no",
                      "%.1f" % loudness if loudness is not None
                      else "n/a"),
                   62),
               fill=(40, 40, 40))
        y += 22
        cues = plan["narration"]["cues"]
        covered = sum(1 for c in cues if c["covered"])
        d.text((ox + 16, y),
               "narration: %d/%d cues, coverage %.2f"
               % (covered, len(cues),
                  measured["narration_coverage"]
                  if measured["narration_coverage"] is not None
                  else -1.0),
               fill=(40, 40, 40))
        y += 22
        review = plan["frames"]["review"]
        d.text((ox + 16, y),
               "frames: %s, review %s"
               % ("returned" if plan["frames"]["returned"]
                  else "not returned",
                  "approved by %s" % review["reviewer"]
                  if review and review["status"] == "approved"
                  and review["reviewer"]
                  else "approved" if review
                  and review["status"] == "approved"
                  else review["status"] if review
                  else "none"),
               fill=(40, 40, 40))
        y += 22
        version = plan["version"]
        d.text((ox + 16, y),
               "version: v%s > v%s, render %s %s change %s%s"
               % (version["number"], version["previous"],
                  version["render_version"],
                  "==" if version["render_version"]
                  == version["latest_change_version"] else "<",
                  version["latest_change_version"],
                  ", OVERWRITES" if version["overwrites_previous"]
                  else ""),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "accepted: %s"
                   % (", ".join("%s (waived)" % code
                                for code in result["waived"])
                      if result["waived"]
                      else "%d entrie(s), 0 waived"
                      % len(plan["accepted"])
                      if plan["accepted"] else "none"),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "ship_ready=%s" % result["ship_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the delivery is measured and "
                   "reviewed.",
                   fill=(46, 160, 67))
    return sheet

def _draw_export_check_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the file, lengths,
    black frames, loudness, SFX, freshness, checksum, beats,
    sheet and taste lines, then the findings. The good dua reel
    v3 export ships clean; the bad panel plants thirteen errors
    and three taste warnings. Panel height 920 fits all sixteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 920
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - checked dua reel v3 export, SHIPS"),
             (bad, "BAD - 13 export errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = export_check_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        measured = plan["file"]["measured"]
        d.text((ox + 16, y),
               _replay_clip(
                   "file: %s (%s)"
                   % (plan["file"]["path"],
                      plan["file"]["container"] or "mp4"),
                   62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in EXPORT_CHECK_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "A/V: %.2f s / %.2f s"
               % (measured["audio_duration_s"],
                  measured["video_duration_s"]),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "black frames inside: %d"
               % (measured["black_frames_interior"],),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "loudness %.1f LUFS, peak %.1f dBTP"
               % (measured["loudness_lufs"],
                  measured["true_peak_dbtp"]),
               fill=(40, 40, 40))
        y += 22
        declared = measured["sfx_declared"]
        present = measured["sfx_present"]
        d.text((ox + 16, y),
               "sfx: %d/%d in the mix"
               % (sum(1 for s in declared if s in present),
                  len(declared)),
               fill=(40, 40, 40))
        y += 22
        inputs = measured["inputs"]
        newest = max((inp["mtime"] for inp in inputs),
                     default=None)
        d.text((ox + 16, y),
               "fresh: film %s input %s"
               % (measured["mtime"], newest),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "sha256: %s vs recorded %s"
                   % (str(measured["sha256"])[:8],
                      str(measured["recorded_sha256"])[:8]),
                   62),
               fill=(40, 40, 40))
        y += 22
        beats = plan["beats"]
        framed = sum(1 for b in beats
                     if b["first_frame"] and b["last_frame"])
        sheet_state = plan["sheet"]
        review = sheet_state["review"]
        d.text((ox + 16, y),
               "beats: %d/%d with first+last frames"
               % (framed, len(beats)),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "sheet: %s, %s"
               % ("read" if sheet_state["read"] else "unread",
                  "approved by %s" % review["reviewer"]
                  if review and review["status"] == "approved"
                  and review["reviewer"]
                  else "approved" if review
                  and review["status"] == "approved"
                  else review["status"] if review
                  else "no review"),
               fill=(40, 40, 40))
        y += 22
        taste = plan["taste"]
        d.text((ox + 16, y),
               "taste: hold %.1f s, gen %.2f, sim %.2f"
               % (taste["opening_hold_s"],
                  taste["generated_share"],
                  taste["previous_similarity"]),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "export_ready=%s" % result["export_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the export is measured, fresh "
                   "and reviewed.",
                   fill=(46, 160, 67))
    return sheet


def _draw_two_view_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the motion, views,
    worst bone, RMS, review and motion_ready lines, then the
    findings. The good wolf gallop ships clean; the bad panel
    plants nine errors and one warning. Panel height 700 fits all
    ten findings plus the summary line."""
    panel_w, panel_h = 540, 700
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - wolf gallop, both views agree, SHIPS"),
             (bad, "BAD - 9 two-view errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = two_view_agreement_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("motion: %s"
                            % (plan["motion"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in TWO_VIEW_AGREEMENT_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        front = plan["motion"]["views"]["front"]
        side = plan["motion"]["views"]["side"]
        d.text((ox + 16, y),
               "views: front %s frames / side %s frames"
               % (("%g" % front["frames"])
                  if front["frames"] is not None else "?",
                  ("%g" % side["frames"])
                  if side["frames"] is not None else "?"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "worst bone: %s at %.1f deg"
               % (result["worst_bone"] or "none",
                  result["worst_deg"] or 0.0),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "whole-clip RMS: %.2f deg (max 3.00)"
               % (result["rms_deg"] or 0.0,),
               fill=(40, 40, 40))
        y += 22
        review = plan["review"]
        d.text((ox + 16, y),
               "review: %s, %s"
               % (review["film"] or "no film",
                  "approved by %s" % review["reviewer"]
                  if review["status"] == "approved"
                  and review["reviewer"]
                  else "approved" if review["status"] == "approved"
                  else review["status"] if review["status"]
                  else "no review"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "motion_ready=%s" % result["motion_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: both views draw the same "
                   "motion.",
                   fill=(46, 160, 67))
    return sheet


def _draw_style_kit_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the kit, palette,
    type, motion, critique and learning lines, then the findings.
    The good riso dua reel ships clean; the bad panel plants
    twelve errors. Panel height 720 fits all twelve findings
    plus the summary line."""
    panel_w, panel_h = 540, 720
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - riso dua reel, kit holds, SHIPS"),
             (bad, "BAD - 12 style-kit errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = style_kit_review_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in STYLE_KIT_REVIEW_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        kit = plan["kit"]
        d.text((ox + 16, y),
               "kit: %s, line weight %s, seed %s"
               % (kit["style"] or "none",
                  kit["line_weight"] if kit["line_weight"] is not None
                  else "?",
                  kit["seed"] if kit["seed"] is not None else "?"),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "palette: %d measured colour(s), %d unknown "
               "(tol %.1f)"
               % (result["measured_colours"],
                  result["unknown_colours"],
                  STYLE_KIT_COLOUR_TOL),
               fill=(40, 40, 40))
        y += 22
        fonts = plan["measured"]["fonts"]
        d.text((ox + 16, y),
               _replay_clip("type: %s"
                            % (", ".join("%s=%s" % (r, f)
                                        for r, f in sorted(
                                            fonts.items()))
                               or "no fonts measured"),
                            62),
               fill=(40, 40, 40))
        y += 22
        motion = plan["measured"]["motion"]
        d.text((ox + 16, y),
               "motion: %s, max speed %s, line weight %s"
               % (motion.get("easing") or "?",
                  ("%g" % motion.get("max_speed"))
                  if motion.get("max_speed") is not None else "?",
                  plan["measured"]["line_weight"]
                  if plan["measured"]["line_weight"] is not None
                  else "?"),
               fill=(40, 40, 40))
        y += 22
        critique = plan["critique"]
        d.text((ox + 16, y),
               "critique: %s, %s"
               % ("approved by %s" % critique["reviewer"]
                  if critique.get("status") == "approved"
                  and critique.get("reviewer")
                  else "approved"
                  if critique.get("status") == "approved"
                  else critique.get("status")
                  if critique.get("status") else "no critique",
                  "%d note(s)" % len(critique.get("notes") or [])),
               fill=(40, 40, 40))
        y += 22
        learning = plan["learning"]
        d.text((ox + 16, y),
               _replay_clip("learning: %s, %d change(s)"
                            % (learning.get("previous_kit")
                               or "no previous kit",
                               len(learning.get("changed") or [])),
                            62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "style_kit_ready=%s" % result["style_kit_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the render wears the kit.",
                   fill=(46, 160, 67))
    return sheet


def _draw_determinism_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the closure, seed,
    clock, repeat, env and stale lines, then the findings. The
    good dua reel ships clean; the bad panel plants twelve
    errors. Panel height 720 fits all twelve findings plus the
    summary line."""
    panel_w, panel_h = 540, 720
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - same closure, same frames, SHIPS"),
             (bad, "BAD - 12 determinism errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = determinism_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in DETERMINISM_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        closure = plan["closure"]
        d.text((ox + 16, y),
               "closure: %d input(s), hash %s"
               % (len(closure["inputs"]),
                  (closure["hash"] or "none")[:12]),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "seed: %s, %s unseeded draw(s)"
               % (plan["seed"] if plan["seed"] is not None else "?",
                  int(plan["random"]["unseeded_draws"] or 0)),
               fill=(40, 40, 40))
        y += 22
        clock = plan["clock"]
        d.text((ox + 16, y),
               "clock: %s at %s fps"
               % (clock.get("kind") or "?",
                  ("%g" % clock.get("fps"))
                  if clock.get("fps") is not None else "?"),
               fill=(40, 40, 40))
        y += 22
        renders = plan["renders"]
        d.text((ox + 16, y),
               "repeat: %d render(s), %s, %s"
               % (len(renders),
                  "identical" if result["repeat_verified"]
                  else "differ",
                  DETERMINISM_FRAME_HASH_ALGO),
               fill=(40, 40, 40))
        y += 22
        env = plan["env"]
        d.text((ox + 16, y),
               "env: %s, %d tool(s)"
               % ("pinned" if env.get("pinned") else "unpinned",
                  len(env.get("tools") or [])),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "stale: render hash %s"
               % ((result["render_closure_hash"] or "none")[:12]),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "determinism_ready=%s" % result["determinism_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the same inputs draw the same "
                   "frames.",
                   fill=(46, 160, 67))
    return sheet


def _draw_segment_sync_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film, audio,
    segments, total, done and last-frame lines, then the
    findings. The good dua reel ships clean; the bad panel
    plants twelve errors. Panel height 720 fits all twelve
    findings plus the summary line."""
    panel_w, panel_h = 540, 720
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - segments sum to the audio, SHIPS"),
             (bad, "BAD - 12 segment-sync errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = segment_sync_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in SEGMENT_SYNC_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        segments = plan["segments"]
        spans = ", ".join(
            "%s %.2f-%.2f"
            % (s["name"] or "?",
               s["start_s"] if s["start_s"] is not None else 0.0,
               (s["start_s"] or 0.0)
               + (s["duration_s"] or 0.0))
            for s in segments)
        d.text((ox + 16, y),
               _replay_clip("segments: %d (%s)"
                            % (len(segments), spans), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "total: %.2f s declared, %.2f s audio"
               % (result["total_declared_s"],
                  result["audio_s"]
                  if result["audio_s"] is not None else 0.0),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "done: %s, last frame %.2f s"
               % (result["done"],
                  plan["last_frame_s"]
                  if plan["last_frame_s"] is not None else 0.0),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "segment_sync_ready=%s"
               % result["segment_sync_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the visuals stay locked to the "
                   "narration.",
                   fill=(46, 160, 67))
    return sheet


def _draw_two_gate_approval_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film, intent,
    preview, final and readiness lines, then the findings. The
    good dua reel ships clean; the bad panel plants eight
    errors and two warnings. Panel height 720 fits all ten
    findings plus the summary line."""
    panel_w, panel_h = 540, 720
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - intent + preview approved, SHIPS"),
             (bad, "BAD - 8 two-gate errors + 2 warnings, "
              "BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = two_gate_approval_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in TWO_GATE_APPROVAL_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        intent = plan["intent"]
        d.text((ox + 16, y),
               _replay_clip(
                   "intent: %s by %s at %.1f s"
                   % ("approved" if intent.get("approved") else
                      "not approved",
                      intent.get("reviewer") or "?",
                      intent.get("approved_at") or 0.0),
                   62),
               fill=(40, 40, 40))
        y += 22
        preview = plan["preview"]
        d.text((ox + 16, y),
               _replay_clip(
                   "preview: %d p, %s by %s at %.1f s"
                   % (preview.get("height") or 0,
                      preview.get("verdict") or "?",
                      preview.get("reviewer") or "?",
                      preview.get("verdict_at") or 0.0),
                   62),
               fill=(40, 40, 40))
        y += 22
        final = plan["final"]
        d.text((ox + 16, y),
               _replay_clip(
                   "final: %d p, rendered at %.1f s"
                   % (final.get("height") or 0,
                      final.get("rendered_at") or 0.0),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "two_gate_ready=%s"
               % result["two_gate_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: a human approved both gates.",
                   fill=(46, 160, 67))
    return sheet


def _draw_seek_t_contract_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the scene, pure,
    pops, loop, ready and frames lines, then the findings. The
    good dua reel ships clean; the bad panel plants fourteen
    errors and one warning. Panel height 780 fits all fifteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - pure seek(t), SHIPS"),
             (bad, "BAD - 14 seek(t) errors + 1 warning, "
              "BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = seek_t_contract_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in SEEK_T_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        scene = plan["scene"]
        d.text((ox + 16, y),
               _replay_clip(
                   "scene: seed %s, %s fps, %s s, %s frames"
                   % (scene.get("seed") if scene.get("seed")
                      is not None else "?",
                      scene.get("fps") or 0,
                      scene.get("duration") or 0,
                      scene.get("frame_count") or 0),
                   62),
               fill=(40, 40, 40))
        y += 22
        pure = plan["pure"]
        d.text((ox + 16, y),
               _replay_clip(
                   "pure: seek(%.2f, %.2f, %.2f) identical=%s"
                   % (pure.get("a") or 0.0, pure.get("b") or 0.0,
                      pure.get("a") or 0.0,
                      pure.get("identical")),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "pops: %d, flashes: %d, cuts: %s"
                   % (len(plan["pops"]), len(plan["flashes"]),
                      ", ".join("%.1f" % c
                                for c in scene.get("cuts", []))
                      or "none"),
                   62),
               fill=(40, 40, 40))
        y += 22
        seam = plan["loop_seam"]
        if scene.get("loop"):
            d.text((ox + 16, y),
                   _replay_clip(
                       "loop: pos %.2f, vel %.2f -> %.2f"
                       % (seam.get("pos_diff") or 0.0,
                          seam.get("vel_in") or 0.0,
                          seam.get("vel_out") or 0.0),
                       62),
                   fill=(40, 40, 40))
        else:
            d.text((ox + 16, y), "loop: off",
                   fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "ready: %s, fonts: %s"
                   % (scene.get("ready"),
                      scene.get("fonts_loaded")),
                   62),
               fill=(40, 40, 40))
        y += 22
        expected = None
        if scene.get("fps") and scene.get("duration"):
            expected = round(scene["fps"] * scene["duration"])
        d.text((ox + 16, y),
               _replay_clip(
                   "frames: %s of %s expected"
                   % (scene.get("frame_count") or 0,
                      expected if expected is not None else "?"),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "seek_t_ready=%s"
               % result["seek_t_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: every frame is a pure "
                   "function of its time.",
                   fill=(46, 160, 67))
    return sheet


def _draw_cartoon_timing_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the scene, keys,
    holds/smears, spacings/moves and ready lines, then the
    findings. The good shot is timed on twos with a measured
    probe; the bad panel plants twelve errors and one warning.
    Panel height 780 fits all thirteen findings plus the
    summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - timed on twos, SHIPS"),
             (bad, "BAD - 12 cartoon-timing errors + 1 warning, "
              "BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = cartoon_timing_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in CARTOON_TIMING_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        scene = plan["scene"]
        d.text((ox + 16, y),
               _replay_clip(
                   "scene: grid %s, %s fps, %s s, %s frames"
                   % (scene.get("grid") or "?",
                      scene.get("fps") or 0,
                      scene.get("duration") or 0,
                      scene.get("frame_count") or 0),
                   62),
               fill=(40, 40, 40))
        y += 22
        key_times = [k["t"] for k in plan["keys"]
                     if k.get("t") is not None]
        d.text((ox + 16, y),
               _replay_clip(
                   "keys: %d on %s, first %.2f s, last %.2f s"
                   % (len(key_times),
                      scene.get("grid") or "?",
                      key_times[0] if key_times else 0.0,
                      key_times[-1] if key_times else 0.0),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "holds: %d, smears: %d"
                   % (len(plan["holds"]), len(plan["smears"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "spacings: %d, moves: %d"
                   % (len(plan["spacings"]), len(plan["moves"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "cartoon_timing_ready=%s"
               % result["cartoon_timing_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: every key lands on the grid.",
                   fill=(46, 160, 67))
    return sheet


def _draw_expression_sheet_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film,
    character/sheets, anchors/vowels/used and ready lines,
    then the findings. The good line is generated from the
    vowel boxes by the probe; the bad panel plants twelve
    errors and one warning. Panel height 780 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - seven sheets, one character, SHIPS"),
             (bad, "BAD - 12 expression-sheet errors + 1 "
              "warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = expression_sheet_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in EXPRESSION_SHEET_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        character = plan["character"]
        d.text((ox + 16, y),
               _replay_clip(
                   "character: %s, %d sheets"
                   % (character.get("name") or "?",
                      len(plan["sheets"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "anchors: eye (%.2f, %.2f), mouth (%.2f, %.2f)"
                   % (_EXPRESSION_SHEET_BASE["eye_x"],
                      _EXPRESSION_SHEET_BASE["eye_y"],
                      _EXPRESSION_SHEET_BASE["mouth_x"],
                      _EXPRESSION_SHEET_BASE["mouth_y"]),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "vowels: %d, used sheets: %d"
                   % (len(plan["vowels"]), len(plan["used"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "expression_sheet_ready=%s"
               % result["expression_sheet_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: one character, seven sheets.",
                   fill=(46, 160, 67))
    return sheet


def _draw_avatar_package_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film,
    character/package/canvas/landmarks/used and ready lines,
    then the findings. The good line is generated from the
    canvas by the probe; the bad panel plants twelve errors
    and one warning. Panel height 780 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - six expressions, one package, SHIPS"),
             (bad, "BAD - 12 avatar-package errors + 1 "
              "warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = avatar_package_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in AVATAR_PACKAGE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        character = plan["character"]
        package = plan["package"]
        d.text((ox + 16, y),
               _replay_clip(
                   "character: %s, package: %s v%s"
                   % (character.get("name") or "?",
                      package.get("name") or "?",
                      package.get("version") or "?"),
                   62),
               fill=(40, 40, 40))
        y += 22
        canvas = plan["canvas"]
        hair = plan["hair"]
        hair_n = sum(1 for side in ("front", "back")
                     if hair.get(side))
        d.text((ox + 16, y),
               _replay_clip(
                   "canvas: %g x %g, %d expressions + %d hair"
                   % (canvas.get("width") or 0,
                      canvas.get("height") or 0,
                      len(plan["expressions"]), hair_n),
                   62),
               fill=(40, 40, 40))
        y += 22
        settings = plan["settings"]
        landmarks = sum(1 for name in AVATAR_PACKAGE_LANDMARKS
                        if settings.get(name) is not None)
        d.text((ox + 16, y),
               _replay_clip(
                   "landmarks: %d/7, used expressions: %d, "
                   "external refs: %d"
                   % (landmarks, len(plan["used"]),
                      len(plan["external"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "avatar_package_ready=%s"
               % result["avatar_package_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: one character, six expressions.",
                   fill=(46, 160, 67))
    return sheet


def _draw_viseme_track_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film,
    character/duration/channels/keyframes and ready lines,
    then the findings. The good line is generated from the
    spoken words by the probe; the bad panel plants twelve
    errors and one warning. Panel height 780 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - seven channels, one track, SHIPS"),
             (bad, "BAD - 12 viseme-track errors + 1 "
              "warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = viseme_track_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in VISEME_TRACK_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        character = plan["character"]
        keys_n = sum(len(c["keyframes"])
                     for c in plan["channels"])
        d.text((ox + 16, y),
               _replay_clip(
                   "character: %s, %d channels, %d keyframes"
                   % (character.get("name") or "?",
                      len(plan["channels"]), keys_n),
                   62),
               fill=(40, 40, 40))
        y += 22
        visemes = ", ".join(c["viseme"]
                            for c in plan["channels"])
        d.text((ox + 16, y),
               _replay_clip("visemes: %s" % visemes, 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "duration: %.2f s, %d fps"
                   % (plan["duration"] or 0, VISEME_TRACK_FPS),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "viseme_track_ready=%s"
               % result["viseme_track_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: one character, seven channels.",
                   fill=(46, 160, 67))
    return sheet


def _draw_project_bible_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film,
    stages/approvals/characters/locations/shots/continuity and
    ready lines, then the findings. The good Bible is generated
    from the shot spec by the probe; the bad panel plants twelve
    errors and one warning. Panel height 780 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - nine stages, three approvals, SHIPS"),
             (bad, "BAD - 12 project-bible errors + 1 "
              "warning, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = project_bible_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in PROJECT_BIBLE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        bible = plan["bible"]
        stages = plan["stages"]
        done = sum(1 for s in stages
                   if s["status"] == "done")
        d.text((ox + 16, y),
               _replay_clip(
                   "stages: %d/9 done, %d approvals, %d "
                   "characters, %d locations"
                   % (done, len(plan["approvals"]),
                      len(bible["characters"]),
                      len(bible["locations"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        shot_ids = ", ".join(s["id"] or "?"
                             for s in bible["shots"])
        d.text((ox + 16, y),
               _replay_clip("shots: %s" % shot_ids, 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "continuity: %d decisions, %d open issues, "
                   "next: %s"
                   % (len(bible["continuity"]),
                      sum(1 for iss in bible["issues"]
                          if iss["open"]),
                      bible["next_step"] or "?"),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "checkpoint: %s"
                   % ("copyable" if plan["checkpoint"]["copies"]
                      else "not copyable"),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "project_bible_ready=%s"
               % result["project_bible_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: one Bible, nine stages.",
                   fill=(46, 160, 67))
    return sheet


def _draw_audio_health_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding
    on that guarantee, red dot = blocked), then the film,
    mix, loudness/peak/clipping/DC/silence/balance and bounce
    lines, then the findings. The good mix is measured off a
    synthesised stereo tone by the probe; the bad panel plants
    eight errors. Panel height 780 fits all eight findings
    plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - measured mix, bounce matches, SHIPS"),
             (bad, "BAD - 8 audio-health errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = audio_health_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in AUDIO_HEALTH_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        mix = plan["mix"]
        measurements = plan["measurements"]
        d.text((ox + 16, y),
               _replay_clip(
                   "mix: %s, %.1f s, %d Hz, %s"
                   % (mix["name"] or "?",
                      mix["duration_s"] or 0,
                      mix["sample_rate"] or 0,
                      "stereo" if mix["channels"] == 2 else "mono"),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "loudness: %.2f LUFS (band %.0f to %.0f), "
                   "peak %.2f dB"
                   % (measurements["loudness_lufs"],
                      AUDIO_HEALTH_LUFS[0], AUDIO_HEALTH_LUFS[1],
                      measurements["true_peak_db"]),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "clipped: %s, DC %.4f, silence %.1f s, "
                   "balance %.2f dB"
                   % (measurements["clipped_samples"],
                      measurements["dc_offset"],
                      measurements["longest_silence_s"],
                      measurements["stereo_balance_db"]),
                   62),
               fill=(40, 40, 40))
        y += 22
        bounce = plan["bounce"]
        d.text((ox + 16, y),
               _replay_clip(
                   "bounce: %s LUFS, peak %s dB"
                   % (bounce["loudness_lufs"],
                      bounce["true_peak_db"]),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "audio_health_ready=%s"
               % result["audio_health_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: one mix, one bounce.",
                   fill=(46, 160, 67))
    return sheet


def _draw_word_alignment_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding
    on that guarantee, red dot = blocked), then the film,
    transcript, aligner, token and confidence lines, then the
    findings. The good alignment is measured off synthesised
    tone bursts by the energy probe; the bad panel plants
    eight errors and one warning. Panel height 780 fits all
    nine findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - words aligned, mean 0.96, SHIPS"),
             (bad, "BAD - 8 word-alignment errors + 1 warning, "
              "BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = word_alignment_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"]
                               or "unnamed"), 62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in WORD_ALIGNMENT_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        _draw_mixed(d, ox + 16, y,
                    _replay_clip("transcript: %s"
                                 % plan["transcript"], 62),
                    font_small, (40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "aligner: %s, %s Hz, language %s, audio "
                   "%.2f s"
                   % (plan["aligner"]["name"],
                      plan["aligner"]["sample_rate"],
                      plan["language"] or "?",
                      plan["audio"]["duration_s"] or 0), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "tokens: %d, mean confidence %s, coverage_ok=%s"
               % (len(plan["tokens"]),
                  result["mean_confidence"],
                  result["coverage_ok"]),
               fill=(40, 40, 40))
        y += 22
        for tok in plan["tokens"]:
            _draw_mixed(
                d, ox + 16, y,
                _replay_clip(
                    "%s %.2f-%.2f s conf %s"
                    % (tok["text"], tok["start_s"],
                       tok["end_s"], tok["confidence"]), 62),
                font_small, (40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "word_alignment_ready=%s"
               % result["word_alignment_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"]
                      else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: every word on its time.",
                   fill=(46, 160, 67))
    return sheet


def _draw_loudnorm_job_sheet(good, bad):
    """One checklist row per guarantee (green dot = no
    finding on that guarantee, red dot = blocked), then the
    film, source, target, measured, decision, output and
    readiness lines, then the findings. The good job is
    measured off synthesised samples by the probe; the bad
    panel plants seven errors. Panel height 780 fits all
    seven findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - measured, linear, verified, SHIPS"),
             (bad, "BAD - 7 loudnorm-job errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = loudnorm_job_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s, source: %s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               plan["source"]["name"]
                               or "unnamed"), 62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in LOUDNORM_JOB_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        m = plan["measured"]
        d.text((ox + 16, y),
               _replay_clip(
                   "measured: input_i %s LUFS, input_tp %s "
                   "dBTP, lra %s, thresh %s"
                   % (m["input_i"], m["input_tp"],
                      m["input_lra"], m["input_thresh"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "target: %s LUFS, ceiling %s dBTP, "
                   "mode %s, gain %s dB, status %s"
                   % (plan["target"]["lufs"],
                      plan["target"]["true_peak_db"],
                      plan["decision"]["mode"],
                      plan["decision"]["gain_db"],
                      plan["status"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "output: %s LUFS, %s dBTP, verified=%s"
                   % (plan["output"]["measured_lufs"],
                      plan["output"]["true_peak_db"],
                      result["output_verified"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "loudnorm_job_ready=%s"
               % result["loudnorm_job_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"]
                      else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: measured, gained, verified.",
                   fill=(46, 160, 67))
    return sheet


def _draw_tiled_upscale_sheet(good, bad):
    """One checklist row per guarantee (green dot = no
    finding on that guarantee, red dot = blocked), then
    the film, source, model, tiling, measured and
    readiness lines, then the findings. The good job is
    measured off a synthesised frame by the probe; the
    bad panel plants seven errors. Panel height 780
    fits all seven findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - tiled, seamed invisible, SHIPS"),
             (bad, "BAD - 7 tiled-upscale errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = tiled_upscale_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s, source: %s %sx%s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               plan["source"]["name"]
                               or "unnamed",
                               plan["source"]["width"],
                               plan["source"]["height"]), 62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in TILED_UPSCALE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        m = plan["measured"]
        d.text((ox + 16, y),
               _replay_clip(
                   "model: %s x%s, tile %s pad %s pre_pad %s"
                   % (plan["model"]["name"] or "unnamed",
                      plan["model"]["scale"],
                      plan["tiling"]["tile"],
                      plan["tiling"]["tile_pad"],
                      plan["tiling"]["pre_pad"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "output: %sx%s (expected %s), status %s"
                   % (plan["output"]["width"],
                      plan["output"]["height"],
                      result["expected_output"],
                      plan["status"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "measured: %s tiles (expected %s), seam "
                   "%s, uncovered %s"
                   % (m["tiles"], result["expected_tiles"],
                      m["seam_max"], m["uncovered_pixels"]),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "tiled_upscale_ready=%s"
               % result["tiled_upscale_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"]
                      else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: covered, seamed, exact size.",
                   fill=(46, 160, 67))
    return sheet


def _draw_lip_sync_sheet(good, bad):
    """One checklist row per guarantee (green dot = no finding on
    that guarantee, red dot = blocked), then the film,
    character/scene, vowels/mouth/silence/blinks and ready
    lines, then the findings. The good line is generated from
    its words by the probe; the bad panel plants twelve errors
    and one warning. Panel height 780 fits all thirteen
    findings plus the summary line."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - mouth follows the vowels, SHIPS"),
             (bad, "BAD - 12 lip-sync errors + 1 warning, "
              "BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = lip_sync_check(plan)
        coverage = result["coverage"]
        y = 44
        d.text((ox + 16, y),
               "guarantees: %d/%d enforced"
               % (coverage["enforced"], coverage["total"]),
               fill=(40, 40, 40))
        y += 26
        d.text((ox + 16, y),
               _replay_clip("film: %s"
                            % (plan["film"]["name"] or "unnamed"),
                            62),
               fill=(40, 40, 40))
        y += 26
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in LIP_SYNC_GUARANTEES:
            dot = (190, 40, 40) if slug in failed else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15], fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        scene = plan["scene"]
        character = plan["character"]
        d.text((ox + 16, y),
               _replay_clip(
                   "character: %s, %d visemes"
                   % (character.get("name") or "?",
                      len(character.get("visemes") or [])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "scene: %s fps, %s s, %s frames"
                   % (scene.get("fps") or 0,
                      scene.get("duration") or 0,
                      scene.get("frame_count") or 0),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "vowels: %d, mouth: %d segments"
                   % (len(plan["vowels"]), len(plan["mouth"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "silence: %d gaps, blinks: %d"
                   % (len(plan["silence"]), len(plan["blinks"])),
                   62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "lip_sync_ready=%s"
               % result["lip_sync_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small, (190, 40, 40))
            y += 22
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- %s"
                   % (result["errors"], result["warnings"],
                      "BLOCKED" if result["errors"] else "SHIPS"),
                   fill=(190, 40, 40) if result["errors"]
                   else (180, 140, 20))
        else:
            d.text((ox + 16, y),
                   "No findings: the mouth says what is spoken.",
                   fill=(46, 160, 67))
    return sheet


def _draw_shot_frame_contract_sheet(good, bad):
    """Three probe frames as thumbnails, the five probe hashes, then
    the findings. The good shot's disc travels left to right; the
    bad shot's frames are flat greys at the wrong height, a different
    one on every call."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - same t, same picture, declared size"),
             (bad, "BAD - wrong height, different picture per call"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        d.text((ox + 16, 34),
               "%dx%d @ %d fps, %.1f s, %d probes, seed %d"
               % (plan["width"], plan["height"], plan["fps"],
                  plan["duration"], plan["probes"], plan["seed"]),
               fill=(40, 40, 40))
        probe_idx = [0, len(plan["probe_times"]) // 2,
                     len(plan["probe_times"]) - 1]
        for n, idx in enumerate(probe_idx):
            t = plan["probe_times"][idx]
            thumb = Image.fromarray(
                np.asarray(bundle["draw"](float(t)))).resize((160, 90))
            sheet.paste(thumb, (ox + 16 + n * 168, 58))
            d.text((ox + 16 + n * 168, 150), "t=%.2fs" % t,
                   fill=(40, 40, 40))
        result = shot_frame_contract_check(
            plan, bundle["draw"], bundle["cold_draw"])
        y = 172
        for idx in range(len(plan["probe_times"])):
            t = plan["probe_times"][idx]
            digest = hashlib.sha256(np.asarray(
                bundle["draw"](float(t))).tobytes()).hexdigest()[:8]
            d.text((ox + 16, y),
                   "t=%.4fs frame %d sha %s"
                   % (t, plan["probe_frames"][idx], digest),
                   fill=(40, 40, 40))
            y += 18
        y += 6
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]), 72),
                   fill=colour)
            y += 18
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s) -- BLOCKED" % result["errors"],
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: same t, same picture, declared size.",
                   fill=(46, 160, 67))
    return sheet


def _surface_chip(base, texture, edge, w=96, h=28):
    """One surface as a swatch: base colour, texture pass overlay,
    edge treatment as the border."""
    from PIL import Image, ImageDraw
    chip = Image.new("RGB", (w, h), tuple(base))
    d = ImageDraw.Draw(chip)
    dark = tuple(int(c * 0.65) for c in base)
    light = tuple(min(255, int(c * 1.3) + 20) for c in base)
    if texture == "hatch":
        for x in range(-h, w, 6):
            d.line([(x, h), (x + h, 0)], fill=dark)
    elif texture == "stipple":
        for y in range(4, h, 8):
            for x in range(4 + (y // 8 % 2) * 4, w, 8):
                d.ellipse([x, y, x + 2, y + 2], fill=dark)
    elif texture == "gradient":
        for x in range(w):
            mix = x / max(1, w - 1)
            col = tuple(int(dark[i] + (light[i] - dark[i]) * mix)
                        for i in range(3))
            d.line([(x, 0), (x, h)], fill=col)
    elif texture == "fabric":
        for x in range(-h, w, 8):
            d.line([(x, h), (x + h, 0)], fill=light)
            d.line([(x + h, 0), (x + 2 * h, h)], fill=dark)
    elif texture == "leather":
        for i in range(12):
            x, y = (i * 13) % (w - 3), (i * 29) % (h - 3)
            d.ellipse([x, y, x + 2, y + 2], fill=dark)
    elif texture == "wood":
        for y in range(5, h, 6):
            d.line([(0, y), (w, y)], fill=dark)
    elif texture == "metal":
        d.polygon([(0, h), (w // 2, 0), (w // 2 + 12, 0), (12, h)],
                  fill=light)
    elif texture == "paper":
        for i in range(8):
            x, y = (i * 17) % (w - 2), (i * 23) % (h - 2)
            d.point((x, y), fill=light)
    elif texture == "fur":
        for x in range(4, w, 6):
            d.line([(x, 6), (x, h - 6)], fill=dark)
    if edge == "hard":
        d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0))
    elif edge == "soft":
        d.rectangle([0, 0, w - 1, h - 1], outline=(128, 128, 128))
    elif edge == "ink":
        d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0), width=3)
    elif edge == "feathered":
        d.rectangle([0, 0, w - 1, h - 1], outline=(200, 200, 200))
    elif edge == "torn":
        for i in range(0, w, 8):
            d.line([(i, 0), (i + 4, 0)], fill=(0, 0, 0), width=2)
            d.line([(i, h - 1), (i + 4, h - 1)], fill=(0, 0, 0),
                   width=2)
    return chip


def _draw_surface_detail_sheet(good, bad):
    """Six bible surfaces as chips (base + texture + edge), the
    sampled status per surface, then the findings. The good render
    matches the bible on every surface; the bad render forgot the
    boots, dyed the scarf bright red, and drew an unlisted
    background."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - every surface as bibled, colours on target"),
             (bad, "BAD - boots missing, scarf dyed red, extra "
                   "background"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        d.text((ox + 16, 34),
               "%d surfaces, tolerance %.1f, %d swatches sampled"
               % (plan["surface_count"], plan["tolerance"],
                  len(bundle["swatches"])),
               fill=(40, 40, 40))
        result = surface_detail_bible_check(plan, bundle["swatches"])
        by_surface = {f["surface"]: f for f in result["findings"]}
        y = 58
        for surface in plan["surfaces"]:
            chip = _surface_chip(surface["base"], surface["texture"],
                                 surface["edge"])
            sheet.paste(chip, (ox + 16, y))
            d.text((ox + 124, y + 2), surface["name"],
                   fill=(30, 30, 30))
            d.text((ox + 124, y + 15),
                   "%s / %s" % (surface["texture"], surface["edge"]),
                   fill=(40, 40, 40))
            finding = by_surface.get(surface["name"])
            if finding is None:
                d.text((ox + 400, y + 8), "OK", fill=(46, 160, 67))
            elif finding["code"] == "surface-colour-drift":
                drift = result["drifts"][surface["name"]]
                d.text((ox + 400, y + 8), "drift %.1f" % drift,
                       fill=(190, 40, 40))
            else:
                d.text((ox + 400, y + 8), "NOT RENDERED",
                       fill=(190, 40, 40))
            y += 40
        y += 6
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]), 72),
                   fill=colour)
            y += 18
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: every surface base, texture and edge "
                   "as bibled.",
                   fill=(46, 160, 67))
    return sheet


def _draw_gait_pose(d, ox, oy, solve, scale=0.8, ground_y=170):
    """One solved walk pose: hip dot, thigh/shin sticks for both
    legs, foot-pitch ticks. Screen y is down; solve y is up from
    the ground."""
    import math

    hip_x = ox + 50
    hip_screen_y = oy + ground_y - solve["hip_height"] * scale
    d.line([(ox + 6, oy + ground_y), (ox + 94, oy + ground_y)],
           fill=(150, 150, 150), width=1)
    colours = {"left": (38, 120, 118), "right": (176, 124, 31)}
    for name in ("left", "right"):
        leg = solve["legs"][name]
        colour = colours[name]
        fx, fy = leg["foot"]
        kx, ky = leg["knee"]
        foot = (hip_x + fx * scale, oy + ground_y - fy * scale)
        knee = (hip_x + kx * scale, oy + ground_y - ky * scale)
        hip = (hip_x, hip_screen_y)
        d.line([hip, knee, foot], fill=colour, width=3)
        d.ellipse([foot[0] - 3, foot[1] - 3, foot[0] + 3, foot[1] + 3],
                  fill=colour)
        pitch = math.radians(leg["pitch_deg"])
        dx, dy = 8 * math.cos(pitch), -8 * math.sin(pitch)
        d.line([(foot[0] - dx, foot[1] - dy),
                (foot[0] + dx, foot[1] + dy)], fill=colour, width=2)
    d.ellipse([hip_x - 4, hip_screen_y - 4, hip_x + 4,
               hip_screen_y + 4], fill=(28, 28, 32))
    d.text((ox + 6, oy + ground_y + 8),
           "ph %.2f" % solve["phase"], fill=(40, 40, 40))


def _draw_gait_sheet(good, bad):
    """Five solved poses + the hip-height curve per walk; the good
    walk passes all 41 samples, the bad solver's output has a foot
    under the floor, a foot pitched -60 deg, and a locked knee."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - solved walk, hip 93.5..98.0, SHIPS"),
             (bad, "BAD - foot under floor, pitch -60, knee locked"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        d.text((ox + 16, 34),
               "leg %.0f, stride %.0f, %.1f steps/s, lift %.1f"
               % (plan["leg_length"], plan["stride_length"],
                  plan["steps_per_second"], plan["foot_lift"]),
               fill=(40, 40, 40))
        result = gait_solver_check(plan, bundle.get("samples"))
        if bundle.get("samples") is None:
            poses = [gait_solve(plan, ph)
                     for ph in (0.0, 0.2, 0.4, 0.6, 0.8)]
            samples = [gait_solve(plan, k / 40.0)
                       for k in range(41)]
        else:
            poses = bundle["samples"]
            samples = bundle["samples"]
        for n, solve in enumerate(poses):
            _draw_gait_pose(d, ox + 16 + n * 102, 56, solve)
        y0, y1 = 268, 328
        d.text((ox + 16, y0 - 16),
               "hip height: %.1f .. %.1f (leg %.0f)"
               % (result["hip_min"], result["hip_max"],
                  plan["leg_length"]), fill=(40, 40, 40))
        lo = 0.7 * plan["leg_length"]
        hi = 1.0 * plan["leg_length"]
        pts = []
        for s in samples:
            x = ox + 16 + 500 * s["phase"]
            y = y1 - (s["hip_height"] - lo) / (hi - lo) * (y1 - y0)
            pts.append((x, y))
        d.line(pts, fill=(38, 120, 118), width=2)
        d.line([(ox + 16, y1), (ox + 516, y1)], fill=(150, 150, 150),
               width=1)
        y = y1 + 12
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                72), fill=colour)
            y += 18
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: no foot under the floor, hip "
                   "93.5..98.0, knees bent, pitch in range.",
                   fill=(46, 160, 67))
    return sheet


def _draw_picture_sound_sheet(good, bad):
    """Two timelines, 0..4 s: a filled circle marks when each event
    is SEEN, a diamond when its cue is HEARD, joined by the delay
    the distance demands. Good: both diamonds land on their derived
    times. Bad: the cannon's diamond sits 0.5 s early, the gallop
    has no diamond, and a stray 'thunder' diamond names nothing."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    t_max = 4.0
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - bang 1.000 s after the flash, SHIPS"),
             (bad, "BAD - cannon 0.5 s early, gallop missing, "
                   "stray thunder"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        d.text((ox + 16, 34),
               "343 m/s: delay = distance / 343, pan = lateral / "
               "distance, level -6 dB per doubling",
               fill=(40, 40, 40))
        x0, x1 = ox + 60, ox + 516

        def tx(t):
            return x0 + (x1 - x0) * t / t_max

        for row, label in ((90, "SEEN"), (190, "HEARD")):
            d.line([(x0, row), (x1, row)], fill=(150, 150, 150),
                   width=1)
            d.text((ox + 16, row - 7), label, fill=(40, 40, 40))
            for k in range(5):
                gx = tx(k)
                d.line([(gx, row - 4), (gx, row + 4)],
                       fill=(180, 180, 180), width=1)
                d.text((gx - 6, row + 10), "%d s" % k,
                       fill=(120, 120, 120))
        colours = {"cannon": (38, 120, 118), "gallop": (176, 124, 31),
                   "thunder": (190, 40, 40)}
        for event in plan["events"]:
            colour = colours[event["name"]]
            sx, hx = (tx(event["picture_time_s"]),
                      tx(event["heard_time_s"]))
            d.line([(sx, 90), (hx, 190)], fill=colour, width=2)
            d.ellipse([sx - 6, 84, sx + 6, 96], fill=colour)
            d.text((sx - 20, 64), event["name"], fill=colour)
            d.text((sx - 20, 120), "%.0f m" % event["distance_m"],
                   fill=(40, 40, 40))
        placed = {c["name"]: c for c in bundle.get("cues", [])}
        planned = [e["name"] for e in plan["events"]]
        for event in plan["events"]:
            cue = placed.get(event["name"])
            hx = tx(event["heard_time_s"])
            if cue is None:
                d.ellipse([hx - 6, 184, hx + 6, 196],
                          outline=(190, 40, 40), width=2)
                d.text((hx - 24, 210), "no cue",
                       fill=(190, 40, 40))
                continue
            hx = tx(float(cue["heard_time_s"]))
            colour = colours[event["name"]]
            d.polygon([(hx, 180), (hx + 7, 190), (hx, 200),
                       (hx - 7, 190)], fill=colour)
            on_time = abs(float(cue["heard_time_s"])
                          - event["heard_time_s"]) <= 1.0 / plan["fps"]
            d.text((hx - 24, 210),
                   "%.2f s %s" % (cue["heard_time_s"],
                                  "OK" if on_time else "EARLY"),
                   fill=(46, 160, 67) if on_time else (190, 40, 40))
        for name, cue in placed.items():
            if name not in planned:
                hx = tx(float(cue["heard_time_s"]))
                d.polygon([(hx, 180), (hx + 7, 190), (hx, 200),
                           (hx - 7, 190)], fill=(190, 40, 40))
                d.text((hx - 24, 210), "stray: %s" % name,
                       fill=(190, 40, 40))
        result = picture_sound_delay_check(plan, bundle.get("cues"))
        y = 268
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                72), fill=colour)
            y += 18
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: every cue heard when the picture "
                   "says it should be.",
                   fill=(46, 160, 67))
    return sheet


def _draw_effort_budget_sheet(good, bad):
    """Two budget panels, 0..200 CU: one horizontal bar per element
    kind, a black budget line at 100 CU. Good: every bar fits left
    of the line (36 CU). Bad: the bars run past it (180 CU) and the
    unpriced 'hologram' row is red."""
    panel_w, panel_h = 540, 460
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    cu_max = 200.0
    colours = {"character": (38, 120, 118),
               "background": (176, 124, 31),
               "effect": (90, 90, 180),
               "text": (46, 160, 67),
               "camera": (120, 120, 120),
               "audio": (160, 80, 160),
               "prop": (180, 140, 40)}
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - 36.0 of 100 CU (36%), SHIPS"),
             (bad, "BAD - 180.0 of 100 CU (180%), BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        d.text((ox + 16, 34),
               "CU = cost/s x seconds x count, scaled by pixels / "
               "(1080x1920)",
               fill=(40, 40, 40))
        x0 = ox + 170
        x1 = ox + 516
        budget_x = x0 + (x1 - x0) * plan["budget_cu"] / cu_max
        y = 70
        rows = [(e["kind"], e["count"], e["cu"])
                for e in plan["elements"]]
        rows.append(("TOTAL", 1, plan["total_cu"]))
        for kind, count, cu in rows:
            is_total = kind == "TOTAL"
            colour = (30, 30, 30) if is_total else colours.get(
                kind, (190, 40, 40))
            label = "%s x%d" % (kind, count) if not is_total else "TOTAL"
            if kind in plan["unknown_kinds"]:
                label += "  UNPRICED"
            d.text((ox + 16, y), label, fill=colour)
            bar_w = (x1 - x0) * cu / cu_max
            if is_total:
                d.rectangle([x0, y + 2, x0 + max(bar_w, 1), y + 12],
                            outline=colour, width=2)
            else:
                d.rectangle([x0, y + 2, x0 + max(bar_w, 1), y + 12],
                            fill=colour)
            d.text((x0 + max(bar_w, 1) + 6, y),
                   "%.1f CU" % cu, fill=colour)
            y += 26
        d.line([(budget_x, 66), (budget_x, y - 4)],
               fill=(30, 30, 30), width=2)
        d.text((budget_x - 34, y + 2), "budget 100 CU",
               fill=(30, 30, 30))
        y += 26
        result = effort_budget_check(plan)
        for f in result["findings"]:
            colour = (190, 40, 40) if f["severity"] == "error" \
                else (176, 124, 31)
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"], f["message"]),
                                72), fill=colour)
            y += 18
        y += 4
        if result["findings"]:
            d.text((ox + 16, y),
                   "%d error(s), %d warning(s) -- BLOCKED"
                   % (result["errors"], result["warnings"]),
                   fill=(190, 40, 40))
        else:
            d.text((ox + 16, y),
                   "No findings: 36.0 CU of a 100 CU budget, every "
                   "element priced.",
                   fill=(46, 160, 67))
    return sheet


def _draw_beats_sheet(good, bad):
    """The 36-frame sheet: 6x6 frozen frames per film, each cell the
    beat playing at that frame's time; a white dot marks a join."""
    cell, gap = 84, 6
    panel_w = cell * 6 + gap * 7
    panel_h = 720
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - a beat every 0.8-2.2 s, joins carry"),
             (bad, "BAD - 3 errors, 3 warnings"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = director_beats_check(plan)
        beat_ids = [b["id"] for b in plan["beats"]]
        for n, t in enumerate(plan["sheet_times"]):
            frame = director_beats_frame(plan, t)
            colour = _BEAT_COLOURS[beat_ids.index(frame["beat"])
                                   % len(_BEAT_COLOURS)]
            row, col = divmod(n, 6)
            x = ox + gap + col * (cell + gap)
            y = 40 + gap + row * (cell + gap)
            d.rectangle([x, y, x + cell, y + cell], fill=colour)
            d.text((x + 4, y + 4), frame["beat"], fill=(255, 255, 255))
            d.text((x + 4, y + cell - 16), f"{t:.1f}s",
                   fill=(255, 255, 255))
            if frame["join"] is not None:
                d.ellipse([x + cell - 16, y + 4, x + cell - 4, y + 16],
                          fill=(255, 255, 255))
        y = 40 + gap * 7 + cell * 6 + 8
        d.text((ox + 16, y), _replay_clip(
            "beats: " + " | ".join(
                f"{b['id']} {b['duration_s']:.1f}s [{b['job']}] "
                f"{b['subject']!r}" for b in plan["beats"]), 78),
            fill=(40, 40, 40))
        y += 18
        if result["findings"]:
            for f in result["findings"]:
                d.text((ox + 16, y), _replay_clip(f["message"], 78),
                       fill=(190, 40, 40))
                y += 16
        else:
            d.text((ox + 16, y),
                   "No findings: a new beat every 0.8-2.2 s and every "
                   "join carries the thing being watched.",
                   fill=(46, 160, 67))
    return sheet


_CRITIC_BAR_KEYS = ("readability", "collision", "label_alignment",
                    "text_contrast", "safe_zones", "edge_cuts",
                    "seam_continuity", "motion_alive")


def _draw_critic_sheet(good, bad):
    """Score bars: 8 criteria per critic round, green >= 8, red below."""
    panel_w, panel_h = 540, 330
    sheet = Image.new("RGB", (panel_w * 2, panel_h), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    for i, (plan, title) in enumerate(
            ((good, "GOOD - every criterion >= 8, SHIPS"),
             (bad, "BAD - 4 below 8, worst 3 are the fix round"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        result = critic_check(plan)
        for n, key in enumerate(_CRITIC_BAR_KEYS):
            score = float(plan["scores"][key])
            y = 40 + n * 28
            colour = (46, 160, 67) if score >= 8 else (190, 40, 40)
            d.text((ox + 16, y), key, fill=(40, 40, 40))
            d.rectangle([ox + 170, y + 2, ox + 170 + 200, y + 12],
                        outline=(180, 180, 180))
            d.rectangle([ox + 170, y + 2,
                         ox + 170 + int(200 * score / 10.0), y + 12],
                        fill=colour)
            d.text((ox + 380, y), "%.1f/10" % score, fill=colour)
            if score >= 8:
                d.line([ox + 170 + 160, y + 2, ox + 170 + 160, y + 12],
                       fill=(30, 30, 30))
        y = 40 + 8 * 28 + 8
        if result["findings"]:
            for f in result["findings"]:
                d.text((ox + 16, y), _replay_clip(f["message"], 78),
                       fill=(190, 40, 40))
                y += 16
        else:
            d.text((ox + 16, y),
                   "No findings: the critic that is not the author "
                   "scores every criterion >= 8.",
                   fill=(46, 160, 67))
    return sheet



def _texture_atlas_sprites():
    sizes = [(200, 150), (180, 180), (150, 120), (120, 200),
             (100, 100), (90, 140), (80, 80), (140, 90),
             (70, 70), (60, 110), (110, 60), (50, 50)]
    names = ["crescent", "rosette", "arch", "minaret",
             "star", "lamp", "tile", "dome", "bead",
             "finial", "band", "dot"]
    return [{"name": n, "width": w, "height": h}
            for n, (w, h) in zip(names, sizes)]


def _texture_atlas_probe():
    """Twelve mixed-size ornament sprites packed for real by
    texture_atlas_pack (MaxRects, padding 4, rotation on)
    into a 512x512 atlas; occupancy measured off the sprite
    areas. All twelve place, occupancy over 60%."""
    sprites = _texture_atlas_sprites()
    packed = texture_atlas_pack(sprites, 512, 512, padding=4,
                                allow_rotate=True)
    assert packed["unplaced"] == []
    assert packed["occupancy"] > 0.60
    return {"film": {"name": "dua-reel-v3"},
            "atlas": {"name": "ornaments", "width": 512,
                      "height": 512, "padding": 4,
                      "allow_rotate": True,
                      "power_of_two": True},
            "sprites": sprites,
            "placements": packed["placements"],
            "measured": {"status": "completed"},
            "accepted": []}


def good_texture_atlas():
    """Real MaxRects pack, 12/12 placed, occupancy 63.6%.
    0 findings, texture_atlas_ready=True."""
    return {"plan": texture_atlas_plan(_texture_atlas_probe())}


def bad_texture_atlas():
    """Seven errors: no atlas name, one sprite unplaced, a
    size mismatch, out of bounds, an overlap, occupancy
    mostly air, job failed. BLOCKED."""
    sprites = [{"name": n, "width": 100, "height": 100}
               for n in ("a", "b", "c", "d")]
    d = {"film": {"name": "dua-reel-v3"},
         "atlas": {"name": "", "width": 512, "height": 512,
                   "padding": 4, "allow_rotate": False,
                   "power_of_two": True},
         "sprites": sprites,
         "placements": [
             {"name": "a", "x": 4, "y": 4, "width": 100,
              "height": 100, "rotated": False},
             {"name": "b", "x": 50, "y": 50, "width": 100,
              "height": 100, "rotated": False},
             {"name": "c", "x": 450, "y": 450, "width": 90,
              "height": 100, "rotated": False}],
         "measured": {"status": "failed"}, "accepted": []}
    return {"plan": texture_atlas_plan(d)}


def warn_texture_atlas():
    """Two warnings, still ships: the good pack declared in
    a 512x600 atlas — occupancy thins under 60% and the
    atlas is not power-of-two, so ready=False."""
    d = _texture_atlas_probe()
    d["atlas"] = dict(d["atlas"], height=600,
                      power_of_two=False)
    return {"plan": texture_atlas_plan(d)}


def _draw_texture_atlas_sheet(good, bad):
    """Atlas rectangles drawn to scale, one checklist row
    per guarantee, occupancy facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    colours = [(46, 134, 171), (242, 193, 78), (190, 90, 60),
               (46, 160, 67), (120, 90, 180), (200, 120, 160)]
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - real MaxRects pack, SHIPS"),
             (bad, "BAD - 7 texture-atlas errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = texture_atlas_check(plan)
        y = 44
        d.text((ox + 16, y),
               _replay_clip("film: %s, atlas: %s %sx%s pad %s"
                            % (plan["film"]["name"]
                               or "unnamed",
                               plan["atlas"]["name"]
                               or "unnamed",
                               plan["atlas"]["width"],
                               plan["atlas"]["height"],
                               plan["atlas"]["padding"]), 62),
               fill=(40, 40, 40))
        y += 28
        scale = 240.0 / max(plan["atlas"]["width"] or 1,
                            plan["atlas"]["height"] or 1)
        d.rectangle([ox + 16, y,
                     ox + 16 + plan["atlas"]["width"] * scale,
                     y + plan["atlas"]["height"] * scale],
                    outline=(90, 90, 90), width=2)
        for k, p in enumerate(plan["placements"]):
            d.rectangle(
                [ox + 16 + p["x"] * scale, y + p["y"] * scale,
                 ox + 16 + (p["x"] + p["width"]) * scale,
                 y + (p["y"] + p["height"]) * scale],
                fill=colours[k % len(colours)],
                outline=(40, 40, 40))
        y += int(plan["atlas"]["height"] * scale) + 14
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in TEXTURE_ATLAS_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("occupancy %s, sprites %s, "
                            "placed %s, POT %s"
                            % (round(facts["occupancy"], 3)
                               if facts["occupancy"]
                               is not None else None,
                               facts["sprite_count"],
                               facts["placed_count"],
                               facts["power_of_two"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "texture_atlas_ready=%s"
               % result["texture_atlas_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet


def _arap_probe(bend=60.0, converged=True):
    """A 9x5 scarf mesh bent for real by arap_deform
    (local/global ARAP): left edge pinned, far corner
    lifted. Strain/flips/area measured off the geometry."""
    mesh = arap_grid_mesh(9, 5)
    v = mesh["vertices"]
    handles = [
        {"vertex": 0, "x": v[0][0], "y": v[0][1]},
        {"vertex": 36, "x": v[36][0], "y": v[36][1]},
        {"vertex": 44, "x": v[44][0] - 20,
         "y": v[44][1] + bend}]
    sol = arap_deform(v, mesh["triangles"], handles,
                      iterations=200)
    assert sol["flipped"] == 0
    assert sol["handle_error"] < 1e-6
    return {"film": {"name": "dua-reel-v3"},
            "mesh": {"name": "scarf", **mesh},
            "handles": handles,
            "deformed": sol["positions"],
            "measured": {"status": "completed",
                         "iterations": sol["iterations"],
                         "converged": converged},
            "accepted": []}


def good_arap():
    """Real ARAP bend, max strain 13.9%, no flips.
    0 findings, arap_ready=True."""
    return {"plan": arap_plan(_arap_probe())}


def bad_arap():
    """Eight errors: no mesh name, isolated vertex,
    duplicate handle, handle not honoured, strain high,
    mean strain high, area extreme, solve failed."""
    mesh = arap_grid_mesh(9, 5)
    verts = mesh["vertices"] + [[400, 400]]
    d = {"film": {"name": "dua-reel-v3"},
         "mesh": {"name": "", "vertices": verts,
                  "triangles": mesh["triangles"]},
         "handles": [{"vertex": 0, "x": 0, "y": 0},
                     {"vertex": 0, "x": 0, "y": 0},
                     {"vertex": 44, "x": 320, "y": 160}],
         "deformed": [[x * 1.6, y * 1.6] for x, y in verts],
         "measured": {"status": "failed", "iterations": 3,
                      "converged": False},
         "accepted": []}
    return {"plan": arap_plan(d)}


def warn_arap():
    """Two warnings, still ships: a harder bend (worst
    strain 25.6%) reported unconverged, ready=False."""
    return {"plan": arap_plan(
        _arap_probe(bend=90.0, converged=False))}


def _draw_arap_sheet(good, bad):
    """Rest vs deformed mesh wireframes, one checklist row
    per guarantee, strain facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - real ARAP bend, SHIPS"),
             (bad, "BAD - 8 arap errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = arap_check(plan)
        y = 44
        d.text((ox + 16, y),
               _replay_clip("film: %s, mesh: %s, %d vertices, "
                            "%d triangles"
                            % (plan["film"]["name"] or "unnamed",
                               plan["mesh"]["name"]
                               or "unnamed",
                               len(plan["mesh"]["vertices"]),
                               len(plan["mesh"]["triangles"])),
                            62),
               fill=(40, 40, 40))
        y += 28
        rest = plan["mesh"]["vertices"]
        deformed = plan["deformed"]
        all_pts = rest + deformed
        min_x = min(p[0] for p in all_pts)
        min_y = min(p[1] for p in all_pts)
        span = max(max(p[0] for p in all_pts) - min_x,
                   max(p[1] for p in all_pts) - min_y, 1.0)
        scale = 300.0 / span

        def px(p):
            return (ox + 16 + (p[0] - min_x) * scale,
                    y + (p[1] - min_y) * scale)

        for tri in plan["mesh"]["triangles"]:
            d.polygon([px(rest[k]) for k in tri],
                      outline=(180, 180, 180))
        for tri in plan["mesh"]["triangles"]:
            if max(tri) < len(deformed):
                d.polygon([px(deformed[k]) for k in tri],
                          outline=(46, 134, 171))
        for h in plan["handles"]:
            hx, hy = px([h["x"], h["y"]])
            d.ellipse([hx - 5, hy - 5, hx + 5, hy + 5],
                      fill=(190, 40, 40))
        y += 316
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in ARAP_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("max strain %s, mean %s, flipped "
                            "%s, area %s..%s"
                            % (round(facts["max_strain"], 3)
                               if facts["max_strain"]
                               is not None else None,
                               round(facts["mean_strain"], 3)
                               if facts["mean_strain"]
                               is not None else None,
                               facts["flipped"],
                               round(facts["area_ratio_min"], 2)
                               if facts["area_ratio_min"]
                               is not None else None,
                               round(facts["area_ratio_max"], 2)
                               if facts["area_ratio_max"]
                               is not None else None), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "arap_ready=%s" % result["arap_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet


def _morph_circle():
    return [[160 + 110 * math.cos(2 * math.pi * i / 48),
             160 + 110 * math.sin(2 * math.pi * i / 48)]
            for i in range(48)]


def _morph_star(inner=70.0):
    return [[160 + (130 if i % 2 == 0 else inner)
             * math.cos(-math.pi / 2 + i * math.pi / 5),
             160 + (130 if i % 2 == 0 else inner)
             * math.sin(-math.pi / 2 + i * math.pi / 5)]
            for i in range(10)]


def _morph_probe(inner=70.0):
    """A circle morphed into a star for real by morph_shapes
    (arc-length resample + start alignment + eased frames);
    crossings/area/travel measured off the frames."""
    sol = morph_shapes(_morph_circle(), _morph_star(inner),
                       points=64, frames=9)
    assert sol["facts"]["self_intersections"] == 0
    assert sol["facts"]["endpoint_error"] == 0.0
    return {"film": {"name": "dua-reel-v3"},
            "morph": {"name": "moon-to-star",
                      "from": _morph_circle(),
                      "to": _morph_star(inner)},
            "frames": sol["frames"],
            "measured": {"status": "completed"},
            "accepted": []}


def good_morph():
    """Real circle-to-star morph, thinnest frame 71% area,
    no crossings. 0 findings, morph_ready=True."""
    return {"plan": morph_plan(_morph_probe())}


def bad_morph():
    """Six errors: no morph name, endpoint miss, frame
    self-intersecting, area collapse, step jump, job failed."""
    tiny = [[160 + 8 * math.cos(2 * math.pi * i / 32),
             160 + 8 * math.sin(2 * math.pi * i / 32)]
            for i in range(32)]
    pts = morph_resample(_morph_star(), 32)
    mid = pts[::2] + pts[1::2]
    d = {"film": {"name": "dua-reel-v3"},
         "morph": {"name": "", "from": _morph_circle(),
                   "to": _morph_star()},
         "frames": [tiny, tiny, mid, tiny, tiny],
         "measured": {"status": "failed"},
         "accepted": []}
    return {"plan": morph_plan(d)}


def warn_morph():
    """One warning, still ships: a sharper star pinches the
    thinnest frame to 46% of endpoint area, ready=False."""
    return {"plan": morph_plan(_morph_probe(inner=45.0))}


def _draw_morph_sheet(good, bad):
    """Morph frames as outlines, one checklist row per
    guarantee, measured facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet = Image.new("RGB", (panel_w * 2, panel_h),
                      (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - real circle-to-star morph, SHIPS"),
             (bad, "BAD - 6 morph errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = morph_check(plan)
        y = 44
        d.text((ox + 16, y),
               _replay_clip("film: %s, morph: %s, %d frames x "
                            "%d points"
                            % (plan["film"]["name"] or "unnamed",
                               plan["morph"]["name"]
                               or "unnamed",
                               len(plan["frames"]),
                               len(plan["frames"][0])
                               if plan["frames"] else 0), 62),
               fill=(40, 40, 40))
        y += 28
        frames = plan["frames"]
        picks = [frames[0], frames[len(frames) // 2],
                 frames[-1]] if frames else []
        all_pts = [p for f in frames for p in f]
        min_x = min(p[0] for p in all_pts)
        min_y = min(p[1] for p in all_pts)
        span = max(max(p[0] for p in all_pts) - min_x,
                   max(p[1] for p in all_pts) - min_y, 1.0)
        scale = 300.0 / span
        colours = [(180, 180, 180), (190, 120, 40),
                   (46, 134, 171)]
        for frame, colour in zip(picks, colours):
            d.polygon([(ox + 16 + (p[0] - min_x) * scale,
                        y + (p[1] - min_y) * scale)
                       for p in frame], outline=colour)
        y += 316
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in MORPH_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip("endpoint err %s, area min %s, "
                            "crossings %s, step %s"
                            % (round(facts["endpoint_error"], 4)
                               if facts["endpoint_error"]
                               is not None else None,
                               round(facts["area_ratio_min"], 3)
                               if facts["area_ratio_min"]
                               is not None else None,
                               facts["self_intersections"],
                               round(facts["step_max"], 3)
                               if facts["step_max"]
                               is not None else None), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "morph_ready=%s" % result["morph_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet


def _shot_sheet_probe(extra_hex=False):
    """A real closed sheet compiled by film_pipeline, expanded
    to 144 frames by shot_sheet_schedule; measured drawings are
    counted off the schedule, hexes off the sheet."""
    pal = ["#101828", "#f2c14e", "#2e86ab", "#f5f3ee"]
    if extra_hex:
        pal = pal + ["#123456"]
    sheet = compile_shot_sheet(
        "the girl catches the falling star", [
            {"name": "open", "seconds": 3, "drawings": 3,
             "hexes": [pal[0], pal[3]]},
            {"name": "rain", "seconds": 2, "drawings": 2,
             "hexes": [pal[0], pal[2]],
             "fast_elements": ["rain"]},
            {"name": "catch", "seconds": 4, "drawings": 24,
             "sakuga": True,
             "hexes": [pal[0], pal[1], pal[3]]},
            {"name": "close", "seconds": 3, "drawings": 3,
             "hexes": [pal[2], pal[3]]}],
        pal, dialogue="got you", aspect="9:16")
    sched = shot_sheet_schedule(sheet, fps=12)
    assert len(sched["frames"]) == 144
    measured = {"status": "completed",
                "dialogue_spoken": "got you", "shots": [
                    {"name": s["name"],
                     "seconds": s["seconds"],
                     "drawings": len({
                         f["drawing"]
                         for f in sched["frames"]
                         if f["shot"] == s["name"]}),
                     "hexes_used": list(s["hexes"])}
                    for s in sheet["shots"]]}
    return {"film": {"name": "dua-reel-v3"}, "sheet": sheet,
            "measured": measured, "accepted": []}


def good_shot_sheet():
    """12s sheet, one hero, closed palette kept in the render.
    0 findings, shot_sheet_ready=True."""
    return {"plan": shot_sheet_plan(_shot_sheet_probe())}


def bad_shot_sheet():
    """Seven errors: film unnamed, 10s total, two heroes, hex
    off the sheet, non-hero over drawing budget, dialogue not
    verbatim, job failed."""
    pal = ["#101828", "#f2c14e", "#f5f3ee"]
    sheet = {"logline": "two heroes fight the budget",
             "total_seconds": 10.0, "palette": pal,
             "dialogue": "got you", "shots": [
                 {"name": "a", "start": 0.0, "seconds": 3.0,
                  "drawings": 20, "sakuga": True,
                  "hexes": [pal[0]]},
                 {"name": "b", "start": 3.0, "seconds": 4.0,
                  "drawings": 20, "sakuga": True,
                  "hexes": [pal[1]]},
                 {"name": "c", "start": 7.0, "seconds": 3.0,
                  "drawings": 3, "sakuga": False,
                  "hexes": [pal[2]]}]}
    measured = {"status": "failed",
                "dialogue_spoken": "gotcha", "shots": [
                    {"name": "a", "seconds": 3.0,
                     "drawings": 20,
                     "hexes_used": [pal[0], "#ff0000"]},
                    {"name": "b", "seconds": 4.0,
                     "drawings": 20, "hexes_used": [pal[1]]},
                    {"name": "c", "seconds": 3.0,
                     "drawings": 9, "hexes_used": [pal[2]]}]}
    return {"plan": shot_sheet_plan(
        {"film": {"name": ""}, "sheet": sheet,
         "measured": measured, "accepted": []})}


def warn_shot_sheet():
    """One warning, still ships: a sheet hex never rendered,
    ready=False."""
    return {"plan": shot_sheet_plan(
        _shot_sheet_probe(extra_hex=True))}


def _draw_shot_sheet_sheet(good, bad):
    """Shot timeline bars in sheet colours, one checklist row
    per guarantee, measured facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - closed sheet obeyed, SHIPS"),
             (bad, "BAD - 7 shot-sheet errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = shot_sheet_check(plan)
        sheet = plan["sheet"]
        y = 44
        d.text((ox + 16, y),
               _replay_clip(
                   "film: %s, total %ss, %d shots, palette %s"
                   % (plan["film"]["name"] or "unnamed",
                      sheet.get("total_seconds"),
                      len(sheet.get("shots") or []),
                      " ".join(sheet.get("palette") or [])),
                   62),
               fill=(40, 40, 40))
        y += 28
        total = sheet.get("total_seconds") or 1.0
        for s in sheet.get("shots") or []:
            x0 = ox + 16 + int(508 * (s.get("start") or 0)
                               / total)
            x1 = ox + 16 + int(508 * ((s.get("start") or 0)
                                      + (s.get("seconds")
                                         or 0)) / total)
            hexv = (s.get("hexes") or ["#888888"])[0]
            rgb = tuple(int(hexv[j:j + 2], 16)
                        for j in (1, 3, 5))
            d.rectangle([x0, y, max(x1 - 2, x0 + 4), y + 54],
                        fill=rgb,
                        outline=(190, 40, 40)
                        if s.get("sakuga") else (90, 90, 90),
                        width=3 if s.get("sakuga") else 1)
            d.text((x0 + 4, y + 58),
                   "%s %ss%s" % (s.get("name"),
                                 s.get("seconds"),
                                 " HERO" if s.get("sakuga")
                                 else ""),
                   fill=(40, 40, 40))
        y += 96
        for hx in sheet.get("palette") or []:
            rgb = tuple(int(hx[j:j + 2], 16)
                        for j in (1, 3, 5))
            d.rectangle([ox + 16, y, ox + 44, y + 18],
                        fill=rgb, outline=(90, 90, 90))
            d.text((ox + 52, y + 2), hx, fill=(40, 40, 40))
            y += 24
        y += 8
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in SHOT_SHEET_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip(
                   "heroes %s, hero share %s, outside %s, "
                   "max non-hero drawings %s"
                   % (facts["hero_shots"],
                      facts["hero_share"],
                      facts["outside_hexes"],
                      facts["max_nonhero_drawings"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "shot_sheet_ready=%s"
               % result["shot_sheet_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img



def _sprite_manifest_probe(spare=False):
    """Real pack + compile: texture_atlas_pack packs 8 frames
    into 1024x512, sprite_manifest_compile builds timelines."""
    sprites = [{"name": "braid_sway_0%d" % i,
                "width": 120 + i * 4, "height": 180}
               for i in range(4)] + [
              {"name": "scarf_wave_0%d" % i, "width": 140,
               "height": 160 + i * 6} for i in range(4)]
    if spare:
        sprites.append({"name": "spare_00", "width": 60,
                        "height": 60})
    packed = texture_atlas_pack(sprites, 1024, 512, padding=4)
    assert packed["unplaced"] == []
    frames = [{"name": q["name"], "x": q["x"], "y": q["y"],
               "width": q["width"], "height": q["height"],
               "pivot": [0.5, 0.92]}
              for q in packed["placements"]]
    manifest = sprite_manifest_compile(
        "dua_atlas.png", 1024, 512, frames, [
            {"name": "braid_sway", "fps": 12, "loop": True,
             "frames": ["braid_sway_0%d" % i
                        for i in range(4)]},
            {"name": "scarf_wave", "fps": 8, "loop": True,
             "frames": [{"frame": "scarf_wave_0%d" % i,
                         "hold": 2} for i in range(4)]}])
    measured = {"status": "completed",
                "image_size": [1024, 512],
                "frames_present": sorted(manifest["frames"])}
    return {"film": {"name": "dua-reel-v3"},
            "manifest": manifest, "measured": measured,
            "accepted": []}


def good_sprite_manifest():
    """8 packed frames, 2 animations, steady pivots. 0
    findings, sprite_manifest_ready=True."""
    return {"plan": sprite_manifest_plan(
        _sprite_manifest_probe())}


def bad_sprite_manifest():
    """Seven errors: film unnamed, rect outside, rect overlap,
    pivot outside, fps invalid, missing frame ref, job failed."""
    manifest = {
        "version": 1,
        "meta": {"image": "bad_atlas.png", "size": [512, 512]},
        "frames": {
            "a": {"rect": [0, 0, 100, 100],
                  "pivot": [0.5, 0.9]},
            "b": {"rect": [50, 50, 100, 100],
                  "pivot": [0.5, 0.9]},
            "c": {"rect": [480, 0, 100, 100],
                  "pivot": [0.5, 0.9]},
            "d": {"rect": [300, 300, 80, 80],
                  "pivot": [1.4, 0.5]}},
        "animations": {"walk": {
            "fps": 0, "loop": True, "total_seconds": 0.4,
            "timeline": [
                {"frame": n, "start": i * 0.1,
                 "duration": 0.1}
                for i, n in enumerate(
                    ["a", "b", "c", "d", "missing"])]}}}
    measured = {"status": "failed", "image_size": [512, 512],
                "frames_present": ["a", "b", "c", "d"]}
    return {"plan": sprite_manifest_plan(
        {"film": {"name": ""}, "manifest": manifest,
         "measured": measured, "accepted": []})}


def warn_sprite_manifest():
    """One warning, still ships: a packed frame never
    animated, ready=False."""
    return {"plan": sprite_manifest_plan(
        _sprite_manifest_probe(spare=True))}


def _draw_sprite_manifest_sheet(good, bad):
    """Atlas rects to scale, one checklist row per guarantee,
    measured facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    colours = [(46, 134, 171), (242, 193, 78), (190, 40, 40),
               (46, 160, 67), (120, 80, 160), (230, 126, 34),
               (26, 188, 156), (90, 90, 90), (200, 100, 150)]
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - manifest honest, SHIPS"),
             (bad, "BAD - 7 manifest errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = sprite_manifest_check(plan)
        man = plan["manifest"]
        size = man["meta"]["size"]
        y = 44
        d.text((ox + 16, y),
               _replay_clip(
                   "film: %s, image %s %sx%s, %d frames, "
                   "%d animations"
                   % (plan["film"]["name"] or "unnamed",
                      man["meta"]["image"], size[0], size[1],
                      len(man["frames"]),
                      len(man["animations"])), 62),
               fill=(40, 40, 40))
        y += 28
        scale = min(508 / size[0], 254 / size[1])
        d.rectangle([ox + 16, y,
                     ox + 16 + int(size[0] * scale),
                     y + int(size[1] * scale)],
                    outline=(90, 90, 90), width=2)
        for j, (name, f) in enumerate(
                sorted(man["frames"].items())):
            x, yy, w, h = f["rect"]
            d.rectangle(
                [ox + 16 + int(x * scale), y + int(yy * scale),
                 ox + 16 + int((x + w) * scale),
                 y + int((yy + h) * scale)],
                fill=colours[j % len(colours)],
                outline=(30, 30, 30))
            d.text((ox + 20 + int(x * scale),
                    y + 4 + int(yy * scale)),
                   _replay_clip(name, 14), fill=(255, 255, 255))
        y += int(size[1] * scale) + 14
        for aname, a in sorted(man["animations"].items()):
            d.text((ox + 16, y),
                   _replay_clip(
                       "%s: %s fps, loop=%s, total %ss, %d "
                       "entries" % (aname, a["fps"], a["loop"],
                                    a["total_seconds"],
                                    len(a["timeline"])), 62),
                   fill=(40, 40, 40))
            y += 22
        y += 6
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in SPRITE_MANIFEST_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        facts = result["facts"]
        d.text((ox + 16, y),
               _replay_clip(
                   "unused %s, max pivot drift %s, totals %s"
                   % (facts["unused_frames"],
                      facts["max_pivot_drift"],
                      facts["totals"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "sprite_manifest_ready=%s"
               % result["sprite_manifest_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img



_FONT_QA_TEXTS = [
    "اللَّهُمَّ ارْزُقْنَا نُورًا فِي الْقُلُوبِ",
    "يَا رَبِّ اشْرَحْ لِي صَدْرِي",
]


def _font_qa_bundle():
    """Real probe: font_qa_probe reads the bundled Amiri-Bold
    sfnt/cmap/features against the exact dua texts."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "fonts", "Amiri-Bold.ttf")
    measured = font_qa_probe(path, _FONT_QA_TEXTS)
    assert measured["missing"] == []
    return {"film": {"name": "dua-reel-v3"},
            "font": {"family": measured["family"],
                     "path": "fonts/Amiri-Bold.ttf"},
            "texts": list(_FONT_QA_TEXTS),
            "measured": measured, "accepted": []}


def good_font_qa():
    """Amiri really probed: full coverage, shaping + mark
    features present. 0 findings, font_qa_ready=True."""
    return {"plan": font_qa_plan(_font_qa_bundle())}


def bad_font_qa():
    """Seven errors: film unnamed, font undeclared, missing
    glyphs, presentation forms, shaping features missing,
    mark features missing, job failed."""
    texts = ["اللَّهُمَّ ﷲ"]
    measured = {"status": "failed", "family": "Fake Arabic",
                "units_per_em": 1000, "num_glyphs": 120,
                "ascender": 800, "descender": -200,
                "tables": ["GDEF", "GPOS", "GSUB", "cmap"],
                "features": ["liga"],
                "cmap_count": 40,
                "present": [0x20, 0x627, 0x644],
                "missing": []}
    return {"plan": font_qa_plan(
        {"film": {"name": ""},
         "font": {"family": "", "path": ""},
         "texts": texts, "measured": measured,
         "accepted": []})}


def warn_font_qa():
    """Two warnings, still ships: liga dropped from the
    measured features and the declared family name drifted,
    ready=False."""
    bundle = _font_qa_bundle()
    bundle["font"]["family"] = "Amiri Bold"
    bundle["measured"]["features"] = [
        f for f in bundle["measured"]["features"]
        if f != "liga"]
    return {"plan": font_qa_plan(bundle)}


def _draw_font_qa_sheet(good, bad):
    """The dua texts set in the probed font, one checklist
    row per guarantee, measured facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        font_ar = ImageFont.truetype(
            os.path.join(here, "fonts", "Amiri-Bold.ttf"), 34)
    except Exception:
        font_ar = font_small
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - font really probed, SHIPS"),
             (bad, "BAD - 7 font QA errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = font_qa_check(plan)
        facts = result["facts"]
        y = 44
        d.text((ox + 16, y),
               _replay_clip(
                   "film: %s, font %s (%s)"
                   % (plan["film"]["name"] or "unnamed",
                      plan["font"]["family"] or "undeclared",
                      plan["font"]["path"] or "no path"), 62),
               fill=(40, 40, 40))
        y += 28
        for text in plan["texts"]:
            d.text((ox + panel_w - 16, y), text,
                   font=font_ar, fill=(90, 20, 40),
                   anchor="ra")
            y += 52
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "coverage %s/%s (%.0f%%), cmap %s, "
                   "glyphs %s, upem %s"
                   % (facts["present"], facts["required"],
                      facts["coverage"] * 100,
                      facts["cmap_count"],
                      facts["num_glyphs"],
                      facts["units_per_em"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               _replay_clip("features: %s"
                            % ", ".join(facts["features"]),
                            62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in FONT_QA_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               _replay_clip(
                   "missing %s, marks %s, pres-forms %s"
                   % (facts["missing"],
                      facts["marks_in_text"],
                      facts["presentation_forms"]), 62),
               fill=(40, 40, 40))
        y += 22
        d.text((ox + 16, y),
               "font_qa_ready=%s" % result["font_qa_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img



_CAPTION_QA_GOOD_SRT = """1
00:00:00,500 --> 00:00:03,000
اللهم ارزقنا نورا
في القلوب

2
00:00:03,200 --> 00:00:05,700
يا رب اشرح لي صدري

3
00:00:05,900 --> 00:00:08,400
ويسر لي أمري
"""

_CAPTION_QA_TRANSCRIPT = (
    "اللهم ارزقنا نورا في القلوب "
    "يا رب اشرح لي صدري ويسر لي أمري")


def _caption_qa_bundle(srt, film=None, source=None,
                       transcript=None):
    """Real parse: caption_qa_parse reads the SRT text into
    measured cues the gate then judges."""
    return {"film": film or {"name": "dua-reel-v3",
                             "duration_s": 9.0},
            "source": source or {"format": "srt",
                                 "path": "dua.srt"},
            "transcript": _CAPTION_QA_TRANSCRIPT
            if transcript is None else transcript,
            "measured": caption_qa_parse(srt),
            "accepted": []}


def good_caption_qa():
    """Real SRT parsed: 3 cues, verbatim, humane reading.
    0 findings, caption_qa_ready=True."""
    return {"plan": caption_qa_plan(
        _caption_qa_bundle(_CAPTION_QA_GOOD_SRT))}


def bad_caption_qa():
    """Eleven errors: film/source undeclared, flash cue,
    unreadable speed, overlong line, overlap, past film
    end, overlong hold, three lines, not verbatim, parse
    error."""
    srt = """1
00:00:00,000 --> 00:00:00,400
اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدري ويسر لي أمري كله

2
00:00:00,300 --> 00:00:12,000
سطر أول
سطر ثان
سطر ثالث

garbage block
"""
    return {"plan": caption_qa_plan(_caption_qa_bundle(
        srt, film={"name": "", "duration_s": 9.0},
        source={"format": "", "path": ""},
        transcript="نص مختلف تماما"))}


def warn_caption_qa():
    """Two warnings, still ships: first cue reads fast and
    the gap before cue two flashes, ready=False."""
    srt = """1
00:00:00,500 --> 00:00:01,700
اللهم ارزقنا نورا في القلوب

2
00:00:01,740 --> 00:00:04,240
يا رب اشرح لي صدري

3
00:00:04,440 --> 00:00:06,940
ويسر لي أمري
"""
    return {"plan": caption_qa_plan(
        _caption_qa_bundle(srt))}


def _draw_caption_qa_sheet(good, bad):
    """Cue timeline bars measured off the parse, one
    checklist row per guarantee, facts, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - real SRT parsed, SHIPS"),
             (bad, "BAD - 11 caption QA errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = caption_qa_check(plan)
        facts = result["facts"]
        y = 44
        d.text((ox + 16, y),
               _replay_clip(
                   "film: %s (%.1fs), source %s (%s)"
                   % (plan["film"]["name"] or "unnamed",
                      plan["film"]["duration_s"] or 0,
                      plan["source"]["path"] or "undeclared",
                      plan["source"]["format"] or "?"), 62),
               fill=(40, 40, 40))
        y += 26
        span = max(plan["film"]["duration_s"] or 9.0, 1.0)
        for cue in plan["measured"]["cues"]:
            x0 = ox + 16 + int(480 * cue["start"] / span)
            x1 = ox + 16 + int(480 * min(cue["end"], span)
                               / span)
            d.rectangle([x0, y, max(x1, x0 + 3), y + 16],
                        fill=(90, 20, 40))
            _draw_mixed(d, ox + 16, y + 20,
                        _replay_clip(
                            "cue %s %.2f-%.2fs: %s"
                            % (cue["id"], cue["start"],
                               cue["end"], cue["text"]), 62),
                        font_small, (40, 40, 40))
            y += 44
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "cues %s, max %.1f cps, mean %.1f cps, "
                   "parse errors %s"
                   % (facts["cue_count"], facts["max_cps"],
                      facts["mean_cps"],
                      facts["parse_errors"]), 62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in CAPTION_QA_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "caption_qa_ready=%s"
               % result["caption_qa_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img


_ARABIC_SPELL_LEXICON = (
    "اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدري ويسر "
    "أمري واجعل يومنا وبركة ورحمة وسلاما على أهلنا جميعا"
).split()

_ARABIC_SPELL_TEXT = (
    "اللهم ارزقنا نورا في القلوب يا رب اشرح لي صدرى ويسر "
    "امرى واجعل يومنا نورا وبركة ورحمة وسلاما على أهلنا "
    "جميعا كده")


def _arabic_spell_bundle(text=None, film=None, source=None,
                         measured=None):
    """Real fix: arabic_spell_fix corrects the dua copy
    against the lexicon; protected كده stays dialect."""
    text = _ARABIC_SPELL_TEXT if text is None else text
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {
                "text": text,
                "lexicon_size": len(_ARABIC_SPELL_LEXICON)},
            "protected": ["كده"],
            "measured": measured or arabic_spell_fix(
                text, _ARABIC_SPELL_LEXICON,
                protected=["كده"]),
            "accepted": []}


def good_arabic_spell():
    """Real correction: صدرى->صدري, امرى->أمري past the
    margin, كده protected. 0 findings, ready=True."""
    return {"plan": arabic_spell_plan(_arabic_spell_bundle())}


def bad_arabic_spell():
    """Eight errors: film/source undeclared, cost over
    budget, thin margin, protected changed, budget blown,
    unlisted change, job failed."""
    measured = {
        "status": "failed",
        "original": "كده صدرى امرى نورا",
        "corrected": "هكذا صدري أمري ضياء",
        "changes": [
            {"index": 0, "from": "كده", "to": "هكذا",
             "cost": 2.0, "margin": 0.1, "candidates": []},
            {"index": 1, "from": "صدرى", "to": "صدري",
             "cost": 0.3, "margin": 1.0, "candidates": []}],
        "uncertain": [], "words": 4, "protected_kept": 0,
        "lexicon_size": 20, "margin": 0.25, "max_cost": 1.2}
    return {"plan": arabic_spell_plan(_arabic_spell_bundle(
        film={"name": ""},
        source={"text": "", "lexicon_size": 0},
        measured=measured))}


def warn_arabic_spell():
    """One warning, still ships: زقزقة has no candidate in
    budget, kept verbatim for the owner, ready=False."""
    text = _ARABIC_SPELL_TEXT + " زقزقة"
    return {"plan": arabic_spell_plan(
        _arabic_spell_bundle(text=text))}


def _draw_arabic_spell_sheet(good, bad):
    """Original/corrected copy, swap rows with cost+margin,
    one checklist row per guarantee, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - margin swaps only, SHIPS"),
             (bad, "BAD - 8 spelling errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = arabic_spell_check(plan)
        facts = result["facts"]
        measured = plan["measured"]
        y = 44
        for label, key in (("original", "original"),
                           ("corrected", "corrected")):
            d.text((ox + 16, y), label + ":",
                   fill=(40, 40, 40))
            y += 22
            _draw_mixed(d, ox + 16, y,
                        _replay_clip(
                            str(measured.get(key, "")), 62),
                        font_small, (40, 40, 40))
            y += 28
        for c in measured.get("changes", []):
            _draw_mixed(
                d, ox + 16, y,
                _replay_clip(
                    "swap %s -> %s cost %.2f margin %s"
                    % (c.get("from"), c.get("to"),
                       c.get("cost", 0),
                       c.get("margin")), 62),
                font_small, (90, 20, 40))
            y += 24
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "words %s, changed %s (%.1f%%), "
                   "uncertain %s, protected kept %s"
                   % (facts["words"], facts["changed"],
                      facts["changed_share"] * 100,
                      facts["uncertain"],
                      facts["protected_kept"]), 62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in ARABIC_SPELL_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "arabic_spell_ready=%s"
               % result["arabic_spell_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            _draw_mixed(d, ox + 16, y,
                        _replay_clip("[%s] %s" % (f["code"],
                                                  f["message"]),
                                     72), font_small,
                        (190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img


_GRADE_LUT_RECIPE = {
    "exposure_ev": 0.10, "contrast": 1.06,
    "saturation": 1.10, "temperature": 0.35, "tint": 0.03,
    "slope": [1.02, 1.0, 0.98],
    "offset": [0.008, 0.004, 0.0],
    "power": [0.96, 0.97, 0.98]}


def _grade_lut_still_pixels():
    """Synthetic dawn still: sky gradient, skin tone, gold
    gradient, shadow -- 100 real pixels to probe the LUT."""
    pixels = []
    for i in range(40):
        t = i / 39
        pixels.append([0.20 + 0.45 * t, 0.30 + 0.30 * t,
                       0.50 - 0.20 * t])
    for _ in range(20):
        pixels.append([0.68, 0.50, 0.38])
    for i in range(20):
        t = i / 19
        pixels.append([0.66 + 0.16 * t, 0.52 + 0.12 * t,
                       0.20 + 0.08 * t])
    for _ in range(20):
        pixels.append([0.12, 0.10, 0.14])
    return pixels


def _grade_lut_bundle(recipe=None, film=None, source=None,
                      measured=None):
    """Real bake: grade_lut_compile writes the 33^3 .cube,
    grade_lut_parse reads it back, grade_lut_measure probes
    it on the dawn still pixels."""
    if measured is None:
        compiled = grade_lut_compile(
            recipe or _GRADE_LUT_RECIPE, title="dawn-gold")
        measured = dict(compiled)
        measured.update(grade_lut_measure(
            compiled, _grade_lut_still_pixels()))
        measured["parse_errors"] = grade_lut_parse(
            compiled["cube"])["errors"]
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"look": "dawn-gold",
                                 "still": "dawn-still.png"},
            "measured": measured,
            "accepted": []}


def good_grade_lut():
    """Real dawn-gold bake: 35,937 entries, parse clean,
    apply error tiny, 0% clipped. 0 findings, ready=True."""
    return {"plan": grade_lut_plan(_grade_lut_bundle())}


def bad_grade_lut():
    """Eight errors: film/source undeclared, exposure out of
    range, entry count wrong, parse errors, clipping high,
    grey ramp inverted, job failed."""
    measured = {
        "status": "failed", "size": 33, "entry_count": 100,
        "recipe": dict(_GRADE_LUT_RECIPE, exposure_ev=3.0),
        "parse_errors": ["entries 100 != 33^3"],
        "samples": 100, "mean_apply_error": 0.0001,
        "max_apply_error": 0.001, "clipped_share": 0.40,
        "mean_shift": 0.20, "max_step": 0.05,
        "grey_worst_drop": 0.05, "sha256": "deadbeef"}
    return {"plan": grade_lut_plan(_grade_lut_bundle(
        film={"name": ""},
        source={"look": "", "still": ""},
        measured=measured))}


def warn_grade_lut():
    """One warning, still ships: exposure +0.18 EV clips 5%
    of the still, ready=False."""
    recipe = dict(_GRADE_LUT_RECIPE, exposure_ev=0.18)
    return {"plan": grade_lut_plan(
        _grade_lut_bundle(recipe=recipe))}


def _draw_grade_lut_sheet(good, bad):
    """Before/after still swatches graded through the real
    LUT, one checklist row per guarantee, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    compiled = grade_lut_compile(_GRADE_LUT_RECIPE,
                                 title="dawn-gold")
    pixels = _grade_lut_still_pixels()
    graded = grade_lut_apply(compiled["entries"],
                             compiled["size"], pixels)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - dawn-gold LUT, SHIPS"),
             (bad, "BAD - 8 grade errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = grade_lut_check(plan)
        facts = result["facts"]
        y = 44
        d.text((ox + 16, y), "still before -> after (LUT):",
               fill=(40, 40, 40))
        y += 24
        for row in range(4):
            for col in range(10):
                idx = row * 25 + col * 2
                before = tuple(int(round(v * 255))
                               for v in pixels[idx])
                after = tuple(int(round(v * 255))
                              for v in graded[idx])
                x0 = ox + 16 + col * 50
                d.rectangle([x0, y, x0 + 22, y + 26],
                            fill=before)
                d.rectangle([x0 + 24, y, x0 + 46, y + 26],
                            fill=after)
            y += 32
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "size %s, entries %s, samples %s, "
                   "mean err %s, clipped %.1f%%, shift %s"
                   % (facts["size"], facts["entry_count"],
                      facts["samples"],
                      facts["mean_apply_error"],
                      (facts["clipped_share"] or 0) * 100,
                      facts["mean_shift"]), 62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in GRADE_LUT_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "grade_lut_ready=%s"
               % result["grade_lut_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"],
                                              f["message"]),
                                 72),
                   fill=(190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img


def _auto_grade_still_pixels():
    """Synthetic tungsten still: a neutral ramp + skin tone
    shot under warm light (R x1.18, B x0.72) -- 100 real
    pixels carrying a strong orange cast."""
    pixels = []
    for i in range(60):
        base = 0.12 + 0.45 * (i / 59)
        pixels.append([base * 1.18, base, base * 0.72])
    for _ in range(40):
        pixels.append([0.48 * 1.18, 0.38, 0.27 * 0.72])
    return pixels


def _auto_grade_bundle(strength=1.0, film=None, source=None,
                       measured=None):
    """Real correction: auto_grade_correct measures the
    tungsten still, solves gains/EV/contrast/saturation,
    applies and re-measures."""
    if measured is None:
        measured = auto_grade_correct(
            _auto_grade_still_pixels(), strength=strength)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"still": "tungsten-still.png"},
            "measured": measured,
            "accepted": []}


def good_auto_grade():
    """Real tungsten correction: cast 0.62 -> 0.02, median
    lands on target, 0% clipped. 0 findings, ready=True."""
    return {"plan": auto_grade_plan(_auto_grade_bundle())}


def bad_auto_grade():
    """Eight errors: film/source undeclared, too few samples,
    strength invalid, gain out of range, cast remains and not
    improved, job failed."""
    measured = {
        "status": "failed", "samples": 12, "strength": 1.4,
        "target_mid": 0.42,
        "recipe": {"exposure_ev": 0.2, "contrast": 1.0,
                   "saturation": 1.0, "temperature": 0.0,
                   "tint": 0.0, "slope": [0.7, 1.0, 1.9],
                   "offset": [0.0, 0.0, 0.0],
                   "power": [1.0, 1.0, 1.0]},
        "cast_before": 0.30, "cast_after": 0.34,
        "median_before": 0.40, "median_after": 0.42,
        "clipped_share": 0.0, "sha256": "deadbeef"}
    return {"plan": auto_grade_plan(_auto_grade_bundle(
        film={"name": ""}, source={"still": ""},
        measured=measured))}


def warn_auto_grade():
    """One warning, still ships: strength 0.9 leaves a small
    cast (0.046), ready=False."""
    return {"plan": auto_grade_plan(
        _auto_grade_bundle(strength=0.9))}


def _word_caption_words(step=0.4, dur=0.35):
    """Real dua word timings (faster-whisper shape)."""
    words = ["اللهم", "ارحمنا", "برحمتك", "الواسعة", "يا",
             "أرحم", "الراحمين", "واغفر", "لنا", "ذنوبنا"]
    out, t = [], 0.0
    for i, word in enumerate(words):
        if i == 6:
            t += 0.55
        out.append((word, round(t, 3), round(t + dur, 3)))
        t += step
    return out


def _word_caption_bundle(words=None, film=None, source=None,
                         measured=None):
    if measured is None:
        measured = word_caption_compile(
            words if words is not None
            else _word_caption_words())
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"timings": "dua-whisper.json"},
            "measured": measured, "accepted": []}


def good_word_caption():
    """10 dua words -> 2 cues, VTT round-trip drift 0,
    verbatim. 0 findings, ready=True."""
    return {"plan": word_caption_plan(_word_caption_bundle())}


def bad_word_caption():
    """Eight errors: film/source undeclared, too few words,
    no cues, reading too fast, drift high, not verbatim,
    job failed (sha honestly pins the empty VTT)."""
    measured = {
        "status": "failed", "word_count": 2, "cue_count": 0,
        "max_words_per_cue": 2, "max_cue_s": 1.0,
        "max_cps": 40.0, "min_word_s": 0.3, "max_word_s": 0.4,
        "max_drift_s": 0.2, "verbatim": False,
        "vtt": "", "srt": "",
        "sha256": hashlib.sha256(b"").hexdigest()}
    return {"plan": word_caption_plan(_word_caption_bundle(
        film={"name": ""}, source={"timings": ""},
        measured=measured))}


def warn_word_caption():
    """One warning, still ships: fast dua words read at
    >17 chars/s, ready=False."""
    return {"plan": word_caption_plan(_word_caption_bundle(
        words=_word_caption_words(step=0.27, dur=0.25)))}


def _vad_samples(phrases=((0.5, 1.2, 180), (2.5, 1.6, 150),
                          (4.7, 1.0, 200)), total_s=6.2):
    """Synthetic dua-like audio: voiced harmonic phrases in
    quiet room noise, deterministic seed."""
    import math as _math
    import random as _random
    rng = _random.Random(7)
    sr = 16000
    out = [rng.gauss(0, 0.001) for _ in range(int(total_s * sr))]
    for start, dur, freq in phrases:
        n = int(dur * sr)
        base = int(start * sr)
        for i in range(n):
            t = i / sr
            env = min(1.0, i / (0.05 * sr), (n - i) / (0.05 * sr))
            out[base + i] += env * (
                0.35 * _math.sin(2 * _math.pi * freq * t)
                + 0.15 * _math.sin(2 * _math.pi * 2 * freq * t))
    return out


def _vad_bundle(samples=None, film=None, source=None,
                measured=None):
    if measured is None:
        measured = vad_segment(
            samples if samples is not None else _vad_samples())
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"audio": "dua-voice.wav"},
            "measured": measured, "accepted": []}


def good_vad():
    """3 dua phrases segmented for real. 0 findings,
    ready=True."""
    return {"plan": vad_plan(_vad_bundle())}


def bad_vad():
    """Eight errors: film/source undeclared, no segments,
    speech too little, peak clipping, noise floor high,
    sha mismatch, job failed."""
    measured = {
        "status": "failed", "duration_s": 6.2,
        "segment_count": 0, "speech_ratio": 0.0,
        "max_gap_s": 0.0, "min_segment_s": 0.0,
        "peak_dbfs": 2.5, "noise_floor_dbfs": -10.0,
        "threshold_dbfs": -30.0, "segments": [],
        "sha256": "0" * 64}
    return {"plan": vad_plan(_vad_bundle(
        film={"name": ""}, source={"audio": ""},
        measured=measured))}


def warn_vad():
    """One warning, still ships: two phrases 5s apart leave
    a long silence gap, ready=False."""
    samples = _vad_samples(
        phrases=((0.5, 1.2, 180), (6.7, 1.2, 150)),
        total_s=8.4)
    return {"plan": vad_plan(_vad_bundle(samples=samples))}


def _lyric_anchor_known():
    return ("اللهم اني اسالك العفو والعافية في الدنيا "
            "والاخرة يا رب").split()


def _lyric_anchor_bundle(measured=None, film=None, source=None,
                         asr=None):
    known = _lyric_anchor_known()
    if measured is None:
        if asr is None:
            asr = [{"word": w, "start_s": 0.5 + i * 0.45,
                    "end_s": 0.85 + i * 0.45}
                   for i, w in enumerate(known)]
            # ASR stretches one word, mishears one, drops one.
            asr[3] = dict(asr[3], word="العفوو")
            asr[5] = dict(asr[5], word="شيء")
            del asr[6]
        measured = lyric_anchor_align(known, asr,
                                      duration_s=6.0)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"words": known,
                                 "audio": "dua-voice.wav"},
            "measured": measured, "accepted": []}


def good_lyric_anchor():
    """8/10 known words anchored to ASR, 2 interpolated,
    verbatim. 0 findings, ready=True."""
    return {"plan": lyric_anchor_plan(_lyric_anchor_bundle())}


def bad_lyric_anchor():
    """Eight errors: film/audio undeclared, anchors
    insufficient, unanchored run long, timing invalid,
    verbatim mismatch, sha mismatch, job failed."""
    measured = {
        "status": "failed", "word_count": 10,
        "anchored_count": 1, "anchor_ratio": 0.1,
        "interpolated_count": 9, "max_unanchored_run": 6,
        "mean_anchor_sim": 0.4, "duration_s": 6.0,
        "timings": [{"word": "شيء", "start_s": 2.0,
                     "end_s": 1.0, "source": "anchor",
                     "asr_word": "شيء", "sim": 0.4}],
        "sha256": "0" * 64}
    return {"plan": lyric_anchor_plan(_lyric_anchor_bundle(
        measured=measured, film={"name": ""},
        source={"words": _lyric_anchor_known(),
                "audio": ""}))}


def warn_lyric_anchor():
    """One warning, still ships: ASR hears only 7/10 words
    (ratio 0.70), ready=False."""
    known = _lyric_anchor_known()
    asr = [{"word": w, "start_s": 0.5 + i * 0.45,
            "end_s": 0.85 + i * 0.45}
           for i, w in enumerate(known)]
    for idx in (1, 4, 7):
        asr[idx] = dict(asr[idx], word="همهمة")
    return {"plan": lyric_anchor_plan(
        _lyric_anchor_bundle(asr=asr))}


def _draw_lyric_anchor_sheet(good, bad):
    """Word-timing strip: anchored vs interpolated + checklist."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        result = lyric_anchor_check(bundle["plan"])
        timings = bundle["plan"]["measured"].get("timings") or []
        y = 84
        d.text((x0 + 18, y),
               "anchored %s/%s  ratio %s  max run %s"
               % (result["facts"]["anchored_count"],
                  result["facts"]["word_count"],
                  result["facts"]["anchor_ratio"],
                  result["facts"]["max_unanchored_run"]),
               fill=(40, 40, 40))
        y += 36
        for t in timings:
            colour = (46, 160, 67) if t["source"] == "anchor" \
                else (200, 140, 30)
            sx = x0 + 18 + (panel_w - 36) * t["start_s"] / 6.0
            ex = x0 + 18 + (panel_w - 36) * t["end_s"] / 6.0
            d.rectangle([sx, y, max(ex, sx + 3), y + 16],
                        fill=colour)
            d.text((x0 + 18, y + 20),
                   "%.2f-%.2fs %s" % (t["start_s"], t["end_s"],
                                       t["source"]),
                   fill=(40, 40, 40))
            y += 44
        y = max(y + 8, 580)
        for name, _desc in LYRIC_ANCHOR_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
    return sheet_img



def _text_path_words():
    return "اللهم اني اسالك العفو والعافية".split()


def _text_path_arc(width=900, height=170):
    return [(40 + width * t, 340 - height * math.sin(math.pi * t))
            for t in (i / 60 for i in range(61))]


def _text_path_bundle(measured=None, film=None, source=None,
                      arc=None):
    words = _text_path_words()
    if measured is None:
        font = _kinetic_font(52)
        widths = [font.getlength(w) for w in words]
        measured = text_on_path_layout(
            words, arc or _text_path_arc(),
            widths_px=widths, font_px=52)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {"words": words,
                                 "path": "dawn-arc"},
            "measured": measured, "accepted": []}


def good_text_path():
    """5 dua words really laid along an arc, RTL, measured
    widths, tangent angles. 0 findings, ready=True."""
    return {"plan": text_path_plan(_text_path_bundle())}


def bad_text_path():
    """Eight errors: film/path undeclared, overflow, steep
    angle, sharp turn, verbatim mismatch, sha mismatch,
    job failed."""
    measured = {
        "status": "failed", "word_count": 5,
        "path_length_px": 300.0, "text_width_px": 520.0,
        "overflow_px": 220.0, "coverage": 1.73,
        "max_angle_deg": 80.0, "max_turn_deg": 70.0,
        "direction": "rtl",
        "placements": [{"word": "شيء", "index": 0, "x": 10,
                        "y": 10, "angle_deg": 80.0,
                        "s_start": 0, "s_end": 90,
                        "width_px": 90}],
        "sha256": "0" * 64}
    return {"plan": text_path_plan(_text_path_bundle(
        measured=measured, film={"name": ""},
        source={"words": _text_path_words(), "path": ""}))}


def warn_text_path():
    """One warning, still ships: text covers >90% of a
    shorter shallow arc, ready=False."""
    return {"plan": text_path_plan(_text_path_bundle(
        arc=_text_path_arc(width=520, height=60)))}


def _draw_text_path_sheet(good, bad):
    """Arc with rotated whole-word sprites + checklist."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font = _kinetic_font(52)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        result = text_path_check(bundle["plan"])
        arc = _text_path_arc()
        scale = (panel_w - 36) / 980.0
        pts = [(x0 + 18 + x * scale, 90 + (y - 170) * scale)
               for x, y in arc]
        d.line(pts, fill=(120, 120, 140), width=2)
        if i == 0:
            for p in bundle["plan"]["measured"]["placements"]:
                w = int(font.getlength(p["word"])) + 16
                sprite = Image.new("RGBA", (w, 84), (0, 0, 0, 0))
                sd = ImageDraw.Draw(sprite)
                sd.text((8, 8), p["word"], font=font,
                        fill=(30, 60, 90, 255))
                sprite = sprite.resize(
                    (max(1, int(w * scale)),
                     max(1, int(84 * scale))))
                sprite = sprite.rotate(
                    -p["angle_deg"], expand=True,
                    resample=Image.BICUBIC)
                cx = x0 + 18 + p["x"] * scale
                cy = 90 + (p["y"] - 170) * scale
                sheet_img.paste(
                    sprite,
                    (int(cx - sprite.width / 2),
                     int(cy - sprite.height / 2)), sprite)
        y = 330
        d.text((x0 + 18, y),
               "coverage %s  max angle %s  max turn %s"
               % (result["facts"]["coverage"],
                  result["facts"]["max_angle_deg"],
                  result["facts"]["max_turn_deg"]),
               fill=(40, 40, 40))
        y += 36
        for name, _desc in TEXT_PATH_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 12
        for f in result["findings"][:8]:
            d.text((x0 + 18, y), "[%s] %s" % (f["code"],
                                               f["message"][:52]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _kinetic_text_words():
    return [{"word": w, "start_s": round(i * 0.6, 2),
             "end_s": round(i * 0.6 + 0.55, 2)}
            for i, w in enumerate(
                "اللهم اني اسالك العفو والعافية في الدنيا"
                .split())]


def _kinetic_text_bundle(measured=None, film=None,
                         source=None):
    words = _kinetic_text_words()
    if measured is None:
        measured = kinetic_text_sample(words)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source or {
                "words": [w["word"] for w in words],
                "timings": "whisper-word-timings"},
            "measured": measured, "accepted": []}


def good_kinetic_text():
    """7 dua words sampled at 30 fps: whole words rise,
    fade, active word scales 1.12, then settles.
    0 findings, ready=True."""
    return {"plan": kinetic_text_plan(_kinetic_text_bundle())}


def bad_kinetic_text():
    """Eight errors: film/timings undeclared, timing bad,
    shaped broken, dy pop, emphasis bad, sha mismatch,
    job failed."""
    measured = {
        "status": "failed", "word_count": 7, "fps": 120,
        "frame_count": 10, "duration_s": 4.4,
        "words": _kinetic_text_words(), "frames": [],
        "shaped_once": False, "max_dy_jump_px": 30.0,
        "max_opacity_jump": 0.2, "max_scale": 1.6,
        "active_frames": 0, "sha256": "0" * 64}
    return {"plan": kinetic_text_plan(_kinetic_text_bundle(
        measured=measured, film={"name": ""},
        source={"words": [w["word"]
                          for w in _kinetic_text_words()],
                "timings": ""}))}


def warn_kinetic_text():
    """One warning, still ships: taller rise jumps
    >10 px/frame, ready=False."""
    measured = kinetic_text_sample(_kinetic_text_words(),
                                   rise_px=40.0)
    return {"plan": kinetic_text_plan(
        _kinetic_text_bundle(measured=measured))}


def _draw_kinetic_text_sheet(good, bad):
    """Four sampled frames of the dua line + checklist."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font = _kinetic_font(34)
    measured = good["plan"]["measured"]
    frames = measured["frames"]
    picks = [frames[int(q * (len(frames) - 1))]
             for q in (0.08, 0.35, 0.62, 0.9)]
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        result = kinetic_text_check(bundle["plan"])
        if i == 0:
            widths = [font.getlength(w["word"]) + 14
                      for w in measured["words"]]
            total = sum(widths)
            for row, fr in enumerate(picks):
                y = 84 + row * 74
                d.text((x0 + 18, y + 8),
                       "t=%.2fs" % fr["t"], fill=(90, 90, 90))
                cursor = x0 + panel_w - 24
                for st, wpx in zip(fr["words"], widths):
                    cursor -= wpx
                    if not st["visible"] or st["opacity"] <= 0:
                        continue
                    size = max(10, int(34 * st["scale"]))
                    wfont = _kinetic_font(size)
                    alpha = int(255 * st["opacity"])
                    colour = (176, 132, 20) if st["active"] \
                        else (30, 60, 90)
                    sprite = Image.new(
                        "RGBA", (int(wpx) + 24, 76),
                        (0, 0, 0, 0))
                    sd = ImageDraw.Draw(sprite)
                    sd.text((10, 8), st["word"], font=wfont,
                            fill=colour + (alpha,))
                    sheet_img.paste(
                        sprite,
                        (int(cursor - 10),
                         int(y + st["dy_px"] * 0.5)),
                        sprite)
        y = 410
        d.text((x0 + 18, y),
               "frames %s  dy jump %s  scale %s"
               % (result["facts"]["frame_count"],
                  result["facts"]["max_dy_jump_px"],
                  result["facts"]["max_scale"]),
               fill=(40, 40, 40))
        y += 36
        for name, _desc in KINETIC_TEXT_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 12
        for f in result["findings"][:8]:
            d.text((x0 + 18, y), "[%s] %s" % (f["code"],
                                               f["message"][:52]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _arabic_fold_line():
    return ("اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ "
            "وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ ١٤٤٨")


def _arabic_fold_bundle(text=None, query="العفو والعافيه",
                        film=None, display=None,
                        measured=None):
    text = _arabic_fold_line() if text is None else text
    if measured is None:
        measured = dict(arabic_fold(text))
        measured["matches"] = arabic_fold_search(text, query)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {"text": text, "query": query,
                       "rules": None,
                       "display": text if display is None
                       else display},
            "measured": measured, "accepted": []}


def good_arabic_fold():
    """Vocalized dua line (86 chars) folds to 53; the
    unvocalized query finds the vocalized span [29, 53).
    0 findings, ready=True."""
    return {"plan": arabic_fold_plan(_arabic_fold_bundle())}


def bad_arabic_fold():
    """Eight errors: film undeclared, folded bad,
    presentation form, offsets bad, search bad, display
    folded, sha mismatch, job failed."""
    text = _arabic_fold_line() + " ﷲ"
    measured = dict(arabic_fold(text))
    measured.update(folded="x" * 200,
                    offset_map=[0, 0, 999], dropped=[],
                    matches=[], display="folded!",
                    status="failed", sha256="0" * 64)
    return {"plan": arabic_fold_plan(_arabic_fold_bundle(
        text=text, film={"name": ""}, display="folded!",
        measured=measured))}


def warn_arabic_fold():
    """One warning, still ships: the query في covers
    under 10% of the folded line, ready=False."""
    return {"plan": arabic_fold_plan(
        _arabic_fold_bundle(query="في"))}


def _draw_arabic_fold_sheet(good, bad):
    """Original vocalized line with the matched span boxed,
    the folded line under it, + checklist."""
    panel_w, panel_h = 540, 830
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font = _kinetic_font(26)
    font_small = _kinetic_font(20)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        result = arabic_fold_check(bundle["plan"])
        if i == 0 and font is not None:
            text = bundle["plan"]["source"]["text"]
            folded = bundle["plan"]["measured"]["folded"]
            match = bundle["plan"]["measured"]["matches"][0]
            d.text((x0 + 18, 76), "original (display):",
                   fill=(90, 90, 90))
            # RTL: string start is the right edge; the span
            # box is measured back from that edge.
            right = x0 + panel_w - 24
            y = 108
            span_right = right - font.getlength(
                text[:match["start"]])
            span_left = right - font.getlength(
                text[:match["end"]])
            d.rectangle([span_left - 4, y - 2,
                         span_right + 4, y + 52],
                        fill=(255, 236, 170),
                        outline=(176, 132, 20), width=2)
            d.text((right - font.getlength(text), y), text,
                   font=font, fill=(30, 60, 90))
            d.text((x0 + 18, 196),
                   "match [%d, %d) query:"
                   % (match["start"], match["end"]),
                   fill=(40, 40, 40))
            if font_small is not None:
                query = bundle["plan"]["source"]["query"]
                d.text((x0 + 170, 190), query,
                       font=font_small, fill=(40, 40, 40))
            if font_small is not None:
                d.text((right - font_small.getlength(
                    match["original"]), 228),
                    match["original"], font=font_small,
                    fill=(176, 132, 20))
            d.text((x0 + 18, 282),
                   "folded (matching only, never display):",
                   fill=(90, 90, 90))
            d.text((right - font.getlength(folded), 314),
                   folded, font=font, fill=(120, 120, 120))
        y = 410
        d.text((x0 + 18, y),
               "original %s  folded %s  matches %s"
               % (result["facts"]["original_len"],
                  result["facts"]["folded_len"],
                  result["facts"]["match_count"]),
               fill=(40, 40, 40))
        y += 36
        for name, _desc in ARABIC_FOLD_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 12
        for f in result["findings"][:8]:
            d.text((x0 + 18, y), "[%s] %s" % (f["code"],
                                               f["message"][:52]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _penfill_polygon():
    # Concave coat-like outline: the notch at (90, 120)
    # must stay unhatched.
    return [(60, 40), (180, 20), (260, 90), (230, 220),
            (120, 260), (40, 180), (90, 120)]


def _penfill_hole():
    # Octagon "buttonhole" fully inside the coat outline:
    # no hatch stroke may cross its interior.
    return [(197, 135), (185, 165), (155, 177), (125, 165),
            (113, 135), (125, 105), (155, 93), (185, 105)]


def _penfill_bundle(stroke=3.0, film=None, polygon=None,
                    spacing=14.0, measured=None, holes=None,
                    passes=None):
    polygon = _penfill_polygon() if polygon is None else polygon
    if measured is None:
        measured = penfill_hatch(
            polygon, spacing, 35.0, stroke,
            holes=holes or (), passes=passes or 1)
    source = {"polygon": polygon, "spacing": spacing,
              "angle_deg": 35.0, "stroke_width": stroke}
    if holes:
        source["holes"] = holes
    if passes is not None:
        source["passes"] = passes
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source,
            "measured": measured, "accepted": []}


def _point_in_polygon(pt, polygon):
    x, y = pt
    inside = False
    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]
        if (y1 > y) != (y2 > y):
            if x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def good_penfill():
    """Concave outline hatched at 35 degrees: 17 strokes,
    ink 21.4%, every stroke clipped inside. SHIPS."""
    return {"plan": penfill_plan(_penfill_bundle())}


def bad_penfill():
    """Eight errors: film undeclared, bowtie geometry,
    spacing out of range, segments not the hatch, stroke
    outside, ink not a hatch, sha mismatch, job failed."""
    measured = {"status": "failed",
                "segments": [[[-50, -50], [500, 500]]],
                "sha256": "0" * 64}
    return {"plan": penfill_plan(_penfill_bundle(
        film={"name": ""},
        polygon=[(0, 0), (200, 200), (200, 0), (0, 200)],
        spacing=1.0, measured=measured))}


def warn_penfill():
    """One warning, still ships: stroke 9 at spacing 14
    inks 64.3% and reads near-solid, ready=False."""
    return {"plan": penfill_plan(_penfill_bundle(stroke=9.0))}


def holes_penfill():
    """Coat outline with an octagon hole + crosshatch
    second pass at 125 degrees: 47 strokes (23 + 24), net
    area 30510, ink 42.7%, no stroke crosses the hole.
    SHIPS."""
    return {"plan": penfill_plan(_penfill_bundle(
        holes=[_penfill_hole()], passes=2))}


def _draw_penfill_holes_sheet(bundle):
    """Crosshatched coat outline, hole left clean: pass 1
    burgundy at 35 degrees, pass 2 teal at 125 degrees."""
    panel_w, panel_h = 640, 760
    sheet_img = Image.new("RGB", (panel_w, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    d.rectangle([0, 0, panel_w, 54], fill=(46, 160, 67))
    d.text((18, 16), "HOLES + CROSSHATCH - SHIPS",
           fill=(255, 255, 255))
    plan = bundle["plan"]
    measured = plan["measured"]
    scale = 1.55
    ox, oy = 110, 90
    split = measured["pass_segment_counts"][0]
    hole_pts = [(ox + x * scale, oy + y * scale)
                for x, y in plan["source"]["holes"][0]]
    # Hole ground first, strokes over it: any stroke
    # crossing the hole would show in the sheet.
    d.polygon(hole_pts, fill=(232, 228, 218))
    for i, (a, b) in enumerate(measured["segments"]):
        d.line([ox + a[0] * scale, oy + a[1] * scale,
                ox + b[0] * scale, oy + b[1] * scale],
               fill=(120, 30, 40) if i < split
               else (20, 110, 120), width=3)
    d.line(hole_pts + [hole_pts[0]], fill=(30, 30, 30),
           width=4)
    pts = [(ox + x * scale, oy + y * scale)
           for x, y in plan["source"]["polygon"]]
    d.line(pts + [pts[0]], fill=(30, 30, 30), width=3)
    result = penfill_check(plan)
    y = 540
    d.text((18, y),
           "strokes %s (pass1 %s + pass2 %s)  "
           "net area %s  ink %s"
           % (result["facts"]["segment_count"],
              measured["pass_segment_counts"][0],
              measured["pass_segment_counts"][1],
              result["facts"]["area"],
              result["facts"]["ink_coverage"]),
           fill=(40, 40, 40))
    y += 32
    for name, _desc in PENFILL_GUARANTEES:
        bad_codes = [f for f in result["findings"]
                     if f["guarantee"] == name]
        mark = "OK " if not bad_codes else "XX "
        d.text((18, y), mark + name,
               fill=(46, 160, 67) if not bad_codes
               else (180, 60, 50))
        y += 24
    return sheet_img


def _draw_penfill_sheet(good, bad):
    """Hatched concave outline (good) vs bowtie (bad)."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        result = penfill_check(bundle["plan"])
        polygon = bundle["plan"]["source"]["polygon"]
        scale = 1.55
        ox, oy = x0 + 70, 90
        pts = [(ox + x * scale, oy + y * scale)
               for x, y in polygon]
        if i == 0:
            for a, b in bundle["plan"]["measured"]["segments"]:
                d.line([ox + a[0] * scale, oy + a[1] * scale,
                        ox + b[0] * scale, oy + b[1] * scale],
                       fill=(120, 30, 40), width=3)
        d.line(pts + [pts[0]], fill=(30, 30, 30), width=3)
        y = 540
        d.text((x0 + 18, y),
               "strokes %s  length %s  ink %s"
               % (result["facts"]["segment_count"],
                  result["facts"]["total_length"],
                  result["facts"]["ink_coverage"]),
               fill=(40, 40, 40))
        y += 32
        for name, _desc in PENFILL_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
    return sheet_img


def _wordcaps_words():
    # ASR heard صدري as صدرى (w0003) -- the one-word typo
    # the editable intermediate exists to fix.
    return [("اللهم", 0.40, 0.85), ("اشرح", 0.90, 1.30),
            ("صدرى", 1.35, 1.75), ("ويسر", 2.40, 2.80),
            ("لي", 2.85, 3.05), ("أمري", 3.10, 3.55),
            ("واحلل", 4.60, 5.05), ("عقدة", 5.10, 5.50),
            ("من", 5.55, 5.75), ("لساني", 5.80, 6.30)]


def _wordcaps_speech(extra=()):
    return [(0.38, 1.78), (2.38, 3.58), (4.58, 6.32)] \
        + list(extra)


def _wordcaps_bundle(film=None, timings_label=None,
                     speech=None, measured=None):
    words = _wordcaps_words()
    speech = _wordcaps_speech() if speech is None else speech
    edits = [{"id": "w0003", "word": "صدري"}]
    if measured is None:
        measured = caption_doc_render(words, speech, edits)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {
                "timings": ("faster-whisper word timestamps"
                            if timings_label is None
                            else timings_label),
                "word_timings": words,
                "speech_segments": speech,
                "edits": edits},
            "measured": measured, "accepted": []}


def good_wordcaps():
    """One typo fixed in the editable document, audit names
    w0003 صدرى->صدري, 9 words untouched, speech fully
    covered, VTT recompiled verbatim. SHIPS."""
    return {"plan": wordcaps_plan(_wordcaps_bundle())}


def bad_wordcaps():
    """Eight errors: film undeclared, source undeclared,
    document tampered, audit wiped, 31.5% of speech
    uncovered, VTT not the recompile, sha mismatch, job
    failed."""
    import copy as _copy
    speech = _wordcaps_speech(extra=[(7.0, 9.0)])
    measured = _copy.deepcopy(caption_doc_render(
        _wordcaps_words(), speech,
        [{"id": "w0003", "word": "صدري"}]))
    measured["doc"]["words"][0]["word"] = "يا رب"
    measured["audit"] = []
    measured["changed_ids"] = []
    measured["vtt"] = "WEBVTT\n"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": wordcaps_plan(_wordcaps_bundle(
        film={"name": ""}, timings_label="",
        speech=speech, measured=measured))}


def warn_wordcaps():
    """One warning, still ships: a 0.35 s speech tail has
    no caption (7.5% uncovered), ready=False."""
    return {"plan": wordcaps_plan(_wordcaps_bundle(
        speech=_wordcaps_speech(extra=[(6.60, 6.95)])))}


def _draw_wordcaps_sheet(good, bad):
    """Speech timeline: VAD segments, word blocks (edited
    word burgundy), uncovered speech red, + checklist."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        doc = plan["measured"]["doc"]
        speech = plan["source"]["speech_segments"]
        t_max = max([s[1] for s in speech]
                    + [w["end_s"] for w in doc["words"]]) + 0.3
        tx, tw = x0 + 30, panel_w - 60

        def px(t):
            return tx + tw * t / t_max

        d.text((tx, 84), "speech (VAD)", fill=(40, 40, 40))
        for start, end in speech:
            d.rectangle([px(start), 108, px(end), 132],
                        fill=(150, 190, 160))
        cov = plan["measured"]["coverage"]
        for start, end in cov["uncovered_spans"]:
            if end - start > 0.15:
                d.rectangle([px(start), 108, px(end), 132],
                            fill=(200, 60, 50))
        d.text((tx, 152), "caption words (edited = burgundy)",
               fill=(40, 40, 40))
        changed = set(plan["measured"]["changed_ids"])
        for w in doc["words"]:
            fill = (120, 30, 40) if w["id"] in changed \
                else (70, 90, 130)
            d.rectangle([px(w["start_s"]), 176,
                         px(w["end_s"]), 210], fill=fill)
            d.text((px(w["start_s"]), 216), w["id"],
                   fill=(40, 40, 40))
        result = wordcaps_check(plan)
        y = 268
        d.text((tx, y),
               "words %s  changed %s  uncovered %.1f%%"
               % (result["facts"]["word_count"],
                  result["facts"]["changed_ids"],
                  100 * (result["facts"]["uncovered_ratio"]
                         or 0)),
               fill=(40, 40, 40))
        y += 30
        for entry in plan["measured"]["audit"]:
            d.text((tx, y),
                   "audit %s %s edited (see doc json)"
                   % (entry["id"], entry["field"]),
                   fill=(120, 30, 40))
            y += 26
        y += 8
        for name, _desc in WORDCAPS_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 10
        for f in result["findings"][:8]:
            d.text((tx, y), "[%s] %s" % (f["code"],
                                          f["message"][:46]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img



def _rawi_models(extra=(), licence_tts="Apache-2.0",
                 licence_stt="MIT"):
    return [
        {"id": "tts-eg", "task": "tts", "dialect": "egyptian",
         "source": "example/tts-eg", "revision": "a" * 40,
         "sha256": "b" * 64, "size_mb": 84,
         "licence": licence_tts, "runtime": "onnx",
         "voice": "eg-f1"},
        {"id": "stt-msa", "task": "stt", "dialect": "msa",
         "source": "example/stt-msa", "revision": "c" * 40,
         "sha256": "d" * 64, "size_mb": 145,
         "licence": licence_stt, "runtime": "ctranslate2"},
    ] + list(extra)


def _rawi_jobs(dialect="egyptian",
               disclosure="صوت اصطناعي بالذكاء الاصطناعي"):
    return [
        {"id": "dua-voice", "task": "tts",
         "dialect": dialect, "model_id": "tts-eg",
         "text": "اللهم اشرح لي صدري ويسر لي أمري",
         "disclosure": disclosure},
        {"id": "ref-transcribe", "task": "stt",
         "dialect": "msa", "model_id": "stt-msa",
         "audio": "ref.wav", "duration_s": 6.3}]


def _rawi_bundle(film=None, runtime=None, models=None,
                 jobs=None, measured=None):
    models = _rawi_models() if models is None else models
    jobs = _rawi_jobs() if jobs is None else jobs
    if measured is None:
        measured = speech_runtime_compile(models, jobs)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {
                "runtime": ("rawi local CPU"
                            if runtime is None else runtime),
                "models": models, "jobs": jobs},
            "measured": measured, "accepted": []}


def good_rawi():
    """Egyptian TTS + MSA STT, both pinned by revision+sha,
    licences permissive, synthetic voice disclosed,
    229 MB download set. SHIPS."""
    return {"plan": rawi_plan(_rawi_bundle())}


def bad_rawi():
    """Nine errors: film/runtime undeclared, manifest
    tampered, GPL route not isolated, OpenRAIL licence,
    dialect mismatch, disclosure missing, sha mismatch,
    job failed."""
    import copy as _copy
    models = _rawi_models(licence_tts="GPL-3.0",
                          licence_stt="OpenRAIL-M")
    jobs = _rawi_jobs(dialect="saudi", disclosure="")
    measured = _copy.deepcopy(
        speech_runtime_compile(models, jobs))
    measured["requests"][0]["payload"]["input"] = "x"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": rawi_plan(_rawi_bundle(
        film={"name": ""}, runtime="", models=models,
        jobs=jobs, measured=measured))}


def warn_rawi():
    """One warning, still ships: an Iraqi TTS model pinned
    but unused (not downloaded), ready=False."""
    extra = [{"id": "tts-iq", "task": "tts",
              "dialect": "iraqi",
              "source": "example/tts-iq",
              "revision": "e" * 40, "sha256": "f" * 64,
              "size_mb": 60, "licence": "MIT",
              "runtime": "onnx"}]
    return {"plan": rawi_plan(_rawi_bundle(
        models=_rawi_models(extra=extra)))}


def _draw_rawi_sheet(good, bad):
    """Pinned-model cards (dialect/licence/size bars) +
    job requests + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 30
        y = 84
        d.text((tx, y), "pinned models", fill=(40, 40, 40))
        y += 28
        for pin in plan["measured"]["manifest"]:
            cls = pin["licence_class"]
            fill = (70, 90, 130) if cls == "permissive" \
                else (200, 60, 50)
            bar = min(panel_w - 60,
                      int(pin["size_mb"] * 2.2))
            d.rectangle([tx, y, tx + bar, y + 22], fill=fill)
            d.text((tx + 6, y + 4),
                   "%s %s/%s %s %.0fMB"
                   % (pin["id"], pin["task"],
                      pin["dialect"], pin["licence"],
                      pin["size_mb"]),
                   fill=(255, 255, 255))
            y += 32
        y += 8
        d.text((tx, y), "jobs -> requests",
               fill=(40, 40, 40))
        y += 28
        for req in plan["measured"]["requests"]:
            d.text((tx, y),
                   "%s %s %s %.2fs"
                   % (req["id"], req["endpoint"],
                      req["dialect"],
                      req["estimated_duration_s"]),
                   fill=(40, 40, 40))
            y += 26
        result = rawi_check(plan)
        y += 8
        d.text((tx, y),
               "models %s  jobs %s  download %sMB"
               % (result["facts"]["model_count"],
                  result["facts"]["job_count"],
                  result["facts"]["download_mb"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in RAWI_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 10
        for f in result["findings"][:9]:
            d.text((tx, y), "[%s] %s" % (f["code"],
                                          f["message"][:46]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


_FONTSTACK_TEXTS = [
    "اللَّهُمَّ اشْرَحْ لِي صَدْرِي ★",
    "وَيَسِّرْ لِي أَمْرِي ☾ ♥",
]


def _fontstack_fonts(extra=(), primary_features=None):
    """Real primary: font_qa_probe reads bundled Amiri-Bold
    against the exact texts (it really lacks ★/☾/♥, so the
    symbol fallback really carries them)."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "fonts", "Amiri-Bold.ttf")
    probe = font_qa_probe(path, _FONTSTACK_TEXTS)
    assert probe["missing"] == [0x2605, 0x263E, 0x2665]
    return [
        {"family": probe["family"],
         "present": probe["present"],
         "features": (probe["features"]
                      if primary_features is None
                      else primary_features)},
        {"family": "Symbols",
         "present": [ord(c) for c in "★☾♥ "],
         "features": []},
    ] + list(extra)


def _fontstack_bundle(film=None, fonts=None, texts=None,
                      measured=None):
    fonts = _fontstack_fonts() if fonts is None else fonts
    texts = list(_FONTSTACK_TEXTS) if texts is None else texts
    if measured is None:
        measured = font_stack_resolve(fonts, texts)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {"fonts": fonts, "texts": texts},
            "measured": measured, "accepted": []}


def good_fontstack():
    """Amiri (really probed) carries the vocalised dua,
    Symbols carries ★/☾/♥ Amiri lacks: 22/22 covered,
    fallback 5.3%, clusters whole. SHIPS."""
    return {"plan": fontstack_plan(_fontstack_bundle())}


def bad_fontstack():
    """Nine errors: film unnamed, tofu mosque, shipped run
    starting with a mark (split cluster), Arabic font
    without shaping or mark features, fallback-heavy,
    measured mismatch, sha mismatch, job failed."""
    import copy as _copy
    texts = ["اللَّهُمَّ ★★★★★★ 🕌"]
    here = os.path.dirname(os.path.abspath(__file__))
    probe = font_qa_probe(
        os.path.join(here, "fonts", "Amiri-Bold.ttf"), texts)
    fonts = [
        {"family": "Fake Arabic",
         "present": probe["present"], "features": []},
        {"family": "Symbols",
         "present": [ord(c) for c in "★ "], "features": []}]
    measured = _copy.deepcopy(
        font_stack_resolve(fonts, texts))
    measured["lines"][0]["runs"].insert(
        0, {"font": 1, "text": "\u064e", "clusters": 1})
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": fontstack_plan(_fontstack_bundle(
        film={"name": ""}, fonts=fonts, texts=texts,
        measured=measured))}


def warn_fontstack():
    """One warning, still ships: a third font pinned in the
    stack but never used, ready=False."""
    extra = [{"family": "Latin Display",
              "present": [ord(c) for c in "ABC "],
              "features": []}]
    return {"plan": fontstack_plan(_fontstack_bundle(
        fonts=_fontstack_fonts(extra=extra)))}


def _draw_fontstack_sheet(good, bad):
    """Per-font load bars + runs + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(20)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 30
        y = 84
        d.text((tx, y), "font stack load (chars)",
               fill=(40, 40, 40))
        y += 28
        total = max(1, plan["measured"]["total_chars"])
        for load in plan["measured"]["per_font"]:
            bar = int((panel_w - 60) * load["chars"] / total)
            d.rectangle([tx, y, tx + max(bar, 4), y + 22],
                        fill=(70, 90, 130))
            d.text((tx + max(bar, 4) + 8, y + 4),
                   "%s %d chars" % (load["family"],
                                     load["chars"]),
                   fill=(40, 40, 40))
            y += 32
        y += 8
        for line in plan["measured"]["lines"]:
            if font_ar is not None:
                d.text((tx, y), line["text"], font=font_ar,
                       fill=(40, 40, 40))
            y += 30
            d.text((tx, y), "runs (font:clusters): "
                   + " | ".join(
                       "%s:%s" % (r["font"], r["clusters"])
                       for r in line["runs"]),
                   fill=(90, 90, 90))
            y += 28
        result = fontstack_check(plan)
        y += 8
        d.text((tx, y),
               "covered %s/%s  tofu %s  fallback %.1f%%"
               % (result["facts"]["covered"],
                  result["facts"]["required"],
                  len(result["facts"]["tofu"]),
                  (result["facts"]["fallback_ratio"] or 0)
                  * 100), fill=(40, 40, 40))
        y += 34
        for name, _desc in FONTSTACK_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 10
        for f in result["findings"][:9]:
            d.text((tx, y), "[%s] %s" % (f["code"],
                                          f["message"][:46]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _draw_vad_sheet(good, bad):
    """Waveform strip with detected segments + checklist."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    samples = _vad_samples()
    measured = good["plan"]["measured"]
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        # waveform
        wy, wh = 120, 90
        step = max(1, len(samples) // (panel_w - 40))
        for px in range(panel_w - 40):
            chunk = samples[px * step:(px + 1) * step]
            amp = max((abs(v) for v in chunk), default=0.0)
            d.line([x0 + 20 + px, wy - amp * wh,
                    x0 + 20 + px, wy + amp * wh],
                   fill=(70, 70, 90))
        if i == 0:
            dur = measured["duration_s"]
            for seg in measured["segments"]:
                sx = x0 + 20 + (panel_w - 40) * seg["start_s"] / dur
                ex = x0 + 20 + (panel_w - 40) * seg["end_s"] / dur
                d.rectangle([sx, wy + wh + 8, ex, wy + wh + 26],
                            fill=(46, 160, 67))
                d.text((sx, wy + wh + 32),
                       "%.2f-%.2fs" % (seg["start_s"],
                                       seg["end_s"]),
                       fill=(40, 40, 40))
        result = vad_check(bundle["plan"])
        y = 300
        d.text((x0 + 18, y),
               "segments %s  speech %.0f%%  floor %s dBFS"
               % (result["facts"]["segment_count"],
                  100 * (result["facts"]["speech_ratio"] or 0),
                  result["facts"]["noise_floor_dbfs"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in VAD_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((x0 + 18, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 26
        y += 12
        for f in result["findings"][:8]:
            d.text((x0 + 18, y), "[%s] %s" % (f["code"],
                                               f["message"][:52]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _draw_word_caption_sheet(good, bad):
    """Word-timing strip + cue text, one checklist row per
    guarantee, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    compiled = word_caption_compile(_word_caption_words())
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - word captions round-trip, SHIPS"),
             (bad, "BAD - 8 word-caption errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = word_caption_check(plan)
        facts = result["facts"]
        y = 44
        d.text((ox + 16, y), "word timings (start -> end):",
               fill=(40, 40, 40))
        y += 24
        for cue in compiled["cues"]:
            for w in cue["words"]:
                x0 = ox + 16 + int(w["start_s"] * 100)
                x1 = ox + 16 + int(w["end_s"] * 100)
                d.rectangle([x0, y, x1, y + 16],
                            fill=(46, 160, 67) if i == 0
                            else (190, 40, 40))
            y += 24
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "words %s, cues %s, max %.1f cps, "
                   "drift %ss, verbatim %s"
                   % (facts["word_count"], facts["cue_count"],
                      facts["max_cps"] or 0,
                      facts["max_drift_s"], facts["verbatim"]),
                   62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"] for f in result["findings"]}
        for slug, text in WORD_CAPTION_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "word_caption_ready=%s"
               % result["word_caption_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"],
                                              f["message"]),
                                 72),
                   fill=(190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img



def _draw_auto_grade_sheet(good, bad):
    """Before/after still swatches corrected through the real
    recipe, one checklist row per guarantee, then findings."""
    panel_w, panel_h = 540, 780
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_small = _kinetic_font(16)
    pixels = _auto_grade_still_pixels()
    recipe = auto_grade_correct(pixels)["recipe"]
    corrected = []
    for pixel in pixels:
        raw = grade_lut_pixel(pixel, recipe)
        corrected.append([min(1.0, max(0.0, v)) for v in raw])
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - tungsten auto-grade, SHIPS"),
             (bad, "BAD - 8 auto-grade errors, BLOCKED"))):
        ox = i * panel_w
        d.text((ox + 16, 12), title, fill=(30, 30, 30))
        plan = bundle["plan"]
        result = auto_grade_check(plan)
        facts = result["facts"]
        y = 44
        d.text((ox + 16, y), "still before -> after (recipe):",
               fill=(40, 40, 40))
        y += 24
        for row in range(4):
            for col in range(10):
                idx = row * 25 + col * 2
                before = tuple(int(round(v * 255))
                               for v in pixels[idx])
                after = tuple(int(round(v * 255))
                              for v in corrected[idx])
                x0 = ox + 16 + col * 50
                d.rectangle([x0, y, x0 + 22, y + 26],
                            fill=before)
                d.rectangle([x0 + 24, y, x0 + 46, y + 26],
                            fill=after)
            y += 32
        y += 6
        d.text((ox + 16, y),
               _replay_clip(
                   "samples %s, cast %s -> %s, "
                   "median %s -> %s, clipped %.1f%%"
                   % (facts["samples"], facts["cast_before"],
                      facts["cast_after"],
                      facts["median_before"],
                      facts["median_after"],
                      (facts["clipped_share"] or 0) * 100), 62),
               fill=(40, 40, 40))
        y += 28
        failed = {f["guarantee"]
                  for f in result["findings"]}
        for slug, text in AUTO_GRADE_GUARANTEES:
            dot = (190, 40, 40) if slug in failed \
                else (46, 160, 67)
            d.ellipse([ox + 16, y + 5, ox + 26, y + 15],
                      fill=dot)
            d.text((ox + 34, y),
                   _replay_clip("%s: %s" % (slug, text), 62),
                   fill=(40, 40, 40))
            y += 22
        d.text((ox + 16, y),
               "auto_grade_ready=%s"
               % result["auto_grade_ready"],
               fill=(40, 40, 40))
        y += 28
        for f in result["findings"]:
            d.text((ox + 16, y),
                   _replay_clip("[%s] %s" % (f["code"],
                                              f["message"]),
                                 72),
                   fill=(190, 40, 40))
            y += 22
        y += 4
        d.text((ox + 16, y),
               "%d error(s), %d warning(s) -- %s"
               % (result["errors"], result["warnings"],
                  "BLOCKED" if result["errors"] else "SHIPS"),
               fill=(190, 40, 40) if result["errors"]
               else (46, 160, 67))
    return sheet_img


_PHONEME_TEXT = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"


def _phoneme_bundle(film=None, source=None, measured=None):
    if source is None:
        total = arabic_phoneme_timing(_PHONEME_TEXT)["total_s"]
        source = {"text": _PHONEME_TEXT, "dialect": "msa",
                  "rate": 1.0, "pausal": False,
                  "target_s": total}
    if measured is None:
        measured = arabic_phoneme_timing(
            source["text"], rate=source.get("rate", 1.0),
            pausal=source.get("pausal", False),
            dialect=source.get("dialect", "msa")
            if source.get("dialect", "msa") in
            ("msa", "egyptian") else "msa")
    return {"film": film or {"name": "dua-reel-v3"},
            "source": source, "measured": measured,
            "accepted": []}


def good_phoneme():
    """Vocalised dua converted for real: allahumma ʃraħ liː
    sˤadriː wajassir liː ʔamriː, 32 phonemes, 3.228 s,
    2.17 words/s, 100% vocalised. SHIPS."""
    return {"plan": phoneme_plan(_phoneme_bundle())}


def bad_phoneme():
    """Ten errors: film unnamed, Levantine dialect on the
    MSA/Egyptian converter, unvocalised text, digits,
    implausible rate, duration off target, broken shipped
    track, measured mismatch, sha mismatch, job failed."""
    import copy as _copy
    source = {"text": "اشرح لي صدري 123",
              "dialect": "levantine", "rate": 1.0,
              "pausal": False, "target_s": 0.5}
    measured = _copy.deepcopy(
        arabic_phoneme_timing(source["text"]))
    measured["phonemes"][1]["start"] = \
        measured["phonemes"][0]["start"]
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": phoneme_plan(_phoneme_bundle(
        film={"name": ""}, source=source,
        measured=measured))}


_PHONEME_EG_TEXT = "قَلْبِي مِشْتَاقْ لِلْجَنَّةْ يَوْمْ الْقِيَامَةْ"


def good_phoneme_egyptian():
    """Egyptian (Cairene) spoken form for real: ʔalbiː
    miʃtaːʔ lilganna joːm ilʔijaːma -- q->hamza, j->g,
    aw->oː, article i, final ة as a, 29 phonemes,
    2.806 s, 1.78 words/s, 100% vocalised. SHIPS."""
    total = arabic_phoneme_timing(
        _PHONEME_EG_TEXT, dialect="egyptian")["total_s"]
    source = {"text": _PHONEME_EG_TEXT,
              "dialect": "egyptian", "rate": 1.0,
              "pausal": False, "target_s": total}
    return {"plan": phoneme_plan(
        _phoneme_bundle(source=source))}


def bad_phoneme_egyptian():
    """An MSA-converted track shipped for an Egyptian job:
    measured-dialect + measured + sha mismatch. BLOCKED."""
    total = arabic_phoneme_timing(
        _PHONEME_EG_TEXT, dialect="egyptian")["total_s"]
    source = {"text": _PHONEME_EG_TEXT,
              "dialect": "egyptian", "rate": 1.0,
              "pausal": False, "target_s": total}
    measured = arabic_phoneme_timing(_PHONEME_EG_TEXT)
    return {"plan": phoneme_plan(_phoneme_bundle(
        source=source, measured=measured))}


def warn_phoneme():
    """One warning, still ships: spoken 3.23 s against a
    3.55 s target slot, ready=False."""
    source = {"text": _PHONEME_TEXT, "dialect": "msa",
              "rate": 1.0, "pausal": False, "target_s": 3.55}
    return {"plan": phoneme_plan(
        _phoneme_bundle(source=source))}


def _draw_phoneme_sheet(good, bad):
    """Word timing bars + spoken form + checklist, good vs
    bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(20)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 30
        y = 84
        d.text((tx, y), "word timing (spoken form)",
               fill=(40, 40, 40))
        y += 28
        total = max(0.001, plan["measured"]["total_s"])
        for word in plan["measured"]["words"][:8]:
            bar = int((panel_w - 190)
                      * (word["end"] - word["start"]) / total)
            d.rectangle([tx, y, tx + max(bar, 4), y + 20],
                        fill=(70, 90, 130))
            label = (word["said"].replace("ʃ", "sh")
                     .replace("ħ", "H").replace("sˤ", "S")
                     .replace("ʔ", "'").replace("ː", ":")
                     .replace("ðˤ", "Z").replace("zˤ", "Z")
                     .replace("ð", "dh").replace("θ", "th")
                     .replace("ʕ", "3").replace("ɣ", "gh")
                     .replace("dˤ", "D").replace("tˤ", "T")
                     .replace("dʒ", "j"))
            d.text((tx + max(bar, 4) + 8, y + 3),
                   "%s %.2fs" % (label,
                                 word["end"]
                                 - word["start"]),
                   fill=(40, 40, 40))
            y += 30
        y += 8
        if font_ar is not None:
            d.text((tx, y), plan["source"]["text"][:34],
                   font=font_ar, fill=(40, 40, 40))
            y += 32
        result = phoneme_check(plan)
        d.text((tx, y),
               "said %.2fs  %.2f w/s  vocal %.0f%%"
               % (result["facts"]["total_s"] or 0,
                  result["facts"]["words_per_s"] or 0,
                  (result["facts"]["vocal_ratio"] or 0)
                  * 100), fill=(40, 40, 40))
        y += 34
        for name, _desc in PHONEME_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 10
        for f in result["findings"][:9]:
            d.text((tx, y), "[%s] %s" % (f["code"],
                                          f["message"][:46]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


def _handtime_doc():
    return caption_doc_build([
        ("اللهم", 0.00, 0.45), ("اشرح", 0.50, 0.95),
        ("لي", 1.00, 1.45), ("صدري", 1.50, 1.95),
        ("ويسر", 2.00, 2.45), ("لي", 2.50, 2.95),
        ("أمري", 3.00, 3.45)])


def _handtime_auto(w0006=(2.45, 3.12)):
    # Fresh ASR pass: it tries to move both hand words
    # (w0004 صدري, w0007 أمري) and overlaps them from
    # both sides -- the merge must ignore/trim, never move.
    return [
        {"id": "w0001", "word": "اللهم",
         "start_s": 0.02, "end_s": 0.47},
        {"id": "w0002", "word": "اشرح",
         "start_s": 0.52, "end_s": 0.97},
        {"id": "w0003", "word": "لي",
         "start_s": 0.95, "end_s": 1.62},
        {"id": "w0004", "word": "صدري",
         "start_s": 1.35, "end_s": 2.10},
        {"id": "w0005", "word": "ويسر",
         "start_s": 1.85, "end_s": 2.42},
        {"id": "w0006", "word": "لي",
         "start_s": w0006[0], "end_s": w0006[1]},
        {"id": "w0007", "word": "أمري",
         "start_s": 2.85, "end_s": 3.60}]


def _handtime_bundle(auto=None, hand=("w0004", "w0007"),
                     measured=None, film=None, label=None):
    doc = _handtime_doc()
    auto = _handtime_auto() if auto is None else auto
    if measured is None:
        measured = caption_doc_retime(
            doc, auto, hand_ids=hand)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": {
                "timings": ("faster-whisper re-align"
                            if label is None else label),
                "doc": doc, "auto_timings": auto,
                "hand_ids": list(hand)},
            "measured": measured, "accepted": []}


def good_handtime():
    """Auto re-align tries to move hand صدري/أمري; they stay
    byte-identical, 3 auto edges trimmed against them,
    2 words retimed. SHIPS."""
    return {"plan": handtime_plan(_handtime_bundle())}


def bad_handtime():
    """Eight errors: film/source undeclared, hand w0004
    tampered (overlap), w0006 squeezed into hand أمري
    (conflict), measured mismatch, sha mismatch, failed."""
    import copy as _copy
    auto = _handtime_auto(w0006=(2.95, 3.40))
    measured = _copy.deepcopy(caption_doc_retime(
        _handtime_doc(), auto,
        hand_ids=("w0004", "w0007")))
    measured["doc"]["words"][3]["start_s"] = 1.42
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": handtime_plan(_handtime_bundle(
        auto=auto, measured=measured,
        film={"name": ""}, label=""))}


def warn_handtime():
    """One warning, still ships: 4 of 7 words hand-timed
    (57%), ready=False."""
    return {"plan": handtime_plan(_handtime_bundle(
        hand=("w0001", "w0004", "w0005", "w0007")))}


def _draw_handtime_sheet(good, bad):
    """Merged word timeline (hand gold, trimmed orange,
    conflict red) + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(14)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"), (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 30
        y = 84
        d.text((tx, y),
               "merged words (gold=hand, orange=trimmed)",
               fill=(40, 40, 40))
        y += 30
        audit = {a["id"]: a
                 for a in plan["measured"]["audit"]}
        fills = {"kept-hand": (196, 150, 40),
                 "trimmed-edge": (220, 130, 50),
                 "conflict": (200, 60, 50),
                 "retimed": (70, 90, 130),
                 "unchanged": (130, 140, 150)}
        for w in plan["measured"]["doc"]["words"]:
            a = audit[w["id"]]
            bx = tx + int(300 * w["start_s"] / 3.6)
            bw = max(int(300 * (w["end_s"] - w["start_s"])
                         / 3.6), 6)
            d.rectangle([bx, y, bx + bw, y + 20],
                        fill=fills[a["action"]])
            label = "%s %.2f-%.2f %s" % (
                w["id"], w["start_s"], w["end_s"],
                a["action"])
            d.text((tx + 318, y + 3), label,
                   fill=(40, 40, 40))
            if font_ar is not None:
                d.text((bx + 3, y + 1), w["word"],
                       font=font_ar, fill=(255, 255, 255))
            y += 30
        y += 8
        result = handtime_check(plan)
        facts = result["facts"]
        d.text((tx, y),
               "hand %s/%s  retimed %s  trimmed %s  "
               "conflicts %s"
               % (facts["hand_count"], facts["word_count"],
                  facts["retimed_count"],
                  facts["trimmed_count"],
                  facts["conflict_count"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in HANDTIME_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 24
        y += 10
        for f in result["findings"][:9]:
            d.text((tx, y), "[%s] %s" % (f["code"],
                                          f["message"][:72]),
                   fill=(120, 40, 30))
            y += 24
    return sheet_img


_CODESWITCH_TEXT = (
    "يَا رَبِّ قَلْبِي مَعَاكْ دَايْمًا "
    "forever يَا حَبِيبِي")
_CODESWITCH_BAD = (
    "love يا heart forever قلبي tonight always معاك "
    "dream shine حبيبي 123 forever tonight")
_CODESWITCH_WARN = (
    "يَا رَبِّ always قَلْبِي مَعَاكْ forever "
    "يَا حَبِيبِي tonight always")


def _codeswitch_bundle(text=None, measured=None,
                       film=None, source=None):
    text = _CODESWITCH_TEXT if text is None else text
    if measured is None:
        measured = codeswitch_spans(text)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("lyric sheet v2" if source is None
                       else source),
            "text": text, "dialect": "egyptian",
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_codeswitch():
    """Vocalised Egyptian dua line, one English word:
    3 spans, 2 switches, Latin 12% of words. SHIPS."""
    return {"plan": codeswitch_plan(_codeswitch_bundle())}


def bad_codeswitch():
    """Nine errors, two warnings: film/source
    undeclared, tampered span (verbatim + offsets),
    measured/sha mismatch, failed, 9 switches, Latin
    64% of words; digits + unvocalised Arabic warn."""
    measured = copy.deepcopy(
        codeswitch_spans(_CODESWITCH_BAD))
    measured["spans"][1]["text"] = "يااا"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": codeswitch_plan(_codeswitch_bundle(
        text=_CODESWITCH_BAD, measured=measured,
        film={"name": ""}, source=""))}


def warn_codeswitch():
    """Two warnings, still ships: 5 switches, Latin
    40% of words, ready=False."""
    return {"plan": codeswitch_plan(_codeswitch_bundle(
        text=_CODESWITCH_WARN))}


def _draw_codeswitch_sheet(good, bad):
    """Span blocks coloured by language (ar-EG teal,
    en blue, num orange) + checklist, good vs bad.
    Arabic labels use the Amiri font when present,
    else the span's phoneme transliteration."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(14)
    fills = {"arabic": (30, 130, 110),
             "latin": (70, 90, 160),
             "digits": (220, 130, 50),
             "other": (130, 140, 150)}
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 30
        y = 84
        d.text((tx, y),
               "spans (teal=ar-EG, blue=en, orange=num)",
               fill=(40, 40, 40))
        y += 30
        measured = plan["measured"]
        total = max(measured.get("duration_s") or 1.0,
                    0.01)
        for span in measured["spans"]:
            bw = max(int(160 * span["duration_s"]
                         / total), 34)
            d.rectangle([tx, y, tx + bw, y + 20],
                        fill=fills[span["kind"]])
            d.text((tx + 4, y + 4), span["lang"],
                   fill=(255, 255, 255))
            shown = span["text"].strip()
            if span["kind"] == "arabic" \
                    and font_ar is None:
                shown = span.get("said", shown)
            label = "[%d:%d] %.2fs %s" % (
                span["start"], span["end"],
                span["duration_s"], shown)
            _draw_mixed(d, tx + 172, y + 3, label[:52],
                        font_ar, (40, 40, 40))
            y += 26
        y += 8
        result = codeswitch_check(plan)
        facts = result["facts"]
        d.text((tx, y),
               "spans %s  switches %s  words %s  "
               "latin %.0f%%"
               % (facts["span_count"],
                  facts["switch_count"],
                  facts["word_count"],
                  100 * (facts["latin_share"] or 0)),
               fill=(40, 40, 40))
        y += 30
        for name, _desc in CODESWITCH_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img


_NOTATION_DUA = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي"


def _notation_bundle(text=None, measured=None, film=None,
                     source=None, src="arabic",
                     dst="buckwalter"):
    text = _NOTATION_DUA if text is None else text
    if measured is None:
        measured = notation_convert(text, src, dst)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("phoneme track v2"
                       if source is None else source),
            "text": text, "source_notation": src,
            "target_notation": dst, "dialect": "msa",
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_notation():
    """Vocalised dua, arabic->buckwalter: lossless,
    round-trips exact. SHIPS."""
    return {"plan": notation_plan(_notation_bundle())}


def bad_notation():
    """Seven errors, one warning: film/source
    undeclared, unknown token, tampered output +
    lossless claim + sha, failed; lossy warns."""
    measured = copy.deepcopy(notation_convert(
        "allah ☾ ʃraħ", "ipa", "xsampa"))
    measured["output"] = "allah SraX"
    measured["lossless"] = True
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": notation_plan(_notation_bundle(
        text="allah ☾ ʃraħ", measured=measured,
        film={"name": ""}, source="",
        src="ipa", dst="xsampa"))}


def warn_notation():
    """One warning, still ships: arabic->ipa is lossy
    (fidelity 0.9), ready=False."""
    return {"plan": notation_plan(
        _notation_bundle(dst="ipa"))}


def _draw_notation_sheet(good, bad):
    """Conversion rows (input -> output, path, fidelity)
    + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(14)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        measured = plan["measured"]
        tx, y = x0 + 30, 84
        d.text((tx, y), "path: " + " -> ".join(
            measured.get("path") or []),
            fill=(40, 40, 40))
        y += 30
        for label, value in (
                ("in ", plan.get("text") or ""),
                ("out", measured.get("output") or "")):
            _draw_mixed(d, tx, y, label + " " + value[:48],
                        font_ar, (40, 40, 40))
            y += 28
        result = notation_check(plan)
        facts = result["facts"]
        d.text((tx, y),
               "fidelity %s  lossless %s  unknown %s  "
               "roundtrip %s"
               % (facts["fidelity"], facts["lossless"],
                  facts["unknown_count"],
                  facts["roundtrip_exact"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in NOTATION_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img



_CUESEG_DUA_WORDS = [
    ("اللهم", 0.0, 0.45), ("اشرح", 0.5, 0.9),
    ("لي", 0.95, 1.15), ("صدري،", 1.2, 1.65),
    ("ويسر", 1.75, 2.15), ("لي", 2.2, 2.4),
    ("أمري.", 2.45, 2.9), ("واحلل", 3.4, 3.85),
    ("عقدة", 3.9, 4.3), ("من", 4.35, 4.55),
    ("لساني،", 4.6, 5.05), ("يفقهوا", 5.15, 5.65),
    ("قولي.", 5.7, 6.15),
]


def _cueseg_bundle(words=None, measured=None, film=None,
                   source=None, params=None):
    words = _CUESEG_DUA_WORDS if words is None else words
    if measured is None:
        measured = cue_segment(words, params)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("aligned words v1"
                       if source is None else source),
            "words": words, "params": params,
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_cueseg():
    """13 aligned dua words cut into 2 sentence cues,
    balanced 2-line wraps, max 12 chars/s. SHIPS."""
    return {"plan": cueseg_plan(_cueseg_bundle())}


def bad_cueseg():
    """Seven errors, two warnings: film/source
    undeclared, over-wide word, reading too fast,
    tampered cue text + sha, failed; orphan + short
    duration warn."""
    words = [("كلمةطويلةجداجداجداجداجداجداجداجدا",
              0.0, 0.5), ("قصيرة.", 0.6, 1.0)]
    measured = copy.deepcopy(cue_segment(words))
    measured["cues"][0]["text"] = "مزيفة"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": cueseg_plan(_cueseg_bundle(
        words=words, measured=measured,
        film={"name": ""}, source=""))}


def warn_cueseg():
    """One warning, still ships: timings compressed to
    70% read at 17.1 chars/s, near the cap."""
    words = [(w, round(a * 0.7, 3), round(b * 0.7, 3))
             for w, a, b in _CUESEG_DUA_WORDS]
    return {"plan": cueseg_plan(
        _cueseg_bundle(words=words))}


def _draw_cueseg_sheet(good, bad):
    """Cue rows (lines, timing, chars/s, break) +
    checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(14)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        measured = plan["measured"]
        tx, y = x0 + 30, 84
        for cue in measured.get("cues") or []:
            d.text((tx, y),
                   "cue %d  %.2f-%.2fs  %.1f cps  %s"
                   % (cue["index"], cue["start_s"],
                      cue["end_s"], cue["cps"],
                      cue["break_after"]),
                   fill=(40, 40, 40))
            y += 24
            for line in cue["lines"]:
                _draw_mixed(d, tx + 16, y, line[:44],
                            font_ar, (40, 40, 40))
                y += 26
            y += 8
        result = cueseg_check(plan)
        facts = result["facts"]
        d.text((tx, y),
               "cues %s  words %s  max_cps %s  "
               "sentence_breaks %s"
               % (facts["cue_count"], facts["word_count"],
                  facts["max_cps"],
                  facts["sentence_breaks"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in CUESEG_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img


_DIACTAG_TEXT = ("الل\u0651\u064eهُم\u0651\u064e اشرح لي "
                 "صدري ويسر لي أمري")
_DIACTAG_YASSIR = "و\u064eي\u064eس\u0651\u0650ر\u0652"
_DIACTAG_PROPS = [
    ("الل\u0651\u064eهُم\u064e", 0.99),
    ("اِشْرَحْ", 0.96), ("لِي", 0.98),
    ("صَدْرِي", 0.93), (_DIACTAG_YASSIR, 0.91),
    ("لِي", 0.97), ("أَمْرِي", 0.62),
]


def _diactag_bundle(text=None, proposals=None,
                    measured=None, film=None, source=None,
                    threshold=None):
    text = _DIACTAG_TEXT if text is None else text
    proposals = (_DIACTAG_PROPS if proposals is None
                 else proposals)
    if measured is None:
        measured = tashkeel_gate_apply(
            text, proposals,
            0.85 if threshold is None else threshold)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("diactag-2.0 proposals v1"
                       if source is None else source),
            "text": text, "proposals": proposals,
            "threshold": threshold,
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_diactag():
    """7 dua words: hand اللَّهُمَّ kept byte-identical
    (proposal ignored), 5 applied at 0.91-0.98, أمري
    abstains at 0.62 to the review list. SHIPS."""
    return {"plan": diactag_plan(_diactag_bundle())}


def bad_diactag():
    """Nine errors: film/source undeclared, threshold
    0.50, tampered output, applied below threshold,
    letter rewrite, invalid mark stack, tampered sha,
    failed."""
    text = "اشرح لي صدري أمري"
    proposals = [("اِشْرَحْ", 0.96), ("لِيَ", 0.40),
                 ("قلبي", 0.99), ("أَمْرِيَْ", 0.95)]
    measured = copy.deepcopy(tashkeel_gate_apply(
        text, proposals, 0.5))
    measured["output_text"] = "مزيف"
    measured["decisions"][1]["decision"] = "applied"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": diactag_plan(_diactag_bundle(
        text=text, proposals=proposals,
        measured=measured, film={"name": ""}, source="",
        threshold=0.5))}


def warn_diactag():
    """Two warnings, still ships: threshold loosened to
    0.80 and ويسر joins أمري on the review list
    (2/7 abstained)."""
    proposals = [(w, c) for (w, _), c in zip(
        _DIACTAG_PROPS,
        [0.99, 0.96, 0.98, 0.93, 0.78, 0.97, 0.62])]
    return {"plan": diactag_plan(_diactag_bundle(
        proposals=proposals, threshold=0.80))}


def _draw_diactag_sheet(good, bad):
    """Per-word decisions (word, confidence, decision)
    + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    font_ar = _kinetic_font(14)
    colours = {"applied": (46, 160, 67),
               "hand": (30, 100, 180),
               "abstained": (200, 140, 20)}
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        measured = plan["measured"]
        tx, y = x0 + 30, 84
        for dec in measured.get("decisions") or []:
            d.text((tx, y),
                   "%.2f  %s" % (dec["confidence"],
                                  dec["decision"]),
                   fill=colours.get(dec["decision"],
                                    (180, 60, 50)))
            _draw_mixed(d, tx + 190, y, dec["output"][:30],
                        font_ar, (40, 40, 40))
            y += 26
        y += 6
        result = diactag_check(plan)
        facts = result["facts"]
        d.text((tx, y),
               "applied %s  hand %s  abstained %s  "
               "rejected %s"
               % (facts["applied_count"],
                  facts["hand_count"],
                  facts["abstained_count"],
                  facts["rejected_count"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in DIACTAG_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img


_AVSYNC_PICTURE = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]


def _avsync_bundle(onsets=None, changes=None,
                   measured=None, film=None, source=None,
                   duration=6.0):
    changes = (_AVSYNC_PICTURE if changes is None
               else changes)
    if onsets is None:
        onsets = [p + o / 1000.0 for p, o in zip(
            _AVSYNC_PICTURE, [12, 18, 9, 15, 11, 16])]
    if measured is None:
        measured = av_sync_measure(onsets, changes,
                                   duration)
    return {"film": film or {"name": "dua-reel-v3"},
            "source": ("onset+cut detector v1"
                       if source is None else source),
            "audio_onsets": onsets,
            "picture_changes": changes,
            "duration_s": duration,
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_avsync():
    """6 hit moments, sound 9-18ms late (median 13.5ms,
    drift 0.14ms/s, residual 4.5ms). SHIPS."""
    return {"plan": avsync_plan(_avsync_bundle())}


def bad_avsync():
    """Seven errors + one warning: film/source/duration
    undeclared, tampered pairs, median offset 150ms,
    tampered sha, failed; 3 of 9 events unmatched."""
    changes = [0.5, 1.5, 2.5]
    onsets = [0.65, 1.65, 2.65, 4.0, 4.5, 5.0]
    measured = copy.deepcopy(av_sync_measure(
        onsets, changes, None))
    measured["pairs"] = []
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": avsync_plan(_avsync_bundle(
        onsets=onsets, changes=changes,
        measured=measured, film={"name": ""}, source="",
        duration=None))}


def warn_avsync():
    """Two warnings, still ships: median offset 57.5ms
    and drift 5.0ms/s (sound creeping later)."""
    onsets = [p + o / 1000.0 for p, o in zip(
        _AVSYNC_PICTURE, [45, 50, 55, 60, 65, 70])]
    return {"plan": avsync_plan(_avsync_bundle(
        onsets=onsets))}


def _draw_avsync_sheet(good, bad):
    """Hit-moment timeline (picture row, audio row, pair
    lines) + checklist, good vs bad."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        duration = plan.get("duration_s") or 6.0
        tx, tw = x0 + 40, panel_w - 80

        def x_at(t):
            return tx + tw * (t / duration)

        pic_y, aud_y = 120, 190
        d.text((tx, pic_y - 26), "picture changes",
               fill=(30, 100, 180))
        d.text((tx, aud_y - 26), "audio onsets",
               fill=(200, 120, 20))
        d.line([tx, pic_y, tx + tw, pic_y],
               fill=(160, 160, 160))
        d.line([tx, aud_y, tx + tw, aud_y],
               fill=(160, 160, 160))
        derived = av_sync_measure(
            plan["audio_onsets"], plan["picture_changes"],
            plan.get("duration_s"))
        for pair in derived["pairs"]:
            d.line([x_at(pair["picture_t"]), pic_y,
                    x_at(pair["audio_t"]), aud_y],
                   fill=(46, 160, 67))
            d.text((x_at(pair["picture_t"]) - 14,
                    aud_y + 14),
                   "%+.0fms" % pair["offset_ms"],
                   fill=(40, 40, 40))
        for t in plan["picture_changes"]:
            d.line([x_at(t), pic_y - 12, x_at(t),
                    pic_y + 12], fill=(30, 100, 180),
                   width=3)
        for t in plan["audio_onsets"]:
            d.line([x_at(t), aud_y - 12, x_at(t),
                    aud_y + 12], fill=(200, 120, 20),
                   width=3)
        result = avsync_check(plan)
        facts = result["facts"]
        y = aud_y + 52
        d.text((tx, y),
               "pairs %s  median %sms  drift %sms/s"
               % (facts["pair_count"],
                  facts["median_offset_ms"],
                  facts["drift_ms_per_s"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "residual %sms  unmatched %.0f%%  "
               "shift %ss"
               % (facts["residual_max_ms"],
                  100 * (facts["unmatched_share"] or 0),
                  facts["correction_shift_s"]),
               fill=(40, 40, 40))
        y += 34
        for name, _desc in AVSYNC_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img

_FOLDKEY_ITEMS = [
    {"id": "dua-001",
     "text": "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"},
    {"id": "dua-002",
     "text": "اللهم اشرح لي صدري ويسر لي امري"},
    {"id": "dua-003",
     "text": "يا رب ارزقني راحة البال وطمأنينة القلب"},
    {"id": "dua-004",
     "text": "يا رب ارزقنى راحه البال وطمأنينه القلب!"},
    {"id": "dua-005",
     "text": "اللهم اغفر لي ولوالدي وللمؤمنين يوم يقوم الحساب"},
    {"id": "dua-006",
     "text": "سبحان الله وبحمده سبحان الله العظيم"},
    {"id": "dua-007",
     "text": "حسبي الله لا إله إلا هو عليه توكلت"},
    {"id": "dua-008",
     "text": "اللهم إني أسألك العفو والعافية في الدنيا والآخرة"},
]


def _foldkey_bundle(items=None, measured=None, film=None,
                    source=None, threshold=0.90):
    items = _FOLDKEY_ITEMS if items is None else items
    if measured is None:
        measured = arabic_dedupe_index(items, threshold)
    return {"film": film or {"name": "dua-corpus-v1"},
            "source": ("reel captions 2026-12-10"
                       if source is None else source),
            "items": items,
            "near_threshold": threshold,
            "measured": measured,
            "status": measured.get("status"),
            "accepted": []}


def good_foldkey():
    """8 duas, 2 folded-key duplicates (vocalised twin,
    ة/ه + ى/ي twin), 6 unique, no near pairs. SHIPS."""
    return {"plan": foldkey_plan(_foldkey_bundle())}


def bad_foldkey():
    """Seven errors: film/source undeclared, loose
    threshold, tampered groups, mutated display,
    tampered sha, failed."""
    measured = copy.deepcopy(arabic_dedupe_index(
        _FOLDKEY_ITEMS, 0.60))
    measured["groups"] = []
    measured["entries"][0]["display"] = "edited"
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    return {"plan": foldkey_plan(_foldkey_bundle(
        measured=measured, film={"name": ""}, source="",
        threshold=0.60))}


def warn_foldkey():
    """Two warnings, still ships: one near pair (same
    dua + one word) and a loose-ish 0.75 threshold."""
    items = _FOLDKEY_ITEMS[:6] + [
        {"id": "dua-009",
         "text": "اللهم اشرح لي صدري ويسر لي امري دائما"}]
    return {"plan": foldkey_plan(_foldkey_bundle(
        items=items, threshold=0.75))}


def _draw_foldkey_sheet(good, bad):
    """Group bars (representative + members) + checklist,
    good vs bad. Ids only: display text is Arabic and
    stays in the JSON proof byte-identical."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        tx = x0 + 40
        derived = arabic_dedupe_index(
            plan["items"], plan["near_threshold"])
        y = 84
        d.text((tx, y),
               "items %d  unique %d  duplicates %d"
               % (derived["item_count"],
                  derived["unique_count"],
                  derived["duplicate_count"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "duplicate share %.0f%%  near pairs %d"
               % (100 * derived["duplicate_share"],
                  derived["near_pair_count"]),
               fill=(40, 40, 40))
        y += 36
        for group in derived["groups"]:
            members = group["member_ids"]
            bar_w = 60 * len(members)
            d.rectangle([tx, y, tx + bar_w, y + 18],
                        fill=(46, 160, 67)
                        if len(members) == 1
                        else (200, 120, 20))
            d.text((tx + bar_w + 10, y + 2),
                   "%s x%d" % (group["representative_id"],
                               len(members)),
                   fill=(40, 40, 40))
            y += 28
        y += 10
        result = foldkey_check(plan)
        for name, _desc in FOLDKEY_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img



_SHAPEORACLE_CASES = [
    {"id": "dua-1",
     "text": "اللَّهُمَّ اشْرَحْ لِي صَدْرِي"},
    {"id": "shahada", "text": "لا إله إلا الله"},
    {"id": "basmala",
     "text": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ"},
    {"id": "rabb",
     "text": "يَا رَبِّ ارزقني راحة البال"},
]


def _shapeoracle_font_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "fonts", "Amiri-Bold.ttf")


def _shapeoracle_bundle(cases=None, measured=None,
                        film=None, source=None, font=None,
                        candidate=None, diff_reasons=None):
    cases = _SHAPEORACLE_CASES if cases is None else cases
    if measured is None:
        measured = shaping_oracle_measure(
            _shapeoracle_font_path(), cases)
    return {"film": film or {"name": "dua-reel-v1"},
            "source": ("dua corpus 2026-12-10"
                       if source is None else source),
            "font": font or {"family": "Amiri Bold",
                             "path": "fonts/Amiri-Bold.ttf"},
            "cases": cases,
            "measured": measured,
            "candidate": candidate,
            "diff_reasons": diff_reasons or {},
            "status": measured.get("status"),
            "accepted": []}


def good_shapeoracle():
    """4 real cases on bundled Amiri-Bold + RAQM:
    clusters/joining re-derived, 0 missing, scale ~2.0.
    SHIPS."""
    return {"plan": shapeoracle_plan(
        _shapeoracle_bundle())}


def bad_shapeoracle():
    """Seven errors: film/source/font undeclared,
    tampered structure, unexplained candidate diff,
    tampered sha, failed."""
    measured = copy.deepcopy(shaping_oracle_measure(
        _shapeoracle_font_path(), _SHAPEORACLE_CASES))
    measured["entries"][0]["structure"][
        "segment_count"] = 1
    measured["sha256"] = "0" * 64
    measured["status"] = "failed"
    candidate = [{"id": e["id"],
                  "advance_px": e["advance_px"] + (
                      12.0 if e["id"] == "dua-1" else 0.0)}
                 for e in measured["entries"]]
    return {"plan": shapeoracle_plan(_shapeoracle_bundle(
        measured=measured, film={"name": ""}, source="",
        font={"family": "", "path": ""},
        candidate=candidate))}


def warn_shapeoracle():
    """One warning, still ships: candidate advance diff
    on dua-1 explained (different hinting)."""
    measured = shaping_oracle_measure(
        _shapeoracle_font_path(), _SHAPEORACLE_CASES)
    candidate = [{"id": e["id"],
                  "advance_px": e["advance_px"] + (
                      3.5 if e["id"] == "dua-1" else 0.0)}
                 for e in measured["entries"]]
    return {"plan": shapeoracle_plan(_shapeoracle_bundle(
        measured=measured, candidate=candidate,
        diff_reasons={"dua-1": "candidate shaper hints "
                               "at 64px; structure same"}))}


def _draw_shapeoracle_sheet(good, bad):
    """Advance bars + segment counts per case and the
    guarantee checklist, good vs bad. The Arabic itself
    is rendered shaped (Amiri+RAQM) on the good panel;
    ids/labels stay Latin for legibility."""
    panel_w, panel_h = 540, 760
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    amiri = _kinetic_font(30)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        measured = plan["measured"]
        tx = x0 + 40
        y = 84
        d.text((tx, y),
               "cases %d  clusters %d  segments %d"
               % (measured["case_count"],
                  measured["total_clusters"],
                  measured["total_segments"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "ligatures %d  missing %d  engine %s"
               % (measured["total_ligatures"],
                  measured["missing_count"],
                  measured["engine"]),
               fill=(40, 40, 40))
        y += 36
        for entry in measured["entries"]:
            if amiri is not None and i == 0:
                d.text((x0 + panel_w - 40, y),
                       entry["text"], font=amiri,
                       fill=(30, 30, 30), anchor="ra")
                y += 52
            bar_w = int(entry["advance_px"] / 2)
            d.rectangle([tx, y, tx + bar_w, y + 16],
                        fill=(46, 160, 67) if i == 0
                        else (200, 120, 20))
            d.text((tx + bar_w + 10, y + 1),
                   "%s %.0fpx seg %d"
                   % (entry["id"], entry["advance_px"],
                      entry["structure"]["segment_count"]),
                   fill=(40, 40, 40))
            y += 26
        y += 10
        result = shapeoracle_check(plan)
        for name, _desc in SHAPEORACLE_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:7]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80],
                   fill=(120, 40, 30))
            y += 22
    return sheet_img



def _doodla_props(jitter=1.5):
    def arc(cx, cy, r, a0, a1, n=40):
        return [[cx + r * math.cos(a0 + (a1 - a0) * i / (n - 1)),
                 cy + r * math.sin(a0 + (a1 - a0) * i / (n - 1))]
                for i in range(n)]
    return {"width": 512, "height": 288,
            "background": [250, 247, 240], "strokes": [
        {"id": "sun", "points": arc(256, 210, 70,
                                    math.pi, 2 * math.pi),
         "width": 5, "colour": [190, 60, 50],
         "jitter": jitter, "passes": 2, "reveal": [0, 2]},
        {"id": "hill-l",
         "points": [[0, 240], [120, 205], [260, 238],
                    [512, 215]],
         "width": 4, "colour": [60, 70, 90],
         "jitter": 1.0, "reveal": [0.5, 2.5]},
        {"id": "hill-r",
         "points": [[0, 262], [180, 232], [360, 258],
                    [512, 240]],
         "width": 4, "colour": [40, 90, 70],
         "jitter": 1.0, "passes": 2, "reveal": [1, 3]},
        {"id": "bird1", "points": [[150, 80], [170, 66],
                                   [190, 80]],
         "width": 3, "colour": [40, 32, 48],
         "jitter": 0.8, "reveal": [1.5, 2.2]},
        {"id": "bird2", "points": [[320, 60], [338, 48],
                                   [356, 60]],
         "width": 3, "colour": [40, 32, 48],
         "jitter": 0.8, "reveal": [1.8, 2.5]},
        {"id": "rays", "points": [[256, 120], [256, 92]],
         "width": 3, "colour": [220, 150, 40],
         "jitter": 0.5, "reveal": [2, 2.8]}]}


def _doodla_bundle(props=None, rendered=None, seed=7,
                   time_s=3.0, film=None, source=None):
    props = _doodla_props() if props is None else props
    if rendered is None:
        rendered = sketch_proof(props, seed, time_s)
    return {"film": film or {"name": "dawn-sketch-v1"},
            "source": ("dawn props 2026-12-10"
                       if source is None else source),
            "props": props, "seed": seed, "time_s": time_s,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_doodla():
    """Dawn sketch, seed 7, t=3s: 6 strokes drawn,
    preview/final same code, ink ratio ~4. SHIPS."""
    return {"plan": doodla_plan(_doodla_bundle())}


def bad_doodla():
    """Four errors: film/source undeclared, tampered
    pixels (re-derived mismatch), failed."""
    rendered = copy.deepcopy(sketch_proof(
        _doodla_props(), 7, 3.0))
    rendered["preview"]["png_sha256"] = "0" * 64
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _doodla_bundle(rendered=rendered,
                            film={"name": ""}, source="")
    return {"plan": doodla_plan(bundle)}


def warn_doodla():
    """One warning, still ships: sun jitter 12 doc units
    is heavy-handed for a 70-unit sun."""
    props = _doodla_props(jitter=12.0)
    return {"plan": doodla_plan(_doodla_bundle(props=props))}


def _draw_doodla_sheet(good, bad):
    """The actual rendered sketch (preview PNG pasted) +
    drawn facts and the guarantee checklist, good vs bad."""
    import io
    panel_w, panel_h = 540, 640
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        rendered = plan["rendered"]
        preview = rendered["preview"]
        sketch = Image.open(io.BytesIO(sketch_png(
            plan["props"], plan["seed"], plan["time_s"], 1.0)))
        sheet_img.paste(sketch, (x0 + 14, 70))
        d = ImageDraw.Draw(sheet_img)
        tx, y = x0 + 40, 380
        d.text((tx, y),
               "strokes %d/%d  ink %d (%.1f%%)  ratio %s"
               % (preview["strokes_drawn"],
                  preview["strokes_total"],
                  preview["ink_pixels"],
                  preview["ink_share"] * 100,
                  rendered["ink_ratio"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "length %.0f doc  bbox %s"
               % (preview["length_doc"], preview["ink_bbox"]),
               fill=(40, 40, 40))
        y += 36
        result = doodla_check(plan)
        for name, _desc in DOODLA_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:6]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80], fill=(120, 40, 30))
            y += 22
    return sheet_img



def _retake_take(tid, freqs, confs, amp=0.4):
    sr = 8000
    script = ["اللهم", "اشرح", "لي", "صدري"]
    samples = [0.0] * int(0.05 * sr)
    words = []
    t = 0.05
    for (word, freq), conf in zip(zip(script, freqs), confs):
        n = int(0.30 * sr)
        for i in range(n):
            env = math.sin(math.pi * i / n) ** 2
            samples.append(
                amp * env * math.sin(
                    2 * math.pi * freq * i / sr))
        words.append({"word": word, "start": round(t, 3),
                      "end": round(t + 0.30, 3),
                      "confidence": conf})
        t += 0.30
        samples += [0.0] * int(0.15 * sr)
        t += 0.15
    return {"id": tid,
            "samples": [round(v, 5) for v in samples],
            "words": words}


def _retake_takes():
    return [
        _retake_take("take-1", [180, 200, 220, 240],
                     [0.95, 0.62, 0.93, 0.58]),
        _retake_take("take-2", [175, 205, 215, 245],
                     [0.70, 0.96, 0.71, 0.94], amp=0.25)]


def _retake_bundle(takes=None, rendered=None, film=None,
                   source=None):
    script = ["اللهم", "اشرح", "لي", "صدري"]
    takes = _retake_takes() if takes is None else takes
    if rendered is None:
        rendered = retake_splice(takes, script,
                                  sample_rate=8000)
    return {"film": film or {"name": "dua-v1"},
            "source": ("dua takes 2026-12-10"
                       if source is None else source),
            "script": script, "takes": takes,
            "sample_rate": 8000, "crossfade_ms": 12.0,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_retake():
    """4-word dua spliced from 2 takes (best word each,
    pause cuts, loudness matched, joins silent). SHIPS."""
    return {"plan": retake_plan(_retake_bundle())}


def bad_retake():
    """Four errors: film/source undeclared, tampered
    audio (re-derived mismatch), failed."""
    rendered = copy.deepcopy(retake_splice(
        _retake_takes(), ["اللهم", "اشرح", "لي", "صدري"],
        sample_rate=8000))
    rendered["pcm_sha256"] = "0" * 64
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _retake_bundle(rendered=rendered,
                             film={"name": ""}, source="")
    return {"plan": retake_plan(bundle)}


def warn_retake():
    """One warning, still ships: weakest chosen word
    only 0.70 confident in every take."""
    takes = _retake_takes()
    takes[0]["words"][0]["confidence"] = 0.70
    takes[1]["words"][0]["confidence"] = 0.65
    return {"plan": retake_plan(_retake_bundle(takes=takes))}


def _draw_retake_sheet(good, bad):
    """Waveform of the real spliced WAV (segments coloured
    by take, joins marked) + facts and guarantee checklist,
    good vs bad."""
    import io
    import struct
    import wave
    panel_w, panel_h = 540, 640
    sheet_img = Image.new("RGB", (panel_w * 2, panel_h),
                          (245, 243, 238))
    d = ImageDraw.Draw(sheet_img)
    colours = {"take-1": (190, 60, 50),
               "take-2": (40, 90, 160)}
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        d.rectangle([x0, 0, x0 + panel_w, 54],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, 16), title, fill=(255, 255, 255))
        plan = bundle["plan"]
        rendered = plan["rendered"]
        wav_bytes = retake_wav_bytes(
            plan["takes"], plan["script"],
            sample_rate=plan["sample_rate"],
            crossfade_ms=plan["crossfade_ms"])
        with wave.open(io.BytesIO(wav_bytes)) as wav:
            pcm = wav.readframes(wav.getnframes())
        values = [v / 32767.0 for v in struct.unpack(
            "<%dh" % (len(pcm) // 2), pcm)]
        wx, wy, ww, wh = x0 + 30, 90, panel_w - 60, 220
        d.rectangle([wx, wy, wx + ww, wy + wh],
                    fill=(255, 255, 255),
                    outline=(180, 175, 165))
        mid = wy + wh // 2
        d.line([wx, mid, wx + ww, mid], fill=(210, 205, 195))
        duration = rendered["duration_s"]
        seg_starts = []
        cursor = 0.0
        for seg in rendered["segments"]:
            seg_starts.append(cursor)
            cursor += seg["cut_end"] - seg["cut_start"]
        for col in range(ww):
            a = int(col * len(values) / ww)
            b = max(a + 1, int((col + 1) * len(values) / ww))
            peak = max(abs(v) for v in values[a:b])
            at_s = col * duration / ww
            take_id = rendered["segments"][0]["take"]
            for start, seg in zip(seg_starts,
                                  rendered["segments"]):
                if at_s >= start:
                    take_id = seg["take"]
            h = max(1, int(peak * (wh // 2 - 6)))
            d.line([wx + col, mid - h, wx + col, mid + h],
                   fill=colours.get(take_id, (40, 40, 40)))
        for join in rendered["joins"]:
            jx = wx + int(join["at_s"] / duration * ww)
            d.line([jx, wy + 6, jx, wy + wh - 6],
                   fill=(220, 150, 40), width=2)
        tx, y = x0 + 40, 340
        d.text((tx, y),
               "words %d  takes %s  %.3fs  peak %.2f"
               % (rendered["words"],
                  "+".join(rendered["takes_used"]),
                  rendered["duration_s"], rendered["peak"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "joins %d  max jump %.3f  min conf %.2f"
               % (len(rendered["joins"]),
                  rendered["max_join_jump"],
                  rendered["min_confidence"]),
               fill=(40, 40, 40))
        y += 36
        result = retake_check(plan)
        for name, _desc in RETAKE_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 22
        y += 8
        for f in result["findings"][:6]:
            line = "[%s] %s" % (f["code"], f["message"])
            d.text((tx, y), line[:80], fill=(120, 40, 30))
            y += 22
    return sheet_img



def _glyphmorph_bundle(words=None, rendered=None, film=None,
                       source=None):
    words = ["الرحمن", "الرحيم"] if words is None else words
    if rendered is None:
        rendered = glyphmorph_frames(words)
    return {"film": film or {"name": "dua-v1"},
            "source": ("basmala words 2026-12-10"
                       if source is None else source),
            "words": words, "points": 64, "size": 160,
            "ks": [0.0, 0.25, 0.5, 0.75, 1.0],
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_glyphmorph():
    """الرحمن morphs into الرحيم as whole shaped words:
    contours paired, endpoints land (IoU > 0.95). SHIPS."""
    return {"plan": glyphmorph_plan(_glyphmorph_bundle())}


def bad_glyphmorph():
    """Four errors: film/source undeclared, tampered frames
    (re-derived mismatch), failed."""
    rendered = copy.deepcopy(glyphmorph_frames(
        ["الرحمن", "الرحيم"]))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _glyphmorph_bundle(
        rendered=rendered, film={"name": ""}, source="")
    return {"plan": glyphmorph_plan(bundle)}


def warn_glyphmorph():
    """One warning, still ships: نور into الرحمن more than
    doubles the ink, so the thinnest frame keeps <55%."""
    return {"plan": glyphmorph_plan(_glyphmorph_bundle(
        words=["نور", "الرحمن"]))}


def _draw_glyphmorph_sheet(good, bad):
    """Real morph frame strip (k=0..1) over facts and the
    guarantee checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(glyphmorph_png_bytes(
        good["plan"]["words"])))
    band_h = 250
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        plan = bundle["plan"]
        rendered = plan["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "contours %s -> %s  paired %d unpaired %d"
               % (rendered["contours_from"],
                  rendered["contours_to"],
                  rendered["paired"],
                  rendered["unpaired"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "endpoint IoU %s  ink %s"
               % (rendered["endpoint_iou"],
                  rendered["ink_areas"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "max travel %.3f  centroid travel %.3f"
               % (rendered["max_point_travel"],
                  rendered["centroid_travel"]),
               fill=(40, 40, 40))
        y += 34
        result = glyphmorph_check(plan)
        for name, _desc in GLYPHMORPH_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img



def _strokeir_nur(pressure=True):
    """Hand-authored timed pen strokes spelling نور as
    polylines (programmatic demo input, NOT handwriting
    recognition): noon bowl + dot, waw loop + tail, ra swoop,
    right to left, pressure varying along each stroke."""
    strokes, clock = [], 0.0

    def add(points):
        nonlocal clock
        stroke = []
        for i, (x, y) in enumerate(points):
            point = {"x": round(x, 1), "y": round(y, 1),
                     "t": round(clock + i * 0.045, 3)}
            if pressure:
                point["pressure"] = round(
                    0.45 + 0.35 * math.sin(
                        math.pi * i / max(len(points) - 1, 1)),
                    3)
            stroke.append(point)
        clock += len(points) * 0.045 + 0.15
        strokes.append(stroke)

    add([(565 - 190 * u, 150 + 125 * math.sin(math.pi * u))
         for u in [i / 16 for i in range(17)]])
    add([(455 + 9 * i, 100 - 7 * i) for i in range(4)])
    add([(300 + 44 * math.cos(2 * math.pi * i / 14),
          165 + 44 * math.sin(2 * math.pi * i / 14))
         for i in range(15)])
    add([(300 - 95 * u, 209 + 55 * math.sin(math.pi * u / 2))
         for u in [i / 8 for i in range(9)]])
    add([(155 - 85 * u, 150 + 135 * u * u)
         for u in [i / 10 for i in range(11)]])
    return strokes


def _strokeir_bundle(strokes=None, rendered=None, film=None,
                     source=None):
    strokes = _strokeir_nur() if strokes is None else strokes
    source = ({"engine": "living-pen stroke-ir (own code)",
               "licence": "MIT",
               "weights_licence": "none-used"}
              if source is None else source)
    if rendered is None:
        rendered = stroke_ir_compile(strokes, source=source)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "strokes": strokes,
            "params": {}, "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_strokeir():
    """نور as timed pressure strokes compiles to a ribbon IR
    with animated SVG. SHIPS."""
    return {"plan": strokeir_plan(_strokeir_bundle())}


def bad_strokeir():
    """Four errors: film undeclared, unlicensed weights,
    tampered IR, failed."""
    rendered = copy.deepcopy(stroke_ir_compile(
        _strokeir_nur(),
        source={"engine": "living-pen stroke-ir (own code)",
                "licence": "MIT",
                "weights_licence": "none-used"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _strokeir_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "neural handwriting engine",
                "licence": "MIT",
                "weights_licence": "unknown"})
    return {"plan": strokeir_plan(bundle)}


def warn_strokeir():
    """One warning, still ships: no pressure captured, so the
    width is speed-derived and the mode says so."""
    return {"plan": strokeir_plan(_strokeir_bundle(
        strokes=_strokeir_nur(pressure=False)))}


def _draw_strokeir_sheet(good, bad):
    """Real ribbon-outline render of نور over facts and the
    guarantee checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(stroke_ir_png_bytes(
        good["plan"]["strokes"],
        source=good["plan"]["source"])))
    band_h = 300
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "strokes %d  points %d  width %s"
               % (rendered["stroke_count"],
                  rendered["point_count"],
                  rendered["width_mode"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "arc %.1f  duration %.2fs  max speed %.0f"
               % (rendered["arc_length"],
                  rendered["duration_s"],
                  rendered["max_speed"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "bbox %s" % (rendered["bbox"],),
               fill=(40, 40, 40))
        y += 34
        result = strokeir_check(bundle["plan"])
        for name, _desc in STROKEIR_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img



def _keylib_keys():
    """Three hand-authored key drawings of one figure, strokes
    cut at the joints and named by body part (programmatic demo
    input): stand, wave (right arm up), step (left leg forward,
    right arm swapped in from wave)."""
    head = [(150 + 42 * math.cos(2 * math.pi * i / 12),
             92 + 42 * math.sin(2 * math.pi * i / 12))
            for i in range(13)]
    torso = [(150, 134), (148, 190), (150, 248)]
    joints = {"neck": (150, 134), "shoulder_left": (146, 152),
              "shoulder_right": (154, 152),
              "hip_left": (144, 248), "hip_right": (156, 248)}
    stand = {
        "name": "stand",
        "parts": {
            "head": head, "torso": torso,
            "left_arm": [(146, 152), (112, 196), (104, 244)],
            "right_arm": [(154, 152), (188, 196), (196, 244)],
            "left_leg": [(144, 248), (132, 312), (128, 376)],
            "right_leg": [(156, 248), (168, 312), (172, 376)]},
        "joints": dict(joints)}
    wave = {
        "name": "wave",
        "parts": {
            "head": head, "torso": torso,
            "left_arm": [(146, 152), (112, 196), (104, 244)],
            "right_arm": [(154, 152), (204, 118), (232, 64)],
            "left_leg": [(144, 248), (132, 312), (128, 376)],
            "right_leg": [(156, 248), (168, 312), (172, 376)]},
        "joints": dict(joints)}
    step = {
        "name": "step",
        "parts": {
            "head": [(x + 14, y + 4) for x, y in head],
            "torso": [(164, 138), (160, 194), (156, 250)],
            "left_arm": [(160, 156), (124, 198), (118, 246)],
            "right_arm": [(168, 156), (196, 200), (202, 246)],
            "left_leg": [(150, 250), (112, 306), (84, 362)],
            "right_leg": [(162, 250), (188, 310), (214, 368)]},
        "joints": {"neck": (164, 138),
                   "shoulder_left": (160, 156),
                   "shoulder_right": (168, 156),
                   "hip_left": (150, 250),
                   "hip_right": (162, 250)},
        "swaps": [{"part": "right_arm", "from_key": "wave"}]}
    return [stand, wave, step]


def _keylib_sheet():
    return [{"key": "stand", "hold": 6},
            {"key": "wave", "hold": 6},
            {"key": "step", "hold": 6},
            {"key": "wave", "hold": 6},
            {"key": "stand", "hold": 6}]


def _keylib_bundle(keys=None, sheet="default", rendered=None,
                   film=None, source=None):
    keys = _keylib_keys() if keys is None else keys
    sheet = _keylib_sheet() if sheet == "default" else sheet
    source = ({"engine": "living-pen key-library (own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = key_library_build(keys, source=source,
                                     sheet=sheet)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "keys": keys, "sheet": sheet,
            "params": {}, "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_keylib():
    """Stand/wave/step register on one template, right arm
    swapped into step from wave, exposure sheet expands to
    30 frames. SHIPS."""
    return {"plan": keylib_plan(_keylib_bundle())}


def bad_keylib():
    """Four errors: film undeclared, licence unknown,
    tampered library, failed."""
    rendered = copy.deepcopy(key_library_build(
        _keylib_keys(),
        source={"engine": "living-pen key-library (own code)",
                "licence": "MIT"},
        sheet=_keylib_sheet()))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _keylib_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed key library",
                "licence": "unknown"})
    return {"plan": keylib_plan(bundle)}


def warn_keylib():
    """One warning, still ships: no exposure sheet, so the
    library carries no sequence yet."""
    return {"plan": keylib_plan(_keylib_bundle(sheet=None))}


def _draw_keylib_sheet(good, bad):
    """Real contact sheet of the three keys (named parts in
    colour, joints as dots) over facts and the guarantee
    checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(key_library_png_bytes(
        good["plan"]["keys"], source=good["plan"]["source"],
        sheet=good["plan"]["sheet"])))
    band_h = 300
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "keys %d  parts %d  joints %d  swaps %d"
               % (rendered["key_count"], rendered["part_count"],
                  rendered["joint_count"],
                  len(rendered["swaps"])),
               fill=(40, 40, 40))
        y += 24
        seq = rendered["sequence"] or {}
        d.text((tx, y),
               "frames %s  duration %ss  max travel %.0f"
               % (seq.get("total_frames"),
                  seq.get("duration_s"),
                  rendered["inbetween_sample"]["max_travel"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "template %s" % (", ".join(
                   rendered["template"]["parts"]),),
               fill=(40, 40, 40))
        y += 34
        result = keylib_check(bundle["plan"])
        for name, _desc in KEYLIB_GUARANTEES:
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img





def _fusealign_words(presences=None):
    """Ten script words of a dua against 4.2 s of audio; the
    aligner heard nine of them -- واحلل carries presence 0.04,
    below the 0.10 threshold, so it is unplaced."""
    texts = ["اللهم", "اشرح", "لي", "صدري", "ويسر",
             "لي", "أمري", "واحلل", "عقدة", "لساني"]
    if presences is None:
        presences = [0.97, 0.93, 0.90, 0.95, 0.88,
                     0.91, 0.94, 0.04, 0.86, 0.92]
    return [{"word": text, "start_s": i * 0.4,
             "end_s": i * 0.4 + 0.32, "presence": p}
            for i, (text, p) in enumerate(
                zip(texts, presences))]


def _fusealign_bundle(words=None, rendered=None, film=None,
                      source=None):
    words = _fusealign_words() if words is None else words
    source = ({"engine": "living-pen presence aligner "
                         "(own code)",
               "licence": "Apache-2.0"}
              if source is None else source)
    if rendered is None:
        rendered = presence_align_compile(
            words, 4.2, source=source)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "words": words,
            "duration_s": 4.2, "threshold": 0.10,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_fusealign():
    """Nine words placed, واحلل unplaced and flagged with an
    estimated window; captions carry the nine heard words
    only. SHIPS."""
    return {"plan": fusealign_plan(_fusealign_bundle())}


def bad_fusealign():
    """Four errors: film undeclared, licence unknown,
    tampered alignment, failed."""
    rendered = copy.deepcopy(presence_align_compile(
        _fusealign_words(), 4.2,
        source={"engine": "living-pen presence aligner "
                          "(own code)",
                "licence": "Apache-2.0"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _fusealign_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed aligner",
                "licence": "unknown"})
    return {"plan": fusealign_plan(bundle)}


def warn_fusealign():
    """Two warnings, still ships: two consecutive unplaced
    words (20% of the script)."""
    words = _fusealign_words(
        [0.97, 0.93, 0.90, 0.95, 0.88,
         0.91, 0.94, 0.04, 0.03, 0.92])
    return {"plan": fusealign_plan(
        _fusealign_bundle(words=words))}


def _draw_fusealign_sheet(good, bad):
    """Real timeline sheet (placed bars solid, unplaced
    estimated windows hollow, presence dots vs threshold)
    over facts and the guarantee checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(presence_png_bytes(
        good["plan"]["words"], good["plan"]["duration_s"],
        threshold=good["plan"]["threshold"],
        source=good["plan"]["source"])))
    band_h = 300
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "placed %d  unplaced %d  share %.0f%%  run %d"
               % (rendered["placed_count"],
                  rendered["unplaced_count"],
                  100 * rendered["unplaced_share"],
                  rendered["longest_unplaced_run"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "captions: %d placed words only"
               % rendered["caption_word_count"],
               fill=(40, 40, 40))
        y += 24
        result = fusealign_check(bundle["plan"])
        for name in FUSEALIGN_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img



def _darija_aligners():
    return {"ar": {"model": "wav2vec2-ar",
                   "licence": "Apache-2.0"},
            "fr": {"model": "wav2vec2-fr",
                   "licence": "Apache-2.0"},
            "en": {"model": "wav2vec2-en",
                   "licence": "MIT"}}


def _darija_words(spec=None):
    """Ten timed caption words switching Arabic -> French ->
    Arabic -> English; Arabic words declare no language
    (script infers ar), Latin words declare fr/en."""
    if spec is None:
        spec = [("اللهم", None), ("اشرح", None), ("لي", None),
                ("صدري", None), ("merci", "fr"),
                ("beaucoup", "fr"), ("ويسر", None),
                ("لي", None), ("أمري", None), ("thanks", "en")]
    words = []
    for i, (text, lang) in enumerate(spec):
        word = {"word": text, "start_s": i * 0.4,
                "end_s": i * 0.4 + 0.32}
        if lang:
            word["lang"] = lang
        words.append(word)
    return words


def _darija_bundle(words=None, rendered=None, film=None,
                   source=None):
    words = _darija_words() if words is None else words
    source = ({"engine": "living-pen code-switch router "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = codeswitch_caption_route(
            words, _darija_aligners(), duration_s=4.2,
            source=source)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "words": words,
            "aligners": _darija_aligners(),
            "duration_s": 4.2, "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_darija():
    """7 Arabic + 2 French + 1 English words, 3 switches,
    each routed to its language's aligner, script preserved,
    captions verbatim. SHIPS."""
    return {"plan": darija_plan(_darija_bundle())}


def bad_darija():
    """Four errors: film undeclared, licence unknown,
    tampered routing, failed."""
    rendered = copy.deepcopy(codeswitch_caption_route(
        _darija_words(), _darija_aligners(), duration_s=4.2,
        source={"engine": "living-pen code-switch router "
                          "(own code)",
                "licence": "MIT"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _darija_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed router",
                "licence": "unknown"})
    return {"plan": darija_plan(bundle)}


def warn_darija():
    """One warning, still ships: 6 of 8 words Latin script
    in an Arabic caption."""
    spec = [("اللهم", None), ("اشرح", None),
            ("merci", "fr"), ("beaucoup", "fr"),
            ("pour", "fr"), ("thank", "en"),
            ("you", "en"), ("friend", "en")]
    return {"plan": darija_plan(
        _darija_bundle(words=_darija_words(spec)))}


def _draw_darija_sheet(good, bad):
    """Real routing sheet (bars coloured by language) over
    facts and the guarantee checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(darija_png_bytes(
        good["plan"]["words"], good["plan"]["aligners"],
        duration_s=good["plan"]["duration_s"],
        source=good["plan"]["source"])))
    band_h = 300
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "words %d  switches %d  latin %.0f%%"
               % (rendered["word_count"],
                  rendered["switch_count"],
                  100 * rendered["latin_share"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "languages: %s"
               % "/".join(rendered["languages"]),
               fill=(40, 40, 40))
        y += 24
        result = darija_check(bundle["plan"])
        for name in DARIJA_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img


def _snapwords_words():
    """Ten timed dua words, 0.4s apart, 0.32s long."""
    texts = ["اللهم", "اشرح", "لي", "صدري", "ويسر",
             "لي", "أمري", "واحلل", "عقدة", "لساني"]
    return [{"word": t, "start_s": i * 0.4,
             "end_s": i * 0.4 + 0.32}
            for i, t in enumerate(texts)]


def _snapwords_bundle(start_s=1.70, end_s=3.00,
                      rendered=None, film=None, source=None):
    words = _snapwords_words()
    source = ({"engine": "living-pen snap-to-words trim "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = trim_snap_to_words(
            words, start_s, end_s, duration_s=4.2,
            source=source)
    return {"film": film or {"name": "dua-v1"},
            "source": source, "words": words,
            "start_s": start_s, "end_s": end_s,
            "duration_s": 4.2, "pad_s": 0.04,
            "max_snap_s": 0.60, "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_snapwords():
    """Rough trim 1.70..3.00 cuts through ويسر and واحلل;
    snapped to whole words 1.56..3.16, 4 words kept,
    pad in the pauses. SHIPS."""
    return {"plan": snapwords_plan(_snapwords_bundle())}


def bad_snapwords():
    """Four errors: film undeclared, licence unknown,
    tampered trim, failed."""
    rendered = copy.deepcopy(trim_snap_to_words(
        _snapwords_words(), 1.70, 3.00, duration_s=4.2,
        source={"engine": "living-pen snap-to-words trim "
                          "(own code)",
                "licence": "MIT"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _snapwords_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed trimmer",
                "licence": "unknown"})
    return {"plan": snapwords_plan(bundle)}


def warn_snapwords():
    """One warning, still ships: trim keeps 3 of 10 words."""
    return {"plan": snapwords_plan(
        _snapwords_bundle(start_s=1.70, end_s=2.60))}


def _draw_snapwords_sheet(good, bad):
    """Real trim sheet (kept green, dropped grey, requested
    vs snapped boundary lines) over facts and the guarantee
    checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(snapwords_png_bytes(
        good["plan"]["words"], good["plan"]["start_s"],
        good["plan"]["end_s"],
        duration_s=good["plan"]["duration_s"],
        source=good["plan"]["source"])))
    band_h = 300
    sheet_img = Image.new(
        "RGB", (strip.size[0], strip.size[1] + band_h),
        (245, 243, 238))
    sheet_img.paste(strip, (0, 0))
    d = ImageDraw.Draw(sheet_img)
    panel_w = strip.size[0] // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = strip.size[1]
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "kept %d/%d  %.2f..%.2fs"
               % (rendered["kept_count"],
                  rendered["word_count"],
                  rendered["snapped_start_s"],
                  rendered["snapped_end_s"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "shift %+.2f/%+.2fs  pad %.2f/%.2fs"
               % (rendered["start_shift_s"],
                  rendered["end_shift_s"],
                  rendered["lead_margin_s"],
                  rendered["tail_margin_s"]),
               fill=(40, 40, 40))
        y += 24
        result = snapwords_check(bundle["plan"])
        for name in SNAPWORDS_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img


def _pgrid_rows():
    """Authored 14x16 lantern sprite, vertically symmetric,
    no orphan pixels."""
    return [".....KKKK.....",
            "....KGGGGK....",
            "...KKKKKKKK...",
            "..KKRRRRRRKK..",
            ".KRYYYYYYYYRK.",
            ".KRYWWWWWWYRK.",
            ".KRYWWYYWWYRK.",
            ".KRYWWYYWWYRK.",
            ".KRYWWWWWWYRK.",
            ".KRYYYYYYYYRK.",
            "..KKRRRRRRKK..",
            "...KKKKKKKK...",
            "....KGGGGK....",
            ".....KKKK.....",
            ".....KRRK.....",
            ".....KRRK....."]


def _pgrid_palette():
    return {".": "transparent", "K": "#2B2118",
            "G": "#E8A33D", "R": "#B03040",
            "Y": "#FFD75E", "W": "#FFF3D6"}


def _pgrid_bundle(rows=None, palette=None, max_orphans=0,
                  rendered=None, film=None, source=None):
    rows = _pgrid_rows() if rows is None else rows
    palette = _pgrid_palette() if palette is None else palette
    source = ({"engine": "living-pen .pgrid sprite lint "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = pgrid_compile(rows, palette,
                                 max_orphans=max_orphans,
                                 source=source)
    return {"film": film or {"name": "lantern-v1"},
            "source": source, "rows": rows,
            "palette": palette, "max_orphans": max_orphans,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_pgrid():
    """Lantern: locked palette, 136 ink cells, coverage
    60.7%, zero orphans, vertical symmetry 1.0. SHIPS."""
    return {"plan": pgrid_plan(_pgrid_bundle())}


def bad_pgrid():
    """Four errors: film undeclared, licence unknown,
    tampered sprite, failed."""
    rendered = copy.deepcopy(pgrid_compile(
        _pgrid_rows(), _pgrid_palette(),
        source={"engine": "living-pen .pgrid sprite lint "
                          "(own code)",
                "licence": "MIT"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _pgrid_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed spriter",
                "licence": "unknown"})
    return {"plan": pgrid_plan(bundle)}


def warn_pgrid():
    """One warning, still ships: one stray spark pixel
    inside the declared orphan threshold of 2."""
    rows = ["Y....KKKK....."] + _pgrid_rows()[1:]
    return {"plan": pgrid_plan(
        _pgrid_bundle(rows=rows, max_orphans=2))}


def _draw_pgrid_sheet(good, bad):
    """Real sprite render (integer scale, checkerboard
    transparency) over facts and the guarantee checklist,
    good vs bad."""
    import io
    strip = Image.open(io.BytesIO(pgrid_png_bytes(
        good["plan"]["rows"], good["plan"]["palette"],
        scale=18)))
    width = 900
    top_h = strip.size[1] + 64
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 48))
    d = ImageDraw.Draw(sheet_img)
    d.text((16, 14),
           "pgrid lantern 14x16: ink 136, coverage 60.7%, "
           "orphans 0, vertical symmetry 1.0",
           fill=(40, 40, 40))
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "ink %d/%d  coverage %.1f%%  orphans %d"
               % (rendered["ink_cells"], rendered["cells"],
                  100 * rendered["coverage"],
                  rendered["orphan_count"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "bbox %dx%d  colours %d  unused %d"
               % (rendered["bbox"]["width"],
                  rendered["bbox"]["height"],
                  len(rendered["colour_counts"]),
                  len(rendered["unused_palette"])),
               fill=(40, 40, 40))
        y += 24
        result = pgrid_check(bundle["plan"])
        for name in PGRID_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img


def _subalign_cues():
    """Approved dua cues, roughly timed by hand."""
    return [{"start_s": 0.0, "end_s": 2.0,
             "text": "اللهم اشرح لي صدري"},
            {"start_s": 2.2, "end_s": 4.2,
             "text": "ويسر لي أمري واحلل عقدة"},
            {"start_s": 4.4, "end_s": 6.0,
             "text": "من لساني يفقهوا قولي"}]


def _subalign_heard():
    """Heard words: real voice starts 0.35s late and
    runs a touch fast; first word vocalised, cue is not."""
    words = ("اللَّهُمَّ اشرح لي صدري ويسر لي أمري "
             "واحلل عقدة من لساني يفقهوا قولي").split()
    heard, t = [], 0.35
    for word in words:
        heard.append({"word": word,
                      "start_s": round(t, 3),
                      "end_s": round(t + 0.32, 3)})
        t += 0.42
    return heard


def _subalign_bundle(cues=None, heard=None, rendered=None,
                     film=None, source=None):
    cues = _subalign_cues() if cues is None else cues
    heard = _subalign_heard() if heard is None else heard
    source = ({"engine": "living-pen per-cue re-alignment "
                         "(own code)",
               "licence": "MIT"}
              if source is None else source)
    if rendered is None:
        rendered = subalign_compile(cues, heard,
                                    source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "cues": cues,
            "heard": heard, "max_shift_s": 2.5,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_subalign():
    """13/13 words matched by folded key, each cue moved
    independently (+0.35/-0.17/-0.27), text untouched.
    SHIPS."""
    return {"plan": subalign_plan(_subalign_bundle())}


def bad_subalign():
    """Four errors: film undeclared, licence unknown,
    tampered alignment, failed."""
    rendered = copy.deepcopy(subalign_compile(
        _subalign_cues(), _subalign_heard(),
        source={"engine": "living-pen per-cue "
                          "re-alignment (own code)",
                "licence": "MIT"}))
    rendered["sha256"] = "0" * 64
    rendered["status"] = "failed"
    bundle = _subalign_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed aligner",
                "licence": "unknown"})
    return {"plan": subalign_plan(bundle)}


def warn_subalign():
    """Warnings, still ships: عقدة was not heard
    (interpolated, marked estimated) and آمين was heard
    but is in no cue."""
    heard = [h for h in _subalign_heard()
             if h["word"] != "عقدة"]
    heard.append({"word": "آمين", "start_s": 6.2,
                  "end_s": 6.6})
    return {"plan": subalign_plan(
        _subalign_bundle(heard=heard))}


def _draw_subalign_sheet(good, bad):
    """Real timeline render (approved grey bars vs refined
    green bars, word ticks) over facts and the guarantee
    checklist, good vs bad."""
    import io
    strip = Image.open(io.BytesIO(subalign_png_bytes(
        good["plan"]["cues"], good["plan"]["heard"])))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "matched %d/%d  offset %+.2fs  drift %+.2fs"
               % (rendered["matched_words"],
                  rendered["word_count"],
                  rendered["global_offset_s"],
                  rendered["drift_s"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "shifts %s  estimated %d  extra %d"
               % ([c["shift_s"] for c in rendered["cues"]],
                  rendered["estimated_words"],
                  len(rendered["extra_heard"])),
               fill=(40, 40, 40))
        y += 24
        result = subalign_check(bundle["plan"])
        for name in SUBALIGN_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img



def _phonepost_frames():
    """105 frames at 50 fps: silence, a 0.8s dua burst
    (a-l-a-?-u), pause, a 0.6s burst (s-a), silence."""
    def sp(phone, p=0.8):
        return {"vad": 0.9, "phones": {phone: p, "x": 0.1}}
    return ([{"vad": 0.05, "phones": {}}] * 10
            + [sp("a")] * 10 + [sp("l")] * 10
            + [sp("a")] * 10 + [sp("h", 0.2)] * 5
            + [sp("u")] * 5
            + [{"vad": 0.1, "phones": {}}] * 15
            + [sp("s")] * 15 + [sp("a")] * 15
            + [{"vad": 0.05, "phones": {}}] * 10)


def _phonepost_bundle(frames=None, rendered=None, film=None,
                      source=None, lag_ms=100.0):
    frames = _phonepost_frames() if frames is None \
        else frames
    source = ({"engine": "wakephonehubert",
               "licence": "Apache-2.0",
               "per_percent": 37.46}
              if source is None else source)
    if rendered is None:
        rendered = phonepost_compile(frames, lag_ms=lag_ms,
                                     source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "frames": frames,
            "frame_ms": 20.0, "lag_ms": lag_ms,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_phonepost():
    """Two speech segments, phone runs a-l-a-?-u / s-a,
    100 ms lag corrected, PER declared. SHIPS."""
    return {"plan": phonepost_plan(_phonepost_bundle())}


def bad_phonepost():
    """Four errors: film undeclared, licence unknown,
    transcript claimed, tampered timing track."""
    rendered = copy.deepcopy(phonepost_compile(
        _phonepost_frames(), lag_ms=100,
        source={"engine": "wakephonehubert",
                "licence": "Apache-2.0",
                "per_percent": 37.46}))
    rendered["sha256"] = "0" * 64
    bundle = _phonepost_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed featurizer",
                "licence": "unknown",
                "per_percent": 37.46,
                "claims_transcript": True})
    return {"plan": phonepost_plan(bundle)}


def warn_phonepost():
    """Warnings, still ships: 200 ms lag and the card's
    78.74% FLEURS phone error declared honestly."""
    return {"plan": phonepost_plan(_phonepost_bundle(
        lag_ms=200.0,
        source={"engine": "wakephonehubert",
                "licence": "Apache-2.0",
                "per_percent": 78.74}))}


def _draw_phonepost_sheet(good, bad):
    """Real timeline render (VAD bars, segments, phone
    runs) over facts and the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(phonepost_png_bytes(
        good["plan"]["frames"], lag_ms=100,
        source=good["plan"]["source"])))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "segments %d  speech %.0f%%  uncertain %.0f%%"
               % (rendered["segment_count"],
                  100 * rendered["speech_share"],
                  100 * rendered["uncertain_share"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "phones %s  lag %.0fms"
               % ("-".join(r["phone"]
                           for r in rendered["phone_runs"]),
                  rendered["lag_ms"]),
               fill=(40, 40, 40))
        y += 24
        result = phonepost_check(bundle["plan"])
        for name in PHONEPOST_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img

_G2P_TEXT = "اللَّهُمَّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي"


def _g2p_bundle(rendered=None, film=None, source=None):
    source = ({"engine": "pen-g2p-spec",
               "licence": "Apache-2.0",
               "tier": "production",
               "per_percent": 4.2,
               "use": "production"}
              if source is None else source)
    if rendered is None:
        rendered = g2p_lattice_compile(
            _G2P_TEXT,
            tier=source.get("tier", "production")
            if source.get("tier") in (
                "stub", "skeleton", "beta", "production")
            else "production",
            per_percent=source.get("per_percent"),
            source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "text": _G2P_TEXT,
            "dialect": "msa", "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_g2p():
    """Vocalised dua, production tier, PER 4.2 declared:
    ranked lattice, 0 ambiguous words. SHIPS."""
    return {"plan": g2p_plan(_g2p_bundle())}


def bad_g2p():
    """Four errors: film undeclared, licence unknown,
    production use of a skeleton spec, tampered lattice."""
    rendered = copy.deepcopy(g2p_lattice_compile(
        _G2P_TEXT, tier="skeleton", per_percent=4.2,
        source={"engine": "pen-g2p-spec",
                "licence": "Apache-2.0",
                "tier": "skeleton",
                "per_percent": 4.2,
                "use": "production"}))
    rendered["sha256"] = "0" * 64
    bundle = _g2p_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed g2p",
                "licence": "unknown",
                "tier": "skeleton",
                "per_percent": 4.2,
                "use": "production"})
    return {"plan": g2p_plan(bundle)}


def warn_g2p():
    """Warnings, still ships: beta tier in production
    with an elevated declared PER of 18%."""
    return {"plan": g2p_plan(_g2p_bundle(
        source={"engine": "pen-g2p-spec",
                "licence": "Apache-2.0",
                "tier": "beta",
                "per_percent": 18.0,
                "use": "production"}))}


def _draw_g2p_sheet(good, bad):
    """Real lattice render (candidate probability bars)
    over facts and the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(g2p_png_bytes(
        good["plan"]["text"], tier="production",
        per_percent=4.2, source=good["plan"]["source"])))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "words %d  ambiguous %.0f%%  entropy %.2f"
               % (rendered["word_count"],
                  100 * rendered["ambiguous_share"],
                  rendered["mean_entropy"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "tier %s  production_allowed %s"
               % (rendered["tier"],
                  rendered["production_allowed"]),
               fill=(40, 40, 40))
        y += 24
        result = g2p_check(bundle["plan"])
        for name in G2P_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img

_CTC_WORDS = ["اللهم", "اشرح", "لي", "صدري",
              "ويسر", "لي", "أمري"]


def _ctc_frames(words=None, prob=0.9):
    frames = []
    for word in (words or _CTC_WORDS):
        for _k in range(3):
            frames.append({word: prob, "<blank>": 0.05})
        frames.append({"<blank>": 0.8, word: 0.1})
    return frames


def _ctc_bundle(rendered=None, film=None, source=None,
                frames=None, decoder_words=None):
    source = ({"engine": "pen-ctc-head",
               "licence": "Apache-2.0",
               "wer_percent": 14.7,
               "fallback_share": 0.0}
              if source is None else source)
    frames = _ctc_frames() if frames is None else frames
    if decoder_words is None:
        decoder_words = [{"word": w, "prob": 0.95}
                         for w in _CTC_WORDS]
    if rendered is None:
        rendered = ctc_decode_compile(
            frames, decoder_words=decoder_words,
            source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "frames": frames,
            "frame_seconds": 0.08, "blank": "<blank>",
            "token_kind": "word",
            "decoder_words": decoder_words,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_ctc():
    """7 dua words from 28 frames x 80ms, decoder agrees
    100%, WER 14.7 declared. SHIPS."""
    return {"plan": ctc_plan(_ctc_bundle())}


def bad_ctc():
    """Four errors: film undeclared, licence unknown,
    WER 38 over ceiling, tampered decode."""
    rendered = copy.deepcopy(ctc_decode_compile(
        _ctc_frames(),
        decoder_words=[{"word": w, "prob": 0.95}
                       for w in _CTC_WORDS],
        source={"engine": "pen-ctc-head",
                "licence": "Apache-2.0",
                "wer_percent": 38.0,
                "fallback_share": 0.0}))
    rendered["sha256"] = "0" * 64
    bundle = _ctc_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed ctc",
                "licence": "unknown",
                "wer_percent": 38.0,
                "fallback_share": 0.0})
    return {"plan": ctc_plan(bundle)}


def warn_ctc():
    """Warnings, still ships: elevated WER 24% and 10%
    proportional-time fallback declared."""
    return {"plan": ctc_plan(_ctc_bundle(
        source={"engine": "pen-ctc-head",
                "licence": "Apache-2.0",
                "wer_percent": 24.0,
                "fallback_share": 0.10}))}


def _draw_ctc_sheet(good, bad):
    """Real decode render (frame argmax strip) over facts
    and the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(ctc_png_bytes(
        good["plan"]["frames"],
        decoder_words=good["plan"]["decoder_words"])))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "words %d  blank %.0f%%  score %.2f"
               % (rendered["word_count"],
                  100 * rendered["blank_share"],
                  rendered["mean_ctc_score"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "decoder agreement %s  duration %.2fs"
               % (rendered["decoder_agreement"],
                  rendered["duration_s"]),
               fill=(40, 40, 40))
        y += 24
        result = ctc_check(bundle["plan"])
        for name in CTC_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img


def _jais_segments(labels=("EG", "MSA")):
    return [
        {"start_s": 0.0, "end_s": 2.8,
         "text": "اللَّهُمَّ اشْرَحْ لِي صَدْرِي",
         "lang": "ar", "dialect": labels[0],
         "no_speech_prob": 0.02,
         "words": [
             {"word": "اللَّهُمَّ", "start_s": 0.0,
              "end_s": 0.8, "prob": 0.96},
             {"word": "اشْرَحْ", "start_s": 0.9,
              "end_s": 1.6, "prob": 0.94},
             {"word": "لِي", "start_s": 1.7,
              "end_s": 2.0, "prob": 0.97},
             {"word": "صَدْرِي", "start_s": 2.1,
              "end_s": 2.8, "prob": 0.95}]},
        {"start_s": 3.0, "end_s": 5.8,
         "text": "وَيَسِّرْ لِي أَمْرِي وَاحْلُلْ عُقْدَةً "
                 "مِنْ لِسَانِي",
         "lang": "ar", "dialect": labels[1],
         "no_speech_prob": 0.03,
         "words": [
             {"word": "وَيَسِّرْ", "start_s": 3.0,
              "end_s": 3.6, "prob": 0.93},
             {"word": "لِي", "start_s": 3.7,
              "end_s": 3.9, "prob": 0.96},
             {"word": "أَمْرِي", "start_s": 4.0,
              "end_s": 4.5, "prob": 0.94},
             {"word": "وَاحْلُلْ", "start_s": 4.6,
              "end_s": 4.9, "prob": 0.92},
             {"word": "عُقْدَةً", "start_s": 4.95,
              "end_s": 5.3, "prob": 0.91},
             {"word": "مِنْ", "start_s": 5.35,
              "end_s": 5.5, "prob": 0.95},
             {"word": "لِسَانِي", "start_s": 5.52,
              "end_s": 5.8, "prob": 0.93}]},
        {"start_s": 6.0, "end_s": 6.6, "text": "",
         "lang": "ar", "dialect": None,
         "no_speech_prob": 0.93},
    ]


def _jais_bundle(rendered=None, film=None, source=None,
                 segments=None):
    source = ({"engine": "pen-jais-adapter",
               "licence": "Apache-2.0",
               "wer_percent": 12.4}
              if source is None else source)
    segments = _jais_segments() if segments is None \
        else segments
    if rendered is None:
        rendered = jais_asr_compile(
            segments, dialect_code="EG", diacritize=True,
            duration_s=7.0, source=source)
    return {"film": film or {"name": "dua-thursday-v1"},
            "source": source, "segments": segments,
            "dialect_code": "EG", "diacritize": True,
            "duration_s": 7.0,
            "rendered": rendered,
            "status": rendered.get("status"),
            "accepted": []}


def good_jais():
    """Vocalised dua, EG+MSA labels, one no-speech tail
    dropped and listed. SHIPS."""
    return {"plan": jais_plan(_jais_bundle())}


def bad_jais():
    """Four errors: film undeclared, licence unknown,
    WER 38 over ceiling, tampered transcript."""
    rendered = copy.deepcopy(jais_asr_compile(
        _jais_segments(), dialect_code="EG",
        diacritize=True, duration_s=7.0,
        source={"engine": "pen-jais-adapter",
                "licence": "Apache-2.0",
                "wer_percent": 38.0}))
    rendered["sha256"] = "0" * 64
    bundle = _jais_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed asr",
                "licence": "unknown",
                "wer_percent": 38.0})
    return {"plan": jais_plan(bundle)}


def warn_jais():
    """Warnings, still ships: elevated WER 24% and one of
    two labels SA against the requested EG."""
    return {"plan": jais_plan(_jais_bundle(
        segments=_jais_segments(labels=("EG", "SA")),
        source={"engine": "pen-jais-adapter",
                "licence": "Apache-2.0",
                "wer_percent": 24.0}))}


def _draw_jais_sheet(good, bad):
    """Real adapter render (segment timeline) over facts
    and the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(jais_png_bytes(
        good["plan"]["segments"], dialect_code="EG",
        diacritize=True, duration_s=7.0)))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "kept %d  dropped %d  words %d"
               % (rendered["kept_count"],
                  rendered["dropped_count"],
                  rendered["word_count"]),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "diacritic %.2f  mismatch %s"
               % (rendered["diacritic_coverage"],
                  rendered["dialect_mismatch_share"]),
               fill=(40, 40, 40))
        y += 24
        result = jais_check(bundle["plan"])
        for name in JAIS_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img


def _cohere_words():
    texts = ["يعني", "اللهم", "اشرح", "لي", "صدري",
             "ويسر", "لي", "أمري", "واحلل", "عقدة",
             "من", "لساني"]
    return [{"word": w, "start_s": round(i * 0.5, 2),
             "end_s": round(i * 0.5 + 0.4, 2),
             "prob": 0.95}
            for i, w in enumerate(texts)]


def _cohere_bundle(rendered=None, film=None, source=None,
                   words=None, **over):
    source = ({"engine": "pen-cohere-adapter",
               "licence": "Apache-2.0",
               "wer_percent": 18.0}
              if source is None else source)
    words = _cohere_words() if words is None else words
    kw = {"mode": "clean", "language": "ar",
          "detected_language": "ar",
          "detect_confidence": 0.97,
          "duration_s": 6.5, "runtime": "transformers",
          "clean_text": "اللهم اشرح لي صدري ويسر لي أمري "
                        "واحلل عقدة من لساني"}
    kw.update(over)
    if rendered is None:
        rendered = cohere_asr_compile(
            words, source=source, **kw)
    bundle = {"film": film or {"name": "dua-thursday-v1"},
              "source": source, "words": words,
              "rendered": rendered,
              "status": rendered.get("status"),
              "accepted": []}
    bundle.update(kw)
    return bundle


def good_cohere():
    """Clean mode drops only the filler يعني, explicit ar,
    10ms grid exact, VTT verbatim. SHIPS."""
    return {"plan": cohere_plan(_cohere_bundle())}


def bad_cohere():
    """Four errors: film undeclared, licence unknown,
    WER 38 over ceiling, tampered transcript."""
    rendered = copy.deepcopy(cohere_asr_compile(
        _cohere_words(), mode="clean", language="ar",
        detected_language="ar", detect_confidence=0.97,
        duration_s=6.5,
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل عقدة من لساني",
        source={"engine": "pen-cohere-adapter",
                "licence": "Apache-2.0",
                "wer_percent": 38.0}))
    rendered["sha256"] = "0" * 64
    bundle = _cohere_bundle(
        rendered=rendered, film={"name": ""},
        source={"engine": "borrowed asr",
                "licence": "unknown",
                "wer_percent": 38.0})
    return {"plan": cohere_plan(bundle)}


def warn_cohere():
    """Warnings, still ships: elevated WER 24% and clean
    text also deletes the content word عقدة."""
    return {"plan": cohere_plan(_cohere_bundle(
        source={"engine": "pen-cohere-adapter",
                "licence": "Apache-2.0",
                "wer_percent": 24.0},
        clean_text="اللهم اشرح لي صدري ويسر لي أمري "
                   "واحلل من لساني"))}


_DEADCODE_CLEAN = (
    "def _helper(x):\n"
    "    return x + 1\n"
    "\n"
    "def _other(x):\n"
    "    return _helper(x) * 2\n"
    "\n"
    "def public_api(x):\n"
    "    return _other(x)\n")

_DEADCODE_DIRTY = _DEADCODE_CLEAN + (
    "\n"
    "def _orphan(x):\n"
    "    return x - 1\n"
    "\n"
    "def public_api(x):\n"
    "    return _other(x) + 1\n")


def _deadcode_bundle(source=None, **over):
    source = _DEADCODE_CLEAN if source is None else source
    bundle = {"film": {"name": "audit-dua"},
              "module": "sample",
              "source_text": source,
              "external_texts": [],
              "allow": [],
              "status": "completed",
              "accepted": []}
    bundle.update(over)
    bundle["rendered"] = dead_code_audit(
        bundle["source_text"], module=bundle["module"],
        external_texts=bundle["external_texts"],
        allow=bundle["allow"])
    return bundle


def good_deadcode():
    """Clean module: every private helper is called."""
    return {"plan": deadcode_plan(_deadcode_bundle())}


def bad_deadcode():
    """One orphan private wrapper + one shadowed public
    definition: both block."""
    return {"plan": deadcode_plan(
        _deadcode_bundle(source=_DEADCODE_DIRTY))}


def warn_deadcode():
    """Allowed dead + stale allow entry: warns, ships."""
    return {"plan": deadcode_plan(_deadcode_bundle(
        source=_DEADCODE_CLEAN + (
            "\ndef _orphan(x):\n    return x - 1\n"),
        allow=["_orphan", "_ghost"]))}


def _draw_deadcode_sheet(real_source):
    """Real audit render of film_check.py itself over the
    guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(deadcode_png_bytes(
        real_source, module="film_check")))
    width, height = 960, 640
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 440
    for name, text in DEADCODE_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img



_TINYVOCA_TEXT = ("اَللّٰهُمَّ اشْرَحْ لِي صَدْرِي "
                  "وَيَسِّرْ لِي أَمْرِي. "
                  "وَاحْلُلْ عُقْدَةً مِنْ لِسَانِي.")


def _tinyvoca_bundle(text=None, **over):
    text = _TINYVOCA_TEXT if text is None else text
    bundle = {"film": {"name": "dua-draft"},
              "licence": "Apache-2.0", "wer": 3.40,
              "text": text, "voice": "a000",
              "dialect": "msa", "sample_rate": 24000,
              "diacritizer": "catt", "rate": 1.0,
              "status": "completed", "accepted": []}
    bundle.update(over)
    bundle["rendered"] = tinyvoca_compile(
        bundle["text"], voice=bundle["voice"],
        dialect=bundle["dialect"],
        sample_rate=bundle["sample_rate"],
        diacritizer=bundle["diacritizer"],
        rate=bundle["rate"])
    return bundle


def good_tinyvoca():
    """Vocalised MSA dua, declared Apache-2.0 + WER 3.40."""
    return {"plan": tinyvoca_plan(_tinyvoca_bundle())}


def bad_tinyvoca():
    """Bare text, no diacritizer, GPL licence, and a claim
    to replace the reference audio: all block."""
    return {"plan": tinyvoca_plan(_tinyvoca_bundle(
        text="اللهم اشرح لي صدري ويسر لي امري واحلل عقدة",
        diacritizer=None, licence="GPL-3.0",
        replaces_reference=True))}


def warn_tinyvoca():
    """Numbers expanded + WER undeclared: warns, ships."""
    return {"plan": tinyvoca_plan(_tinyvoca_bundle(
        text="قَرَأْتُ ٢٥ صَفْحَةً فِي 3 أَيَّامٍ.",
        wer=None))}


def _draw_tinyvoca_sheet(good):
    """Real request render over the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(tinyvoca_png_bytes(
        _TINYVOCA_TEXT, diacritizer="catt")))
    width, height = 960, 640
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 440
    for name, text in TINYVOCA_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _draw_cohere_sheet(good, bad):
    """Real backend render (word timeline) over facts
    and the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(cohere_png_bytes(
        good["plan"]["words"], mode="clean", language="ar",
        detected_language="ar", detect_confidence=0.97,
        duration_s=6.5,
        clean_text=good["plan"]["clean_text"])))
    width = 900
    top_h = strip.size[1] + 16
    band_h = 300
    sheet_img = Image.new(
        "RGB", (width, top_h + band_h), (245, 243, 238))
    sheet_img.paste(strip, ((width - strip.size[0]) // 2, 8))
    d = ImageDraw.Draw(sheet_img)
    panel_w = width // 2
    for i, (bundle, title) in enumerate(
            ((good, "GOOD - SHIPS"),
             (bad, "BAD - BLOCKED"))):
        x0 = i * panel_w
        y0 = top_h
        d.rectangle([x0, y0, x0 + panel_w, y0 + 40],
                    fill=(46, 160, 67) if i == 0
                    else (180, 60, 50))
        d.text((x0 + 18, y0 + 12), title,
               fill=(255, 255, 255))
        rendered = bundle["plan"]["rendered"]
        tx, y = x0 + 40, y0 + 56
        d.text((tx, y),
               "words %d  deleted %d  inserted %d"
               % (rendered["word_count"],
                  len(rendered["deleted_words"]),
                  len(rendered["inserted_words"])),
               fill=(40, 40, 40))
        y += 24
        d.text((tx, y),
               "off-grid %.0f%%  grid %.0fms"
               % (100 * rendered["off_grid_share"],
                  rendered["grid_ms"]),
               fill=(40, 40, 40))
        y += 24
        result = cohere_check(bundle["plan"])
        for name in COHERE_GUARANTEES:
            name = name[0]
            bad_codes = [f for f in result["findings"]
                         if f["guarantee"] == name]
            mark = "OK " if not bad_codes else "XX "
            d.text((tx, y), mark + name,
                   fill=(46, 160, 67) if not bad_codes
                   else (180, 60, 50))
            y += 20
    return sheet_img



def _metro_frames(ambiguous=False):
    blank = "<blank>"

    def fr(**kw):
        row = {blank: -3.0}
        row.update(kw)
        return row

    second = ({"اشرح": -0.75, "اسرح": -0.55}
              if ambiguous else {"اشرح": -0.25})
    return [
        fr(**{"اللهم": -0.2}), fr(**{"اللهم": -0.3}), fr(),
        fr(**second), fr(**second), fr(),
        fr(**{"لي": -0.25}), fr(**{"لي": -0.35}), fr(),
        fr(**{"صدري": -0.3}), fr(**{"صدري": -0.4}), fr(),
        fr(**{"ok": -0.4}), fr(**{"ok": -0.5}), fr(),
    ]


def _metro_head():
    return {"name": "dua-eg-5gram", "domain": "dua",
            "sha256": "a" * 64, "order": 5,
            "ngrams": {"<s>|اللهم": -0.3,
                       "اللهم|اشرح": -0.2,
                       "اللهم|اسرح": -6.0,
                       "اشرح|لي": -0.4,
                       "لي|صدري": -0.4,
                       "صدري|ok": -1.5},
            "unknown": -8.0}


def _metro_previous():
    return {"name": "general-eg-5gram",
            "domain": "general",
            "sha256": "b" * 64, "order": 5}


def _metro_bundle(frames=None, **over):
    frames = _metro_frames() if frames is None else frames
    bundle = {"film": {"name": "dua-asr"},
              "licence": "MIT", "wer": 12.0,
              "frames": frames, "mode": "beam",
              "beam_width": 8,
              "language_head": _metro_head(),
              "previous_head": _metro_previous(),
              "alpha": 0.5, "beta": 0.0,
              "frame_seconds": 0.04,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = metro_decode_compile(
            bundle["frames"], mode=bundle["mode"],
            beam_width=bundle["beam_width"],
            language_head=bundle["language_head"],
            previous_head=bundle["previous_head"],
            alpha=bundle["alpha"], beta=bundle["beta"],
            frame_seconds=bundle["frame_seconds"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_metro():
    """Clean Egyptian dua frames, dua head swapped in."""
    return {"plan": metro_plan(_metro_bundle())}


def bad_metro():
    """Beam without a head, GPL licence, WER 40: blocks."""
    return {"plan": metro_plan(_metro_bundle(
        language_head=None, previous_head=None,
        licence="GPL-3.0", wer=40.0))}


def warn_metro():
    """Ambiguous acoustics: head fixes اسرح, WER missing."""
    return {"plan": metro_plan(_metro_bundle(
        frames=_metro_frames(ambiguous=True), wer=None))}


def _draw_metro_sheet(good):
    """Real decode render over the guarantee checklist."""
    import io
    strip = Image.open(io.BytesIO(metro_png_bytes(
        _metro_frames(), language_head=_metro_head(),
        previous_head=_metro_previous())))
    width, height = 960, 640
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 440
    for name, text in METRO_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _egwhisper_words(warn=False):
    words = [
        {"word": "اللهم", "start": 0.0, "end": 0.4},
        {"word": "اشرح", "start": 0.44, "end": 0.84},
        {"word": "لي", "start": 0.88, "end": 1.08},
        {"word": "صدري", "start": 1.12, "end": 1.52},
        {"word": "ويسر", "start": 1.56, "end": 1.96},
        {"word": "أمري", "start": 2.0, "end": 2.4},
        {"word": "واحلل", "start": None, "end": None},
        {"word": "وارزقني", "start": 3.6, "end": 4.0},
        {"word": "من", "start": 4.04, "end": 4.24},
        {"word": "حيث", "start": 4.28, "end": 4.56},
        {"word": "لا", "start": 4.6, "end": 4.8},
        {"word": "أحتسب", "start": 4.84, "end": 5.24},
    ]
    if warn:
        words[0] = dict(words[0], word="ٱللَّهُمَّ")
        words[11] = dict(words[11], word="3مرات")
    return words


def _egwhisper_bundle(words=None, **over):
    words = _egwhisper_words() if words is None else words
    bundle = {"film": {"name": "dua-eg-whisper"},
              "licence": "Apache-2.0", "wer": 14.0,
              "words": words, "predict_timestamps": True,
              "timestamp_mix_pct": 23.4,
              "group_gap_s": 0.80, "max_cue_s": 7.0,
              "max_cue_chars": 42, "speakers": 1,
              "register": "formal", "purpose": "navigation",
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = egwhisper_compile(
            bundle["words"],
            predict_timestamps=bundle["predict_timestamps"],
            timestamp_mix_pct=bundle["timestamp_mix_pct"],
            group_gap_s=bundle["group_gap_s"],
            max_cue_s=bundle["max_cue_s"],
            max_cue_chars=bundle["max_cue_chars"],
            speakers=bundle["speakers"],
            register=bundle["register"],
            purpose=bundle["purpose"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_egwhisper():
    """Egyptian dua, one dropped word kept, two cues."""
    return {"plan": egwhisper_plan(_egwhisper_bundle())}


def bad_egwhisper():
    """Routing flag off, GPL licence, WER 40: blocks."""
    return {"plan": egwhisper_plan(_egwhisper_bundle(
        predict_timestamps=False, licence="GPL-3.0",
        wer=40.0))}


def warn_egwhisper():
    """WER missing, tashkeel + digit token: warns."""
    return {"plan": egwhisper_plan(_egwhisper_bundle(
        words=_egwhisper_words(warn=True), wer=None))}


def _draw_egwhisper_sheet(good):
    """Real transcript render over the guarantee list."""
    import io
    strip = Image.open(io.BytesIO(egwhisper_png_bytes(
        _egwhisper_words())))
    width, height = 960, 640
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 440
    for name, text in EGWHISPER_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _inklayer_existing():
    # Human lantern outline on a 960x1080 level.
    return [
        {"id": "human-top", "author": "human",
         "points": [[380, 220, 0.8], [580, 220, 0.85],
                    [620, 300, 0.8]], "width": 4},
        {"id": "human-body", "author": "human",
         "points": [[340, 300, 0.8], [340, 760, 0.75],
                    [620, 760, 0.8], [620, 300, 0.8]],
         "width": 4},
        {"id": "human-base", "author": "human",
         "points": [[380, 760, 0.7], [580, 760, 0.7],
                    [560, 840, 0.7], [400, 840, 0.7]],
         "width": 4},
    ]


def _inklayer_agent(warn=False):
    strokes = [
        {"id": "agent-flame", "author": "agent",
         "points": [[480, 640, 0.6], [440, 520, 0.75],
                    [480, 420, 0.9], [520, 520, 0.75],
                    [480, 640, 0.6]], "width": 3},
        {"id": "agent-ray-l", "author": "agent",
         "points": [[300, 480, 0.5], [200, 440, 0.4]],
         "width": 3},
        {"id": "agent-ray-r", "author": "agent",
         "points": [[660, 480, 0.5], [760, 440, 0.4]],
         "width": 3},
    ]
    if warn:
        strokes[1] = {"id": "agent-ray-l",
                      "author": "agent",
                      "points": [[300, 480], [200, 440]],
                      "width": 3}
    return strokes


def _inklayer_bundle(existing=None, agent=None, **over):
    bundle = {"film": {"name": "lantern-ink"},
              "licence": "MIT",
              "existing": _inklayer_existing()
              if existing is None else existing,
              "agent_strokes": _inklayer_agent()
              if agent is None else agent,
              "canvas": [960, 1080], "snapshot": True,
              "live_bridge": True,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = inklayer_compile(
            bundle["existing"], bundle["agent_strokes"],
            canvas=bundle["canvas"],
            snapshot=bundle["snapshot"],
            live_bridge=bundle["live_bridge"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_inklayer():
    """Agent adds flame + rays; human lantern untouched."""
    return {"plan": inklayer_plan(_inklayer_bundle())}


def bad_inklayer():
    """Agent reuses a human id, GPL, no snapshot: blocks."""
    agent = _inklayer_agent()
    agent[0] = dict(agent[0], id="human-body")
    return {"plan": inklayer_plan(_inklayer_bundle(
        agent=agent, licence="GPL-3.0", snapshot=False))}


def warn_inklayer():
    """No live bridge + pressureless points: warns."""
    return {"plan": inklayer_plan(_inklayer_bundle(
        agent=_inklayer_agent(warn=True),
        live_bridge=False))}


def _draw_inklayer_sheet(good):
    """Real merged-layer render over the guarantee list."""
    import io
    strip = Image.open(io.BytesIO(inklayer_png_bytes(
        _inklayer_existing(), _inklayer_agent(),
        canvas=[960, 1080])))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in INKLAYER_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img



def _cosprite_project():
    # Human lantern outline 8x8, one frame; agent layer empty.
    human = ["..GGGG..", ".G....G.", ".G....G.", ".G....G.",
             ".G....G.", ".G....G.", "..GGGG..", "........"]
    return {"width": 8, "height": 8,
            "palette": {"G": "#C9A227", "F": "#E4572E",
                        "Y": "#F2C14E"},
            "layers": [{"name": "outline", "author": "human"},
                       {"name": "flame", "author": "agent"}],
            "frames": [{"duration_ms": 120,
                        "cels": {"outline": human}}],
            "tags": [{"name": "idle", "from": 0, "to": 0}]}


def _cosprite_ops():
    return [
        {"op": "set_pixels", "name": "agent draws flame",
         "layer": "flame", "frame": 0,
         "pixels": [[3, 4, "F"], [4, 4, "F"], [3, 3, "Y"],
                    [4, 3, "F"], [3, 5, "F"], [4, 5, "F"]]},
        {"op": "add_frame", "name": "agent adds flicker frame",
         "after": 0, "duration_ms": 90},
        {"op": "set_pixels", "name": "agent shifts flame",
         "layer": "flame", "frame": 1,
         "pixels": [[3, 3, "."], [4, 2, "Y"]]},
        {"op": "set_tag", "name": "agent tags flicker",
         "tag": "idle", "from": 0, "to": 1},
        {"op": "set_duration", "name": "agent holds frame 0",
         "frame": 0, "duration_ms": 160},
    ]


def _cosprite_bundle(project=None, ops=None, **over):
    bundle = {"film": {"name": "lantern-sprite"},
              "licence": "MIT",
              "project": _cosprite_project()
              if project is None else project,
              "agent_ops": _cosprite_ops()
              if ops is None else ops,
              "live_review": True,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = cosprite_compile(
            bundle["project"], bundle["agent_ops"],
            live_review=bundle["live_review"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_cosprite():
    """Agent flame + flicker frame; human outline untouched."""
    return {"plan": cosprite_plan(_cosprite_bundle())}


def bad_cosprite():
    """Agent writes the human layer, GPL: blocks."""
    ops = [{"op": "set_pixels", "name": "overwrite human",
            "layer": "outline", "frame": 0,
            "pixels": [[2, 0, "F"]]}]
    return {"plan": cosprite_plan(_cosprite_bundle(
        ops=ops, licence="GPL-3.0"))}


def warn_cosprite():
    """No live review: warns, still ships."""
    return {"plan": cosprite_plan(_cosprite_bundle(
        live_review=False))}


def _draw_cosprite_sheet(good):
    """Real spritesheet strip over the guarantee list."""
    import io
    strip = Image.open(io.BytesIO(cosprite_png_bytes(
        _cosprite_project(), _cosprite_ops())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in COSPRITE_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _paintback_canvas():
    return {"width": 24, "height": 18,
            "background": "#101018",
            "layers": [
                {"name": "human-sketch",
                 "author": "human", "locked": True},
                {"name": "paint", "author": "agent"}]}


def _paintback_steps(seen=True):
    steps = [
        {"tool": "fill", "name": "sky", "layer": "paint",
         "rect": [0, 0, 24, 10], "colour": "#2A4A7F"},
        {"tool": "brush", "name": "sun arc",
         "layer": "paint", "colour": "#F2C14E",
         "radius": 1.6,
         "points": [[4, 8, 0.5], [8, 4, 0.9],
                    [12, 3, 1.0], [16, 4, 0.9],
                    [20, 8, 0.5]]},
        {"tool": "add_layer", "name": "glow"},
        {"tool": "brush", "name": "glow stroke",
         "layer": "glow", "colour": "#E4572E",
         "radius": 2.2,
         "points": [[12, 5, 0.4], [12, 7, 0.6]]},
        {"tool": "filter", "name": "soften glow",
         "layer": "glow", "kind": "blur"},
        {"tool": "brush", "name": "bad stroke",
         "layer": "paint", "colour": "#000000",
         "radius": 3.0,
         "points": [[2, 16, 1.0], [22, 16, 1.0]]},
        {"tool": "undo", "name": "undo bad stroke"},
    ]
    if seen:
        # First pass returns every picture; the agent
        # then acknowledges each returned sha in turn.
        first = paintback_compile(
            _paintback_canvas(), steps,
            live_view="http://localhost:8765")
        steps[0]["seen_sha"] = \
            first["initial_picture_sha256"]
        for i in range(1, len(steps)):
            steps[i]["seen_sha"] = first["journal"][i - 1][
                "picture_sha256"]
    return steps


def _paintback_bundle(steps=None, **over):
    bundle = {"film": {"name": "dawn-paint"},
              "licence": "MIT",
              "canvas": _paintback_canvas(),
              "steps": _paintback_steps()
              if steps is None else steps,
              "live_view": "http://localhost:8765",
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = paintback_compile(
            bundle["canvas"], bundle["steps"],
            live_view=bundle["live_view"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_paintback():
    """Seen-every-picture dawn painting SHIPS."""
    return {"plan": paintback_plan(_paintback_bundle())}


def bad_paintback():
    """Blind batch + GPL: blocks."""
    return {"plan": paintback_plan(_paintback_bundle(
        steps=_paintback_steps(seen=False),
        licence="GPL-3.0"))}


def warn_paintback():
    """No live view: warns, still ships."""
    return {"plan": paintback_plan(_paintback_bundle(
        live_view=None))}


def _draw_paintback_sheet(good):
    """Returned-picture contact sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(paintback_png_bytes(
        _paintback_canvas(), _paintback_steps(),
        live_view="http://localhost:8765")))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in PAINTBACK_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _brushstudio_canvas():
    return {"width": 32, "height": 24,
            "background": "#101018"}


def _brushstudio_brushes():
    return [
        {"name": "ink", "size": 2.0, "opacity": 0.9,
         "hardness": 0.8, "spacing": 0.25},
        {"name": "chalk", "size": 3.0, "opacity": 0.7,
         "hardness": 0.3, "spacing": 0.4,
         "texture": "chalk", "pressure_curve": "soft"},
        {"name": "spray", "size": 4.0, "opacity": 0.5,
         "hardness": 0.1, "spacing": 0.5,
         "texture": "spray", "pressure_curve": "firm"}]


def _brushstudio_strokes():
    return [
        {"name": "sun arc", "brush": "ink",
         "colour": "#F2C14E", "symmetry": "vertical",
         "points": [[4, 18, 0.5], [8, 6, 1.0],
                    [12, 4, 0.8]]},
        {"name": "ground", "brush": "chalk",
         "colour": "#E4572E",
         "points": [[2, 21, 0.6], [16, 22, 0.9],
                    [30, 21, 0.6]]},
        {"name": "dawn haze", "brush": "spray",
         "colour": "#7FB2E5", "symmetry": "horizontal",
         "points": [[6, 3, 0.7], [16, 2, 0.9],
                    [26, 3, 0.7]]}]


def _brushstudio_preview():
    return {"url": "http://localhost:8766",
            "feedback": [
                {"kind": "click", "x": 0.25, "y": 0.25,
                 "note": "sun here"},
                {"kind": "box",
                 "rect": [0.0, 0.75, 1.0, 0.25],
                 "note": "ground band"}]}


def _brushstudio_tween():
    return {"brush": "ink",
            "from_points": [[4, 18, 0.5], [12, 4, 0.8]],
            "to_points": [[20, 18, 0.5], [12, 10, 1.0]],
            "colour_from": "#F2C14E",
            "colour_to": "#E4572E",
            "frames": 8, "easing": "ease-in-out"}


def _brushstudio_bundle(**over):
    bundle = {"film": {"name": "dawn-studio"},
              "licence": "MIT",
              "canvas": _brushstudio_canvas(),
              "brushes": _brushstudio_brushes(),
              "strokes": _brushstudio_strokes(),
              "preview": _brushstudio_preview(),
              "tween": _brushstudio_tween(),
              "exports": ["png", "svg", "apng"],
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = brushstudio_compile(
            bundle["canvas"], bundle["brushes"],
            bundle["strokes"], preview=bundle["preview"],
            tween=bundle["tween"],
            exports=bundle["exports"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_brushstudio():
    """Brush library + symmetry + feedback + tween SHIPS."""
    return {"plan": brushstudio_plan(_brushstudio_bundle())}


def bad_brushstudio():
    """Feedback outside preview + GPL: blocks."""
    preview = _brushstudio_preview()
    preview["feedback"] = [
        {"kind": "box", "rect": [0.9, 0.9, 0.5, 0.5]}]
    return {"plan": brushstudio_plan(_brushstudio_bundle(
        preview=preview, licence="GPL-3.0"))}


def warn_brushstudio():
    """No live preview: warns, still ships."""
    return {"plan": brushstudio_plan(_brushstudio_bundle(
        preview=None))}


def _draw_brushstudio_sheet(good):
    """Final painting + feedback + tween + guarantees."""
    import io
    strip = Image.open(io.BytesIO(brushstudio_png_bytes(
        _brushstudio_canvas(), _brushstudio_brushes(),
        _brushstudio_strokes(),
        preview=_brushstudio_preview(),
        tween=_brushstudio_tween(),
        exports=["png", "svg", "apng"])))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in BRUSHSTUDIO_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _poseguide_canvas():
    return {"width": 720, "height": 1280}


def _poseguide_joints():
    return {"head_top": [0.5, 0.05], "chin": [0.5, 0.175],
            "neck": [0.5, 0.20], "chest": [0.5, 0.32],
            "pelvis": [0.5, 0.52],
            "shoulder_l": [0.38, 0.22],
            "shoulder_r": [0.62, 0.22],
            "elbow_l": [0.34, 0.345],
            "elbow_r": [0.66, 0.345],
            "wrist_l": [0.32, 0.47],
            "wrist_r": [0.68, 0.47],
            "hip_l": [0.44, 0.54], "hip_r": [0.56, 0.54],
            "knee_l": [0.43, 0.74], "knee_r": [0.57, 0.74],
            "ankle_l": [0.43, 0.95],
            "ankle_r": [0.57, 0.95]}


def _poseguide_bundle(**over):
    bundle = {"film": {"name": "dawn-pose"},
              "licence": "MIT",
              "canvas": _poseguide_canvas(),
              "joints": _poseguide_joints(),
              "style": "realistic", "bones": None,
              "ground_y": 0.95, "horizon_y": 0.45,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = poseguide_compile(
            bundle["canvas"], bundle["joints"],
            style=bundle["style"], bones=bundle["bones"],
            ground_y=bundle["ground_y"],
            horizon_y=bundle["horizon_y"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_poseguide():
    """7.2-head realistic pose, symmetric, balanced."""
    return {"plan": poseguide_plan(_poseguide_bundle())}


def bad_poseguide():
    """Chibi claim on a 7.2-head pose + GPL: blocks."""
    return {"plan": poseguide_plan(_poseguide_bundle(
        style="chibi", licence="GPL-3.0"))}


def warn_poseguide():
    """No ground line: warns, still ships."""
    return {"plan": poseguide_plan(_poseguide_bundle(
        ground_y=None))}


def _draw_poseguide_sheet(good):
    """Guide overlay + measurements + guarantees."""
    import io
    strip = Image.open(io.BytesIO(poseguide_png_bytes(
        _poseguide_canvas(), _poseguide_joints(),
        ground_y=0.95, horizon_y=0.45)))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in POSEGUIDE_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _scatter_canvas():
    return {"width": 720, "height": 1280}


def _scatter_kwargs_demo():
    return {"region": {"x": 0.03, "y": 0.04,
                       "w": 0.94, "h": 0.92},
            "count": 220, "seed": 20261210,
            "min_distance": 28.0,
            "size_range": (3.0, 9.0),
            "rotation_range": (-35.0, 35.0),
            "opacity_range": (0.35, 0.95),
            "shape": "leaf",
            "colours": ["#f2c14e", "#f6ead2",
                        "#e58aa5", "#9fc98f"],
            "falloff": "linear-y", "perspective": True,
            "exclusions": [{"x": 0.36, "y": 0.38,
                            "w": 0.28, "h": 0.42}],
            "margin": 12.0}


def _scatter_bundle(**over):
    bundle = {"film": {"name": "dawn-scatter"},
              "licence": "MIT",
              "canvas": _scatter_canvas(),
              "status": "completed", "accepted": []}
    bundle.update(_scatter_kwargs_demo())
    bundle.update(over)
    try:
        bundle["rendered"] = scatter_compile(
            bundle["canvas"],
            **{k: bundle[k]
               for k in _scatter_kwargs_demo()})
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_scatter():
    """220 dawn leaves, seeded, characters excluded."""
    return {"plan": scatter_plan(_scatter_bundle())}


def bad_scatter():
    """Impossible density + GPL: blocks."""
    return {"plan": scatter_plan(_scatter_bundle(
        min_distance=220.0, licence="GPL-3.0"))}


def warn_scatter():
    """No exclusions: warns, still ships."""
    return {"plan": scatter_plan(_scatter_bundle(
        exclusions=[]))}


def _draw_scatter_sheet(good):
    """Scatter sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(scatter_png_bytes(
        _scatter_canvas(), **_scatter_kwargs_demo())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in SCATTER_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _feedback_canvas():
    return {"width": 720, "height": 1280}


def _feedback_items_demo():
    return [
        {"id": "f1", "kind": "click", "x": 0.50, "y": 0.62,
         "text": "sun disc too low behind hill",
         "severity": "must", "author": "human",
         "picture_sha": "pic-v1", "seq": 1},
        {"id": "f2", "kind": "box",
         "rect": {"x": 0.10, "y": 0.08, "w": 0.30,
                  "h": 0.12},
         "text": "title letters crowded here",
         "severity": "should", "author": "human",
         "picture_sha": "pic-v1", "seq": 2},
        {"id": "f3", "kind": "click", "x": 0.78, "y": 0.30,
         "text": "add one more bird",
         "severity": "nice", "author": "human",
         "picture_sha": "pic-v2", "seq": 3},
        {"id": "f4", "kind": "note", "x": 0.50, "y": 0.90,
         "text": "caption sits too close to edge",
         "severity": "must", "author": "human",
         "picture_sha": "pic-v2", "seq": 4}]


def _feedback_resolutions_demo():
    return [
        {"id": "f1", "action": "fixed",
         "note": "raised sun 60px", "by": "agent",
         "after_picture_sha": "pic-v2"},
        {"id": "f2", "action": "fixed",
         "note": "letter spacing widened", "by": "agent",
         "after_picture_sha": "pic-v2"},
        {"id": "f3", "action": "wontfix",
         "note": "one bird keeps the dawn quiet",
         "by": "agent"},
        {"id": "f4", "action": "fixed",
         "note": "caption lifted into safe area",
         "by": "agent", "after_picture_sha": "pic-v3"}]


def _feedback_bundle(**over):
    bundle = {"film": {"name": "dawn-feedback"},
              "licence": "MIT",
              "canvas": _feedback_canvas(),
              "items": _feedback_items_demo(),
              "resolutions": _feedback_resolutions_demo(),
              "current_picture_sha": "pic-v3",
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = feedback_compile(
            bundle["canvas"], bundle["items"],
            bundle["resolutions"],
            bundle["current_picture_sha"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_feedback():
    """4 human notes, all resolved with evidence."""
    return {"plan": feedback_plan(_feedback_bundle())}


def bad_feedback():
    """Open must + fixed-without-change + GPL: blocks."""
    resolutions = [
        {"id": "f1", "action": "fixed",
         "note": "done", "by": "agent",
         "after_picture_sha": "pic-v1"}]
    return {"plan": feedback_plan(_feedback_bundle(
        resolutions=resolutions, licence="GPL-3.0"))}


def warn_feedback():
    """One open nice note on the current picture: warns."""
    return {"plan": feedback_plan(_feedback_bundle(
        resolutions=_feedback_resolutions_demo()[:2]
        + [_feedback_resolutions_demo()[3]],
        current_picture_sha="pic-v2"))}


def _draw_feedback_sheet(good):
    """Feedback sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(feedback_png_bytes(
        _feedback_canvas(), _feedback_items_demo(),
        _feedback_resolutions_demo(), "pic-v3")))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in FEEDBACK_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img



def _particles_emitter_demo():
    return {"x": 0.5, "y": 0.82, "rate": 90, "burst": 20,
            "speed": [160, 320], "angle_deg": -90,
            "spread_deg": 35, "life": [1.2, 2.0],
            "size": [3, 7], "gravity": 420,
            "wind": [12, 0], "drag": 0.4,
            "colour_start": "#ffd27f",
            "colour_end": "#e5484d", "opacity": [1, 0],
            "bounds": "bounce", "restitution": 0.45}


def _particles_bundle(**over):
    bundle = {"film": {"name": "dawn-sparks"},
              "licence": "MIT",
              "canvas": {"width": 720, "height": 1280},
              "emitter": _particles_emitter_demo(),
              "duration": 2.0, "fps": 24, "seed": 7,
              "max_alive": 500,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = particles_compile(
            bundle["canvas"], bundle["emitter"],
            bundle["duration"], bundle["fps"],
            bundle["seed"], bundle["max_alive"])
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_particles():
    """Dawn sparks: seeded, bouncing, ships clean."""
    return {"plan": particles_plan(_particles_bundle())}


def bad_particles():
    """GPL + peak over budget: blocks."""
    return {"plan": particles_plan(_particles_bundle(
        licence="GPL-3.0", max_alive=10))}


def warn_particles():
    """No declared seed: warns, still ships."""
    return {"plan": particles_plan(_particles_bundle(
        seed=None))}


def _draw_particles_sheet(good):
    """Particle sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(particles_png_bytes(
        {"width": 720, "height": 1280},
        _particles_emitter_demo(), 2.0, 24, 7, 500)))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in PARTICLES_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _snaplook_looks_demo():
    return [
        {"id": "sun", "after_step": 1,
         "crop": [0, 0, 24, 12], "zoom": 3,
         "purpose": "sun arc shape"},
        {"id": "glow", "after_step": 3,
         "crop": [7, 1, 11, 11], "zoom": 4,
         "purpose": "glow centre"},
        {"id": "final", "after_step": 6,
         "crop": [0, 0, 24, 18], "zoom": 2,
         "purpose": "whole dawn, bad stroke gone"}]


def _snaplook_bundle(**over):
    bundle = {"film": {"name": "dawn-paint"},
              "licence": "contract-only",
              "canvas": _paintback_canvas(),
              "steps": _paintback_steps(),
              "looks": _snaplook_looks_demo(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = snaplook_compile(
            bundle["canvas"], bundle["steps"],
            bundle["looks"],
            bundle.get("min_zoom", 2.0))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_snaplook():
    """Looked at sun, glow and final: ships clean."""
    return {"plan": snaplook_plan(_snaplook_bundle())}


def bad_snaplook():
    """GPL + one blank corner look, final unseen: blocks."""
    return {"plan": snaplook_plan(_snaplook_bundle(
        licence="GPL-3.0",
        looks=[{"id": "corner", "after_step": 0,
                "crop": [0, 12, 4, 4], "zoom": 3,
                "purpose": "corner"}]))}


def warn_snaplook():
    """One low-zoom look: warns, still ships."""
    looks = _snaplook_looks_demo()
    looks[0]["zoom"] = 1
    return {"plan": snaplook_plan(
        _snaplook_bundle(looks=looks))}


def _draw_snaplook_sheet(good):
    """Snapshot-look sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(snaplook_png_bytes(
        _paintback_canvas(), _paintback_steps(),
        _snaplook_looks_demo())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in SNAPLOOK_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img



def _readback_versions_demo():
    def node(nid, label, x, y):
        return {"id": nid, "label": label, "x": x, "y": y,
                "w": 140, "h": 52}
    agent = {
        "id": "v1", "author": "agent",
        "nodes": [node("brief", "Brief", 40, 40),
                  node("shots", "Shots", 260, 40),
                  node("render", "Render", 480, 40),
                  node("qa", "QA", 480, 180)],
        "edges": [
            {"id": "e1", "source": "brief",
             "target": "shots", "label": "plan"},
            {"id": "e2", "source": "shots",
             "target": "render"},
            {"id": "e3", "source": "render",
             "target": "qa"}]}
    human = {
        "id": "v2", "author": "human",
        "nodes": [node("brief", "Brief", 40, 40),
                  node("shots", "Shot list", 280, 70),
                  node("render", "Render", 480, 40),
                  node("qa", "QA", 480, 180),
                  node("publish", "Publish", 700, 180)],
        "edges": agent["edges"] + [
            {"id": "e4", "source": "qa",
             "target": "publish"}]}
    return [agent, human]


def _readback_bundle(**over):
    bundle = {"film": {"name": "dawn-diagram"},
              "licence": "contract-only",
              "versions": _readback_versions_demo(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = readback_compile(
            bundle["versions"],
            bundle.get("read_back_version"),
            bundle.get("outline_s", 3.0))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_readback():
    """Human moved/relabelled/added: read back, ships."""
    return {"plan": readback_plan(_readback_bundle())}


def bad_readback():
    """GPL + read back the stale agent version: blocks."""
    return {"plan": readback_plan(_readback_bundle(
        licence="GPL-3.0", read_back_version="v1"))}


def warn_readback():
    """Human added an orphan node: warns, still ships."""
    versions = _readback_versions_demo()
    versions[1]["nodes"].append(
        {"id": "idea", "label": "Idea", "x": 40,
         "y": 300, "w": 140, "h": 52})
    return {"plan": readback_plan(
        _readback_bundle(versions=versions))}


def _draw_readback_sheet(good):
    """Diagram read-back sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(readback_png_bytes(
        _readback_versions_demo())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in READBACK_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img



def _gridinspect_canvas_demo():
    return {"w": 800, "h": 480}


def _gridinspect_elements_demo():
    return [
        {"id": "sun", "kind": "circle", "x": 80, "y": 40,
         "w": 120, "h": 120, "label": "Sun",
         "fill": "#F2C14E"},
        {"id": "title", "kind": "text", "x": 240, "y": 40,
         "w": 320, "h": 40, "label": "Dawn",
         "fill": "#EDEDF2"},
        {"id": "hill", "kind": "rect", "x": 40, "y": 320,
         "w": 320, "h": 120, "label": "Hill",
         "fill": "#4E9B47"},
        {"id": "house", "kind": "rect", "x": 440, "y": 240,
         "w": 160, "h": 160, "label": "House",
         "fill": "#C96F4A"},
        {"id": "tree", "kind": "rect", "x": 640, "y": 200,
         "w": 80, "h": 200, "label": "Tree",
         "fill": "#2E7D5B"}]


def _gridinspect_patches_demo():
    return [{"id": "#sun", "set": {"x": 120}}]


def _gridinspect_bundle(**over):
    bundle = {"film": {"name": "dawn-canvas"},
              "licence": "contract-only",
              "canvas": _gridinspect_canvas_demo(),
              "elements": _gridinspect_elements_demo(),
              "cell": 40, "major_every": 4,
              "patches": _gridinspect_patches_demo(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = gridinspect_compile(
            bundle["canvas"], bundle["elements"],
            bundle.get("cell", 40),
            bundle.get("major_every", 4),
            bundle.get("patches"))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_gridinspect():
    """#sun patched onto the grid: inspected, ships."""
    return {"plan": gridinspect_plan(_gridinspect_bundle())}


def bad_gridinspect():
    """GPL + #sun patched out of canvas: blocks."""
    return {"plan": gridinspect_plan(_gridinspect_bundle(
        licence="GPL-3.0",
        patches=[{"id": "sun", "set": {"x": 760}}]))}


def warn_gridinspect():
    """Tree nudged off-grid: warns, still ships."""
    return {"plan": gridinspect_plan(_gridinspect_bundle(
        patches=[{"id": "tree", "set": {"x": 647}}]))}


def _draw_gridinspect_sheet(good):
    """Grid-overlay inspection sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(gridinspect_png_bytes(
        _gridinspect_canvas_demo(),
        _gridinspect_elements_demo(), 40, 4,
        _gridinspect_patches_demo())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in GRIDINSPECT_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _flowdesc_nodes_demo():
    return [
        {"id": "brief", "kind": "card", "role": "start",
         "label": "Brief", "x": 0, "y": 0},
        {"id": "shots", "kind": "card", "role": "step",
         "label": "Shots", "x": 200, "y": 0},
        {"id": "ok", "kind": "shape", "role": "decision",
         "label": "Approved?", "x": 400, "y": 0},
        {"id": "render", "kind": "card", "role": "step",
         "label": "Render", "x": 600, "y": 0},
        {"id": "revise", "kind": "sticky", "role": "step",
         "label": "Revise", "x": 600, "y": 160},
        {"id": "publish", "kind": "card", "role": "end",
         "label": "Publish", "x": 800, "y": 80}]


def _flowdesc_edges_demo():
    return [{"from": "brief", "to": "shots"},
            {"from": "shots", "to": "ok"},
            {"from": "ok", "to": "render", "label": "yes"},
            {"from": "ok", "to": "revise", "label": "no"},
            {"from": "render", "to": "publish"},
            {"from": "revise", "to": "publish"}]


def _flowdesc_bundle(**over):
    bundle = {"film": {"name": "dawn-flow"},
              "licence": "MIT",
              "nodes": _flowdesc_nodes_demo(),
              "edges": _flowdesc_edges_demo(),
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = flowdesc_compile(
            bundle["nodes"], bundle.get("edges"))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_flowdesc():
    """Brief to Publish, decision branched: ships."""
    return {"plan": flowdesc_plan(_flowdesc_bundle())}


def bad_flowdesc():
    """GPL + decision loses its no-branch: blocks."""
    edges = [e for e in _flowdesc_edges_demo()
             if e.get("label") != "no"]
    return {"plan": flowdesc_plan(_flowdesc_bundle(
        licence="GPL-3.0", edges=edges))}


def warn_flowdesc():
    """An unlabelled note joins: warns, still ships."""
    nodes = _flowdesc_nodes_demo() + [
        {"id": "blank", "kind": "note", "role": "note",
         "label": "", "x": 0, "y": 300}]
    return {"plan": flowdesc_plan(
        _flowdesc_bundle(nodes=nodes))}


def _draw_flowdesc_sheet(good):
    """Numbered-flow sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(flowdesc_png_bytes(
        _flowdesc_nodes_demo(),
        _flowdesc_edges_demo())))
    width, height = 960, 760
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = 560
    for name, text in FLOWDESC_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def _coordgrid_viewport_demo():
    return {"width": 1000, "height": 800}


def _coordgrid_targets_demo():
    return [
        {"id": "title", "label": "Title", "x": 100,
         "y": 60, "w": 400, "h": 60},
        {"id": "thumb", "label": "Thumbnail", "x": 120,
         "y": 240, "w": 240, "h": 180},
        {"id": "publish", "label": "Publish", "x": 720,
         "y": 640, "w": 200, "h": 80}]


def _coordgrid_picks_demo():
    return [
        {"target": "title", "x": 300, "y": 90,
         "cell": "D1", "confidence": 0.95},
        {"target": "thumb", "x": 240, "y": 330,
         "cell": "C4", "confidence": 0.9},
        {"target": "publish", "x": 820, "y": 680,
         "cell": "I7", "confidence": 0.92}]


def _coordgrid_bundle(**over):
    bundle = {"film": {"name": "dawn-grid"},
              "licence": "contract-only",
              "viewport": _coordgrid_viewport_demo(),
              "targets": _coordgrid_targets_demo(),
              "picks": _coordgrid_picks_demo(),
              "cols": 10, "rows": 8,
              "status": "completed", "accepted": []}
    bundle.update(over)
    try:
        bundle["rendered"] = coordgrid_compile(
            bundle["viewport"], bundle["targets"],
            bundle.get("picks"), bundle.get("cols", 10),
            bundle.get("rows", 8))
    except ValueError:
        bundle["rendered"] = {"stale": True}
    return bundle


def good_coordgrid():
    """Three centred picks on the grid: ships."""
    return {"plan": coordgrid_plan(_coordgrid_bundle())}


def bad_coordgrid():
    """GPL + publish picked in B2, far outside: blocks."""
    picks = _coordgrid_picks_demo()
    picks[2] = {"target": "publish", "x": 100, "y": 100,
                "cell": "B2", "confidence": 0.9}
    return {"plan": coordgrid_plan(_coordgrid_bundle(
        licence="GPL-3.0", picks=picks))}


def warn_coordgrid():
    """Title picked at 0.4 confidence: warns, ships."""
    picks = _coordgrid_picks_demo()
    picks[0] = dict(picks[0], confidence=0.4)
    return {"plan": coordgrid_plan(
        _coordgrid_bundle(picks=picks))}


def _draw_coordgrid_sheet(good):
    """Grid overlay sheet + guarantees."""
    import io
    strip = Image.open(io.BytesIO(coordgrid_png_bytes(
        _coordgrid_viewport_demo(),
        _coordgrid_targets_demo(),
        _coordgrid_picks_demo(), 10, 8)))
    width, height = 960, strip.height + 190
    img = Image.new("RGB", (width, height), (24, 24, 32))
    draw = ImageDraw.Draw(img)
    img.paste(strip, (0, 0))
    y = strip.height + 14
    for name, text in COORDGRID_GUARANTEES:
        draw.text((40, y), "%s: %s" % (name, text[:72]),
                  fill=(180, 180, 195))
        y += 26
    return img


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    plan = good_plan()
    print(cinema_brief_text(plan))
    print()

    # 1) The good plan passes every cinema house rule.
    findings = cinema_house_check(plan)
    print("good plan findings:", len(findings))
    assert findings == [], f"good plan should pass, got {findings}"
    report = cinema_check_report(plan)
    assert report["passed"] and report["errors"] == 0
    report_path = os.path.join(OUT_DIR, "cinema_house_check_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print("report:", report_path)

    # 2) The bad plan fires every cinema rule.
    bad = bad_plan()
    bad_findings = cinema_house_check(bad)
    bad_rules = sorted({f.rule for f in bad_findings})
    print("bad plan findings:", len(bad_findings), bad_rules)
    expected = {"cinema_camera_move", "cinema_parallax",
                "cinema_text_in_frame", "cinema_one_idea",
                "cinema_light", "cinema_light_haze", "cinema_grain",
                "cinema_bloom", "cinema_label_square", "cinema_duration"}
    assert expected <= set(bad_rules), f"missing rules: {expected - set(bad_rules)}"
    assert any(f.severity == "error" for f in bad_findings)

    # 3) Wired into the main QA path: check_report with cinema_plans.
    board = make_storyboard("cinema demo", [
        make_shot("s1", "Case file desk from above", 5.0,
                  camera={"kind": "push-in", "zoom": 0.12}),
    ], fps=30, width=1080, height=1920)
    layers = [Layer(layer_id="callout-1", shot_id="s1", kind="text",
                    x=120, y=1400, w=300, h=88, font_size=48,
                    text="PHOTO A", role="callout"),
              Layer(layer_id="callout-2", shot_id="s1", kind="text",
                    x=660, y=1400, w=300, h=88, font_size=48,
                    text="PHOTO B", role="callout")]
    wired = check_report(board, layers, cinema_plans={"s1": plan})
    print("wired check_report passed:", wired["passed"],
          "errors:", wired["errors"], "warnings:", wired["warnings"])
    assert wired["passed"] and wired["errors"] == 0
    wired_bad = check_report(board, layers, cinema_plans={"s1": bad})
    assert not wired_bad["passed"] and wired_bad["errors"] > 0
    assert any(f["rule"].startswith("cinema_")
               for f in wired_bad["findings"])

    # 4) Render the start/middle/end test frames (cinema Step 5).
    probes = [0.0, plan["duration_s"] / 2.0, plan["duration_s"]]
    frames = [_draw_probe_frame(plan, t) for t in probes]
    sheet = Image.new("RGB", (W * 3, H), (0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(Image.fromarray(frame), (i * W, 0))
    sheet_path = os.path.join(OUT_DIR, "cinema_test_frame_sheet.png")
    sheet.save(sheet_path)
    clip_frames = []
    for frame in frames:
        clip_frames.extend([frame] * 15)  # 0.5 s per probe at 30 fps
    preset = dict(VERTICAL_9_16, width=W, height=H, fps=30)
    clip_path = os.path.join(OUT_DIR, "cinema_test_frame.mp4")
    frames_to_mp4(clip_frames, clip_path, preset=preset)

    # 5) Explainer quality rubric: good ships, bad is blocked with
    #    specific fixes; wired into the main QA path.
    rubric_good = good_rubric()
    rubric_bad = bad_rubric()
    print(explainer_rubric_text(rubric_good))
    print()
    print(explainer_rubric_text(rubric_bad))
    assert explainer_rubric_check(rubric_good)["ships"] is True
    bad_result = explainer_rubric_check(rubric_bad)
    assert bad_result["ships"] is False
    assert len(bad_result["blockers"]) == 3  # facts, cueing, loudness
    rubric_wired = check_report(board, layers,
                                explainer_rubric=rubric_good)
    assert rubric_wired["passed"] and rubric_wired["errors"] == 0
    rubric_wired_bad = check_report(board, layers,
                                    explainer_rubric=rubric_bad)
    assert not rubric_wired_bad["passed"] \
        and rubric_wired_bad["errors"] == 3
    assert all(f["rule"] == "explainer_rubric"
               for f in rubric_wired_bad["findings"])
    rubric_report = {
        "good": explainer_rubric_report(rubric_good),
        "bad": explainer_rubric_report(rubric_bad),
    }
    rubric_report_path = os.path.join(OUT_DIR,
                                      "explainer_rubric_report.json")
    with open(rubric_report_path, "w", encoding="utf-8") as fh:
        json.dump(rubric_report, fh, indent=2, ensure_ascii=False)
    print("rubric report:", rubric_report_path)
    rubric_sheet = _draw_rubric_sheet(rubric_good, rubric_bad)
    rubric_sheet_path = os.path.join(OUT_DIR,
                                     "explainer_rubric_sheet.png")
    rubric_sheet.save(rubric_sheet_path)

    # 6) Studio review loop: good ships, bad forces a re-render with
    #    every failure naming its way out; wired into the main QA path.
    review_good = good_review()
    review_bad = bad_review()
    print(studio_review_text(review_good))
    print()
    print(studio_review_text(review_bad))
    assert studio_review_check(review_good)["ships"] is True
    assert studio_review_check(review_good)["verdict"] == "ship"
    bad_result = studio_review_check(review_bad)
    assert bad_result["ships"] is False
    assert bad_result["verdict"] == "re-render"
    assert len(bad_result["blockers"]) == 7  # note, checklist, fresh,
    # frozen span, flash, subtitle, colour tag
    assert len(bad_result["vh_failures"]) == 4
    review_wired = check_report(board, layers,
                                studio_review=review_good)
    assert review_wired["passed"] and review_wired["errors"] == 0
    review_wired_bad = check_report(board, layers,
                                    studio_review=review_bad)
    assert not review_wired_bad["passed"] \
        and review_wired_bad["errors"] == 7
    assert all(f["rule"] == "studio_review"
               for f in review_wired_bad["findings"])
    review_report = {
        "good": studio_review_report(review_good),
        "bad": studio_review_report(review_bad),
    }
    review_report_path = os.path.join(OUT_DIR,
                                      "studio_review_report.json")
    with open(review_report_path, "w", encoding="utf-8") as fh:
        json.dump(review_report, fh, indent=2, ensure_ascii=False)
    print("review report:", review_report_path)
    review_md_path = os.path.join(OUT_DIR, "REVIEW.md")
    with open(review_md_path, "w", encoding="utf-8") as fh:
        fh.write(studio_review_review_md(review_bad))
    print("review md:", review_md_path)
    review_sheet = _draw_review_sheet(review_good, review_bad)
    review_sheet_path = os.path.join(OUT_DIR,
                                     "studio_review_sheet.png")
    review_sheet.save(review_sheet_path)

    # 7) Relative-position diagram layout: good draws as written,
    #    bad is blocked with findings that name file, line, kind,
    #    where and how much; wired into the main QA path.
    layout_good = good_layout()
    layout_bad = bad_layout()
    print(rel_layout_text(layout_good))
    print()
    print(rel_layout_text(layout_bad))
    assert rel_layout_check(layout_good)["ok"] is True
    bad_layout_result = rel_layout_check(layout_bad)
    assert bad_layout_result["errors"] == 3
    assert {f["kind"] for f in bad_layout_result["findings"]} == \
        {"node-overlap", "text-overlap", "edge-node-overlap"}
    layout_wired = check_report(board, layers,
                                diagram_layout=layout_good)
    assert layout_wired["passed"] and layout_wired["errors"] == 0
    layout_wired_bad = check_report(board, layers,
                                    diagram_layout=layout_bad)
    assert not layout_wired_bad["passed"] \
        and layout_wired_bad["errors"] == 3
    assert all(f["rule"] == "diagram_layout"
               for f in layout_wired_bad["findings"])
    layout_report = {
        "good": rel_layout_report(layout_good),
        "bad": rel_layout_report(layout_bad),
    }
    layout_report_path = os.path.join(OUT_DIR,
                                      "rel_layout_report.json")
    with open(layout_report_path, "w", encoding="utf-8") as fh:
        json.dump(layout_report, fh, indent=2, ensure_ascii=False)
    print("layout report:", layout_report_path)
    layout_sheet = _draw_layout_sheet(layout_good, layout_bad)
    layout_sheet_path = os.path.join(OUT_DIR, "rel_layout_sheet.png")
    layout_sheet.save(layout_sheet_path)

    # 8) State-machine step-through replay: good opens on the complete
    #    picture and every step carries one cited claim; bad leaves a
    #    state unvisited, cites nothing once, and runs one caption long;
    #    wired into the main QA path.
    replay_good = good_replay()
    replay_bad = bad_replay()
    print(state_replay_text(replay_good))
    print()
    print(state_replay_text(replay_bad))
    assert state_replay_check(replay_good)["ok"] is True
    bad_replay_result = state_replay_check(replay_bad)
    assert bad_replay_result["errors"] == 1
    assert bad_replay_result["warnings"] == 2
    assert {f["kind"] for f in bad_replay_result["findings"]} == \
        {"not-full-picture", "guard-not-cited", "caption-long"}
    opened = state_replay_frame(replay_good, 0.0)
    assert opened["step"] == 0 and opened["lit_nodes"] == list(
        replay_good["order"])
    mid = state_replay_frame(
        replay_good,
        replay_good["events"][2]["start_s"] + 0.45)
    assert mid["step"] == 3 and mid["token"]["progress"] == 0.5
    ended = state_replay_frame(replay_good, replay_good["total_s"])
    assert ended["step"] == 7 and ended["token"]["progress"] == 1.0
    replay_wired = check_report(board, layers, state_replay=replay_good)
    assert replay_wired["passed"] and replay_wired["errors"] == 0
    replay_wired_bad = check_report(board, layers,
                                    state_replay=replay_bad)
    assert not replay_wired_bad["passed"] \
        and replay_wired_bad["errors"] == 1
    assert all(f["rule"] == "state_replay"
               for f in replay_wired_bad["findings"])
    replay_report = {
        "good": state_replay_report(replay_good),
        "bad": state_replay_report(replay_bad),
        "frames": {
            "opened": state_replay_frame(replay_good, 0.0),
            "mid_step_3": mid,
            "ended": ended,
        },
    }
    replay_report_path = os.path.join(OUT_DIR,
                                      "state_replay_report.json")
    with open(replay_report_path, "w", encoding="utf-8") as fh:
        json.dump(replay_report, fh, indent=2, ensure_ascii=False)
    print("replay report:", replay_report_path)
    replay_sheet = _draw_replay_sheet(replay_good, replay_bad)
    replay_sheet_path = os.path.join(OUT_DIR, "state_replay_sheet.png")
    replay_sheet.save(replay_sheet_path)

    # 9) Reference-to-remake workflow: good matches the reference cut
    #    for cut and marks every change; bad drifts the demo and the
    #    CTA off their reference moments and changes the CTA line
    #    without marking it; wired into the main QA path.
    remake_good = good_remake()
    remake_bad = bad_remake()
    print(remake_workflow_text(remake_good))
    print()
    print(remake_workflow_text(remake_bad))
    assert remake_workflow_check(remake_good)["ok"] is True
    bad_remake_result = remake_workflow_check(remake_bad)
    assert bad_remake_result["errors"] == 2
    assert bad_remake_result["warnings"] == 2
    assert {f["kind"] for f in bad_remake_result["findings"]} == \
        {"cut-drift", "duration-drift", "no-change"}
    first_pair = remake_workflow_frame(remake_good, 0.0)
    assert first_pair["remake_shot"] == "r1"
    assert first_pair["reference_shot"] == "hook"
    mid_pair = remake_workflow_frame(remake_good, 4.0)
    assert mid_pair["remake_shot"] == "r2"
    assert mid_pair["moment_s"] == 1.0
    assert mid_pair["replace"] == ["media", "caption"]
    last_pair = remake_workflow_frame(
        remake_good, remake_good["total_s"] + 5.0)
    assert last_pair["remake_shot"] == "r3"
    assert last_pair["reference_shot"] == "cta"
    remake_wired = check_report(board, layers,
                                remake_workflow=remake_good)
    assert remake_wired["passed"] and remake_wired["errors"] == 0
    remake_wired_bad = check_report(board, layers,
                                    remake_workflow=remake_bad)
    assert not remake_wired_bad["passed"] \
        and remake_wired_bad["errors"] == 2
    assert all(f["rule"] == "remake_workflow"
               for f in remake_wired_bad["findings"])
    remake_report = {
        "good": remake_workflow_report(remake_good),
        "bad": remake_workflow_report(remake_bad),
        "frames": {
            "first_pair": first_pair,
            "mid_pair": mid_pair,
            "last_pair": last_pair,
        },
    }
    remake_report_path = os.path.join(OUT_DIR,
                                      "remake_workflow_report.json")
    with open(remake_report_path, "w", encoding="utf-8") as fh:
        json.dump(remake_report, fh, indent=2, ensure_ascii=False)
    print("remake report:", remake_report_path)
    remake_sheet = _draw_remake_sheet(remake_good, remake_bad)
    remake_sheet_path = os.path.join(OUT_DIR,
                                     "remake_workflow_sheet.png")
    remake_sheet.save(remake_sheet_path)

    # 10) Director beats: story first, a new beat every 0.8-2.2 s,
    #    every join carries the thing being watched; wired into the
    #    main QA path.
    beats_good = good_beats()
    beats_bad = bad_beats()
    print(director_beats_text(beats_good))
    print()
    print(director_beats_text(beats_bad))
    assert director_beats_check(beats_good)["ok"] is True
    bad_beats_result = director_beats_check(beats_bad)
    assert bad_beats_result["errors"] == 3
    assert bad_beats_result["warnings"] == 3
    assert {f["kind"] for f in bad_beats_result["findings"]} == \
        {"beat-too-short", "beat-too-long", "join-drops-subject",
         "dead-hold", "few-passes"}
    assert len(beats_good["sheet_times"]) == 36
    first_beat = director_beats_frame(beats_good, 0.0)
    assert first_beat["beat"] == "b1" and first_beat["join"] is None
    join_beat = director_beats_frame(beats_good, 1.25)
    assert join_beat["beat"] == "b2"
    assert join_beat["join"]["carries"] == "phone"
    assert join_beat["join"]["carried"] is True
    mid_beat = director_beats_frame(beats_good, 4.0)
    assert mid_beat["beat"] == "b3" and mid_beat["moment_s"] == 1.0
    last_beat = director_beats_frame(
        beats_good, beats_good["total_s"] + 5.0)
    assert last_beat["beat"] == "b5"
    beats_wired = check_report(board, layers,
                               director_beats=beats_good)
    assert beats_wired["passed"] and beats_wired["errors"] == 0
    beats_wired_bad = check_report(board, layers,
                                   director_beats=beats_bad)
    assert not beats_wired_bad["passed"] \
        and beats_wired_bad["errors"] == 3
    assert all(f["rule"] == "director_beats"
               for f in beats_wired_bad["findings"])
    beats_report = {
        "good": director_beats_report(beats_good),
        "bad": director_beats_report(beats_bad),
        "frames": {
            "first_beat": first_beat,
            "join_beat": join_beat,
            "mid_beat": mid_beat,
            "last_beat": last_beat,
        },
    }
    beats_report_path = os.path.join(OUT_DIR,
                                     "director_beats_report.json")
    with open(beats_report_path, "w", encoding="utf-8") as fh:
        json.dump(beats_report, fh, indent=2, ensure_ascii=False)
    print("director beats report:", beats_report_path)
    beats_sheet = _draw_beats_sheet(beats_good, beats_bad)
    beats_sheet_path = os.path.join(OUT_DIR,
                                    "director_beats_sheet.png")
    beats_sheet.save(beats_sheet_path)

    # 11) Independent critic: a critic that is not the author scores
    #    8 criteria with evidence; the film ships only when every
    #    score is >= 8, and the 3 worst name the next fix round.
    critic_good = good_critic()
    critic_bad = bad_critic()
    print(critic_text(critic_good))
    print()
    print(critic_text(critic_bad))
    assert critic_check(critic_good)["ok"] is True
    assert critic_check(critic_good)["ship"] is True
    bad_critic_result = critic_check(critic_bad)
    assert bad_critic_result["errors"] == 4
    assert bad_critic_result["worst3"] == ["motion_alive", "collision",
                                           "edge_cuts"]
    assert bad_critic_result["ship"] is False
    assert {f["kind"] for f in bad_critic_result["findings"]} == \
        {"critic-below-ship"}
    assert any("logo overlaps the ticket" in f["message"]
               for f in bad_critic_result["findings"])
    critic_wired = check_report(board, layers, critic=critic_good)
    assert critic_wired["passed"] and critic_wired["errors"] == 0
    critic_wired_bad = check_report(board, layers, critic=critic_bad)
    assert not critic_wired_bad["passed"] \
        and critic_wired_bad["errors"] == 4
    assert all(f["rule"] == "critic"
               for f in critic_wired_bad["findings"])
    critic_reports = {
        "good": critic_report(critic_good),
        "bad": critic_report(critic_bad),
    }
    critic_report_path = os.path.join(OUT_DIR, "critic_report.json")
    with open(critic_report_path, "w", encoding="utf-8") as fh:
        json.dump(critic_reports, fh, indent=2, ensure_ascii=False)
    print("critic report:", critic_report_path)
    critic_sheet = _draw_critic_sheet(critic_good, critic_bad)
    critic_sheet_path = os.path.join(OUT_DIR, "critic_sheet.png")
    critic_sheet.save(critic_sheet_path)

    # 12) Render oracle: a strict 9-invariant check over the rendered
    #    frame's own measurements; the frame ships only when all 9
    #    pass, and a blocker names the exact occluder.
    oracle_good = good_oracle()
    oracle_bad = bad_oracle()
    print(render_oracle_text(oracle_good))
    print()
    print(render_oracle_text(oracle_bad))
    print(render_oracle_telemetry(oracle_good))
    print(render_oracle_telemetry(oracle_bad))
    assert render_oracle_check(oracle_good)["ok"] is True
    assert render_oracle_check(oracle_good)["ship"] is True
    bad_oracle_result = render_oracle_check(oracle_bad)
    assert bad_oracle_result["errors"] == 4
    assert bad_oracle_result["failed"] == [
        "framing", "hero_occlusion", "exposure_blown", "convergence"]
    assert bad_oracle_result["ship"] is False
    assert {f["kind"] for f in bad_oracle_result["findings"]} == \
        {"render-oracle-failed"}
    assert any("blocked by pipe" in f["message"]
               for f in bad_oracle_result["findings"])
    assert "PASS" in render_oracle_telemetry(oracle_good)
    assert "FAIL" in render_oracle_telemetry(oracle_bad)
    oracle_wired = check_report(board, layers,
                                render_oracle=oracle_good)
    assert oracle_wired["passed"] and oracle_wired["errors"] == 0
    oracle_wired_bad = check_report(board, layers,
                                    render_oracle=oracle_bad)
    assert not oracle_wired_bad["passed"] \
        and oracle_wired_bad["errors"] == 4
    assert all(f["rule"] == "render_oracle"
               for f in oracle_wired_bad["findings"])
    oracle_reports = {
        "good": render_oracle_report(oracle_good),
        "bad": render_oracle_report(oracle_bad),
    }
    oracle_report_path = os.path.join(OUT_DIR, "render_oracle_report.json")
    with open(oracle_report_path, "w", encoding="utf-8") as fh:
        json.dump(oracle_reports, fh, indent=2, ensure_ascii=False)
    print("render oracle report:", oracle_report_path)
    oracle_sheet = _draw_oracle_sheet(oracle_good, oracle_bad)
    oracle_sheet_path = os.path.join(OUT_DIR, "render_oracle_sheet.png")
    oracle_sheet.save(oracle_sheet_path)

    # 13) Kinetic-type lyric words: every word does what it says --
    #    يسقط falls, ويدور spins, ويكبر grows, ويتوقف freezes a full
    #    second; wired into the main QA path.
    kinetic_good = good_kinetic()
    kinetic_bad = bad_kinetic()
    print(kinetic_word_text(kinetic_good))
    print()
    print(kinetic_word_text(kinetic_bad))
    assert kinetic_word_check(kinetic_good)["ok"] is True
    bad_kinetic_result = kinetic_word_check(kinetic_bad)
    assert bad_kinetic_result["errors"] == 3
    assert {f["kind"] for f in bad_kinetic_result["findings"]} == \
        {"freeze-hold-short", "motion-too-fast", "repeat-too-short"}
    assert kinetic_good["total_s"] == 5.8
    assert kinetic_good["motions_used"] == ["fall", "freeze", "grow",
                                            "hold", "spin"]
    fall_frame = kinetic_word_frame(kinetic_good, 0.3)
    assert fall_frame["word"] == "يسقط" and fall_frame["motion"] == "fall"
    assert fall_frame["transform"]["offset_y"] < 0
    spin_frame = kinetic_word_frame(kinetic_good, 1.5)
    assert spin_frame["word"] == "ويدور"
    assert spin_frame["transform"]["rotation_deg"] == 270.0
    frozen_frame = kinetic_word_frame(kinetic_good, 4.6)
    assert frozen_frame["word"] == "ويتوقف" \
        and frozen_frame["frozen"] is True
    assert frozen_frame["transform"] == {"scale_x": 1.0, "scale_y": 1.0,
                                         "rotation_deg": 0.0,
                                         "offset_x": 0.0, "offset_y": 0.0,
                                         "opacity": 1.0}
    kinetic_wired = check_report(board, layers,
                                 kinetic_words=kinetic_good)
    assert kinetic_wired["passed"] and kinetic_wired["errors"] == 0
    kinetic_wired_bad = check_report(board, layers,
                                     kinetic_words=kinetic_bad)
    assert not kinetic_wired_bad["passed"] \
        and kinetic_wired_bad["errors"] == 3
    assert all(f["rule"] == "kinetic_words"
               for f in kinetic_wired_bad["findings"])
    kinetic_reports = {
        "good": kinetic_word_report(kinetic_good),
        "bad": kinetic_word_report(kinetic_bad),
        "frames": {
            "fall_frame": fall_frame,
            "spin_frame": spin_frame,
            "frozen_frame": frozen_frame,
        },
    }
    kinetic_report_path = os.path.join(OUT_DIR,
                                       "kinetic_words_report.json")
    with open(kinetic_report_path, "w", encoding="utf-8") as fh:
        json.dump(kinetic_reports, fh, indent=2, ensure_ascii=False)
    print("kinetic words report:", kinetic_report_path)
    kinetic_sheet = _draw_kinetic_sheet(kinetic_good, kinetic_bad)
    kinetic_sheet_path = os.path.join(OUT_DIR, "kinetic_words_sheet.png")
    kinetic_sheet.save(kinetic_sheet_path)

    # 14) Arabic copy lint: the lyric source itself is checked before
    #    it is rendered -- no tatweel typed in, no pre-shaped glyphs,
    #    no letter-spacing on Arabic; wired into the main QA path.
    arabic_good = good_arabic_copy()
    arabic_bad = bad_arabic_copy()
    print(arabic_copy_text(arabic_good))
    print()
    print(arabic_copy_text(arabic_bad))
    assert arabic_copy_check(arabic_good)["ok"] is True
    bad_arabic_result = arabic_copy_check(arabic_bad)
    assert bad_arabic_result["errors"] == 4
    assert bad_arabic_result["warnings"] == 4
    assert {f["code"] for f in bad_arabic_result["findings"]} == \
        {"tatweel-in-source", "too-fast-to-read", "presentation-forms",
         "letter-spacing-arabic", "repeated-word", "mixed-digits",
         "western-punctuation", "partial-tashkeel"}
    arabic_wired = check_report(board, layers,
                                arabic_copy=arabic_good)
    assert arabic_wired["passed"] and arabic_wired["errors"] == 0
    arabic_wired_bad = check_report(board, layers,
                                    arabic_copy=arabic_bad)
    assert not arabic_wired_bad["passed"] \
        and arabic_wired_bad["errors"] == 4
    assert all(f["rule"] == "arabic_copy"
               for f in arabic_wired_bad["findings"])
    arabic_reports = {
        "good": arabic_copy_report(arabic_good),
        "bad": arabic_copy_report(arabic_bad),
    }
    arabic_report_path = os.path.join(OUT_DIR, "arabic_copy_report.json")
    with open(arabic_report_path, "w", encoding="utf-8") as fh:
        json.dump(arabic_reports, fh, indent=2, ensure_ascii=False)
    print("arabic copy report:", arabic_report_path)
    arabic_sheet = _draw_arabic_copy_sheet(arabic_good, arabic_bad)
    arabic_sheet_path = os.path.join(OUT_DIR, "arabic_copy_sheet.png")
    arabic_sheet.save(arabic_sheet_path)

    # 15) Enhanced LRC import: word times come from the file, never
    #    from an even split; the last word needs a closing timestamp.
    lrc_good = good_enhanced_lrc()
    lrc_bad = bad_enhanced_lrc()
    print(enhanced_lrc_text(lrc_good))
    print()
    print(enhanced_lrc_text(lrc_bad))
    assert enhanced_lrc_check(lrc_good)["ok"] is True
    bad_lrc_result = enhanced_lrc_check(lrc_bad)
    assert bad_lrc_result["errors"] == 1
    assert bad_lrc_result["warnings"] == 1
    assert {f["code"] for f in bad_lrc_result["findings"]} == \
        {"karaoke-timing", "open-final-word"}
    lrc_wired = check_report(board, layers, enhanced_lrc=lrc_good)
    assert lrc_wired["passed"] and lrc_wired["errors"] == 0
    lrc_wired_bad = check_report(board, layers, enhanced_lrc=lrc_bad)
    assert not lrc_wired_bad["passed"] and lrc_wired_bad["errors"] == 1
    assert all(f["rule"] == "enhanced_lrc"
               for f in lrc_wired_bad["findings"])
    lrc_reports = {
        "good": enhanced_lrc_report(lrc_good),
        "bad": enhanced_lrc_report(lrc_bad),
    }
    lrc_report_path = os.path.join(OUT_DIR, "enhanced_lrc_report.json")
    with open(lrc_report_path, "w", encoding="utf-8") as fh:
        json.dump(lrc_reports, fh, indent=2, ensure_ascii=False)
    print("enhanced LRC report:", lrc_report_path)
    lrc_sheet = _draw_enhanced_lrc_sheet(lrc_good, lrc_bad)
    lrc_sheet_path = os.path.join(OUT_DIR, "enhanced_lrc_sheet.png")
    lrc_sheet.save(lrc_sheet_path)

    # 16) Whiteboard painting order: characters paint first, one
    #    Lab-space colour group at a time, ink lines split groups,
    #    and the hand walks the shorter route.
    paint_good = good_whiteboard_paint()
    paint_bad = bad_whiteboard_paint()
    print(whiteboard_paint_text(paint_good))
    print()
    print(whiteboard_paint_text(paint_bad))
    assert whiteboard_paint_check(paint_good)["ok"] is True
    bad_paint_result = whiteboard_paint_check(paint_bad)
    assert bad_paint_result["errors"] == 2
    assert bad_paint_result["warnings"] == 1
    assert {f["code"] for f in bad_paint_result["findings"]} == \
        {"paint-order", "ink-split", "background-order"}
    assert paint_good["groups"][0]["kind"] == "character"
    assert [g["kind"] for g in paint_good["groups"]] == \
        ["character", "prop", "background", "background"]
    assert paint_good["travel_saved_px"] > 100
    assert [r["id"] for r in paint_good["groups"][0]["regions"]] == \
        ["face", "braid", "scarf"]
    mid_paint = whiteboard_paint_frame(paint_good, 3.5)
    assert mid_paint["phase"] == "ink" and mid_paint["region"] == "sky"
    assert mid_paint["painted"] == ["face", "braid", "scarf", "book"]
    end_paint = whiteboard_paint_frame(paint_good,
                                       paint_good["duration_s"])
    assert end_paint["phase"] == "done"
    assert end_paint["painted"] == paint_good["paint_order"]
    assert whiteboard_paint_frame(paint_good, 3.5) == mid_paint
    paint_wired = check_report(board, layers,
                               whiteboard_paint=paint_good)
    assert paint_wired["passed"] and paint_wired["errors"] == 0
    paint_wired_bad = check_report(board, layers,
                                   whiteboard_paint=paint_bad)
    assert not paint_wired_bad["passed"] \
        and paint_wired_bad["errors"] == 2
    assert all(f["rule"] == "whiteboard_paint"
               for f in paint_wired_bad["findings"])
    paint_reports = {
        "good": whiteboard_paint_report(paint_good),
        "bad": whiteboard_paint_report(paint_bad),
        "frames": {"mid": mid_paint, "end": end_paint},
    }
    paint_report_path = os.path.join(OUT_DIR,
                                     "whiteboard_paint_report.json")
    with open(paint_report_path, "w", encoding="utf-8") as fh:
        json.dump(paint_reports, fh, indent=2, ensure_ascii=False)
    print("whiteboard paint report:", paint_report_path)
    paint_sheet = _draw_whiteboard_paint_sheet(paint_good, paint_bad)
    paint_sheet_path = os.path.join(OUT_DIR,
                                    "whiteboard_paint_sheet.png")
    paint_sheet.save(paint_sheet_path)

    # 17) Arabic shaping conformance: the Pen's own shaper held to
    #    HarfAra's discipline -- hand-verified presentation forms,
    #    lam-alef ligatures, tashkeel kept, no double-shaping, and
    #    the wraps land where the rules say.
    shaping_good = good_arabic_shaping()
    shaping_bad = bad_arabic_shaping()
    print(arabic_shaping_conformance_text(shaping_good))
    print()
    print(arabic_shaping_conformance_text(shaping_bad))
    assert arabic_shaping_conformance_check(shaping_good)["ok"] is True
    assert arabic_shaping_conformance_check(shaping_good)["probes"] == 15
    bad_shaping_result = arabic_shaping_conformance_check(shaping_bad)
    assert bad_shaping_result["errors"] == 2
    assert {f["code"] for f in bad_shaping_result["findings"]} == \
        {"joining-form", "line-break-count"}
    shaping_wired = check_report(board, layers,
                                 arabic_shaping=shaping_good)
    assert shaping_wired["passed"] and shaping_wired["errors"] == 0
    shaping_wired_bad = check_report(board, layers,
                                     arabic_shaping=shaping_bad)
    assert not shaping_wired_bad["passed"] \
        and shaping_wired_bad["errors"] == 2
    assert all(f["rule"] == "arabic_shaping"
               for f in shaping_wired_bad["findings"])
    shaping_reports = {
        "good": arabic_shaping_conformance_report(shaping_good),
        "bad": arabic_shaping_conformance_report(shaping_bad),
    }
    shaping_report_path = os.path.join(OUT_DIR,
                                       "arabic_shaping_report.json")
    with open(shaping_report_path, "w", encoding="utf-8") as fh:
        json.dump(shaping_reports, fh, indent=2, ensure_ascii=False)
    print("arabic shaping report:", shaping_report_path)
    shaping_sheet = _draw_arabic_shaping_sheet(shaping_good, shaping_bad)
    shaping_sheet_path = os.path.join(OUT_DIR,
                                      "arabic_shaping_sheet.png")
    shaping_sheet.save(shaping_sheet_path)
    # 18. frame(t) shot contract (openfilm model): a shot is one
    #    function frame(t) -- same t, same picture, declared size.
    #    The good sunrise disc passes all 5 probes; the bad draw
    #    returns 80-row frames and a different grey per call.
    contract_good = good_shot_frame_contract()
    contract_bad = bad_shot_frame_contract()
    print(shot_frame_contract_text(contract_good["plan"],
                                   contract_good["draw"],
                                   contract_good["cold_draw"]))
    print()
    print(shot_frame_contract_text(contract_bad["plan"],
                                   contract_bad["draw"],
                                   contract_bad["cold_draw"]))
    assert shot_frame_contract_check(
        contract_good["plan"], contract_good["draw"],
        contract_good["cold_draw"])["ok"] is True
    assert shot_frame_contract_check(
        contract_good["plan"], contract_good["draw"],
        contract_good["cold_draw"])["probes"] == 5
    bad_contract_result = shot_frame_contract_check(
        contract_bad["plan"], contract_bad["draw"],
        contract_bad["cold_draw"])
    assert bad_contract_result["errors"] == 9
    assert {f["code"] for f in bad_contract_result["findings"]} == \
        {"frame-geometry", "frame-nondeterministic"}
    contract_wired = check_report(board, layers,
                                  shot_frame_contract=contract_good)
    assert contract_wired["passed"] and contract_wired["errors"] == 0
    contract_wired_bad = check_report(board, layers,
                                      shot_frame_contract=contract_bad)
    assert not contract_wired_bad["passed"] \
        and contract_wired_bad["errors"] == 9
    assert all(f["rule"] == "shot_frame_contract"
               for f in contract_wired_bad["findings"])
    contract_reports = {
        "good": shot_frame_contract_report(
            contract_good["plan"], contract_good["draw"],
            contract_good["cold_draw"]),
        "bad": shot_frame_contract_report(
            contract_bad["plan"], contract_bad["draw"],
            contract_bad["cold_draw"]),
    }
    contract_report_path = os.path.join(OUT_DIR,
                                        "shot_frame_contract_report.json")
    with open(contract_report_path, "w", encoding="utf-8") as fh:
        json.dump(contract_reports, fh, indent=2, ensure_ascii=False)
    print("shot frame contract report:", contract_report_path)
    contract_sheet = _draw_shot_frame_contract_sheet(contract_good,
                                                     contract_bad)
    contract_sheet_path = os.path.join(OUT_DIR,
                                       "shot_frame_contract_sheet.png")
    contract_sheet.save(contract_sheet_path)
    # 19. Surface detail bible (claude-animation-skill detail-bible
    #    model): every surface declares base colour, texture pass
    #    and edge treatment. The good two-characters bible passes
    #    all 6 surfaces; the bad render forgot the boots, dyed the
    #    scarf bright red, and drew an unlisted background.
    detail_good = good_surface_detail_bible()
    detail_bad = bad_surface_detail_bible()
    print(surface_detail_bible_text(detail_good["plan"],
                                    detail_good["swatches"]))
    print()
    print(surface_detail_bible_text(detail_bad["plan"],
                                    detail_bad["swatches"]))
    assert surface_detail_bible_check(
        detail_good["plan"], detail_good["swatches"])["ok"] is True
    assert surface_detail_bible_check(
        detail_good["plan"], detail_good["swatches"])["checked"] == 6
    bad_detail_result = surface_detail_bible_check(
        detail_bad["plan"], detail_bad["swatches"])
    assert bad_detail_result["errors"] == 2
    assert bad_detail_result["warnings"] == 1
    assert {f["code"] for f in bad_detail_result["findings"]} == \
        {"surface-not-rendered", "surface-colour-drift",
         "surface-unlisted"}
    detail_wired = check_report(board, layers,
                                surface_detail=detail_good)
    assert detail_wired["passed"] and detail_wired["errors"] == 0
    detail_wired_bad = check_report(board, layers,
                                    surface_detail=detail_bad)
    assert not detail_wired_bad["passed"] \
        and detail_wired_bad["errors"] == 2
    assert detail_wired_bad["warnings"] == 1
    assert all(f["rule"] == "surface_detail"
               for f in detail_wired_bad["findings"])
    detail_reports = {
        "good": surface_detail_bible_report(
            detail_good["plan"], detail_good["swatches"]),
        "bad": surface_detail_bible_report(
            detail_bad["plan"], detail_bad["swatches"]),
    }
    detail_report_path = os.path.join(OUT_DIR,
                                      "surface_detail_report.json")
    with open(detail_report_path, "w", encoding="utf-8") as fh:
        json.dump(detail_reports, fh, indent=2, ensure_ascii=False)
    print("surface detail report:", detail_report_path)
    detail_sheet = _draw_surface_detail_sheet(detail_good, detail_bad)
    detail_sheet_path = os.path.join(OUT_DIR,
                                     "surface_detail_sheet.png")
    detail_sheet.save(detail_sheet_path)
    # 20. Gait solver (line-art-animation gait-solver model): a walk
    #    solved from leg reach -- hip height from the stance leg,
    #    two-bone knees, heel peel. The good walk passes all 41
    #    samples; the bad solver's output has a foot under the
    #    floor, a foot pitched -60 deg, and a locked knee.
    gait_good = good_gait()
    gait_bad = bad_gait()
    print(gait_solver_text(gait_good["plan"]))
    print()
    print(gait_solver_text(gait_bad["plan"], gait_bad["samples"]))
    assert gait_solver_check(gait_good["plan"])["ok"] is True
    assert gait_solver_check(gait_good["plan"])["samples"] == 41
    bad_gait_result = gait_solver_check(gait_bad["plan"],
                                        gait_bad["samples"])
    assert bad_gait_result["errors"] == 3
    assert {f["code"] for f in bad_gait_result["findings"]} == \
        {"gait-foot-below-ground", "gait-foot-pitch",
         "gait-knee-flex"}
    gait_wired = check_report(board, layers, gait=gait_good)
    assert gait_wired["passed"] and gait_wired["errors"] == 0
    gait_wired_bad = check_report(board, layers, gait=gait_bad)
    assert not gait_wired_bad["passed"] \
        and gait_wired_bad["errors"] == 3
    assert all(f["rule"] == "gait"
               for f in gait_wired_bad["findings"])
    gait_reports = {
        "good": gait_solver_report(gait_good["plan"]),
        "bad": gait_solver_report(gait_bad["plan"],
                                  gait_bad["samples"]),
    }
    gait_report_path = os.path.join(OUT_DIR,
                                    "gait_solver_report.json")
    with open(gait_report_path, "w", encoding="utf-8") as fh:
        json.dump(gait_reports, fh, indent=2, ensure_ascii=False)
    print("gait solver report:", gait_report_path)
    gait_sheet = _draw_gait_sheet(gait_good, gait_bad)
    gait_sheet_path = os.path.join(OUT_DIR,
                                   "gait_solver_sheet.png")
    gait_sheet.save(gait_sheet_path)
    # 21. Picture-derived sound (Austerlitz sound-from-picture
    #    model): sound travels at 343 m/s, so a cannon seen 343 m
    #    away is heard exactly 1.000 s after its flash. The good
    #    mix places both cues where the picture says; the bad mix
    #    hears the cannon 0.5 s early, drops the gallop, and adds a
    #    stray 'thunder' cue.
    sound_good = good_picture_sound()
    sound_bad = bad_picture_sound()
    print(picture_sound_delay_text(sound_good["plan"],
                                   sound_good["cues"]))
    print()
    print(picture_sound_delay_text(sound_bad["plan"],
                                   sound_bad["cues"]))
    assert picture_sound_delay_check(
        sound_good["plan"], sound_good["cues"])["ok"] is True
    assert picture_sound_delay_check(
        sound_good["plan"], sound_good["cues"])["warnings"] == 0
    bad_sound_result = picture_sound_delay_check(
        sound_bad["plan"], sound_bad["cues"])
    assert bad_sound_result["errors"] == 3
    assert {f["code"] for f in bad_sound_result["findings"]} == \
        {"picture-sound-heard-time", "picture-sound-missing-cue",
         "picture-sound-unknown-cue"}
    sound_wired = check_report(board, layers,
                               picture_sound=sound_good)
    assert sound_wired["passed"] and sound_wired["errors"] == 0
    sound_wired_bad = check_report(board, layers,
                                   picture_sound=sound_bad)
    assert not sound_wired_bad["passed"] \
        and sound_wired_bad["errors"] == 3
    assert all(f["rule"] == "picture_sound"
               for f in sound_wired_bad["findings"])
    sound_reports = {
        "good": picture_sound_delay_report(sound_good["plan"],
                                           sound_good["cues"]),
        "bad": picture_sound_delay_report(sound_bad["plan"],
                                          sound_bad["cues"]),
    }
    sound_report_path = os.path.join(OUT_DIR,
                                     "picture_sound_report.json")
    with open(sound_report_path, "w", encoding="utf-8") as fh:
        json.dump(sound_reports, fh, indent=2, ensure_ascii=False)
    print("picture sound report:", sound_report_path)
    sound_sheet = _draw_picture_sound_sheet(sound_good, sound_bad)
    sound_sheet_path = os.path.join(OUT_DIR,
                                    "picture_sound_sheet.png")
    sound_sheet.save(sound_sheet_path)
    # Section 22: effort budget (CU) -- the good two-character shot
    # costs 36 of its 100 CU; the bad crowd finale costs 180 CU and
    # carries an unpriced 'hologram' element: 2 errors.
    budget_good = good_effort_budget()
    budget_bad = bad_effort_budget()
    print(effort_budget_text(budget_good["plan"]))
    print()
    print(effort_budget_text(budget_bad["plan"]))
    assert effort_budget_check(budget_good["plan"])["ok"] is True
    assert effort_budget_check(budget_good["plan"])["warnings"] == 0
    bad_budget_result = effort_budget_check(budget_bad["plan"])
    assert bad_budget_result["errors"] == 2
    assert {f["code"] for f in bad_budget_result["findings"]} == \
        {"effort-over-budget", "effort-unknown-kind"}
    budget_wired = check_report(board, layers,
                                effort_budget=budget_good)
    assert budget_wired["passed"] and budget_wired["errors"] == 0
    budget_wired_bad = check_report(board, layers,
                                    effort_budget=budget_bad)
    assert not budget_wired_bad["passed"] \
        and budget_wired_bad["errors"] == 2
    assert all(f["rule"] == "effort_budget"
               for f in budget_wired_bad["findings"])
    budget_reports = {
        "good": effort_budget_report(budget_good["plan"]),
        "bad": effort_budget_report(budget_bad["plan"]),
    }
    budget_report_path = os.path.join(OUT_DIR,
                                      "effort_budget_report.json")
    with open(budget_report_path, "w", encoding="utf-8") as fh:
        json.dump(budget_reports, fh, indent=2, ensure_ascii=False)
    print("effort budget report:", budget_report_path)
    budget_sheet = _draw_effort_budget_sheet(budget_good, budget_bad)
    budget_sheet_path = os.path.join(OUT_DIR,
                                     "effort_budget_sheet.png")
    budget_sheet.save(budget_sheet_path)
    # Section 23: Arabic word-level kinetic type -- the good dua line
    # animates four whole words; the bad line splits a word into
    # letters, slides an Arabic word from the left, rushes a word,
    # orphans a ؟, and reorders two words: 5 errors.
    kinetic_good = good_arabic_kinetic()
    kinetic_bad = bad_arabic_kinetic()
    print(arabic_kinetic_text(kinetic_good["plan"]))
    print()
    print(arabic_kinetic_text(kinetic_bad["plan"]))
    assert arabic_kinetic_check(kinetic_good["plan"])["ok"] is True
    assert arabic_kinetic_check(kinetic_good["plan"])["warnings"] == 0
    bad_kinetic_result = arabic_kinetic_check(kinetic_bad["plan"])
    assert bad_kinetic_result["errors"] == 5
    assert {f["code"] for f in bad_kinetic_result["findings"]} == \
        {"kinetic-letter-split", "kinetic-wrong-slide-side",
         "kinetic-short-word", "kinetic-orphan-punctuation",
         "kinetic-out-of-order"}
    kinetic_wired = check_report(board, layers,
                                 arabic_kinetic=kinetic_good)
    assert kinetic_wired["passed"] and kinetic_wired["errors"] == 0
    kinetic_wired_bad = check_report(board, layers,
                                     arabic_kinetic=kinetic_bad)
    assert not kinetic_wired_bad["passed"] \
        and kinetic_wired_bad["errors"] == 5
    assert all(f["rule"] == "arabic_kinetic"
               for f in kinetic_wired_bad["findings"])
    kinetic_reports = {
        "good": arabic_kinetic_report(kinetic_good["plan"]),
        "bad": arabic_kinetic_report(kinetic_bad["plan"]),
    }
    arabic_kinetic_report_path = os.path.join(
        OUT_DIR, "arabic_kinetic_report.json")
    with open(arabic_kinetic_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(kinetic_reports, fh, indent=2, ensure_ascii=False)
    print("arabic kinetic report:", arabic_kinetic_report_path)
    kinetic_sheet = _draw_arabic_kinetic_sheet(kinetic_good,
                                               kinetic_bad)
    arabic_kinetic_sheet_path = os.path.join(
        OUT_DIR, "arabic_kinetic_sheet.png")
    kinetic_sheet.save(arabic_kinetic_sheet_path)
    # Section 24: RTL captions + the ffmpeg caption-order fix -- the
    # good dua line is burned as shaped visual text; the bad track
    # dumps the raw logical string, orphans a ؟, runs a 60-char
    # line, shuffles a render, and hides a bidi control: 5 errors.
    rtl_good = good_rtl_caption()
    rtl_bad = bad_rtl_caption()
    print(rtl_caption_text(rtl_good["plan"]))
    print()
    print(rtl_caption_text(rtl_bad["plan"]))
    assert rtl_caption_check(rtl_good["plan"])["ok"] is True
    assert rtl_caption_check(rtl_good["plan"])["warnings"] == 0
    bad_rtl_result = rtl_caption_check(rtl_bad["plan"])
    assert bad_rtl_result["errors"] == 5
    assert {f["code"] for f in bad_rtl_result["findings"]} == \
        {"rtl-unshaped-export", "rtl-orphan-punctuation",
         "rtl-line-too-long", "rtl-order-mismatch",
         "rtl-bidi-control"}
    rtl_wired = check_report(board, layers, rtl_caption=rtl_good)
    assert rtl_wired["passed"] and rtl_wired["errors"] == 0
    rtl_wired_bad = check_report(board, layers, rtl_caption=rtl_bad)
    assert not rtl_wired_bad["passed"] \
        and rtl_wired_bad["errors"] == 5
    assert all(f["rule"] == "rtl_caption"
               for f in rtl_wired_bad["findings"])
    rtl_reports = {
        "good": rtl_caption_report(rtl_good["plan"]),
        "bad": rtl_caption_report(rtl_bad["plan"]),
    }
    rtl_caption_report_path = os.path.join(
        OUT_DIR, "rtl_caption_report.json")
    with open(rtl_caption_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(rtl_reports, fh, indent=2, ensure_ascii=False)
    print("rtl caption report:", rtl_caption_report_path)
    rtl_sheet = _draw_rtl_caption_sheet(rtl_good, rtl_bad)
    rtl_caption_sheet_path = os.path.join(
        OUT_DIR, "rtl_caption_sheet.png")
    rtl_sheet.save(rtl_caption_sheet_path)
    # Section 25: tashkeel (Arabic diacritics) — the good dua line
    # carries 15 marks in canonical order with 4 shadda+vowel
    # ligatures; the bad track plants one of each of the six
    # mark-level errors: 6 errors.
    tash_good = good_tashkeel()
    tash_bad = bad_tashkeel()
    print(tashkeel_text(tash_good["plan"]))
    print()
    print(tashkeel_text(tash_bad["plan"]))
    assert tashkeel_check(tash_good["plan"])["ok"] is True
    assert tashkeel_check(tash_good["plan"])["warnings"] == 0
    assert tashkeel_check(tash_good["plan"])["marks"] == 15
    assert tashkeel_check(tash_good["plan"])["ligatures"] == 4
    bad_tash_result = tashkeel_check(tash_bad["plan"])
    assert bad_tash_result["errors"] == 6
    assert {f["code"] for f in bad_tash_result["findings"]} == \
        {"tashkeel-leading-mark", "tashkeel-double-vocalisation",
         "tashkeel-shadda-after-vowel", "tashkeel-unknown-mark",
         "tashkeel-double-shadda", "tashkeel-mark-on-non-letter"}
    tash_wired = check_report(board, layers, tashkeel=tash_good)
    assert tash_wired["passed"] and tash_wired["errors"] == 0
    tash_wired_bad = check_report(board, layers, tashkeel=tash_bad)
    assert not tash_wired_bad["passed"] \
        and tash_wired_bad["errors"] == 6
    assert all(f["rule"] == "tashkeel"
               for f in tash_wired_bad["findings"])
    tash_reports = {
        "good": tashkeel_report(tash_good["plan"]),
        "bad": tashkeel_report(tash_bad["plan"]),
    }
    tashkeel_report_path = os.path.join(
        OUT_DIR, "tashkeel_report.json")
    with open(tashkeel_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(tash_reports, fh, indent=2, ensure_ascii=False)
    print("tashkeel report:", tashkeel_report_path)
    tash_sheet = _draw_tashkeel_sheet(tash_good, tash_bad)
    tashkeel_sheet_path = os.path.join(
        OUT_DIR, "tashkeel_sheet.png")
    tash_sheet.save(tashkeel_sheet_path)
    # Section 26: three-check-in contract — the good dua reel
    # approved story, look and storyboard in order (0 findings);
    # the bad piece plants nine errors: a beat gap, an untitled
    # beat, an unchecked fact, too few look frames with no
    # thumbs-up, and four key-frame errors.
    check_good = good_checkin()
    check_bad = bad_checkin()
    print(checkin_text(check_good["plan"]))
    print()
    print(checkin_text(check_bad["plan"]))
    assert checkin_check(check_good["plan"])["ok"] is True
    assert checkin_check(check_good["plan"])["warnings"] == 0
    assert checkin_check(check_good["plan"])["approved_gates"] == 3
    assert checkin_check(check_good["plan"])["beats"] == 3
    bad_check_result = checkin_check(check_bad["plan"])
    assert bad_check_result["errors"] == 9
    assert {f["code"] for f in bad_check_result["findings"]} == \
        {"checkin-beat-gap", "checkin-beat-no-title",
         "checkin-unapproved-fact", "checkin-too-few-frames",
         "checkin-frame-unapproved", "checkin-keyframe-missing",
         "checkin-keyframe-no-sound",
         "checkin-keyframe-no-transition",
         "checkin-keyframe-unknown-beat"}
    check_wired = check_report(board, layers, checkin=check_good)
    assert check_wired["passed"] and check_wired["errors"] == 0
    check_wired_bad = check_report(board, layers, checkin=check_bad)
    assert not check_wired_bad["passed"] \
        and check_wired_bad["errors"] == 9
    assert all(f["rule"] == "checkin"
               for f in check_wired_bad["findings"])
    check_reports = {
        "good": checkin_report(check_good["plan"]),
        "bad": checkin_report(check_bad["plan"]),
    }
    checkin_report_path = os.path.join(
        OUT_DIR, "checkin_report.json")
    with open(checkin_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(check_reports, fh, indent=2, ensure_ascii=False)
    print("checkin report:", checkin_report_path)
    check_sheet = _draw_checkin_sheet(check_good, check_bad)
    checkin_sheet_path = os.path.join(
        OUT_DIR, "checkin_sheet.png")
    check_sheet.save(checkin_sheet_path)
    # Section 27: lyric alignment — align-then-render with
    # placed-not-aligned honesty. The good dua lyric aligns every
    # word (one placed word honestly reported, filling steadily);
    # the bad lyric plants five errors (placed per-word fill,
    # even-split placed timing, missing source, zero duration,
    # overlap) plus one all-placed warning.
    align_good = good_lyric_align()
    align_bad = bad_lyric_align()
    print(lyric_align_text(align_good["plan"]))
    print()
    print(lyric_align_text(align_bad["plan"]))
    assert lyric_align_check(align_good["plan"])["ok"] is True
    assert lyric_align_check(align_good["plan"])["warnings"] == 0
    assert lyric_align_check(align_good["plan"])["placed"] == 1
    assert lyric_align_check(align_good["plan"])["words"] == 6
    frame_good = lyric_fill_frame(align_good["plan"], 0, 1.0)
    assert frame_good["words"][0]["state"] == "lifted"
    assert frame_good["words"][0]["fill"] == 1.0
    assert frame_good["words"][0]["lift_px"] == 12.0
    assert frame_good["words"][1]["state"] == "filling"
    assert abs(frame_good["words"][1]["fill"] - 0.1429) < 0.001
    frame_placed = lyric_fill_frame(align_good["plan"], 1, 1.0)
    assert frame_placed["words"][1]["state"] == "steady"
    assert abs(frame_placed["words"][1]["fill"] - 0.7143) < 0.001
    assert frame_placed["words"][1]["lift_px"] == 0.0
    bad_align_result = lyric_align_check(align_bad["plan"])
    assert bad_align_result["errors"] == 5
    assert bad_align_result["warnings"] == 1
    assert {f["code"] for f in bad_align_result["findings"]} == \
        {"lyric_align-even-split-placed",
         "lyric_align-placed-per-word-fill",
         "lyric_align-missing-source",
         "lyric_align-bad-duration",
         "lyric_align-overlap",
         "lyric_align-all-placed"}
    try:
        lyric_fill_frame(align_bad["plan"], 0, 1.0)
    except ValueError:
        pass
    else:
        raise AssertionError("frame must refuse a bad plan")
    align_wired = check_report(board, layers, lyric_align=align_good)
    assert align_wired["passed"] and align_wired["errors"] == 0
    align_wired_bad = check_report(board, layers,
                                   lyric_align=align_bad)
    assert not align_wired_bad["passed"] \
        and align_wired_bad["errors"] == 5
    assert all(f["rule"] == "lyric_align"
               for f in align_wired_bad["findings"])
    # Section 28: the 12 principles of animation — a shot ships
    # only when every principle it claims is honoured. The good leap
    # anticipates, arcs, squashes volume-preserving with follow-
    # through, and keeps the scarf secondary; the bad shot plants
    # thirteen errors (no anticipation, no method, linear ease,
    # straight path, too-fast duration, doubled volume, heavy faster
    # than light, two focuses in one beat) plus one missing-appeal
    # warning.
    principles_good = good_motion_principles()
    principles_bad = bad_motion_principles()
    print(motion_principles_text(principles_good["plan"]))
    print()
    print(motion_principles_text(principles_bad["plan"]))
    assert motion_principles_check(
        principles_good["plan"])["ok"] is True
    assert motion_principles_check(
        principles_good["plan"])["warnings"] == 0
    assert motion_principles_check(
        principles_good["plan"])["moves"] == 3
    assert motion_principles_check(
        principles_good["plan"])["beats"] == 2
    bad_principles_result = motion_principles_check(
        principles_bad["plan"])
    assert bad_principles_result["errors"] == 13
    assert bad_principles_result["warnings"] == 1
    assert {f["code"] for f in bad_principles_result["findings"]} == \
        {"principle-no-anticipation", "principle-no-method",
         "principle-linear-ease", "principle-straight-path",
         "principle-timing", "principle-squash-volume",
         "principle-staging", "principle-timing-mass",
         "principle-no-appeal"}
    principles_wired = check_report(
        board, layers, motion_principles=principles_good)
    assert principles_wired["passed"] \
        and principles_wired["errors"] == 0
    principles_wired_bad = check_report(
        board, layers, motion_principles=principles_bad)
    assert not principles_wired_bad["passed"] \
        and principles_wired_bad["errors"] == 13
    assert all(f["rule"] == "motion_principles"
               for f in principles_wired_bad["findings"])
    principles_reports = {
        "good": motion_principles_report(principles_good["plan"]),
        "bad": motion_principles_report(principles_bad["plan"]),
    }
    motion_principles_report_path = os.path.join(
        OUT_DIR, "motion_principles_report.json")
    with open(motion_principles_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(principles_reports, fh, indent=2, ensure_ascii=False)
    print("motion principles report:", motion_principles_report_path)
    principles_sheet = _draw_motion_principles_sheet(
        principles_good, principles_bad)
    motion_principles_sheet_path = os.path.join(
        OUT_DIR, "motion_principles_sheet.png")
    principles_sheet.save(motion_principles_sheet_path)
    # Section 29: the six-beat story template — a short film ships
    # only when all six beats are present exactly once in order,
    # every beat names its action, come-in starts at 0.0 s and
    # aftermath ends at the duration, sequential beats abut, the
    # result overlaps the action and the aftermath overlaps the
    # leave. The good dua short is clean; the bad one plants seven
    # errors (late start, no action, short main action, no overlap,
    # dead gap, missing aftermath, unknown beat) plus one short-beat
    # warning.
    six_good = good_six_beat()
    six_bad = bad_six_beat()
    print(six_beat_text(six_good["plan"]))
    print()
    print(six_beat_text(six_bad["plan"]))
    assert six_beat_check(six_good["plan"])["ok"] is True
    assert six_beat_check(six_good["plan"])["warnings"] == 0
    assert six_beat_check(six_good["plan"])["beats"] == 6
    assert six_beat_check(six_good["plan"])["duration"] == 6.0
    bad_six_result = six_beat_check(six_bad["plan"])
    assert bad_six_result["errors"] == 7
    assert bad_six_result["warnings"] == 1
    assert {f["code"] for f in bad_six_result["findings"]} == \
        {"six-beat-gap", "six-beat-no-action",
         "six-beat-main-action-short", "six-beat-no-overlap",
         "six-beat-missing-beat", "six-beat-unknown-beat",
         "six-beat-short-beat"}
    six_wired = check_report(board, layers, six_beat=six_good)
    assert six_wired["passed"] and six_wired["errors"] == 0
    six_wired_bad = check_report(board, layers, six_beat=six_bad)
    assert not six_wired_bad["passed"] \
        and six_wired_bad["errors"] == 7
    assert all(f["rule"] == "six_beat"
               for f in six_wired_bad["findings"])
    six_reports = {
        "good": six_beat_report(six_good["plan"]),
        "bad": six_beat_report(six_bad["plan"]),
    }
    six_beat_report_path = os.path.join(
        OUT_DIR, "six_beat_report.json")
    with open(six_beat_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(six_reports, fh, indent=2, ensure_ascii=False)
    print("six-beat report:", six_beat_report_path)
    six_sheet = _draw_six_beat_sheet(six_good, six_bad)
    six_beat_sheet_path = os.path.join(
        OUT_DIR, "six_beat_sheet.png")
    six_sheet.save(six_beat_sheet_path)
    # Section 30: the 39-style crosswalk — a film ships only when
    # every style it uses is one of the 39 catalogue slugs, each
    # appears once, the one primary style is declared and listed,
    # and every new style carries a recipe note. The good dua short
    # uses chalkboard + watercolour (both covered); the bad one
    # plants four errors (unknown style, duplicate, new style
    # without a recipe, no primary); a third case ships with one
    # warning — a new primary with a written recipe.
    cross_good = good_style_crosswalk()
    cross_bad = bad_style_crosswalk()
    cross_warn = warn_style_crosswalk()
    print(style_crosswalk_text(cross_good["plan"]))
    print()
    print(style_crosswalk_text(cross_bad["plan"]))
    print()
    print(style_crosswalk_text(cross_warn["plan"]))
    cross_good_result = style_crosswalk_check(cross_good["plan"])
    assert cross_good_result["ok"] is True
    assert cross_good_result["warnings"] == 0
    assert (cross_good_result["coverage"]["total"],
            cross_good_result["coverage"]["covered"],
            cross_good_result["coverage"]["partial"],
            cross_good_result["coverage"]["new"]) == (39, 9, 11, 19)
    bad_cross_result = style_crosswalk_check(cross_bad["plan"])
    assert bad_cross_result["errors"] == 4
    assert bad_cross_result["warnings"] == 0
    assert {f["code"] for f in bad_cross_result["findings"]} == \
        {"style-crosswalk-unknown-style",
         "style-crosswalk-duplicate-style",
         "style-crosswalk-new-no-recipe",
         "style-crosswalk-no-primary"}
    warn_cross_result = style_crosswalk_check(cross_warn["plan"])
    assert warn_cross_result["ok"] is True
    assert warn_cross_result["warnings"] == 1
    assert warn_cross_result["findings"][0]["code"] == \
        "style-crosswalk-primary-new"
    cross_wired = check_report(board, layers,
                               style_crosswalk=cross_good)
    assert cross_wired["passed"] and cross_wired["errors"] == 0
    cross_wired_bad = check_report(board, layers,
                                   style_crosswalk=cross_bad)
    assert not cross_wired_bad["passed"] \
        and cross_wired_bad["errors"] == 4
    assert all(f["rule"] == "style_crosswalk"
               for f in cross_wired_bad["findings"])
    cross_reports = {
        "good": style_crosswalk_report(cross_good["plan"]),
        "bad": style_crosswalk_report(cross_bad["plan"]),
        "warn": style_crosswalk_report(cross_warn["plan"]),
    }
    cross_report_path = os.path.join(
        OUT_DIR, "style_crosswalk_report.json")
    with open(cross_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(cross_reports, fh, indent=2, ensure_ascii=False)
    print("style crosswalk report:", cross_report_path)
    cross_sheet = _draw_style_crosswalk_sheet(cross_good, cross_bad)
    cross_sheet_path = os.path.join(
        OUT_DIR, "style_crosswalk_sheet.png")
    cross_sheet.save(cross_sheet_path)
    # Section 31: the 17-move + 10-transition catalogue — a film
    # ships only when every move is one of the 17 kinds with its
    # parameters in range and inside its shot, no two scale moves /
    # two focus moves / freeze-frame overlap, and every transition
    # is one of the 10 kinds lasting 0.1-2.0 s into a next shot.
    # The good dua line uses a push-in + handheld and a rack-focus
    # (all rendered); the bad one plants seven errors and two
    # warnings; a third case ships with two warnings — a partial
    # dolly-zoom and a recipe-only whip transition.
    cam_good = good_camera_moves()
    cam_bad = bad_camera_moves()
    cam_warn = warn_camera_moves()
    print(camera_moves_text(cam_good["plan"]))
    print()
    print(camera_moves_text(cam_bad["plan"]))
    print()
    print(camera_moves_text(cam_warn["plan"]))
    cam_good_result = camera_moves_check(cam_good["plan"])
    assert cam_good_result["ok"] is True
    assert cam_good_result["warnings"] == 0
    assert (cam_good_result["coverage"]["total"],
            cam_good_result["coverage"]["rendered"],
            cam_good_result["coverage"]["partial"],
            cam_good_result["coverage"]["recipe"]) == (17, 12, 2, 3)
    bad_cam_result = camera_moves_check(cam_bad["plan"])
    assert bad_cam_result["errors"] == 7
    assert bad_cam_result["warnings"] == 2
    assert {f["code"] for f in bad_cam_result["findings"]
            if f["severity"] == "error"} == {
        "camera-move-unknown-kind",
        "camera-move-param-out-of-range",
        "camera-move-conflict",
        "camera-transition-unknown-kind",
        "camera-transition-duration",
        "camera-transition-no-next"}
    warn_cam_result = camera_moves_check(cam_warn["plan"])
    assert warn_cam_result["ok"] is True
    assert warn_cam_result["warnings"] == 2
    assert [f["code"] for f in warn_cam_result["findings"]] == [
        "camera-move-partial-render", "camera-transition-recipe-only"]
    cam_wired = check_report(board, layers,
                             camera_moves=cam_good)
    assert cam_wired["passed"] and cam_wired["errors"] == 0
    cam_wired_bad = check_report(board, layers,
                                 camera_moves=cam_bad)
    assert not cam_wired_bad["passed"] \
        and cam_wired_bad["errors"] == 7
    assert all(f["rule"] == "camera_moves"
               for f in cam_wired_bad["findings"])
    cam_reports = {
        "good": camera_moves_report(cam_good["plan"]),
        "bad": camera_moves_report(cam_bad["plan"]),
        "warn": camera_moves_report(cam_warn["plan"]),
    }
    cam_report_path = os.path.join(
        OUT_DIR, "camera_moves_report.json")
    with open(cam_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(cam_reports, fh, indent=2, ensure_ascii=False)
    print("camera moves report:", cam_report_path)
    cam_sheet = _draw_camera_moves_sheet(cam_good, cam_bad)
    cam_sheet_path = os.path.join(
        OUT_DIR, "camera_moves_sheet.png")
    cam_sheet.save(cam_sheet_path)
    # Section 32: the single-source-of-truth manifest — a film ships
    # only when its versioned project manifest names every shot, text
    # clip and export setting, shots abut, generated shots name a
    # template and layers, agent edits are snapshotted, and the latest
    # snapshot matches the project version and the current hash. The
    # good dua manifest ships clean; the bad one plants eighteen
    # errors; a third case ships with two warnings — a declared
    # no-word-times clip and a -13 LUFS export target.
    truth_good = good_project_truth()
    truth_bad = bad_project_truth()
    truth_warn = warn_project_truth()
    print(project_truth_text(truth_good["plan"]))
    print()
    print(project_truth_text(truth_bad["plan"]))
    print()
    print(project_truth_text(truth_warn["plan"]))
    truth_good_result = project_truth_check(truth_good["plan"])
    assert truth_good_result["ok"] is True
    assert truth_good_result["warnings"] == 0
    assert (truth_good_result["coverage"]["total"],
            truth_good_result["coverage"]["enforced"]) == (6, 6)
    bad_truth_result = project_truth_check(truth_bad["plan"])
    assert bad_truth_result["errors"] == 18
    assert bad_truth_result["warnings"] == 0
    assert {f["code"] for f in bad_truth_result["findings"]} == {
        "project-truth-no-name",
        "project-truth-bad-version",
        "project-truth-duplicate-shot-id",
        "project-truth-generated-no-template",
        "project-truth-generated-no-layers",
        "project-truth-shot-no-source",
        "project-truth-shot-bad-kind",
        "project-truth-shot-overlap",
        "project-truth-shot-gap",
        "project-truth-snapshot-bad-hash",
        "project-truth-snapshot-not-increasing",
        "project-truth-snapshot-stale",
        "project-truth-hash-mismatch",
        "project-truth-agent-edit-no-snapshot",
        "project-truth-text-no-shot",
        "project-truth-word-bad-span",
        "project-truth-export-no-format",
        "project-truth-export-no-loudness"}
    warn_truth_result = project_truth_check(truth_warn["plan"])
    assert warn_truth_result["ok"] is True
    assert warn_truth_result["warnings"] == 2
    assert [f["code"] for f in warn_truth_result["findings"]] == [
        "project-truth-text-no-word-times",
        "project-truth-loudness-outside"]
    truth_wired = check_report(board, layers,
                               project_truth=truth_good)
    assert truth_wired["passed"] and truth_wired["errors"] == 0
    truth_wired_bad = check_report(board, layers,
                                   project_truth=truth_bad)
    assert not truth_wired_bad["passed"] \
        and truth_wired_bad["errors"] == 18
    assert all(f["rule"] == "project_truth"
               for f in truth_wired_bad["findings"])
    truth_reports = {
        "good": project_truth_report(truth_good["plan"]),
        "bad": project_truth_report(truth_bad["plan"]),
        "warn": project_truth_report(truth_warn["plan"]),
    }
    truth_report_path = os.path.join(
        OUT_DIR, "project_truth_report.json")
    with open(truth_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(truth_reports, fh, indent=2, ensure_ascii=False)
    print("project truth report:", truth_report_path)
    truth_sheet = _draw_project_truth_sheet(truth_good, truth_bad)
    truth_sheet_path = os.path.join(
        OUT_DIR, "project_truth_sheet.png")
    truth_sheet.save(truth_sheet_path)
    # Section 33: the lyric story contract + look gate — a lyric video
    # ships only when its story.json names every word with its own
    # start/end inside its chunk, highlights and squiggles name real
    # words, events are known kinds inside their chunk, zoom windows
    # sit inside the film, typing follows each word's own timing
    # (never an even spread), and the final render passes the look
    # gate — 6 stills, an 8 s preview, approved. The good dua story
    # ships clean; the bad one plants seventeen errors; a third case
    # ships with three warnings — no preset, a 0.05 s word, and a
    # look sheet not rendered yet.
    story_good = good_lyric_story()
    story_bad = bad_lyric_story()
    story_warn = warn_lyric_story()
    print(lyric_story_text(story_good["plan"]))
    print()
    print(lyric_story_text(story_bad["plan"]))
    print()
    print(lyric_story_text(story_warn["plan"]))
    story_good_result = lyric_story_check(story_good["plan"])
    assert story_good_result["ok"] is True
    assert story_good_result["warnings"] == 0
    assert (story_good_result["coverage"]["total"],
            story_good_result["coverage"]["enforced"]) == (6, 6)
    bad_story_result = lyric_story_check(story_bad["plan"])
    assert bad_story_result["errors"] == 17
    assert bad_story_result["warnings"] == 0
    assert {f["code"] for f in bad_story_result["findings"]} == {
        "lyric-story-no-title",
        "lyric-story-unknown-preset",
        "lyric-story-word-overlap",
        "lyric-story-word-bad-span",
        "lyric-story-word-no-id",
        "lyric-story-highlight-unknown-word",
        "lyric-story-squiggle-unknown-word",
        "lyric-story-event-unknown-kind",
        "lyric-story-event-outside",
        "lyric-story-zoom-outside",
        "lyric-story-zoom-overlap",
        "lyric-story-typing-even-spread",
        "lyric-story-chunk-no-words",
        "lyric-story-chunk-overlap",
        "lyric-story-chunk-outside",
        "lyric-story-style-unknown-key",
        "lyric-story-look-missing"}
    warn_story_result = lyric_story_check(story_warn["plan"])
    assert warn_story_result["ok"] is True
    assert warn_story_result["warnings"] == 3
    assert [f["code"] for f in warn_story_result["findings"]] == [
        "lyric-story-preset-default",
        "lyric-story-word-very-short",
        "lyric-story-look-pending"]
    story_wired = check_report(board, layers,
                               lyric_story=story_good)
    assert story_wired["passed"] and story_wired["errors"] == 0
    story_wired_bad = check_report(board, layers,
                                   lyric_story=story_bad)
    assert not story_wired_bad["passed"] \
        and story_wired_bad["errors"] == 17
    assert all(f["rule"] == "lyric_story"
               for f in story_wired_bad["findings"])
    story_reports = {
        "good": lyric_story_report(story_good["plan"]),
        "bad": lyric_story_report(story_bad["plan"]),
        "warn": lyric_story_report(story_warn["plan"]),
    }
    story_report_path = os.path.join(
        OUT_DIR, "lyric_story_report.json")
    with open(story_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(story_reports, fh, indent=2, ensure_ascii=False)
    print("lyric story report:", story_report_path)
    story_sheet = _draw_lyric_story_sheet(story_good, story_bad)
    story_sheet_path = os.path.join(
        OUT_DIR, "lyric_story_sheet.png")
    story_sheet.save(story_sheet_path)
    # Section 34: the film publish gate (kanvis-video model) — a
    # rendered film publishes only when the auto checks pass AND a
    # human approved the final render: the master declares its
    # container, resolution, fps and duration, audio tracks are
    # present with loudness in -16..-14 LUFS, every asset names a
    # licence, spoken words have captions inside the film, and every
    # blocked finding from the other gates is fixed or waived with
    # a reason. The good dua reel ships clean; the bad one plants
    # twelve errors and one warning; a third case ships with two
    # warnings — -13 LUFS audio and an approved review with no
    # reviewer named.
    gate_good = good_film_publish_gate()
    gate_bad = bad_film_publish_gate()
    gate_warn = warn_film_publish_gate()
    print(film_publish_gate_text(gate_good["plan"]))
    print()
    print(film_publish_gate_text(gate_bad["plan"]))
    print()
    print(film_publish_gate_text(gate_warn["plan"]))
    gate_good_result = film_publish_gate_check(gate_good["plan"])
    assert gate_good_result["ok"] is True
    assert gate_good_result["warnings"] == 0
    assert gate_good_result["publish_ready"] is True
    assert (gate_good_result["coverage"]["total"],
            gate_good_result["coverage"]["enforced"]) == (6, 6)
    bad_gate_result = film_publish_gate_check(gate_bad["plan"])
    assert bad_gate_result["errors"] == 12
    assert bad_gate_result["warnings"] == 1
    assert bad_gate_result["publish_ready"] is False
    assert {f["code"] for f in bad_gate_result["findings"]} == {
        "publish-no-title",
        "publish-bad-duration",
        "publish-bad-aspect",
        "publish-bad-fps",
        "publish-bad-container",
        "publish-no-audio",
        "publish-asset-blocked-licence",
        "publish-asset-no-licence",
        "publish-asset-no-source",
        "publish-words-no-captions",
        "publish-visual-missing",
        "publish-unresolved-finding",
        "publish-waiver-unknown-code"}
    warn_gate_result = film_publish_gate_check(gate_warn["plan"])
    assert warn_gate_result["ok"] is True
    assert warn_gate_result["warnings"] == 2
    assert warn_gate_result["publish_ready"] is True
    assert [f["code"] for f in warn_gate_result["findings"]] == [
        "publish-loudness-outside",
        "publish-visual-no-reviewer"]
    gate_wired = check_report(board, layers,
                              publish_gate=gate_good)
    assert gate_wired["passed"] and gate_wired["errors"] == 0
    gate_wired_bad = check_report(board, layers,
                                  publish_gate=gate_bad)
    assert not gate_wired_bad["passed"] \
        and gate_wired_bad["errors"] == 12
    assert all(f["rule"] == "publish_gate"
               for f in gate_wired_bad["findings"])
    gate_reports = {
        "good": film_publish_gate_report(gate_good["plan"]),
        "bad": film_publish_gate_report(gate_bad["plan"]),
        "warn": film_publish_gate_report(gate_warn["plan"]),
    }
    gate_report_path = os.path.join(
        OUT_DIR, "film_publish_gate_report.json")
    with open(gate_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(gate_reports, fh, indent=2, ensure_ascii=False)
    print("publish gate report:", gate_report_path)
    gate_sheet = _draw_film_publish_gate_sheet(gate_good, gate_bad)
    gate_sheet_path = os.path.join(
        OUT_DIR, "film_publish_gate_sheet.png")
    gate_sheet.save(gate_sheet_path)
    # Section 35: the motif review gate (WeftCut model) — a film
    # ships only when its code-written overlays are declared
    # motifs with known kinds, spans inside the film and
    # deterministic renders, custom motifs carry a recipe, agent
    # edits start from a restore checkpoint with every change
    # listed, the timeline diff is approved or reverted, no open
    # or outdated tack ships, and a human approved the motif
    # render and the diff. The good dua reel ships clean; the bad
    # one plants seventeen errors and one warning; a third case
    # ships with two warnings — an approved diff with no reviewer
    # named and an answered-but-unresolved tack.
    motif_good = good_motif_review()
    motif_bad = bad_motif_review()
    motif_warn = warn_motif_review()
    print(motif_review_text(motif_good["plan"]))
    print()
    print(motif_review_text(motif_bad["plan"]))
    print()
    print(motif_review_text(motif_warn["plan"]))
    motif_good_result = motif_review_check(motif_good["plan"])
    assert motif_good_result["ok"] is True
    assert motif_good_result["warnings"] == 0
    assert motif_good_result["ship_ready"] is True
    assert (motif_good_result["coverage"]["total"],
            motif_good_result["coverage"]["enforced"]) == (6, 6)
    bad_motif_result = motif_review_check(motif_bad["plan"])
    assert bad_motif_result["errors"] == 17
    assert bad_motif_result["warnings"] == 1
    assert bad_motif_result["ship_ready"] is False
    assert {f["code"] for f in bad_motif_result["findings"]} == {
        "motif-unknown-kind",
        "motif-duplicate-name",
        "motif-bad-span",
        "motif-outside-film",
        "motif-not-deterministic",
        "motif-custom-no-recipe",
        "motif-diff-no-checkpoint",
        "motif-diff-unknown-kind",
        "motif-diff-bad-span",
        "motif-diff-outside",
        "motif-diff-no-detail",
        "motif-diff-undecided",
        "motif-tack-open",
        "motif-tack-outdated",
        "motif-tack-bad-span",
        "motif-tack-unknown-status",
        "motif-review-missing",
        "motif-tack-unresolved"}
    warn_motif_result = motif_review_check(motif_warn["plan"])
    assert warn_motif_result["ok"] is True
    assert warn_motif_result["warnings"] == 2
    assert warn_motif_result["ship_ready"] is True
    assert [f["code"] for f in warn_motif_result["findings"]] == [
        "motif-diff-no-reviewer",
        "motif-tack-unresolved"]
    motif_wired = check_report(board, layers,
                               motif_review=motif_good)
    assert motif_wired["passed"] and motif_wired["errors"] == 0
    motif_wired_bad = check_report(board, layers,
                                   motif_review=motif_bad)
    assert not motif_wired_bad["passed"] \
        and motif_wired_bad["errors"] == 17
    assert all(f["rule"] == "motif_review"
               for f in motif_wired_bad["findings"])
    motif_reports = {
        "good": motif_review_report(motif_good["plan"]),
        "bad": motif_review_report(motif_bad["plan"]),
        "warn": motif_review_report(motif_warn["plan"]),
    }
    motif_report_path = os.path.join(
        OUT_DIR, "film_motif_review_report.json")
    with open(motif_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(motif_reports, fh, indent=2, ensure_ascii=False)
    print("motif review report:", motif_report_path)
    motif_sheet = _draw_motif_review_sheet(motif_good, motif_bad)
    motif_sheet_path = os.path.join(
        OUT_DIR, "film_motif_review_sheet.png")
    motif_sheet.save(motif_sheet_path)
    # Section 36: the ship delivery gate (Orkas-VideoStudio model)
    # — a delivery ships only when the file is measured from the
    # actual MP4 and matches the declaration, loudness sits in
    # -16..-14 LUFS, every narration cue is covered, frames from
    # the actual MP4 were looked at by a human, the version is a
    # new immutable one built after the latest change, and any
    # remaining finding was accepted with its exact code and a
    # reason. The good dua reel ships clean; the bad one plants
    # twelve errors; a third case ships with one warning — a
    # loudness finding accepted with its exact code and reason,
    # and an approved review with no reviewer named.
    ship_good = good_ship_gate()
    ship_bad = bad_ship_gate()
    ship_warn = warn_ship_gate()
    print(ship_gate_text(ship_good["plan"]))
    print()
    print(ship_gate_text(ship_bad["plan"]))
    print()
    print(ship_gate_text(ship_warn["plan"]))
    ship_good_result = ship_gate_check(ship_good["plan"])
    assert ship_good_result["ok"] is True
    assert ship_good_result["warnings"] == 0
    assert ship_good_result["ship_ready"] is True
    assert (ship_good_result["coverage"]["total"],
            ship_good_result["coverage"]["enforced"]) == (6, 6)
    bad_ship_result = ship_gate_check(ship_bad["plan"])
    assert bad_ship_result["errors"] == 12
    assert bad_ship_result["warnings"] == 0
    assert bad_ship_result["ship_ready"] is False
    assert {f["code"] for f in bad_ship_result["findings"]} == {
        "ship-declared-mismatch",
        "ship-no-audio",
        "ship-narration-uncovered",
        "ship-narration-coverage-low",
        "ship-frames-not-returned",
        "ship-visual-not-checked",
        "ship-stale-render",
        "ship-version-not-increased",
        "ship-overwrites-previous",
        "ship-accept-no-reason",
        "ship-accept-unknown-code"}
    warn_ship_result = ship_gate_check(ship_warn["plan"])
    assert warn_ship_result["ok"] is True
    assert warn_ship_result["warnings"] == 1
    assert warn_ship_result["ship_ready"] is True
    assert warn_ship_result["waived"] == [
        "ship-loudness-out-of-range"]
    assert [f["code"] for f in warn_ship_result["findings"]] == [
        "ship-visual-no-reviewer"]
    ship_wired = check_report(board, layers,
                              ship_gate=ship_good)
    assert ship_wired["passed"] and ship_wired["errors"] == 0
    ship_wired_bad = check_report(board, layers,
                                  ship_gate=ship_bad)
    assert not ship_wired_bad["passed"] \
        and ship_wired_bad["errors"] == 12
    assert all(f["rule"] == "ship_gate"
               for f in ship_wired_bad["findings"])
    ship_reports = {
        "good": ship_gate_report(ship_good["plan"]),
        "bad": ship_gate_report(ship_bad["plan"]),
        "warn": ship_gate_report(ship_warn["plan"]),
    }
    ship_report_path = os.path.join(
        OUT_DIR, "film_ship_gate_report.json")
    with open(ship_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(ship_reports, fh, indent=2, ensure_ascii=False)
    print("ship gate report:", ship_report_path)
    ship_sheet = _draw_ship_gate_sheet(ship_good, ship_bad)
    ship_sheet_path = os.path.join(
        OUT_DIR, "film_ship_gate_sheet.png")
    ship_sheet.save(ship_sheet_path)
    # Section 37: the export check gate (script2film model) — an
    # export uploads only when audio and video agree in length,
    # no black frames sit inside, loudness and peak are in range,
    # every declared SFX is really in the mix, the film is newer
    # than its inputs, the recorded SHA-256 matches the file, the
    # per-beat sheet holds the first and last frame of every beat
    # and was read and approved by a human. The good dua reel v3
    # export ships clean; the bad one plants thirteen errors and
    # three taste warnings; a third case ships with two warnings —
    # a loudness finding accepted with its exact code and reason,
    # an approved sheet with no reviewer named, and a 6.0 s
    # opening hold that never blocks.
    export_good = good_export_check()
    export_bad = bad_export_check()
    export_warn = warn_export_check()
    print(export_check_text(export_good["plan"]))
    print()
    print(export_check_text(export_bad["plan"]))
    print()
    print(export_check_text(export_warn["plan"]))
    export_good_result = export_check_check(export_good["plan"])
    assert export_good_result["ok"] is True
    assert export_good_result["warnings"] == 0
    assert export_good_result["export_ready"] is True
    assert (export_good_result["coverage"]["total"],
            export_good_result["coverage"]["enforced"]) == (8, 8)
    bad_export_result = export_check_check(export_bad["plan"])
    assert bad_export_result["errors"] == 13
    assert bad_export_result["warnings"] == 3
    assert bad_export_result["export_ready"] is False
    assert {f["code"] for f in bad_export_result["findings"]} == {
        "export-av-length-mismatch",
        "export-black-frames",
        "export-loudness-out-of-range",
        "export-true-peak-high",
        "export-sfx-missing",
        "export-stale-film",
        "export-checksum-mismatch",
        "export-beat-missing-frame",
        "export-sheet-not-read",
        "export-sheet-not-approved",
        "export-taste-opening-hold",
        "export-taste-generated-share",
        "export-taste-too-close",
        "export-accept-no-reason",
        "export-accept-unknown-code"}
    warn_export_result = export_check_check(export_warn["plan"])
    assert warn_export_result["ok"] is True
    assert warn_export_result["warnings"] == 2
    assert warn_export_result["export_ready"] is True
    assert warn_export_result["waived"] == [
        "export-loudness-out-of-range"]
    assert [f["code"] for f in warn_export_result["findings"]] == [
        "export-sheet-no-reviewer",
        "export-taste-opening-hold"]
    export_wired = check_report(board, layers,
                                export_check=export_good)
    assert export_wired["passed"] and export_wired["errors"] == 0
    export_wired_bad = check_report(board, layers,
                                    export_check=export_bad)
    assert not export_wired_bad["passed"] \
        and export_wired_bad["errors"] == 13
    assert all(f["rule"] == "export_check"
               for f in export_wired_bad["findings"])
    export_reports = {
        "good": export_check_report(export_good["plan"]),
        "bad": export_check_report(export_bad["plan"]),
        "warn": export_check_report(export_warn["plan"]),
    }
    export_report_path = os.path.join(
        OUT_DIR, "film_export_check_report.json")
    with open(export_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(export_reports, fh, indent=2, ensure_ascii=False)
    print("export check report:", export_report_path)
    export_sheet = _draw_export_check_sheet(export_good,
                                            export_bad)
    export_sheet_path = os.path.join(
        OUT_DIR, "film_export_check_sheet.png")
    export_sheet.save(export_sheet_path)
    # Section 38: the two-view agreement gate (video2rig model) —
    # a character motion is accepted only when its front and side
    # readings draw the same joint angles, the whole-clip RMS sits
    # within 3 deg, the worst bone is named, a failed take was
    # regenerated, and a human approved the review film. The good
    # wolf gallop ships clean; the bad one plants nine errors and
    # one warning; a third case ships with two warnings — one bone
    # at 6 deg and an approved review with no reviewer named.
    two_view_good = good_two_view_agreement()
    two_view_bad = bad_two_view_agreement()
    two_view_warn = warn_two_view_agreement()
    print(two_view_agreement_text(two_view_good["plan"]))
    print()
    print(two_view_agreement_text(two_view_bad["plan"]))
    print()
    print(two_view_agreement_text(two_view_warn["plan"]))
    two_view_good_result = two_view_agreement_check(
        two_view_good["plan"])
    assert two_view_good_result["ok"] is True
    assert two_view_good_result["warnings"] == 0
    assert two_view_good_result["motion_ready"] is True
    assert (two_view_good_result["coverage"]["total"],
            two_view_good_result["coverage"]["enforced"]) == (6, 6)
    bad_two_view_result = two_view_agreement_check(
        two_view_bad["plan"])
    assert bad_two_view_result["errors"] == 9
    assert bad_two_view_result["warnings"] == 1
    assert bad_two_view_result["motion_ready"] is False
    assert {f["code"] for f in bad_two_view_result["findings"]} == {
        "two-view-frame-mismatch",
        "two-view-bone-mismatch",
        "two-view-bone-disagreement",
        "two-view-bone-warning",
        "two-view-rms-high",
        "two-view-no-review-film",
        "two-view-fail-not-regenerated",
        "two-view-accept-no-reason",
        "two-view-accept-unknown-code"}
    warn_two_view_result = two_view_agreement_check(
        two_view_warn["plan"])
    assert warn_two_view_result["ok"] is True
    assert warn_two_view_result["warnings"] == 2
    assert warn_two_view_result["motion_ready"] is True
    assert warn_two_view_result["waived"] == []
    assert [f["code"] for f in warn_two_view_result["findings"]] == [
        "two-view-bone-warning", "two-view-review-no-reviewer"]
    two_view_wired = check_report(board, layers,
                                  two_view_agreement=two_view_good)
    assert two_view_wired["passed"] and two_view_wired["errors"] == 0
    two_view_wired_bad = check_report(board, layers,
                                      two_view_agreement=two_view_bad)
    assert not two_view_wired_bad["passed"] \
        and two_view_wired_bad["errors"] == 9
    assert all(f["rule"] == "two_view_agreement"
               for f in two_view_wired_bad["findings"])
    two_view_reports = {
        "good": two_view_agreement_report(two_view_good["plan"]),
        "bad": two_view_agreement_report(two_view_bad["plan"]),
        "warn": two_view_agreement_report(two_view_warn["plan"]),
    }
    two_view_report_path = os.path.join(
        OUT_DIR, "film_two_view_agreement_report.json")
    with open(two_view_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(two_view_reports, fh, indent=2, ensure_ascii=False)
    print("two-view agreement report:", two_view_report_path)
    two_view_sheet = _draw_two_view_sheet(two_view_good,
                                          two_view_bad)
    two_view_sheet_path = os.path.join(
        OUT_DIR, "film_two_view_agreement_sheet.png")
    two_view_sheet.save(two_view_sheet_path)
    # Section 39: the style-kit review gate (drawn-by-code model) —
    # a rendered film is accepted only when its declared style kit
    # is a known Pen kit with typography and motion rules, every
    # colour measured in the render sits in the kit palette within
    # 12 RGB units, every text role uses the kit font, the measured
    # motion follows the kit rules, the critique names what to
    # change per rule with every unfixed note retried, and the
    # learning loop records what changed. The good riso dua reel
    # ships clean; the bad one plants twelve errors; a third case
    # ships with two warnings — an approved critique with no
    # reviewer named and a learning loop with no changes recorded.
    style_kit_good = good_style_kit_review()
    style_kit_bad = bad_style_kit_review()
    style_kit_warn = warn_style_kit_review()
    print(style_kit_review_text(style_kit_good["plan"]))
    print()
    print(style_kit_review_text(style_kit_bad["plan"]))
    print()
    print(style_kit_review_text(style_kit_warn["plan"]))
    style_kit_good_result = style_kit_review_check(
        style_kit_good["plan"])
    assert style_kit_good_result["ok"] is True
    assert style_kit_good_result["warnings"] == 0
    assert style_kit_good_result["style_kit_ready"] is True
    assert (style_kit_good_result["coverage"]["total"],
            style_kit_good_result["coverage"]["enforced"]) == (6, 6)
    bad_style_kit_result = style_kit_review_check(
        style_kit_bad["plan"])
    assert bad_style_kit_result["errors"] == 12
    assert bad_style_kit_result["warnings"] == 0
    assert bad_style_kit_result["style_kit_ready"] is False
    assert {f["code"] for f in bad_style_kit_result["findings"]} == {
        "style-kit-no-film",
        "style-kit-unknown-colour",
        "style-kit-wrong-font",
        "style-kit-wrong-easing",
        "style-kit-too-fast",
        "style-kit-wrong-line-weight",
        "style-kit-no-critique",
        "style-kit-no-learning",
        "style-kit-fail-not-regenerated",
        "style-kit-accept-no-reason",
        "style-kit-accept-unknown-code"}
    warn_style_kit_result = style_kit_review_check(
        style_kit_warn["plan"])
    assert warn_style_kit_result["ok"] is True
    assert warn_style_kit_result["warnings"] == 2
    assert warn_style_kit_result["style_kit_ready"] is True
    assert warn_style_kit_result["waived"] == []
    assert [f["code"] for f in warn_style_kit_result["findings"]] == [
        "style-kit-critique-no-reviewer",
        "style-kit-no-changes-noted"]
    style_kit_wired = check_report(board, layers,
                                   style_kit_review=style_kit_good)
    assert style_kit_wired["passed"] \
        and style_kit_wired["errors"] == 0
    style_kit_wired_bad = check_report(
        board, layers, style_kit_review=style_kit_bad)
    assert not style_kit_wired_bad["passed"] \
        and style_kit_wired_bad["errors"] == 12
    assert all(f["rule"] == "style_kit_review"
               for f in style_kit_wired_bad["findings"])
    style_kit_reports = {
        "good": style_kit_review_report(style_kit_good["plan"]),
        "bad": style_kit_review_report(style_kit_bad["plan"]),
        "warn": style_kit_review_report(style_kit_warn["plan"]),
    }
    style_kit_report_path = os.path.join(
        OUT_DIR, "film_style_kit_review_report.json")
    with open(style_kit_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(style_kit_reports, fh, indent=2, ensure_ascii=False)
    print("style-kit review report:", style_kit_report_path)
    style_kit_sheet = _draw_style_kit_sheet(style_kit_good,
                                            style_kit_bad)
    style_kit_sheet_path = os.path.join(
        OUT_DIR, "film_style_kit_review_sheet.png")
    style_kit_sheet.save(style_kit_sheet_path)
    # Section 40: the determinism contract gate (franken_manim
    # model) — a render is reproducible only when the same inputs
    # always draw the same frames: a content-hashed input
    # closure, a seeded random source, a rational frame clock,
    # two identical renders, a pinned environment and a fresh
    # closure hash. The good dua reel ships clean; the bad one
    # plants twelve errors; a third case ships with two warnings
    # — a sampled repeat check and a pinned tool with no version
    # recorded.
    determinism_good = good_determinism()
    determinism_bad = bad_determinism()
    determinism_warn = warn_determinism()
    print(determinism_text(determinism_good["plan"]))
    print()
    print(determinism_text(determinism_bad["plan"]))
    print()
    print(determinism_text(determinism_warn["plan"]))
    determinism_good_result = determinism_check(
        determinism_good["plan"])
    assert determinism_good_result["ok"] is True
    assert determinism_good_result["warnings"] == 0
    assert determinism_good_result["determinism_ready"] is True
    assert determinism_good_result["repeat_verified"] is True
    assert (determinism_good_result["coverage"]["total"],
            determinism_good_result["coverage"]["enforced"]) == (6, 6)
    bad_determinism_result = determinism_check(
        determinism_bad["plan"])
    assert bad_determinism_result["errors"] == 12
    assert bad_determinism_result["warnings"] == 0
    assert bad_determinism_result["determinism_ready"] is False
    assert bad_determinism_result["repeat_verified"] is False
    assert {f["code"] for f in bad_determinism_result["findings"]} == {
        "determinism-no-film",
        "determinism-input-unhashed",
        "determinism-no-seed",
        "determinism-unseeded-random",
        "determinism-unseeded",
        "determinism-wall-clock",
        "determinism-hash-mismatch",
        "determinism-env-unpinned",
        "determinism-stale-render",
        "determinism-accept-no-reason",
        "determinism-accept-unknown-code"}
    warn_determinism_result = determinism_check(
        determinism_warn["plan"])
    assert warn_determinism_result["ok"] is True
    assert warn_determinism_result["warnings"] == 2
    assert warn_determinism_result["determinism_ready"] is True
    assert warn_determinism_result["repeat_verified"] is True
    assert warn_determinism_result["waived"] == []
    assert [f["code"] for f in warn_determinism_result["findings"]] == [
        "determinism-sampled-repeat",
        "determinism-tool-unversioned"]
    determinism_wired = check_report(board, layers,
                                     determinism=determinism_good)
    assert determinism_wired["passed"] \
        and determinism_wired["errors"] == 0
    determinism_wired_bad = check_report(
        board, layers, determinism=determinism_bad)
    assert not determinism_wired_bad["passed"] \
        and determinism_wired_bad["errors"] == 12
    assert all(f["rule"] == "determinism"
               for f in determinism_wired_bad["findings"])
    determinism_reports = {
        "good": determinism_report(determinism_good["plan"]),
        "bad": determinism_report(determinism_bad["plan"]),
        "warn": determinism_report(determinism_warn["plan"]),
    }
    determinism_report_path = os.path.join(
        OUT_DIR, "film_determinism_report.json")
    with open(determinism_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(determinism_reports, fh, indent=2,
                  ensure_ascii=False)
    print("determinism report:", determinism_report_path)
    determinism_sheet = _draw_determinism_sheet(determinism_good,
                                                determinism_bad)
    determinism_sheet_path = os.path.join(
        OUT_DIR, "film_determinism_sheet.png")
    determinism_sheet.save(determinism_sheet_path)
    # Section 41: the segment-duration sync gate (explainer-video
    # model) — the narration is split into segments and the
    # visuals stay locked to them: every segment is declared
    # with a name and a positive duration, the declared durations
    # sum to the measured audio duration within 0.10 s, every
    # segment carries a measured duration matching its declared
    # duration within 0.05 s, the segments cover the whole audio
    # with no gaps and no overlaps, and the scene signals done
    # with its last frame reaching the audio end. The good dua
    # reel ships clean; the bad one plants twelve errors; a third
    # case ships with two warnings — a 0.03 s drift and an
    # unnamed segment.
    segment_sync_good = good_segment_sync()
    segment_sync_bad = bad_segment_sync()
    segment_sync_warn = warn_segment_sync()
    print(segment_sync_text(segment_sync_good["plan"]))
    print()
    print(segment_sync_text(segment_sync_bad["plan"]))
    print()
    print(segment_sync_text(segment_sync_warn["plan"]))
    segment_sync_good_result = segment_sync_check(
        segment_sync_good["plan"])
    assert segment_sync_good_result["ok"] is True
    assert segment_sync_good_result["warnings"] == 0
    assert segment_sync_good_result["segment_sync_ready"] is True
    assert segment_sync_good_result["done"] is True
    assert (segment_sync_good_result["coverage"]["total"],
            segment_sync_good_result["coverage"]["enforced"]) == (6, 6)
    bad_segment_sync_result = segment_sync_check(
        segment_sync_bad["plan"])
    assert bad_segment_sync_result["errors"] == 12
    assert bad_segment_sync_result["warnings"] == 0
    assert bad_segment_sync_result["segment_sync_ready"] is False
    assert bad_segment_sync_result["done"] is False
    assert {f["code"] for f in bad_segment_sync_result["findings"]} == {
        "segment_sync-no-film",
        "segment_sync-segment-drift",
        "segment_sync-no-measured",
        "segment_sync-total-drift",
        "segment_sync-overlap",
        "segment_sync-gap",
        "segment_sync-uncovered-tail",
        "segment_sync-not-done",
        "segment_sync-early-end",
        "segment_sync-accept-no-reason",
        "segment_sync-accept-unknown-code"}
    warn_segment_sync_result = segment_sync_check(
        segment_sync_warn["plan"])
    assert warn_segment_sync_result["ok"] is True
    assert warn_segment_sync_result["warnings"] == 2
    assert warn_segment_sync_result["segment_sync_ready"] is True
    assert warn_segment_sync_result["done"] is True
    assert warn_segment_sync_result["waived"] == []
    assert [f["code"] for f in warn_segment_sync_result["findings"]] == [
        "segment_sync-segment-drift-warn",
        "segment_sync-unnamed-segment"]
    segment_sync_wired = check_report(board, layers,
                                      segment_sync=segment_sync_good)
    assert segment_sync_wired["passed"] \
        and segment_sync_wired["errors"] == 0
    segment_sync_wired_bad = check_report(
        board, layers, segment_sync=segment_sync_bad)
    assert not segment_sync_wired_bad["passed"] \
        and segment_sync_wired_bad["errors"] == 12
    assert all(f["rule"] == "segment_sync"
               for f in segment_sync_wired_bad["findings"])
    segment_sync_reports = {
        "good": segment_sync_report(segment_sync_good["plan"]),
        "bad": segment_sync_report(segment_sync_bad["plan"]),
        "warn": segment_sync_report(segment_sync_warn["plan"]),
    }
    segment_sync_report_path = os.path.join(
        OUT_DIR, "film_segment_sync_report.json")
    with open(segment_sync_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(segment_sync_reports, fh, indent=2,
                  ensure_ascii=False)
    print("segment_sync report:", segment_sync_report_path)
    segment_sync_sheet = _draw_segment_sync_sheet(segment_sync_good,
                                                  segment_sync_bad)
    segment_sync_sheet_path = os.path.join(
        OUT_DIR, "film_segment_sync_sheet.png")
    segment_sync_sheet.save(segment_sync_sheet_path)
    # Section 42: the two-gate approval gate (ai-explainer-videos
    # model) — a film renders only after a human approves its
    # intent, and ships only after a human approves its 720p
    # preview: the intent must be approved by a named human
    # before any render starts, a 720p preview must carry a
    # recorded human verdict before the final render, the final
    # is 720p unless 1080p was justified in writing, a rejected
    # preview never proceeds to a final render and a
    # changes-requested preview is re-rendered with every
    # requested change addressed. The good dua reel ships clean;
    # the bad one plants eight errors and two warnings; a third
    # case ships with two warnings — an approved intent and an
    # approved preview verdict that name no reviewer.
    two_gate_good = good_two_gate_approval()
    two_gate_bad = bad_two_gate_approval()
    two_gate_warn = warn_two_gate_approval()
    print(two_gate_approval_text(two_gate_good["plan"]))
    print()
    print(two_gate_approval_text(two_gate_bad["plan"]))
    print()
    print(two_gate_approval_text(two_gate_warn["plan"]))
    two_gate_good_result = two_gate_approval_check(
        two_gate_good["plan"])
    assert two_gate_good_result["ok"] is True
    assert two_gate_good_result["warnings"] == 0
    assert two_gate_good_result["two_gate_ready"] is True
    assert two_gate_good_result["intent_approved"] is True
    assert two_gate_good_result["preview_verdict"] == "approved"
    assert (two_gate_good_result["coverage"]["total"],
            two_gate_good_result["coverage"]["enforced"]) == (6, 6)
    bad_two_gate_result = two_gate_approval_check(
        two_gate_bad["plan"])
    assert bad_two_gate_result["errors"] == 8
    assert bad_two_gate_result["warnings"] == 2
    assert bad_two_gate_result["two_gate_ready"] is False
    assert bad_two_gate_result["intent_approved"] is True
    assert bad_two_gate_result["preview_verdict"] == \
        "changes_requested"
    assert {f["code"] for f in bad_two_gate_result["findings"]} == {
        "two_gate-no-film",
        "two_gate-intent-unnamed",
        "two_gate-preview-not-720",
        "two_gate-preview-unreviewed",
        "two_gate-final-not-720-unjustified",
        "two_gate-intent-late",
        "two_gate-changes-unaddressed",
        "two_gate-final-before-preview",
        "two_gate-accept-no-reason",
        "two_gate-accept-unknown-code"}
    warn_two_gate_result = two_gate_approval_check(
        two_gate_warn["plan"])
    assert warn_two_gate_result["ok"] is True
    assert warn_two_gate_result["warnings"] == 2
    assert warn_two_gate_result["two_gate_ready"] is True
    assert warn_two_gate_result["intent_approved"] is True
    assert warn_two_gate_result["preview_verdict"] == "approved"
    assert warn_two_gate_result["waived"] == []
    assert [f["code"] for f in warn_two_gate_result["findings"]] == [
        "two_gate-intent-unnamed",
        "two_gate-preview-unreviewed"]
    two_gate_wired = check_report(board, layers,
                                  two_gate_approval=two_gate_good)
    assert two_gate_wired["passed"] \
        and two_gate_wired["errors"] == 0
    two_gate_wired_bad = check_report(
        board, layers, two_gate_approval=two_gate_bad)
    assert not two_gate_wired_bad["passed"] \
        and two_gate_wired_bad["errors"] == 8
    assert all(f["rule"] == "two_gate_approval"
               for f in two_gate_wired_bad["findings"])
    two_gate_reports = {
        "good": two_gate_approval_report(two_gate_good["plan"]),
        "bad": two_gate_approval_report(two_gate_bad["plan"]),
        "warn": two_gate_approval_report(two_gate_warn["plan"]),
    }
    two_gate_report_path = os.path.join(
        OUT_DIR, "film_two_gate_approval_report.json")
    with open(two_gate_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(two_gate_reports, fh, indent=2,
                  ensure_ascii=False)
    print("two_gate_approval report:", two_gate_report_path)
    two_gate_sheet = _draw_two_gate_approval_sheet(two_gate_good,
                                                   two_gate_bad)
    two_gate_sheet_path = os.path.join(
        OUT_DIR, "film_two_gate_approval_sheet.png")
    two_gate_sheet.save(two_gate_sheet_path)
    # Section 43: the seek(t) contract gate (frame-motion model)
    # — every frame is a pure function of its time: seek(a, b, a)
    # returns identical pixels, every random draw is seeded from
    # the declared seed, no frame-diff spike or single-frame
    # flash above the threshold appears except at a declared cut,
    # a looping scene's seam matches in position AND velocity,
    # fonts and assets are loaded before the first frame, and fps
    # is declared with the frame count equal to duration x fps.
    # The good dua reel ships clean with a measured re-seek
    # proof; the bad one plants fourteen errors and one warning;
    # a third case ships with two warnings — unloaded fonts and
    # a visible frame step in the warn band.
    seek_t_good = good_seek_t_contract()
    seek_t_bad = bad_seek_t_contract()
    seek_t_warn = warn_seek_t_contract()
    print(seek_t_contract_text(seek_t_good["plan"]))
    print()
    print(seek_t_contract_text(seek_t_bad["plan"]))
    print()
    print(seek_t_contract_text(seek_t_warn["plan"]))
    seek_t_good_result = seek_t_contract_check(
        seek_t_good["plan"])
    assert seek_t_good_result["ok"] is True
    assert seek_t_good_result["warnings"] == 0
    assert seek_t_good_result["seek_t_ready"] is True
    assert seek_t_good_result["pure_verified"] is True
    assert seek_t_good_result["ready"] is True
    assert (seek_t_good_result["coverage"]["total"],
            seek_t_good_result["coverage"]["enforced"]) == (6, 6)
    bad_seek_t_result = seek_t_contract_check(
        seek_t_bad["plan"])
    assert bad_seek_t_result["errors"] == 14
    assert bad_seek_t_result["warnings"] == 1
    assert bad_seek_t_result["seek_t_ready"] is False
    assert bad_seek_t_result["pure_verified"] is False
    assert bad_seek_t_result["ready"] is False
    assert {f["code"] for f in bad_seek_t_result["findings"]} == {
        "seek-t-no-film",
        "seek-t-no-seed",
        "seek-t-forbidden-source",
        "seek-t-not-ready",
        "seek-t-fonts-not-loaded",
        "seek-t-frame-count",
        "seek-t-cut-outside",
        "seek-t-not-pure",
        "seek-t-pop",
        "seek-t-flash",
        "seek-t-loop-pos",
        "seek-t-loop-vel",
        "seek-t-accept-no-reason",
        "seek-t-accept-unknown-code"}
    warn_seek_t_result = seek_t_contract_check(
        seek_t_warn["plan"])
    assert warn_seek_t_result["ok"] is True
    assert warn_seek_t_result["warnings"] == 2
    assert warn_seek_t_result["seek_t_ready"] is True
    assert warn_seek_t_result["pure_verified"] is True
    assert warn_seek_t_result["ready"] is True
    assert warn_seek_t_result["waived"] == []
    assert [f["code"] for f in warn_seek_t_result["findings"]] == [
        "seek-t-fonts-not-loaded",
        "seek-t-pop-warn"]
    seek_t_wired = check_report(board, layers,
                                seek_t_contract=seek_t_good)
    assert seek_t_wired["passed"] \
        and seek_t_wired["errors"] == 0
    seek_t_wired_bad = check_report(
        board, layers, seek_t_contract=seek_t_bad)
    assert not seek_t_wired_bad["passed"] \
        and seek_t_wired_bad["errors"] == 14
    assert all(f["rule"] == "seek_t_contract"
               for f in seek_t_wired_bad["findings"])
    seek_t_reports = {
        "good": seek_t_contract_report(seek_t_good["plan"]),
        "bad": seek_t_contract_report(seek_t_bad["plan"]),
        "warn": seek_t_contract_report(seek_t_warn["plan"]),
    }
    seek_t_report_path = os.path.join(
        OUT_DIR, "film_seek_t_contract_report.json")
    with open(seek_t_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(seek_t_reports, fh, indent=2,
                  ensure_ascii=False)
    print("seek_t_contract report:", seek_t_report_path)
    seek_t_sheet = _draw_seek_t_contract_sheet(seek_t_good,
                                               seek_t_bad)
    seek_t_sheet_path = os.path.join(
        OUT_DIR, "film_seek_t_contract_sheet.png")
    seek_t_sheet.save(seek_t_sheet_path)
    # Section 44: the cartoon timing gate (animeStudio model)
    # — a timing grid (ones, twos, threes or mixed) is declared
    # with fps, duration and a frame count equal to duration x
    # fps; every key pose time lands on a grid step, every hold
    # lasts a whole number of steps and at least one step, every
    # smear lasts exactly one step and sits strictly between two
    # keys, every consecutive key pair declares a spacing with a
    # valid ease, and every move travelling at least 0.4 of the
    # frame declares an anticipation beat. The good shot is timed
    # on twos with its key times measured from a real probe
    # render; the bad one plants twelve errors and one warning;
    # a third case ships with two warnings — a still 2.5 s hold
    # and an anticipation beat with no time.
    timing_good = good_cartoon_timing()
    timing_bad = bad_cartoon_timing()
    timing_warn = warn_cartoon_timing()
    print(cartoon_timing_text(timing_good["plan"]))
    print()
    print(cartoon_timing_text(timing_bad["plan"]))
    print()
    print(cartoon_timing_text(timing_warn["plan"]))
    assert len(timing_good["change_frames"]) == 47
    assert len(timing_good["plan"]["keys"]) == 47
    timing_good_result = cartoon_timing_check(
        timing_good["plan"])
    assert timing_good_result["ok"] is True
    assert timing_good_result["warnings"] == 0
    assert timing_good_result["cartoon_timing_ready"] is True
    assert timing_good_result["keys_present"] is True
    assert (timing_good_result["coverage"]["total"],
            timing_good_result["coverage"]["enforced"]) == (6, 6)
    bad_timing_result = cartoon_timing_check(
        timing_bad["plan"])
    assert bad_timing_result["errors"] == 12
    assert bad_timing_result["warnings"] == 1
    assert bad_timing_result["cartoon_timing_ready"] is False
    assert bad_timing_result["keys_present"] is True
    assert {f["code"] for f in bad_timing_result["findings"]} == {
        "cartoon-timing-no-film",
        "cartoon-timing-frame-count",
        "cartoon-timing-key-off-grid",
        "cartoon-timing-hold-not-whole",
        "cartoon-timing-hold-short",
        "cartoon-timing-smear-length",
        "cartoon-timing-time-outside",
        "cartoon-timing-bad-ease",
        "cartoon-timing-no-spacing",
        "cartoon-timing-no-anticipation",
        "cartoon-timing-anticipation-no-time",
        "cartoon-timing-accept-no-reason",
        "cartoon-timing-accept-unknown-code"}
    warn_timing_result = cartoon_timing_check(
        timing_warn["plan"])
    assert warn_timing_result["ok"] is True
    assert warn_timing_result["warnings"] == 2
    assert warn_timing_result["cartoon_timing_ready"] is True
    assert warn_timing_result["keys_present"] is True
    assert warn_timing_result["waived"] == []
    assert [f["code"] for f in warn_timing_result["findings"]] == [
        "cartoon-timing-still-hold",
        "cartoon-timing-anticipation-no-time"]
    timing_wired = check_report(board, layers,
                                cartoon_timing=timing_good)
    assert timing_wired["passed"] \
        and timing_wired["errors"] == 0
    timing_wired_bad = check_report(
        board, layers, cartoon_timing=timing_bad)
    assert not timing_wired_bad["passed"] \
        and timing_wired_bad["errors"] == 12
    assert all(f["rule"] == "cartoon_timing"
               for f in timing_wired_bad["findings"])
    timing_reports = {
        "good": cartoon_timing_report(timing_good["plan"]),
        "bad": cartoon_timing_report(timing_bad["plan"]),
        "warn": cartoon_timing_report(timing_warn["plan"]),
    }
    timing_report_path = os.path.join(
        OUT_DIR, "film_cartoon_timing_report.json")
    with open(timing_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(timing_reports, fh, indent=2,
                  ensure_ascii=False)
    print("cartoon_timing report:", timing_report_path)
    timing_sheet = _draw_cartoon_timing_sheet(timing_good,
                                              timing_bad)
    timing_sheet_path = os.path.join(
        OUT_DIR, "film_cartoon_timing_sheet.png")
    timing_sheet.save(timing_sheet_path)
    # Section 45: the lip-sync gate (Keshin2D model) — every
    # mouth segment uses a declared viseme and the track covers
    # the whole scene, the mouth shape over each spoken vowel
    # matches that vowel (a -> open, e/i -> wide, o/u ->
    # round), every mouth-shape change lands on a phoneme
    # boundary, the mouth is closed during silence, no single
    # mouth shape is held past the frozen-mouth limit, and
    # every blink is a short morph spaced from the next blink.
    # The good line is generated from its words by the probe;
    # the bad one plants twelve errors and one warning; a third
    # case ships with two warnings — a 0.70 s hold and two
    # blinks 0.03 s apart.
    sync_good = good_lip_sync()
    sync_bad = bad_lip_sync()
    sync_warn = warn_lip_sync()
    print(lip_sync_text(sync_good["plan"]))
    print()
    print(lip_sync_text(sync_bad["plan"]))
    print()
    print(lip_sync_text(sync_warn["plan"]))
    assert len(sync_good["plan"]["mouth"]) == 10
    assert len(sync_good["plan"]["vowels"]) == 3
    sync_good_result = lip_sync_check(sync_good["plan"])
    assert sync_good_result["ok"] is True
    assert sync_good_result["warnings"] == 0
    assert sync_good_result["lip_sync_ready"] is True
    assert sync_good_result["vowels_present"] is True
    assert sync_good_result["mouth_present"] is True
    assert (sync_good_result["coverage"]["total"],
            sync_good_result["coverage"]["enforced"]) == (6, 6)
    bad_sync_result = lip_sync_check(sync_bad["plan"])
    assert bad_sync_result["errors"] == 12
    assert bad_sync_result["warnings"] == 1
    assert bad_sync_result["lip_sync_ready"] is False
    assert bad_sync_result["vowels_present"] is True
    assert bad_sync_result["mouth_present"] is True
    assert {f["code"] for f in bad_sync_result["findings"]} == {
        "lip-sync-no-film",
        "lip-sync-frame-count",
        "lip-sync-bad-viseme",
        "lip-sync-unknown-vowel",
        "lip-sync-vowel-mismatch",
        "lip-sync-open-in-silence",
        "lip-sync-frozen-mouth",
        "lip-sync-blink-flutter",
        "lip-sync-blink-outside",
        "lip-sync-accept-no-reason",
        "lip-sync-accept-unknown-code"}
    warn_sync_result = lip_sync_check(sync_warn["plan"])
    assert warn_sync_result["ok"] is True
    assert warn_sync_result["warnings"] == 2
    assert warn_sync_result["lip_sync_ready"] is True
    assert warn_sync_result["vowels_present"] is True
    assert warn_sync_result["mouth_present"] is True
    assert warn_sync_result["waived"] == []
    assert [f["code"] for f in warn_sync_result["findings"]] == [
        "lip-sync-long-hold",
        "lip-sync-blink-flutter"]
    sync_wired = check_report(board, layers,
                              lip_sync=sync_good)
    assert sync_wired["passed"] \
        and sync_wired["errors"] == 0
    sync_wired_bad = check_report(
        board, layers, lip_sync=sync_bad)
    assert not sync_wired_bad["passed"] \
        and sync_wired_bad["errors"] == 12
    assert all(f["rule"] == "lip_sync"
               for f in sync_wired_bad["findings"])
    sync_reports = {
        "good": lip_sync_report(sync_good["plan"]),
        "bad": lip_sync_report(sync_bad["plan"]),
        "warn": lip_sync_report(sync_warn["plan"]),
    }
    sync_report_path = os.path.join(
        OUT_DIR, "film_lip_sync_report.json")
    with open(sync_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(sync_reports, fh, indent=2,
                  ensure_ascii=False)
    print("lip_sync report:", sync_report_path)
    sync_sheet = _draw_lip_sync_sheet(sync_good, sync_bad)
    sync_sheet_path = os.path.join(
        OUT_DIR, "film_lip_sync_sheet.png")
    sync_sheet.save(sync_sheet_path)
    # Section 46: the expression-sheet gate (PachiPakuGen
    # model) — all seven sheets present, each once, the eye
    # and mouth anchors at the same place on every sheet,
    # every vowel mouth different from the closed mouth and
    # from every other vowel mouth, each vowel mouth inside
    # its vowel's (open, width) box and the closed mouth shut,
    # the eyes-closed sheet's eyes shut and every other
    # sheet's eyes open, and every vowel the track needs
    # covered with every sheet used. The good line is
    # generated from the vowel boxes by the probe; the bad one
    # plants twelve errors and one warning; a third case ships
    # with two warnings — a mouth 0.02 from its box edge and
    # an unused sheet.
    expr_good = good_expression_sheet()
    expr_bad = bad_expression_sheet()
    expr_warn = warn_expression_sheet()
    print(expression_sheet_text(expr_good["plan"]))
    print()
    print(expression_sheet_text(expr_bad["plan"]))
    print()
    print(expression_sheet_text(expr_warn["plan"]))
    assert len(expr_good["plan"]["sheets"]) == 7
    expr_good_result = expression_sheet_check(expr_good["plan"])
    assert expr_good_result["ok"] is True
    assert expr_good_result["warnings"] == 0
    assert expr_good_result["expression_sheet_ready"] is True
    assert expr_good_result["complete"] is True
    assert expr_good_result["used_present"] is True
    assert (expr_good_result["coverage"]["total"],
            expr_good_result["coverage"]["enforced"]) == (6, 6)
    bad_expr_result = expression_sheet_check(expr_bad["plan"])
    assert bad_expr_result["errors"] == 12
    assert bad_expr_result["warnings"] == 1
    assert bad_expr_result["expression_sheet_ready"] is False
    assert bad_expr_result["complete"] is False
    assert bad_expr_result["used_present"] is True
    assert {f["code"] for f in bad_expr_result["findings"]} == {
        "expression-sheet-no-film",
        "expression-sheet-missing",
        "expression-sheet-unknown",
        "expression-sheet-anchor-drift",
        "expression-sheet-not-distinct",
        "expression-sheet-vowel-shape",
        "expression-sheet-mouth-not-closed",
        "expression-sheet-eyes-not-closed",
        "expression-sheet-eyes-not-open",
        "expression-sheet-vowel-uncovered",
        "expression-sheet-unknown-vowel",
        "expression-sheet-unused"}
    warn_expr_result = expression_sheet_check(expr_warn["plan"])
    assert warn_expr_result["ok"] is True
    assert warn_expr_result["warnings"] == 2
    assert warn_expr_result["expression_sheet_ready"] is True
    assert warn_expr_result["complete"] is True
    assert warn_expr_result["used_present"] is True
    assert warn_expr_result["waived"] == []
    assert [f["code"] for f in warn_expr_result["findings"]] == [
        "expression-sheet-vowel-edge",
        "expression-sheet-unused"]
    expr_wired = check_report(board, layers,
                              expression_sheet=expr_good)
    assert expr_wired["passed"] \
        and expr_wired["errors"] == 0
    expr_wired_bad = check_report(
        board, layers, expression_sheet=expr_bad)
    assert not expr_wired_bad["passed"] \
        and expr_wired_bad["errors"] == 12
    assert all(f["rule"] == "expression_sheet"
               for f in expr_wired_bad["findings"])
    expr_reports = {
        "good": expression_sheet_report(expr_good["plan"]),
        "bad": expression_sheet_report(expr_bad["plan"]),
        "warn": expression_sheet_report(expr_warn["plan"]),
    }
    expr_report_path = os.path.join(
        OUT_DIR, "film_expression_sheet_report.json")
    with open(expr_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(expr_reports, fh, indent=2,
                  ensure_ascii=False)
    print("expression_sheet report:", expr_report_path)
    expr_sheet = _draw_expression_sheet_sheet(expr_good, expr_bad)
    expr_sheet_path = os.path.join(
        OUT_DIR, "film_expression_sheet_sheet.png")
    expr_sheet.save(expr_sheet_path)
    # Section 47: the avatar-package gate (PuruPuruPNGTuber
    # model) — a character avatar is one self-contained
    # package: six expression PNGs, front-hair + back-hair
    # PNGs, optional items, and a settings file with the face
    # landmarks, all on one canvas, referencing no file
    # outside itself. The good line is generated from the
    # canvas by the probe; the bad one plants twelve errors
    # and one warning; a third case ships with two warnings —
    # an item with no file and an unused expression.
    pack_good = good_avatar_package()
    pack_bad = bad_avatar_package()
    pack_warn = warn_avatar_package()
    print(avatar_package_text(pack_good["plan"]))
    print()
    print(avatar_package_text(pack_bad["plan"]))
    print()
    print(avatar_package_text(pack_warn["plan"]))
    assert len(pack_good["plan"]["expressions"]) == 6
    pack_good_result = avatar_package_check(pack_good["plan"])
    assert pack_good_result["ok"] is True
    assert pack_good_result["warnings"] == 0
    assert pack_good_result["avatar_package_ready"] is True
    assert pack_good_result["complete"] is True
    assert pack_good_result["used_present"] is True
    assert (pack_good_result["coverage"]["total"],
            pack_good_result["coverage"]["enforced"]) == (6, 6)
    bad_pack_result = avatar_package_check(pack_bad["plan"])
    assert bad_pack_result["errors"] == 12
    assert bad_pack_result["warnings"] == 1
    assert bad_pack_result["avatar_package_ready"] is False
    assert bad_pack_result["complete"] is False
    assert bad_pack_result["used_present"] is True
    assert {f["code"] for f in bad_pack_result["findings"]} == {
        "avatar-package-no-film",
        "avatar-package-missing",
        "avatar-package-unknown",
        "avatar-package-duplicate",
        "avatar-package-canvas-mismatch",
        "avatar-package-no-file",
        "avatar-package-no-landmark",
        "avatar-package-landmark-range",
        "avatar-package-neck-order",
        "avatar-package-used-unknown",
        "avatar-package-external",
        "avatar-package-unused"}
    assert sum(1 for f in bad_pack_result["findings"]
               if f["code"] == "avatar-package-canvas-mismatch") == 2
    warn_pack_result = avatar_package_check(pack_warn["plan"])
    assert warn_pack_result["ok"] is True
    assert warn_pack_result["warnings"] == 2
    assert warn_pack_result["avatar_package_ready"] is True
    assert warn_pack_result["complete"] is True
    assert warn_pack_result["used_present"] is True
    assert warn_pack_result["waived"] == []
    assert [f["code"] for f in warn_pack_result["findings"]] == [
        "avatar-package-item-no-file",
        "avatar-package-unused"]
    pack_wired = check_report(board, layers,
                              avatar_package=pack_good)
    assert pack_wired["passed"] \
        and pack_wired["errors"] == 0
    pack_wired_bad = check_report(
        board, layers, avatar_package=pack_bad)
    assert not pack_wired_bad["passed"] \
        and pack_wired_bad["errors"] == 12
    assert all(f["rule"] == "avatar_package"
               for f in pack_wired_bad["findings"])
    pack_reports = {
        "good": avatar_package_report(pack_good["plan"]),
        "bad": avatar_package_report(pack_bad["plan"]),
        "warn": avatar_package_report(pack_warn["plan"]),
    }
    pack_report_path = os.path.join(
        OUT_DIR, "film_avatar_package_report.json")
    with open(pack_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(pack_reports, fh, indent=2,
                  ensure_ascii=False)
    print("avatar_package report:", pack_report_path)
    pack_sheet = _draw_avatar_package_sheet(pack_good, pack_bad)
    pack_sheet_path = os.path.join(
        OUT_DIR, "film_avatar_package_sheet.png")
    pack_sheet.save(pack_sheet_path)
    # Section 48: the viseme-track gate (OpenFaceFX model) —
    # every channel names one of the fifteen Oculus/Meta
    # visemes, each once, every weight in 0..1 and every time
    # inside the scene, keyframes in strictly increasing time,
    # every channel spans the whole scene, no channel jumps
    # faster than the Cohen-Massaro slope limit, and no
    # keyframe is redundant by RDP thinning. The good line is
    # generated from the spoken words by the probe; the bad
    # one plants twelve errors and one warning; a third case
    # ships with two warnings — a ramp at 12.9/s and a
    # keyframe 0.03 from its neighbours' line.
    vise_good = good_viseme_track()
    vise_bad = bad_viseme_track()
    vise_warn = warn_viseme_track()
    print(viseme_track_text(vise_good["plan"]))
    print()
    print(viseme_track_text(vise_bad["plan"]))
    print()
    print(viseme_track_text(vise_warn["plan"]))
    assert len(vise_good["plan"]["channels"]) == 7
    vise_good_result = viseme_track_check(vise_good["plan"])
    assert vise_good_result["ok"] is True
    assert vise_good_result["warnings"] == 0
    assert vise_good_result["viseme_track_ready"] is True
    assert vise_good_result["complete"] is True
    assert vise_good_result["used_present"] is True
    assert (vise_good_result["coverage"]["total"],
            vise_good_result["coverage"]["enforced"]) == (6, 6)
    bad_vise_result = viseme_track_check(vise_bad["plan"])
    assert bad_vise_result["errors"] == 12
    assert bad_vise_result["warnings"] == 1
    assert bad_vise_result["viseme_track_ready"] is False
    assert bad_vise_result["complete"] is False
    assert bad_vise_result["used_present"] is True
    assert {f["code"] for f in bad_vise_result["findings"]} == {
        "viseme-track-no-film",
        "viseme-track-no-character",
        "viseme-track-unknown-viseme",
        "viseme-track-duplicate",
        "viseme-track-bad-weight",
        "viseme-track-bad-time",
        "viseme-track-unordered",
        "viseme-track-not-spanning",
        "viseme-track-hard-cut",
        "viseme-track-redundant",
        "viseme-track-no-keyframes",
        "viseme-track-steep"}
    warn_vise_result = viseme_track_check(vise_warn["plan"])
    assert warn_vise_result["ok"] is True
    assert warn_vise_result["warnings"] == 2
    assert warn_vise_result["viseme_track_ready"] is True
    assert warn_vise_result["complete"] is True
    assert warn_vise_result["used_present"] is True
    assert warn_vise_result["waived"] == []
    assert [f["code"] for f in warn_vise_result["findings"]] == [
        "viseme-track-near-redundant",
        "viseme-track-steep"]
    vise_wired = check_report(board, layers,
                              viseme_track=vise_good)
    assert vise_wired["passed"] \
        and vise_wired["errors"] == 0
    vise_wired_bad = check_report(
        board, layers, viseme_track=vise_bad)
    assert not vise_wired_bad["passed"] \
        and vise_wired_bad["errors"] == 12
    assert all(f["rule"] == "viseme_track"
               for f in vise_wired_bad["findings"])
    vise_reports = {
        "good": viseme_track_report(vise_good["plan"]),
        "bad": viseme_track_report(vise_bad["plan"]),
        "warn": viseme_track_report(vise_warn["plan"]),
    }
    vise_report_path = os.path.join(
        OUT_DIR, "film_viseme_track_report.json")
    with open(vise_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(vise_reports, fh, indent=2,
                  ensure_ascii=False)
    print("viseme_track report:", vise_report_path)
    vise_sheet = _draw_viseme_track_sheet(vise_good, vise_bad)
    vise_sheet_path = os.path.join(
        OUT_DIR, "film_viseme_track_sheet.png")
    vise_sheet.save(vise_sheet_path)
    # Section 49: the project-bible gate (universal-ai-film
    # model) — the film declares all nine journey stages, in
    # order, each once, with a valid status, the screenplay,
    # Visual Bible and storyboard are approved separately,
    # never all three at once, and nothing generates before
    # all three approvals, every character and location
    # declares a real anchor, every shot has a unique id
    # naming a declared character and location, every
    # continuity decision names a declared shot, every open
    # issue names a shot, the Bible declares the next safe
    # step, and a copyable checkpoint resumes the project in
    # another chat or agent. The good Bible is generated from
    # the shot spec by the probe; the bad one plants twelve
    # errors and one warning; a third case ships with two
    # warnings — a 7-character anchor stub and an open issue
    # with no shot.
    bible_good = good_project_bible()
    bible_bad = bad_project_bible()
    bible_warn = warn_project_bible()
    print(project_bible_text(bible_good["plan"]))
    print()
    print(project_bible_text(bible_bad["plan"]))
    print()
    print(project_bible_text(bible_warn["plan"]))
    assert len(bible_good["plan"]["stages"]) == 9
    bible_good_result = project_bible_check(bible_good["plan"])
    assert bible_good_result["ok"] is True
    assert bible_good_result["warnings"] == 0
    assert bible_good_result["project_bible_ready"] is True
    assert bible_good_result["complete"] is True
    assert bible_good_result["resumable"] is True
    assert (bible_good_result["coverage"]["total"],
            bible_good_result["coverage"]["enforced"]) == (6, 6)
    bad_bible_result = project_bible_check(bible_bad["plan"])
    assert bad_bible_result["errors"] == 12
    assert bad_bible_result["warnings"] == 1
    assert bad_bible_result["project_bible_ready"] is False
    assert bad_bible_result["complete"] is False
    assert bad_bible_result["resumable"] is False
    assert {f["code"] for f in bad_bible_result["findings"]} == {
        "project-bible-no-film",
        "project-bible-missing-stage",
        "project-bible-stage-order",
        "project-bible-unknown-stage",
        "project-bible-duplicate-stage",
        "project-bible-no-approval",
        "project-bible-generate-before-approval",
        "project-bible-anchor-missing",
        "project-bible-shot-unknown-character",
        "project-bible-duplicate-shot",
        "project-bible-continuity-unknown-shot",
        "project-bible-no-checkpoint",
        "project-bible-checkpoint-not-copyable"}
    warn_bible_result = project_bible_check(bible_warn["plan"])
    assert warn_bible_result["ok"] is True
    assert warn_bible_result["warnings"] == 2
    assert warn_bible_result["project_bible_ready"] is True
    assert warn_bible_result["complete"] is True
    assert warn_bible_result["resumable"] is True
    assert warn_bible_result["waived"] == []
    assert [f["code"] for f in warn_bible_result["findings"]] == [
        "project-bible-anchor-stub",
        "project-bible-issue-no-shot"]
    bible_wired = check_report(board, layers,
                               project_bible=bible_good)
    assert bible_wired["passed"] \
        and bible_wired["errors"] == 0
    bible_wired_bad = check_report(
        board, layers, project_bible=bible_bad)
    assert not bible_wired_bad["passed"] \
        and bible_wired_bad["errors"] == 12
    assert all(f["rule"] == "project_bible"
               for f in bible_wired_bad["findings"])
    bible_reports = {
        "good": project_bible_report(bible_good["plan"]),
        "bad": project_bible_report(bible_bad["plan"]),
        "warn": project_bible_report(bible_warn["plan"]),
    }
    bible_report_path = os.path.join(
        OUT_DIR, "film_project_bible_report.json")
    with open(bible_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(bible_reports, fh, indent=2,
                  ensure_ascii=False)
    print("project_bible report:", bible_report_path)
    bible_sheet = _draw_project_bible_sheet(bible_good, bible_bad)
    bible_sheet_path = os.path.join(
        OUT_DIR, "film_project_bible_sheet.png")
    bible_sheet.save(bible_sheet_path)
    # Section 50: the audio-health gate (soundcraft
    # model) — the film and mix are declared with a real
    # duration, sample rate and channel count, the integrated
    # loudness sits in the -16 to -14 LUFS publish band, the
    # true peak stays at or below -1.5 dBTP with no sample
    # clipping, there is no DC offset and no long silence
    # inside the mix, stereo channels stay balanced within 3
    # dB, and the bounce matches the mix loudness within 0.5
    # LU with its own peak in bounds. The good mix is
    # measured off a synthesised stereo tone by the probe; the
    # bad one plants eight errors; a third case ships with two
    # warnings — no bounce and a 3.0 s silence.
    health_good = good_audio_health()
    health_bad = bad_audio_health()
    health_warn = warn_audio_health()
    print(audio_health_text(health_good["plan"]))
    print()
    print(audio_health_text(health_bad["plan"]))
    print()
    print(audio_health_text(health_warn["plan"]))
    assert len(health_good["plan"]["measurements"]) == 7
    health_good_result = audio_health_check(health_good["plan"])
    assert health_good_result["ok"] is True
    assert health_good_result["warnings"] == 0
    assert health_good_result["audio_health_ready"] is True
    assert health_good_result["complete"] is True
    assert health_good_result["bounce_ok"] is True
    assert (health_good_result["coverage"]["total"],
            health_good_result["coverage"]["enforced"]) == (6, 6)
    bad_health_result = audio_health_check(health_bad["plan"])
    assert bad_health_result["errors"] == 8
    assert bad_health_result["warnings"] == 0
    assert bad_health_result["audio_health_ready"] is False
    assert bad_health_result["complete"] is True
    assert bad_health_result["bounce_ok"] is False
    assert {f["code"] for f in bad_health_result["findings"]} == {
        "audio-health-loudness-outside-band",
        "audio-health-true-peak-over",
        "audio-health-clipped",
        "audio-health-dc-offset",
        "audio-health-long-silence",
        "audio-health-stereo-imbalance",
        "audio-health-bounce-loudness-drift",
        "audio-health-bounce-true-peak-over"}
    warn_health_result = audio_health_check(health_warn["plan"])
    assert warn_health_result["ok"] is True
    assert warn_health_result["warnings"] == 2
    assert warn_health_result["audio_health_ready"] is False
    assert warn_health_result["complete"] is True
    assert warn_health_result["bounce_ok"] is False
    assert warn_health_result["waived"] == []
    assert [f["code"] for f in warn_health_result["findings"]] == [
        "audio-health-silence-gap",
        "audio-health-no-bounce"]
    health_wired = check_report(board, layers,
                                audio_health=health_good)
    assert health_wired["passed"] \
        and health_wired["errors"] == 0
    health_wired_bad = check_report(
        board, layers, audio_health=health_bad)
    assert not health_wired_bad["passed"] \
        and health_wired_bad["errors"] == 8
    assert all(f["rule"] == "audio_health"
               for f in health_wired_bad["findings"])
    health_reports = {
        "good": audio_health_report(health_good["plan"]),
        "bad": audio_health_report(health_bad["plan"]),
        "warn": audio_health_report(health_warn["plan"]),
    }
    health_report_path = os.path.join(
        OUT_DIR, "film_audio_health_report.json")
    with open(health_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(health_reports, fh, indent=2,
                  ensure_ascii=False)
    print("audio_health report:", health_report_path)
    health_sheet = _draw_audio_health_sheet(health_good, health_bad)
    health_sheet_path = os.path.join(
        OUT_DIR, "film_audio_health_sheet.png")
    health_sheet.save(health_sheet_path)
    # Section 51: the word-alignment gate (sherpa-onnx
    # model) — the film, transcript, audio duration, language
    # and aligner are declared, every transcript word is
    # aligned exactly once in order with the same text, every
    # token sits inside the audio without overlapping its
    # neighbour, every token carries a confidence with the
    # mean over the publish line, no silence gap inside the
    # speech runs long, and the speech span covers the audio.
    # The good alignment is measured off synthesised tone
    # bursts by the energy probe; the bad one plants eight
    # errors and one warning; a third case ships with two
    # warnings — a 3.0 s gap and a 0.45-confidence token.
    wa_good = good_word_alignment()
    wa_bad = bad_word_alignment()
    wa_warn = warn_word_alignment()
    print(word_alignment_text(wa_good["plan"]))
    print()
    print(word_alignment_text(wa_bad["plan"]))
    print()
    print(word_alignment_text(wa_warn["plan"]))
    assert len(wa_good["plan"]["tokens"]) == 5
    wa_good_result = word_alignment_check(wa_good["plan"])
    assert wa_good_result["ok"] is True
    assert wa_good_result["warnings"] == 0
    assert wa_good_result["word_alignment_ready"] is True
    assert wa_good_result["complete"] is True
    assert wa_good_result["coverage_ok"] is True
    assert wa_good_result["mean_confidence"] == 0.96
    assert (wa_good_result["coverage"]["total"],
            wa_good_result["coverage"]["enforced"]) == (6, 6)
    wa_bad_result = word_alignment_check(wa_bad["plan"])
    assert wa_bad_result["errors"] == 8
    assert wa_bad_result["warnings"] == 1
    assert wa_bad_result["word_alignment_ready"] is False
    assert wa_bad_result["complete"] is False
    assert wa_bad_result["coverage_ok"] is False
    assert {f["code"] for f in wa_bad_result["findings"]} == {
        "word-alignment-no-language",
        "word-alignment-bad-sample-rate",
        "word-alignment-before-audio",
        "word-alignment-low-confidence",
        "word-alignment-coverage-text",
        "word-alignment-overlap",
        "word-alignment-bad-confidence",
        "word-alignment-long-gap",
        "word-alignment-past-audio"}
    wa_warn_result = word_alignment_check(wa_warn["plan"])
    assert wa_warn_result["ok"] is True
    assert wa_warn_result["warnings"] == 2
    assert wa_warn_result["word_alignment_ready"] is False
    assert wa_warn_result["complete"] is True
    assert wa_warn_result["coverage_ok"] is True
    assert wa_warn_result["mean_confidence"] == 0.858
    assert wa_warn_result["waived"] == []
    assert [f["code"] for f in wa_warn_result["findings"]] == [
        "word-alignment-low-confidence",
        "word-alignment-gap"]
    wa_wired = check_report(board, layers,
                            word_alignment=wa_good)
    assert wa_wired["passed"] and wa_wired["errors"] == 0
    wa_wired_bad = check_report(board, layers,
                                word_alignment=wa_bad)
    assert not wa_wired_bad["passed"] \
        and wa_wired_bad["errors"] == 8
    assert all(f["rule"] == "word_alignment"
               for f in wa_wired_bad["findings"])
    wa_reports = {
        "good": word_alignment_report(wa_good["plan"]),
        "bad": word_alignment_report(wa_bad["plan"]),
        "warn": word_alignment_report(wa_warn["plan"]),
    }
    wa_report_path = os.path.join(
        OUT_DIR, "film_word_alignment_report.json")
    with open(wa_report_path, "w", encoding="utf-8") as fh:
        json.dump(wa_reports, fh, indent=2,
                  ensure_ascii=False)
    print("word_alignment report:", wa_report_path)
    wa_sheet = _draw_word_alignment_sheet(wa_good, wa_bad)
    wa_sheet_path = os.path.join(
        OUT_DIR, "film_word_alignment_sheet.png")
    wa_sheet.save(wa_sheet_path)
    # Section 52: the loudnorm-job gate (ffmpeg-normalize
    # model) — the film, source and EBU R128 target are
    # declared, the first pass measured the input,
    # skip/linear/dynamic is the honest decision, the gain
    # is target minus measured, the shipped output was
    # re-measured on target, and the status matches the
    # mode. The good job is measured off synthesised
    # samples by the probe; the bad one plants seven
    # errors; a third case ships with two warnings —
    # needless dynamic and a 0.7 LU output drift.
    ln_good = good_loudnorm_job()
    ln_bad = bad_loudnorm_job()
    ln_warn = warn_loudnorm_job()
    print(loudnorm_job_text(ln_good["plan"]))
    print()
    print(loudnorm_job_text(ln_bad["plan"]))
    print()
    print(loudnorm_job_text(ln_warn["plan"]))
    ln_good_result = loudnorm_job_check(ln_good["plan"])
    assert ln_good_result["ok"] is True
    assert ln_good_result["warnings"] == 0
    assert ln_good_result["loudnorm_job_ready"] is True
    assert ln_good_result["complete"] is True
    assert ln_good_result["output_verified"] is True
    assert (ln_good_result["coverage"]["total"],
            ln_good_result["coverage"]["enforced"]) == (6, 6)
    ln_bad_result = loudnorm_job_check(ln_bad["plan"])
    assert ln_bad_result["errors"] == 7
    assert ln_bad_result["warnings"] == 0
    assert ln_bad_result["loudnorm_job_ready"] is False
    assert ln_bad_result["complete"] is False
    assert ln_bad_result["output_verified"] is False
    assert {f["code"] for f in ln_bad_result["findings"]} == {
        "loudnorm-job-bad-sample-rate",
        "loudnorm-job-bad-true-peak",
        "loudnorm-job-bad-channels",
        "loudnorm-job-skip-not-at-target",
        "loudnorm-job-gain-math",
        "loudnorm-job-skip-changed",
        "loudnorm-job-status-mismatch"}
    ln_warn_result = loudnorm_job_check(ln_warn["plan"])
    assert ln_warn_result["ok"] is True
    assert ln_warn_result["warnings"] == 2
    assert ln_warn_result["loudnorm_job_ready"] is False
    assert ln_warn_result["complete"] is True
    assert ln_warn_result["output_verified"] is False
    assert ln_warn_result["waived"] == []
    assert [f["code"] for f in ln_warn_result["findings"]] == [
        "loudnorm-job-dynamic-needless",
        "loudnorm-job-output-drift"]
    ln_wired = check_report(board, layers,
                            loudnorm_job=ln_good)
    assert ln_wired["passed"] and ln_wired["errors"] == 0
    ln_wired_bad = check_report(board, layers,
                                loudnorm_job=ln_bad)
    assert not ln_wired_bad["passed"] \
        and ln_wired_bad["errors"] == 7
    assert all(f["rule"] == "loudnorm_job"
               for f in ln_wired_bad["findings"])
    ln_reports = {
        "good": loudnorm_job_report(ln_good["plan"]),
        "bad": loudnorm_job_report(ln_bad["plan"]),
        "warn": loudnorm_job_report(ln_warn["plan"]),
    }
    ln_report_path = os.path.join(
        OUT_DIR, "film_loudnorm_job_report.json")
    with open(ln_report_path, "w", encoding="utf-8") as fh:
        json.dump(ln_reports, fh, indent=2,
                  ensure_ascii=False)
    print("loudnorm_job report:", ln_report_path)
    ln_sheet = _draw_loudnorm_job_sheet(ln_good, ln_bad)
    ln_sheet_path = os.path.join(
        OUT_DIR, "film_loudnorm_job_sheet.png")
    ln_sheet.save(ln_sheet_path)
    # Section 53: the tiled-upscale gate (Real-ESRGAN
    # model) — the film, source and model are declared,
    # the output is exactly source x scale, the measured
    # tiles are the ceil-division count, the tile pad is
    # sane, the seams were measured invisible, no pixel
    # is uncovered, and the job completed. The good job
    # is measured off a synthesised frame by the probe
    # (a real tiled Lanczos upscale); the bad one plants
    # seven errors; a third case ships with two warnings
    # — a 4px pad and a visible seam.
    tu_good = good_tiled_upscale()
    tu_bad = bad_tiled_upscale()
    tu_warn = warn_tiled_upscale()
    print(tiled_upscale_text(tu_good["plan"]))
    print()
    print(tiled_upscale_text(tu_bad["plan"]))
    print()
    print(tiled_upscale_text(tu_warn["plan"]))
    tu_good_result = tiled_upscale_check(tu_good["plan"])
    assert tu_good_result["ok"] is True
    assert tu_good_result["warnings"] == 0
    assert tu_good_result["tiled_upscale_ready"] is True
    assert tu_good_result["complete"] is True
    assert tu_good_result["output_verified"] is True
    assert tu_good_result["expected_tiles"] == 12
    assert tu_good_result["expected_output"] == [360, 480]
    assert (tu_good_result["coverage"]["total"],
            tu_good_result["coverage"]["enforced"]) == (6, 6)
    tu_bad_result = tiled_upscale_check(tu_bad["plan"])
    assert tu_bad_result["errors"] == 7
    assert tu_bad_result["warnings"] == 0
    assert tu_bad_result["tiled_upscale_ready"] is False
    assert tu_bad_result["complete"] is False
    assert tu_bad_result["output_verified"] is False
    assert {f["code"] for f in tu_bad_result["findings"]} == {
        "tiled-upscale-no-model",
        "tiled-upscale-output-size",
        "tiled-upscale-tile-count",
        "tiled-upscale-bad-pad",
        "tiled-upscale-seam-broken",
        "tiled-upscale-uncovered-pixels",
        "tiled-upscale-not-completed"}
    tu_warn_result = tiled_upscale_check(tu_warn["plan"])
    assert tu_warn_result["ok"] is True
    assert tu_warn_result["warnings"] == 2
    assert tu_warn_result["tiled_upscale_ready"] is False
    assert tu_warn_result["complete"] is True
    assert tu_warn_result["output_verified"] is False
    assert tu_warn_result["waived"] == []
    assert [f["code"] for f in tu_warn_result["findings"]] == [
        "tiled-upscale-small-pad",
        "tiled-upscale-seam-visible"]
    tu_wired = check_report(board, layers,
                            tiled_upscale=tu_good)
    assert tu_wired["passed"] and tu_wired["errors"] == 0
    tu_wired_bad = check_report(board, layers,
                                tiled_upscale=tu_bad)
    assert not tu_wired_bad["passed"] \
        and tu_wired_bad["errors"] == 7
    assert all(f["rule"] == "tiled_upscale"
               for f in tu_wired_bad["findings"])
    tu_reports = {
        "good": tiled_upscale_report(tu_good["plan"]),
        "bad": tiled_upscale_report(tu_bad["plan"]),
        "warn": tiled_upscale_report(tu_warn["plan"]),
    }
    tu_report_path = os.path.join(
        OUT_DIR, "film_tiled_upscale_report.json")
    with open(tu_report_path, "w", encoding="utf-8") as fh:
        json.dump(tu_reports, fh, indent=2,
                  ensure_ascii=False)
    print("tiled_upscale report:", tu_report_path)
    tu_sheet = _draw_tiled_upscale_sheet(tu_good, tu_bad)
    tu_sheet_path = os.path.join(
        OUT_DIR, "film_tiled_upscale_sheet.png")
    tu_sheet.save(tu_sheet_path)

    # Section 54: the palette gate (color-analysis-tool
    # model) — declared palette proven in OKLab: roles,
    # shares, distinctness, WCAG contrast, lightness
    # spread, measured frame shares counted off a
    # synthesised frame. Bad plants seven errors; warn
    # drifts measured shares by 4 points.
    pal_good = good_palette()
    pal_bad = bad_palette()
    pal_warn = warn_palette()
    print(palette_text(pal_good["plan"]))
    print()
    print(palette_text(pal_bad["plan"]))
    print()
    print(palette_text(pal_warn["plan"]))
    pal_good_result = palette_check(pal_good["plan"])
    assert pal_good_result["ok"] is True
    assert pal_good_result["warnings"] == 0
    assert pal_good_result["palette_ready"] is True
    assert pal_good_result["complete"] is True
    assert pal_good_result["palette_verified"] is True
    assert (pal_good_result["coverage"]["total"],
            pal_good_result["coverage"]["enforced"]) == (6, 6)
    pal_bad_result = palette_check(pal_bad["plan"])
    assert pal_bad_result["errors"] == 7
    assert pal_bad_result["warnings"] == 0
    assert pal_bad_result["palette_ready"] is False
    assert pal_bad_result["complete"] is False
    pal_warn_result = palette_check(pal_warn["plan"])
    assert pal_warn_result["ok"] is True
    assert pal_warn_result["warnings"] == 2
    assert pal_warn_result["palette_ready"] is False
    assert pal_warn_result["complete"] is True
    assert pal_warn_result["palette_verified"] is False
    pal_wired = check_report(board, layers, palette=pal_good)
    assert pal_wired["passed"] and pal_wired["errors"] == 0
    pal_wired_bad = check_report(board, layers,
                                 palette=pal_bad)
    assert not pal_wired_bad["passed"] \
        and pal_wired_bad["errors"] == 7
    assert all(f["rule"] == "palette"
               for f in pal_wired_bad["findings"])
    pal_reports = {
        "good": palette_report(pal_good["plan"]),
        "bad": palette_report(pal_bad["plan"]),
        "warn": palette_report(pal_warn["plan"]),
    }
    pal_report_path = os.path.join(
        OUT_DIR, "film_palette_report.json")
    with open(pal_report_path, "w", encoding="utf-8") as fh:
        json.dump(pal_reports, fh, indent=2,
                  ensure_ascii=False)
    print("palette report:", pal_report_path)
    pal_sheet = _draw_palette_sheet(pal_good, pal_bad)
    pal_sheet_path = os.path.join(
        OUT_DIR, "film_palette_sheet.png")
    pal_sheet.save(pal_sheet_path)

    # Section 55: the panorama stitch gate (stitching
    # model) — three overlapping crops blended back into
    # the plate, seam difference measured pixel by pixel,
    # exact union coverage computed by the gate. Bad
    # plants seven errors; warn thins the overlap and
    # softens the seam.
    sti_good = good_stitch()
    sti_bad = bad_stitch()
    sti_warn = warn_stitch()
    print(stitch_text(sti_good["plan"]))
    print()
    print(stitch_text(sti_bad["plan"]))
    print()
    print(stitch_text(sti_warn["plan"]))
    sti_good_result = stitch_check(sti_good["plan"])
    assert sti_good_result["ok"] is True
    assert sti_good_result["warnings"] == 0
    assert sti_good_result["stitch_ready"] is True
    assert sti_good_result["complete"] is True
    assert sti_good_result["stitch_verified"] is True
    assert (sti_good_result["coverage"]["total"],
            sti_good_result["coverage"]["enforced"]) == (6, 6)
    assert sti_good_result["facts"]["coverage"] == 1.0
    sti_bad_result = stitch_check(sti_bad["plan"])
    assert sti_bad_result["errors"] == 7
    assert sti_bad_result["warnings"] == 0
    assert sti_bad_result["stitch_ready"] is False
    assert sti_bad_result["complete"] is False
    sti_warn_result = stitch_check(sti_warn["plan"])
    assert sti_warn_result["ok"] is True
    assert sti_warn_result["warnings"] == 2
    assert sti_warn_result["stitch_ready"] is False
    assert sti_warn_result["complete"] is True
    assert sti_warn_result["stitch_verified"] is False
    sti_wired = check_report(board, layers, stitch=sti_good)
    assert sti_wired["passed"] and sti_wired["errors"] == 0
    sti_wired_bad = check_report(board, layers,
                                 stitch=sti_bad)
    assert not sti_wired_bad["passed"] \
        and sti_wired_bad["errors"] == 7
    assert all(f["rule"] == "stitch"
               for f in sti_wired_bad["findings"])
    sti_reports = {
        "good": stitch_report(sti_good["plan"]),
        "bad": stitch_report(sti_bad["plan"]),
        "warn": stitch_report(sti_warn["plan"]),
    }
    sti_report_path = os.path.join(
        OUT_DIR, "film_stitch_report.json")
    with open(sti_report_path, "w", encoding="utf-8") as fh:
        json.dump(sti_reports, fh, indent=2,
                  ensure_ascii=False)
    print("stitch report:", sti_report_path)
    sti_sheet = _draw_stitch_sheet(sti_good, sti_bad)
    sti_sheet_path = os.path.join(
        OUT_DIR, "film_stitch_sheet.png")
    sti_sheet.save(sti_sheet_path)
    # Section 56: the SVG export gate (svgo model) — a
    # real ornament SVG optimised by stripping comments,
    # metadata and whitespace, bytes/ids/texts/viewBox
    # measured off both versions, path data identical.
    # Bad plants seven errors; warn thins the savings
    # and softens the render difference.
    svg_good = good_svg_export()
    svg_bad = bad_svg_export()
    svg_warn = warn_svg_export()
    print(svg_export_text(svg_good["plan"]))
    print()
    print(svg_export_text(svg_bad["plan"]))
    print()
    print(svg_export_text(svg_warn["plan"]))
    svg_good_result = svg_export_check(svg_good["plan"])
    assert svg_good_result["ok"] is True
    assert svg_good_result["warnings"] == 0
    assert svg_good_result["svg_export_ready"] is True
    assert svg_good_result["complete"] is True
    assert svg_good_result["svg_export_verified"] is True
    assert (svg_good_result["coverage"]["total"],
            svg_good_result["coverage"]["enforced"]) == (6, 6)
    assert svg_good_result["facts"]["savings_fraction"] > 0.10
    assert svg_good_result["facts"]["render_diff"] == 0.0
    svg_bad_result = svg_export_check(svg_bad["plan"])
    assert svg_bad_result["errors"] == 7
    assert svg_bad_result["warnings"] == 0
    assert svg_bad_result["svg_export_ready"] is False
    assert svg_bad_result["complete"] is False
    svg_warn_result = svg_export_check(svg_warn["plan"])
    assert svg_warn_result["ok"] is True
    assert svg_warn_result["warnings"] == 2
    assert svg_warn_result["svg_export_ready"] is False
    assert svg_warn_result["complete"] is True
    assert svg_warn_result["svg_export_verified"] is False
    svg_wired = check_report(board, layers,
                             svg_export=svg_good)
    assert svg_wired["passed"] and svg_wired["errors"] == 0
    svg_wired_bad = check_report(board, layers,
                                 svg_export=svg_bad)
    assert not svg_wired_bad["passed"] \
        and svg_wired_bad["errors"] == 7
    assert all(f["rule"] == "svg_export"
               for f in svg_wired_bad["findings"])
    svg_reports = {
        "good": svg_export_report(svg_good["plan"]),
        "bad": svg_export_report(svg_bad["plan"]),
        "warn": svg_export_report(svg_warn["plan"]),
    }
    svg_report_path = os.path.join(
        OUT_DIR, "film_svg_export_report.json")
    with open(svg_report_path, "w", encoding="utf-8") as fh:
        json.dump(svg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("svg_export report:", svg_report_path)
    svg_sheet = _draw_svg_export_sheet(svg_good, svg_bad)
    svg_sheet_path = os.path.join(
        OUT_DIR, "film_svg_export_sheet.png")
    svg_sheet.save(svg_sheet_path)
    # Section 57: the texture atlas gate (PyTexturePacker
    # model) — twelve mixed-size sprites packed for real by
    # texture_atlas_pack (MaxRects), occupancy measured.
    # Bad plants seven errors; warn thins occupancy and
    # drops power-of-two.
    atlas_good = good_texture_atlas()
    atlas_bad = bad_texture_atlas()
    atlas_warn = warn_texture_atlas()
    print(texture_atlas_text(atlas_good["plan"]))
    print()
    print(texture_atlas_text(atlas_bad["plan"]))
    print()
    print(texture_atlas_text(atlas_warn["plan"]))
    atlas_good_result = texture_atlas_check(atlas_good["plan"])
    assert atlas_good_result["ok"] is True
    assert atlas_good_result["warnings"] == 0
    assert atlas_good_result["texture_atlas_ready"] is True
    assert atlas_good_result["complete"] is True
    assert atlas_good_result["texture_atlas_verified"] is True
    assert (atlas_good_result["coverage"]["total"],
            atlas_good_result["coverage"]["enforced"]) == (6, 6)
    assert atlas_good_result["facts"]["placed_count"] == 12
    assert atlas_good_result["facts"]["occupancy"] > 0.60
    atlas_bad_result = texture_atlas_check(atlas_bad["plan"])
    assert atlas_bad_result["errors"] == 7
    assert atlas_bad_result["warnings"] == 0
    assert atlas_bad_result["texture_atlas_ready"] is False
    assert atlas_bad_result["complete"] is False
    atlas_warn_result = texture_atlas_check(atlas_warn["plan"])
    assert atlas_warn_result["ok"] is True
    assert atlas_warn_result["warnings"] == 2
    assert atlas_warn_result["texture_atlas_ready"] is False
    assert atlas_warn_result["complete"] is True
    assert atlas_warn_result["texture_atlas_verified"] is False
    atlas_wired = check_report(board, layers,
                               texture_atlas=atlas_good)
    assert atlas_wired["passed"] and atlas_wired["errors"] == 0
    atlas_wired_bad = check_report(board, layers,
                                   texture_atlas=atlas_bad)
    assert not atlas_wired_bad["passed"] \
        and atlas_wired_bad["errors"] == 7
    assert all(f["rule"] == "texture_atlas"
               for f in atlas_wired_bad["findings"])
    atlas_reports = {
        "good": texture_atlas_report(atlas_good["plan"]),
        "bad": texture_atlas_report(atlas_bad["plan"]),
        "warn": texture_atlas_report(atlas_warn["plan"]),
    }
    atlas_report_path = os.path.join(
        OUT_DIR, "film_texture_atlas_report.json")
    with open(atlas_report_path, "w", encoding="utf-8") as fh:
        json.dump(atlas_reports, fh, indent=2,
                  ensure_ascii=False)
    print("texture_atlas report:", atlas_report_path)
    atlas_sheet = _draw_texture_atlas_sheet(atlas_good, atlas_bad)
    atlas_sheet_path = os.path.join(
        OUT_DIR, "film_texture_atlas_sheet.png")
    atlas_sheet.save(atlas_sheet_path)
    # Section 58: the ARAP deform gate (as-rigid-as-possible
    # model) — a 9x5 scarf mesh bent for real by arap_deform
    # (local/global ARAP), strain measured off the geometry.
    # Bad plants eight errors; warn bends harder and stops
    # unconverged.
    arap_good = good_arap()
    arap_bad = bad_arap()
    arap_warn = warn_arap()
    print(arap_text(arap_good["plan"]))
    print()
    print(arap_text(arap_bad["plan"]))
    print()
    print(arap_text(arap_warn["plan"]))
    arap_good_result = arap_check(arap_good["plan"])
    assert arap_good_result["ok"] is True
    assert arap_good_result["warnings"] == 0
    assert arap_good_result["arap_ready"] is True
    assert arap_good_result["complete"] is True
    assert arap_good_result["arap_verified"] is True
    assert (arap_good_result["coverage"]["total"],
            arap_good_result["coverage"]["enforced"]) == (6, 6)
    assert arap_good_result["facts"]["flipped"] == 0
    assert arap_good_result["facts"]["max_strain"] < 0.20
    arap_bad_result = arap_check(arap_bad["plan"])
    assert arap_bad_result["errors"] == 8
    assert arap_bad_result["warnings"] == 0
    assert arap_bad_result["arap_ready"] is False
    assert arap_bad_result["complete"] is False
    arap_warn_result = arap_check(arap_warn["plan"])
    assert arap_warn_result["ok"] is True
    assert arap_warn_result["warnings"] == 2
    assert arap_warn_result["arap_ready"] is False
    assert arap_warn_result["complete"] is True
    assert arap_warn_result["arap_verified"] is False
    arap_wired = check_report(board, layers,
                              arap=arap_good)
    assert arap_wired["passed"] and arap_wired["errors"] == 0
    arap_wired_bad = check_report(board, layers,
                                  arap=arap_bad)
    assert not arap_wired_bad["passed"] \
        and arap_wired_bad["errors"] == 8
    assert all(f["rule"] == "arap"
               for f in arap_wired_bad["findings"])
    arap_reports = {
        "good": arap_report(arap_good["plan"]),
        "bad": arap_report(arap_bad["plan"]),
        "warn": arap_report(arap_warn["plan"]),
    }
    arap_report_path = os.path.join(
        OUT_DIR, "film_arap_report.json")
    with open(arap_report_path, "w", encoding="utf-8") as fh:
        json.dump(arap_reports, fh, indent=2,
                  ensure_ascii=False)
    print("arap report:", arap_report_path)
    arap_sheet = _draw_arap_sheet(arap_good, arap_bad)
    arap_sheet_path = os.path.join(
        OUT_DIR, "film_arap_sheet.png")
    arap_sheet.save(arap_sheet_path)

    # Section 59: the shape morph gate (flubber model) — a
    # circle morphed into a star for real by morph_shapes
    # (arc-length resample + start alignment + eased frames),
    # crossings/area/travel measured off the frames. Bad
    # plants six errors; warn pinches a sharper star.
    morph_good = good_morph()
    morph_bad = bad_morph()
    morph_warn = warn_morph()
    print(morph_text(morph_good["plan"]))
    print()
    print(morph_text(morph_bad["plan"]))
    print()
    print(morph_text(morph_warn["plan"]))
    morph_good_result = morph_check(morph_good["plan"])
    assert morph_good_result["ok"] is True
    assert morph_good_result["warnings"] == 0
    assert morph_good_result["morph_ready"] is True
    assert morph_good_result["complete"] is True
    assert morph_good_result["morph_verified"] is True
    assert (morph_good_result["coverage"]["total"],
            morph_good_result["coverage"]["enforced"]) == (6, 6)
    assert morph_good_result["facts"]["self_intersections"] == 0
    assert morph_good_result["facts"]["endpoint_error"] == 0.0
    morph_bad_result = morph_check(morph_bad["plan"])
    assert morph_bad_result["errors"] == 6
    assert morph_bad_result["warnings"] == 0
    assert morph_bad_result["morph_ready"] is False
    assert morph_bad_result["complete"] is False
    morph_warn_result = morph_check(morph_warn["plan"])
    assert morph_warn_result["ok"] is True
    assert morph_warn_result["warnings"] == 1
    assert morph_warn_result["morph_ready"] is False
    assert morph_warn_result["complete"] is True
    assert morph_warn_result["morph_verified"] is False
    morph_wired = check_report(board, layers,
                               morph=morph_good)
    assert morph_wired["passed"] and morph_wired["errors"] == 0
    morph_wired_bad = check_report(board, layers,
                                   morph=morph_bad)
    assert not morph_wired_bad["passed"] \
        and morph_wired_bad["errors"] == 6
    assert all(f["rule"] == "morph"
               for f in morph_wired_bad["findings"])
    morph_reports = {
        "good": morph_report(morph_good["plan"]),
        "bad": morph_report(morph_bad["plan"]),
        "warn": morph_report(morph_warn["plan"]),
    }
    morph_report_path = os.path.join(
        OUT_DIR, "film_morph_report.json")
    with open(morph_report_path, "w", encoding="utf-8") as fh:
        json.dump(morph_reports, fh, indent=2,
                  ensure_ascii=False)
    print("morph report:", morph_report_path)
    morph_sheet = _draw_morph_sheet(morph_good, morph_bad)
    morph_sheet_path = os.path.join(
        OUT_DIR, "film_morph_sheet.png")
    morph_sheet.save(morph_sheet_path)

    # Section 60: the closed shot-sheet gate (html-anime
    # model) -- film_pipeline compiles the sheet, the schedule
    # expands it to 144 frames, measured drawings counted off
    # the schedule. Bad plants seven errors; warn leaves a
    # sheet hex unrendered.
    ss_good = good_shot_sheet()
    ss_bad = bad_shot_sheet()
    ss_warn = warn_shot_sheet()
    print(shot_sheet_text(ss_good["plan"]))
    print()
    print(shot_sheet_text(ss_bad["plan"]))
    print()
    print(shot_sheet_text(ss_warn["plan"]))
    ss_good_result = shot_sheet_check(ss_good["plan"])
    assert ss_good_result["ok"] is True
    assert ss_good_result["warnings"] == 0
    assert ss_good_result["shot_sheet_ready"] is True
    assert ss_good_result["complete"] is True
    assert ss_good_result["shot_sheet_verified"] is True
    assert (ss_good_result["coverage"]["total"],
            ss_good_result["coverage"]["enforced"]) == (6, 6)
    assert ss_good_result["facts"]["hero_shots"] == 1
    assert ss_good_result["facts"]["outside_hexes"] == []
    ss_bad_result = shot_sheet_check(ss_bad["plan"])
    assert ss_bad_result["errors"] == 7
    assert ss_bad_result["warnings"] == 0
    assert ss_bad_result["shot_sheet_ready"] is False
    assert ss_bad_result["complete"] is False
    ss_warn_result = shot_sheet_check(ss_warn["plan"])
    assert ss_warn_result["ok"] is True
    assert ss_warn_result["warnings"] == 1
    assert ss_warn_result["shot_sheet_ready"] is False
    assert ss_warn_result["complete"] is True
    assert ss_warn_result["shot_sheet_verified"] is False
    ss_wired = check_report(board, layers,
                            shot_sheet=ss_good)
    assert ss_wired["passed"] and ss_wired["errors"] == 0
    ss_wired_bad = check_report(board, layers,
                                shot_sheet=ss_bad)
    assert not ss_wired_bad["passed"] \
        and ss_wired_bad["errors"] == 7
    assert all(f["rule"] == "shot_sheet"
               for f in ss_wired_bad["findings"])
    ss_reports = {
        "good": shot_sheet_report(ss_good["plan"]),
        "bad": shot_sheet_report(ss_bad["plan"]),
        "warn": shot_sheet_report(ss_warn["plan"]),
    }
    ss_report_path = os.path.join(
        OUT_DIR, "film_shot_sheet_report.json")
    with open(ss_report_path, "w", encoding="utf-8") as fh:
        json.dump(ss_reports, fh, indent=2,
                  ensure_ascii=False)
    print("shot sheet report:", ss_report_path)
    ss_sheet_img = _draw_shot_sheet_sheet(ss_good, ss_bad)
    ss_sheet_path = os.path.join(
        OUT_DIR, "film_shot_sheet_sheet.png")
    ss_sheet_img.save(ss_sheet_path)

    # Section 61: the sprite manifest gate (sprite-gen model)
    # -- texture_atlas_pack packs 8 frames, the compiler builds
    # 2 animation timelines. Bad plants seven errors; warn
    # packs a frame nothing animates.
    sm_good = good_sprite_manifest()
    sm_bad = bad_sprite_manifest()
    sm_warn = warn_sprite_manifest()
    print(sprite_manifest_text(sm_good["plan"]))
    print()
    print(sprite_manifest_text(sm_bad["plan"]))
    print()
    print(sprite_manifest_text(sm_warn["plan"]))
    sm_good_result = sprite_manifest_check(sm_good["plan"])
    assert sm_good_result["ok"] is True
    assert sm_good_result["warnings"] == 0
    assert sm_good_result["sprite_manifest_ready"] is True
    assert sm_good_result["complete"] is True
    assert sm_good_result["sprite_manifest_verified"] is True
    assert (sm_good_result["coverage"]["total"],
            sm_good_result["coverage"]["enforced"]) == (6, 6)
    assert sm_good_result["facts"]["frames"] == 8
    assert sm_good_result["facts"]["max_pivot_drift"] == 0.0
    sm_bad_result = sprite_manifest_check(sm_bad["plan"])
    assert sm_bad_result["errors"] == 7
    assert sm_bad_result["warnings"] == 0
    assert sm_bad_result["sprite_manifest_ready"] is False
    assert sm_bad_result["complete"] is False
    sm_warn_result = sprite_manifest_check(sm_warn["plan"])
    assert sm_warn_result["ok"] is True
    assert sm_warn_result["warnings"] == 1
    assert sm_warn_result["sprite_manifest_ready"] is False
    assert sm_warn_result["complete"] is True
    assert sm_warn_result["sprite_manifest_verified"] is False
    sm_wired = check_report(board, layers,
                            sprite_manifest=sm_good)
    assert sm_wired["passed"] and sm_wired["errors"] == 0
    sm_wired_bad = check_report(board, layers,
                                sprite_manifest=sm_bad)
    assert not sm_wired_bad["passed"] \
        and sm_wired_bad["errors"] == 7
    assert all(f["rule"] == "sprite_manifest"
               for f in sm_wired_bad["findings"])
    sm_reports = {
        "good": sprite_manifest_report(sm_good["plan"]),
        "bad": sprite_manifest_report(sm_bad["plan"]),
        "warn": sprite_manifest_report(sm_warn["plan"]),
        "manifest": sm_good["plan"]["manifest"],
    }
    sm_report_path = os.path.join(
        OUT_DIR, "film_sprite_manifest_report.json")
    with open(sm_report_path, "w", encoding="utf-8") as fh:
        json.dump(sm_reports, fh, indent=2,
                  ensure_ascii=False)
    print("sprite manifest report:", sm_report_path)
    sm_sheet_img = _draw_sprite_manifest_sheet(sm_good, sm_bad)
    sm_sheet_path = os.path.join(
        OUT_DIR, "film_sprite_manifest_sheet.png")
    sm_sheet_img.save(sm_sheet_path)

    # Section 62: the Arabic font QA gate (fontspector/
    # fontbakery/shaperglot model) -- font_qa_probe really
    # reads the bundled Amiri-Bold sfnt/cmap/features against
    # the exact dua texts. Bad plants seven errors; warn
    # drops liga and drifts the family name.
    fq_good = good_font_qa()
    fq_bad = bad_font_qa()
    fq_warn = warn_font_qa()
    print(font_qa_text(fq_good["plan"]))
    print()
    print(font_qa_text(fq_bad["plan"]))
    print()
    print(font_qa_text(fq_warn["plan"]))
    fq_good_result = font_qa_check(fq_good["plan"])
    assert fq_good_result["ok"] is True
    assert fq_good_result["warnings"] == 0
    assert fq_good_result["font_qa_ready"] is True
    assert fq_good_result["complete"] is True
    assert fq_good_result["font_qa_verified"] is True
    assert (fq_good_result["coverage"]["total"],
            fq_good_result["coverage"]["enforced"]) == (6, 6)
    assert fq_good_result["facts"]["coverage"] == 1.0
    assert fq_good_result["facts"]["missing"] == []
    fq_bad_result = font_qa_check(fq_bad["plan"])
    assert fq_bad_result["errors"] == 7
    assert fq_bad_result["warnings"] == 0
    assert fq_bad_result["font_qa_ready"] is False
    assert fq_bad_result["complete"] is False
    fq_warn_result = font_qa_check(fq_warn["plan"])
    assert fq_warn_result["ok"] is True
    assert fq_warn_result["warnings"] == 2
    assert fq_warn_result["font_qa_ready"] is False
    assert fq_warn_result["complete"] is True
    assert fq_warn_result["font_qa_verified"] is False
    fq_wired = check_report(board, layers, font_qa=fq_good)
    assert fq_wired["passed"] and fq_wired["errors"] == 0
    fq_wired_bad = check_report(board, layers, font_qa=fq_bad)
    assert not fq_wired_bad["passed"] \
        and fq_wired_bad["errors"] == 7
    assert all(f["rule"] == "font_qa"
               for f in fq_wired_bad["findings"])
    fq_reports = {
        "good": font_qa_report(fq_good["plan"]),
        "bad": font_qa_report(fq_bad["plan"]),
        "warn": font_qa_report(fq_warn["plan"]),
    }
    fq_report_path = os.path.join(
        OUT_DIR, "film_font_qa_report.json")
    with open(fq_report_path, "w", encoding="utf-8") as fh:
        json.dump(fq_reports, fh, indent=2,
                  ensure_ascii=False)
    print("font qa report:", fq_report_path)
    fq_sheet_img = _draw_font_qa_sheet(fq_good, fq_bad)
    fq_sheet_path = os.path.join(
        OUT_DIR, "film_font_qa_sheet.png")
    fq_sheet_img.save(fq_sheet_path)

    # Section 63: the caption QA gate (caption-qa/
    # subtitle-validator model) -- caption_qa_parse really
    # parses the dua SRT; gate judges timing, reading speed,
    # layout and verbatim transcript. Bad plants eleven
    # errors; warn reads fast with a flashing gap.
    cq_good = good_caption_qa()
    cq_bad = bad_caption_qa()
    cq_warn = warn_caption_qa()
    print(caption_qa_text(cq_good["plan"]))
    print()
    print(caption_qa_text(cq_bad["plan"]))
    print()
    print(caption_qa_text(cq_warn["plan"]))
    cq_good_result = caption_qa_check(cq_good["plan"])
    assert cq_good_result["ok"] is True
    assert cq_good_result["warnings"] == 0
    assert cq_good_result["caption_qa_ready"] is True
    assert cq_good_result["complete"] is True
    assert cq_good_result["caption_qa_verified"] is True
    assert (cq_good_result["coverage"]["total"],
            cq_good_result["coverage"]["enforced"]) == (6, 6)
    assert cq_good_result["facts"]["cue_count"] == 3
    assert cq_good_result["facts"]["parse_errors"] == 0
    cq_bad_result = caption_qa_check(cq_bad["plan"])
    assert cq_bad_result["errors"] == 11
    assert cq_bad_result["warnings"] == 0
    assert cq_bad_result["caption_qa_ready"] is False
    assert cq_bad_result["complete"] is False
    cq_warn_result = caption_qa_check(cq_warn["plan"])
    assert cq_warn_result["ok"] is True
    assert cq_warn_result["warnings"] == 2
    assert cq_warn_result["caption_qa_ready"] is False
    assert cq_warn_result["complete"] is True
    assert cq_warn_result["caption_qa_verified"] is False
    cq_wired = check_report(board, layers, caption_qa=cq_good)
    assert cq_wired["passed"] and cq_wired["errors"] == 0
    cq_wired_bad = check_report(board, layers,
                                caption_qa=cq_bad)
    assert not cq_wired_bad["passed"] \
        and cq_wired_bad["errors"] == 11
    assert all(f["rule"] == "caption_qa"
               for f in cq_wired_bad["findings"])
    cq_reports = {
        "good": caption_qa_report(cq_good["plan"]),
        "bad": caption_qa_report(cq_bad["plan"]),
        "warn": caption_qa_report(cq_warn["plan"]),
    }
    cq_report_path = os.path.join(
        OUT_DIR, "film_caption_qa_report.json")
    with open(cq_report_path, "w", encoding="utf-8") as fh:
        json.dump(cq_reports, fh, indent=2,
                  ensure_ascii=False)
    print("caption qa report:", cq_report_path)
    cq_sheet_img = _draw_caption_qa_sheet(cq_good, cq_bad)
    cq_sheet_path = os.path.join(
        OUT_DIR, "film_caption_qa_sheet.png")
    cq_sheet_img.save(cq_sheet_path)
    # Section 64: the Arabic spelling margin gate
    # (tinyfix-ar model) -- arabic_spell_fix really corrects
    # the dua copy; swaps only past the margin, protected
    # dialect word كده untouched. Bad plants eight errors;
    # warn keeps an uncertain word verbatim.
    as_good = good_arabic_spell()
    as_bad = bad_arabic_spell()
    as_warn = warn_arabic_spell()
    print(arabic_spell_text(as_good["plan"]))
    print()
    print(arabic_spell_text(as_bad["plan"]))
    print()
    print(arabic_spell_text(as_warn["plan"]))
    as_good_result = arabic_spell_check(as_good["plan"])
    assert as_good_result["ok"] is True
    assert as_good_result["warnings"] == 0
    assert as_good_result["arabic_spell_ready"] is True
    assert as_good_result["complete"] is True
    assert as_good_result["arabic_spell_verified"] is True
    assert (as_good_result["coverage"]["total"],
            as_good_result["coverage"]["enforced"]) == (6, 6)
    assert as_good_result["facts"]["changed"] == 2
    assert as_good_result["facts"]["protected_kept"] == 1
    assert as_good["plan"]["measured"]["corrected"].endswith(
        "كده")
    as_bad_result = arabic_spell_check(as_bad["plan"])
    assert as_bad_result["errors"] == 8
    assert as_bad_result["warnings"] == 0
    assert as_bad_result["arabic_spell_ready"] is False
    assert as_bad_result["complete"] is False
    as_warn_result = arabic_spell_check(as_warn["plan"])
    assert as_warn_result["ok"] is True
    assert as_warn_result["warnings"] == 1
    assert as_warn_result["arabic_spell_ready"] is False
    assert as_warn_result["complete"] is True
    assert as_warn_result["arabic_spell_verified"] is False
    as_wired = check_report(board, layers,
                            arabic_spell=as_good)
    assert as_wired["passed"] and as_wired["errors"] == 0
    as_wired_bad = check_report(board, layers,
                                arabic_spell=as_bad)
    assert not as_wired_bad["passed"] \
        and as_wired_bad["errors"] == 8
    assert all(f["rule"] == "arabic_spell"
               for f in as_wired_bad["findings"])
    as_reports = {
        "good": arabic_spell_report(as_good["plan"]),
        "bad": arabic_spell_report(as_bad["plan"]),
        "warn": arabic_spell_report(as_warn["plan"]),
    }
    as_report_path = os.path.join(
        OUT_DIR, "film_arabic_spell_report.json")
    with open(as_report_path, "w", encoding="utf-8") as fh:
        json.dump(as_reports, fh, indent=2,
                  ensure_ascii=False)
    print("arabic spell report:", as_report_path)
    as_sheet_img = _draw_arabic_spell_sheet(as_good, as_bad)
    as_sheet_path = os.path.join(
        OUT_DIR, "film_arabic_spell_sheet.png")
    as_sheet_img.save(as_sheet_path)
    # Section 65: the grade-to-LUT gate
    # (scenario-video-color-grade model) -- the dawn-gold
    # grade really bakes into a 33^3 .cube, re-parses clean
    # and probes on still pixels. Bad plants eight errors;
    # warn clips 5% of the still.
    gl_good = good_grade_lut()
    gl_bad = bad_grade_lut()
    gl_warn = warn_grade_lut()
    print(grade_lut_text(gl_good["plan"]))
    print()
    print(grade_lut_text(gl_bad["plan"]))
    print()
    print(grade_lut_text(gl_warn["plan"]))
    gl_good_result = grade_lut_check(gl_good["plan"])
    assert gl_good_result["ok"] is True
    assert gl_good_result["warnings"] == 0
    assert gl_good_result["grade_lut_ready"] is True
    assert gl_good_result["complete"] is True
    assert gl_good_result["grade_lut_verified"] is True
    assert (gl_good_result["coverage"]["total"],
            gl_good_result["coverage"]["enforced"]) == (6, 6)
    assert gl_good_result["facts"]["entry_count"] == 35937
    assert gl_good_result["facts"]["clipped_share"] == 0.0
    gl_bad_result = grade_lut_check(gl_bad["plan"])
    assert gl_bad_result["errors"] == 8
    assert gl_bad_result["warnings"] == 0
    assert gl_bad_result["grade_lut_ready"] is False
    assert gl_bad_result["complete"] is False
    gl_warn_result = grade_lut_check(gl_warn["plan"])
    assert gl_warn_result["ok"] is True
    assert gl_warn_result["warnings"] == 1
    assert gl_warn_result["grade_lut_ready"] is False
    assert gl_warn_result["complete"] is True
    assert gl_warn_result["grade_lut_verified"] is False
    gl_wired = check_report(board, layers,
                            grade_lut=gl_good)
    assert gl_wired["passed"] and gl_wired["errors"] == 0
    gl_wired_bad = check_report(board, layers,
                                grade_lut=gl_bad)
    assert not gl_wired_bad["passed"] \
        and gl_wired_bad["errors"] == 8
    assert all(f["rule"] == "grade_lut"
               for f in gl_wired_bad["findings"])
    gl_reports = {
        "good": grade_lut_report(gl_good["plan"]),
        "bad": grade_lut_report(gl_bad["plan"]),
        "warn": grade_lut_report(gl_warn["plan"]),
    }
    gl_report_path = os.path.join(
        OUT_DIR, "film_grade_lut_report.json")
    with open(gl_report_path, "w", encoding="utf-8") as fh:
        json.dump(gl_reports, fh, indent=2,
                  ensure_ascii=False)
    print("grade lut report:", gl_report_path)
    gl_cube = grade_lut_compile(_GRADE_LUT_RECIPE,
                                title="dawn-gold")
    gl_cube_path = os.path.join(
        OUT_DIR, "film_grade_lut_dawn_gold.cube")
    with open(gl_cube_path, "w", encoding="utf-8") as fh:
        fh.write(gl_cube["cube"])
    print("grade lut cube:", gl_cube_path)
    gl_sheet_img = _draw_grade_lut_sheet(gl_good, gl_bad)
    gl_sheet_path = os.path.join(
        OUT_DIR, "film_grade_lut_sheet.png")
    gl_sheet_img.save(gl_sheet_path)
    # Section 66: the auto-grade gate (fullgrade model) --
    # the tungsten still really measures, corrects and
    # re-measures; its recipe bakes through grade_lut_compile.
    # Bad plants eight errors; warn leaves a small cast.
    ag_good = good_auto_grade()
    ag_bad = bad_auto_grade()
    ag_warn = warn_auto_grade()
    print(auto_grade_text(ag_good["plan"]))
    print()
    print(auto_grade_text(ag_bad["plan"]))
    print()
    print(auto_grade_text(ag_warn["plan"]))
    ag_good_result = auto_grade_check(ag_good["plan"])
    assert ag_good_result["ok"] is True
    assert ag_good_result["warnings"] == 0
    assert ag_good_result["auto_grade_ready"] is True
    assert ag_good_result["complete"] is True
    assert ag_good_result["auto_grade_verified"] is True
    assert (ag_good_result["coverage"]["total"],
            ag_good_result["coverage"]["enforced"]) == (6, 6)
    assert ag_good_result["facts"]["cast_before"] > 0.6
    assert ag_good_result["facts"]["cast_after"] < 0.04
    assert ag_good_result["facts"]["clipped_share"] == 0.0
    ag_lut = grade_lut_compile(
        ag_good_result["facts"]["recipe"],
        title="tungsten-corrected")
    assert ag_lut["entry_count"] == 35937
    ag_bad_result = auto_grade_check(ag_bad["plan"])
    assert ag_bad_result["errors"] == 8, ag_bad_result
    assert ag_bad_result["warnings"] == 0
    assert ag_bad_result["auto_grade_ready"] is False
    assert ag_bad_result["complete"] is False
    ag_warn_result = auto_grade_check(ag_warn["plan"])
    assert ag_warn_result["ok"] is True
    assert ag_warn_result["warnings"] == 1
    assert ag_warn_result["auto_grade_ready"] is False
    assert ag_warn_result["complete"] is True
    assert ag_warn_result["auto_grade_verified"] is False
    ag_wired = check_report(board, layers,
                            auto_grade=ag_good)
    assert ag_wired["passed"] and ag_wired["errors"] == 0
    ag_wired_bad = check_report(board, layers,
                                auto_grade=ag_bad)
    assert not ag_wired_bad["passed"] \
        and ag_wired_bad["errors"] == 8
    assert all(f["rule"] == "auto_grade"
               for f in ag_wired_bad["findings"])
    ag_reports = {
        "good": auto_grade_report(ag_good["plan"]),
        "bad": auto_grade_report(ag_bad["plan"]),
        "warn": auto_grade_report(ag_warn["plan"]),
    }
    ag_report_path = os.path.join(
        OUT_DIR, "film_auto_grade_report.json")
    with open(ag_report_path, "w", encoding="utf-8") as fh:
        json.dump(ag_reports, fh, indent=2,
                  ensure_ascii=False)
    print("auto grade report:", ag_report_path)
    ag_sheet_img = _draw_auto_grade_sheet(ag_good, ag_bad)
    ag_sheet_path = os.path.join(
        OUT_DIR, "film_auto_grade_sheet.png")
    ag_sheet_img.save(ag_sheet_path)
    # Section 67: the word-caption round-trip gate
    # (lattifai-captions model) -- dua word timings really
    # compile to word-timed WebVTT + SRT and re-parse with
    # zero drift. Bad plants eight errors; warn reads fast.
    wc_good = good_word_caption()
    wc_bad = bad_word_caption()
    wc_warn = warn_word_caption()
    print(word_caption_text(wc_good["plan"]))
    print()
    print(word_caption_text(wc_bad["plan"]))
    print()
    print(word_caption_text(wc_warn["plan"]))
    wc_good_result = word_caption_check(wc_good["plan"])
    assert wc_good_result["ok"] is True
    assert wc_good_result["warnings"] == 0
    assert wc_good_result["word_caption_ready"] is True
    assert wc_good_result["complete"] is True
    assert wc_good_result["word_caption_verified"] is True
    assert (wc_good_result["coverage"]["total"],
            wc_good_result["coverage"]["enforced"]) == (6, 6)
    assert wc_good_result["facts"]["word_count"] == 10
    assert wc_good_result["facts"]["cue_count"] == 2
    assert wc_good_result["facts"]["max_drift_s"] == 0.0
    assert wc_good_result["facts"]["verbatim"] is True
    wc_parsed = word_caption_parse_vtt(
        wc_good["plan"]["measured"]["vtt"])
    assert [w["word"] for w in wc_parsed["words"]] == [
        w for w, _a, _b in _word_caption_words()]
    assert wc_parsed["parse_errors"] == []
    wc_bad_result = word_caption_check(wc_bad["plan"])
    assert wc_bad_result["errors"] == 8, wc_bad_result
    assert wc_bad_result["warnings"] == 0
    assert wc_bad_result["word_caption_ready"] is False
    assert wc_bad_result["complete"] is False
    wc_warn_result = word_caption_check(wc_warn["plan"])
    assert wc_warn_result["ok"] is True
    assert wc_warn_result["warnings"] == 1
    assert wc_warn_result["word_caption_ready"] is False
    assert wc_warn_result["complete"] is True
    assert wc_warn_result["word_caption_verified"] is False
    wc_wired = check_report(board, layers,
                            word_caption=wc_good)
    assert wc_wired["passed"] and wc_wired["errors"] == 0
    wc_wired_bad = check_report(board, layers,
                                word_caption=wc_bad)
    assert not wc_wired_bad["passed"] \
        and wc_wired_bad["errors"] == 8
    assert all(f["rule"] == "word_caption"
               for f in wc_wired_bad["findings"])
    wc_reports = {
        "good": word_caption_report(wc_good["plan"]),
        "bad": word_caption_report(wc_bad["plan"]),
        "warn": word_caption_report(wc_warn["plan"]),
    }
    wc_report_path = os.path.join(
        OUT_DIR, "film_word_caption_report.json")
    with open(wc_report_path, "w", encoding="utf-8") as fh:
        json.dump(wc_reports, fh, indent=2,
                  ensure_ascii=False)
    print("word caption report:", wc_report_path)
    wc_vtt_path = os.path.join(
        OUT_DIR, "film_word_caption_dua.vtt")
    with open(wc_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(wc_good["plan"]["measured"]["vtt"])
    print("word caption vtt:", wc_vtt_path)
    wc_sheet_img = _draw_word_caption_sheet(wc_good, wc_bad)
    wc_sheet_path = os.path.join(
        OUT_DIR, "film_word_caption_sheet.png")
    wc_sheet_img.save(wc_sheet_path)
    # Section 68: the voice-activity gate (voxprep model)
    # -- dua phrases really segmented from PCM by adaptive
    # threshold. Bad plants eight errors; warn leaves a gap.
    vad_good = good_vad()
    vad_bad = bad_vad()
    vad_warn = warn_vad()
    print(vad_text(vad_good["plan"]))
    print()
    print(vad_text(vad_bad["plan"]))
    print()
    print(vad_text(vad_warn["plan"]))
    vad_good_result = vad_check(vad_good["plan"])
    assert vad_good_result["ok"] is True
    assert vad_good_result["warnings"] == 0
    assert vad_good_result["vad_ready"] is True
    assert vad_good_result["complete"] is True
    assert vad_good_result["vad_verified"] is True
    assert (vad_good_result["coverage"]["total"],
            vad_good_result["coverage"]["enforced"]) == (6, 6)
    assert vad_good_result["facts"]["segment_count"] == 3
    assert 0.5 < vad_good_result["facts"]["speech_ratio"] < 0.8
    vad_bad_result = vad_check(vad_bad["plan"])
    assert vad_bad_result["errors"] == 8, vad_bad_result
    assert vad_bad_result["warnings"] == 0
    assert vad_bad_result["vad_ready"] is False
    assert vad_bad_result["complete"] is False
    vad_warn_result = vad_check(vad_warn["plan"])
    assert vad_warn_result["ok"] is True
    assert vad_warn_result["warnings"] == 1
    assert vad_warn_result["vad_ready"] is False
    assert vad_warn_result["complete"] is True
    assert vad_warn_result["vad_verified"] is False
    vad_wired = check_report(board, layers, vad=vad_good)
    assert vad_wired["passed"] and vad_wired["errors"] == 0
    vad_wired_bad = check_report(board, layers, vad=vad_bad)
    assert not vad_wired_bad["passed"] \
        and vad_wired_bad["errors"] == 8
    assert all(f["rule"] == "vad"
               for f in vad_wired_bad["findings"])
    vad_reports = {
        "good": vad_report(vad_good["plan"]),
        "bad": vad_report(vad_bad["plan"]),
        "warn": vad_report(vad_warn["plan"]),
    }
    vad_report_path = os.path.join(
        OUT_DIR, "film_vad_report.json")
    with open(vad_report_path, "w", encoding="utf-8") as fh:
        json.dump(vad_reports, fh, indent=2,
                  ensure_ascii=False)
    print("vad report:", vad_report_path)
    vad_segments_path = os.path.join(
        OUT_DIR, "film_vad_segments.json")
    with open(vad_segments_path, "w", encoding="utf-8") as fh:
        json.dump(vad_good["plan"]["measured"], fh, indent=2,
                  ensure_ascii=False)
    print("vad segments:", vad_segments_path)
    vad_sheet_img = _draw_vad_sheet(vad_good, vad_bad)
    vad_sheet_path = os.path.join(
        OUT_DIR, "film_vad_sheet.png")
    vad_sheet_img.save(vad_sheet_path)
    # Section 69: the lyric-anchor gate (lyrics-transcriber
    # model) -- known dua words really aligned to ASR timings,
    # misheard/dropped words interpolated, verbatim shipped
    # into word captions. Bad plants eight errors; warn hears
    # only 7/10.
    la_good = good_lyric_anchor()
    la_bad = bad_lyric_anchor()
    la_warn = warn_lyric_anchor()
    print(lyric_anchor_text(la_good["plan"]))
    print()
    print(lyric_anchor_text(la_bad["plan"]))
    print()
    print(lyric_anchor_text(la_warn["plan"]))
    la_good_result = lyric_anchor_check(la_good["plan"])
    assert la_good_result["ok"] is True
    assert la_good_result["warnings"] == 0
    assert la_good_result["lyric_anchor_ready"] is True
    assert la_good_result["complete"] is True
    assert la_good_result["lyric_anchor_verified"] is True
    assert (la_good_result["coverage"]["total"],
            la_good_result["coverage"]["enforced"]) == (6, 6)
    assert la_good_result["facts"]["anchored_count"] == 8
    assert la_good_result["facts"]["anchor_ratio"] == 0.8
    assert la_good_result["facts"]["interpolated_count"] == 2
    la_timings = la_good["plan"]["measured"]["timings"]
    assert [t["word"] for t in la_timings] == \
        _lyric_anchor_known()
    assert [t["source"] for t in la_timings].count(
        "interpolated") == 2
    la_caption = word_caption_compile(
        [(t["word"], t["start_s"], t["end_s"])
         for t in la_timings])
    assert la_caption["verbatim"] is True
    assert la_caption["max_drift_s"] == 0.0
    la_bad_result = lyric_anchor_check(la_bad["plan"])
    assert la_bad_result["errors"] == 8, la_bad_result
    assert la_bad_result["warnings"] == 0
    assert la_bad_result["lyric_anchor_ready"] is False
    assert la_bad_result["complete"] is False
    la_warn_result = lyric_anchor_check(la_warn["plan"])
    assert la_warn_result["ok"] is True
    assert la_warn_result["warnings"] == 1
    assert la_warn_result["lyric_anchor_ready"] is False
    assert la_warn_result["complete"] is True
    assert la_warn_result["lyric_anchor_verified"] is False
    la_wired = check_report(board, layers, lyric_anchor=la_good)
    assert la_wired["passed"] and la_wired["errors"] == 0
    la_wired_bad = check_report(board, layers,
                                lyric_anchor=la_bad)
    assert not la_wired_bad["passed"] \
        and la_wired_bad["errors"] == 8
    assert all(f["rule"] == "lyric_anchor"
               for f in la_wired_bad["findings"])
    la_reports = {
        "good": lyric_anchor_report(la_good["plan"]),
        "bad": lyric_anchor_report(la_bad["plan"]),
        "warn": lyric_anchor_report(la_warn["plan"]),
    }
    la_report_path = os.path.join(
        OUT_DIR, "film_lyric_anchor_report.json")
    with open(la_report_path, "w", encoding="utf-8") as fh:
        json.dump(la_reports, fh, indent=2,
                  ensure_ascii=False)
    print("lyric anchor report:", la_report_path)
    la_timings_path = os.path.join(
        OUT_DIR, "film_lyric_anchor_timings.json")
    with open(la_timings_path, "w", encoding="utf-8") as fh:
        json.dump(la_good["plan"]["measured"], fh, indent=2,
                  ensure_ascii=False)
    print("lyric anchor timings:", la_timings_path)
    la_vtt_path = os.path.join(
        OUT_DIR, "film_lyric_anchor_dua.vtt")
    with open(la_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(la_caption["vtt"])
    print("lyric anchor vtt:", la_vtt_path)
    la_sheet_img = _draw_lyric_anchor_sheet(la_good, la_bad)
    la_sheet_path = os.path.join(
        OUT_DIR, "film_lyric_anchor_sheet.png")
    la_sheet_img.save(la_sheet_path)

    # Section 70: the text-on-path gate (text_on_path model)
    # -- whole dua words really laid along an arc by arc
    # length, RTL, measured widths, tangent angles. Bad
    # plants eight errors; warn covers >90% of the path.
    tp_good = good_text_path()
    tp_bad = bad_text_path()
    tp_warn = warn_text_path()
    print(text_path_text(tp_good["plan"]))
    print()
    print(text_path_text(tp_bad["plan"]))
    print()
    print(text_path_text(tp_warn["plan"]))
    tp_good_result = text_path_check(tp_good["plan"])
    assert tp_good_result["ok"] is True
    assert tp_good_result["warnings"] == 0
    assert tp_good_result["text_path_ready"] is True
    assert tp_good_result["complete"] is True
    assert tp_good_result["text_path_verified"] is True
    assert (tp_good_result["coverage"]["total"],
            tp_good_result["coverage"]["enforced"]) == (6, 6)
    tp_placements = tp_good["plan"]["measured"]["placements"]
    assert [p["word"] for p in tp_placements] == _text_path_words()
    # RTL: first word sits furthest along the path
    assert tp_placements[0]["s_start"] > tp_placements[-1]["s_start"]
    assert tp_good_result["facts"]["overflow_px"] == 0.0
    tp_bad_result = text_path_check(tp_bad["plan"])
    assert tp_bad_result["errors"] == 8, tp_bad_result
    assert tp_bad_result["warnings"] == 0
    assert tp_bad_result["text_path_ready"] is False
    assert tp_bad_result["complete"] is False
    tp_warn_result = text_path_check(tp_warn["plan"])
    assert tp_warn_result["ok"] is True
    assert tp_warn_result["warnings"] == 1, tp_warn_result
    assert tp_warn_result["text_path_ready"] is False
    assert tp_warn_result["complete"] is True
    assert tp_warn_result["text_path_verified"] is False
    tp_wired = check_report(board, layers, text_path=tp_good)
    assert tp_wired["passed"] and tp_wired["errors"] == 0
    tp_wired_bad = check_report(board, layers, text_path=tp_bad)
    assert not tp_wired_bad["passed"] \
        and tp_wired_bad["errors"] == 8
    assert all(f["rule"] == "text_path"
               for f in tp_wired_bad["findings"])
    tp_reports = {
        "good": text_path_report(tp_good["plan"]),
        "bad": text_path_report(tp_bad["plan"]),
        "warn": text_path_report(tp_warn["plan"]),
    }
    tp_report_path = os.path.join(
        OUT_DIR, "film_text_path_report.json")
    with open(tp_report_path, "w", encoding="utf-8") as fh:
        json.dump(tp_reports, fh, indent=2, ensure_ascii=False)
    print("text path report:", tp_report_path)
    tp_layout_path = os.path.join(
        OUT_DIR, "film_text_path_layout.json")
    with open(tp_layout_path, "w", encoding="utf-8") as fh:
        json.dump(tp_good["plan"]["measured"], fh, indent=2,
                  ensure_ascii=False)
    print("text path layout:", tp_layout_path)
    tp_sheet_img = _draw_text_path_sheet(tp_good, tp_bad)
    tp_sheet_path = os.path.join(
        OUT_DIR, "film_text_path_sheet.png")
    tp_sheet_img.save(tp_sheet_path)

    # Section 71: the kinetic-text gate (kinetic_text model)
    # -- 7 dua words sampled frame by frame, whole shaped
    # words rise/fade, active word scales, then settles.
    # Bad plants eight errors; warn rises too tall.
    kt_good = good_kinetic_text()
    kt_bad = bad_kinetic_text()
    kt_warn = warn_kinetic_text()
    print(kinetic_text_text(kt_good["plan"]))
    print()
    print(kinetic_text_text(kt_bad["plan"]))
    print()
    print(kinetic_text_text(kt_warn["plan"]))
    kt_good_result = kinetic_text_check(kt_good["plan"])
    assert kt_good_result["ok"] is True
    assert kt_good_result["warnings"] == 0
    assert kt_good_result["kinetic_text_ready"] is True
    assert kt_good_result["complete"] is True
    assert kt_good_result["kinetic_text_verified"] is True
    assert (kt_good_result["coverage"]["total"],
            kt_good_result["coverage"]["enforced"]) == (6, 6)
    kt_measured = kt_good["plan"]["measured"]
    assert kt_measured["shaped_once"] is True
    assert kt_measured["frame_count"] == 133
    assert kt_measured["max_scale"] == 1.12
    assert kt_measured["max_dy_jump_px"] <= 10.0
    assert all([st["word"] for st in fr["words"]]
               == [w["word"] for w in _kinetic_text_words()]
               for fr in kt_measured["frames"])
    kt_bad_result = kinetic_text_check(kt_bad["plan"])
    assert kt_bad_result["errors"] == 8, kt_bad_result
    assert kt_bad_result["warnings"] == 0
    assert kt_bad_result["kinetic_text_ready"] is False
    assert kt_bad_result["complete"] is False
    kt_warn_result = kinetic_text_check(kt_warn["plan"])
    assert kt_warn_result["ok"] is True
    assert kt_warn_result["warnings"] == 1, kt_warn_result
    assert kt_warn_result["kinetic_text_ready"] is False
    assert kt_warn_result["complete"] is True
    assert kt_warn_result["kinetic_text_verified"] is False
    kt_wired = check_report(board, layers, kinetic_text=kt_good)
    assert kt_wired["passed"] and kt_wired["errors"] == 0
    kt_wired_bad = check_report(board, layers,
                                kinetic_text=kt_bad)
    assert not kt_wired_bad["passed"] \
        and kt_wired_bad["errors"] == 8
    assert all(f["rule"] == "kinetic_text"
               for f in kt_wired_bad["findings"])
    kt_reports = {
        "good": kinetic_text_report(kt_good["plan"]),
        "bad": kinetic_text_report(kt_bad["plan"]),
        "warn": kinetic_text_report(kt_warn["plan"]),
    }
    kt_report_path = os.path.join(
        OUT_DIR, "film_kinetic_text_report.json")
    with open(kt_report_path, "w", encoding="utf-8") as fh:
        json.dump(kt_reports, fh, indent=2, ensure_ascii=False)
    print("kinetic text report:", kt_report_path)
    kt_frames_path = os.path.join(
        OUT_DIR, "film_kinetic_text_frames.json")
    with open(kt_frames_path, "w", encoding="utf-8") as fh:
        json.dump(kt_measured, fh, indent=2, ensure_ascii=False)
    print("kinetic text frames:", kt_frames_path)
    kt_sheet_img = _draw_kinetic_text_sheet(kt_good, kt_bad)
    kt_sheet_path = os.path.join(
        OUT_DIR, "film_kinetic_text_sheet.png")
    kt_sheet_img.save(kt_sheet_path)

    # Section 72: the Arabic-fold gate (arabic_text_kit
    # model) -- a vocalized dua line folds for matching
    # only; the unvocalized query highlights the exact
    # original span. Bad plants eight errors; warn queries
    # a thin fragment.
    af_good = good_arabic_fold()
    af_bad = bad_arabic_fold()
    af_warn = warn_arabic_fold()
    print(arabic_fold_text(af_good["plan"]))
    print()
    print(arabic_fold_text(af_bad["plan"]))
    print()
    print(arabic_fold_text(af_warn["plan"]))
    af_good_result = arabic_fold_check(af_good["plan"])
    assert af_good_result["ok"] is True
    assert af_good_result["warnings"] == 0
    assert af_good_result["arabic_fold_ready"] is True
    assert af_good_result["complete"] is True
    assert af_good_result["arabic_fold_verified"] is True
    assert (af_good_result["coverage"]["total"],
            af_good_result["coverage"]["enforced"]) == (6, 6)
    af_measured = af_good["plan"]["measured"]
    assert af_measured["original_len"] == 86
    assert af_measured["folded_len"] == 53
    assert af_measured["counts"]["harakat"] == 33
    assert af_measured["counts"]["digits"] == 4
    assert af_good["plan"]["source"]["display"] == \
        _arabic_fold_line()
    af_match = af_measured["matches"][0]
    assert (af_match["start"], af_match["end"]) == (29, 53)
    assert af_match["original"] == "الْعَفْوَ وَالْعَافِيَةَ"
    assert arabic_fold(af_match["original"])["folded"] == \
        "العفو والعافيه"
    af_bad_result = arabic_fold_check(af_bad["plan"])
    assert af_bad_result["errors"] == 8, af_bad_result
    assert af_bad_result["warnings"] == 0
    assert af_bad_result["arabic_fold_ready"] is False
    assert af_bad_result["complete"] is False
    af_warn_result = arabic_fold_check(af_warn["plan"])
    assert af_warn_result["ok"] is True
    assert af_warn_result["warnings"] == 1, af_warn_result
    assert af_warn_result["arabic_fold_ready"] is False
    assert af_warn_result["complete"] is True
    assert af_warn_result["arabic_fold_verified"] is False
    af_wired = check_report(board, layers, arabic_fold=af_good)
    assert af_wired["passed"] and af_wired["errors"] == 0
    af_wired_bad = check_report(board, layers,
                                arabic_fold=af_bad)
    assert not af_wired_bad["passed"] \
        and af_wired_bad["errors"] == 8
    assert all(f["rule"] == "arabic_fold"
               for f in af_wired_bad["findings"])
    af_reports = {
        "good": arabic_fold_report(af_good["plan"]),
        "bad": arabic_fold_report(af_bad["plan"]),
        "warn": arabic_fold_report(af_warn["plan"]),
    }
    af_report_path = os.path.join(
        OUT_DIR, "film_arabic_fold_report.json")
    with open(af_report_path, "w", encoding="utf-8") as fh:
        json.dump(af_reports, fh, indent=2, ensure_ascii=False)
    print("arabic fold report:", af_report_path)
    af_sheet_img = _draw_arabic_fold_sheet(af_good, af_bad)
    af_sheet_path = os.path.join(
        OUT_DIR, "film_arabic_fold_sheet.png")
    af_sheet_img.save(af_sheet_path)

    # Section 73: the penfill hatch gate (penfill model) --
    # a concave coat outline filled with pen strokes clipped
    # exactly to it, boustrophedon order. Bad plants eight
    # errors; warn inks near-solid.
    pf_good = good_penfill()
    pf_bad = bad_penfill()
    pf_warn = warn_penfill()
    pf_holes = holes_penfill()
    print(penfill_text(pf_good["plan"]))
    print()
    print(penfill_text(pf_bad["plan"]))
    print()
    print(penfill_text(pf_warn["plan"]))
    print()
    print(penfill_text(pf_holes["plan"]))
    pf_good_result = penfill_check(pf_good["plan"])
    assert pf_good_result["ok"] is True
    assert pf_good_result["warnings"] == 0
    assert pf_good_result["penfill_ready"] is True
    assert pf_good_result["complete"] is True
    assert pf_good_result["penfill_verified"] is True
    assert (pf_good_result["coverage"]["total"],
            pf_good_result["coverage"]["enforced"]) == (6, 6)
    pf_measured = pf_good["plan"]["measured"]
    assert pf_measured["segment_count"] == 17
    assert pf_measured["line_count"] == 17
    assert pf_measured["ink_coverage"] == 0.2144
    assert pf_measured["area"] == 35550.0
    pf_bad_result = penfill_check(pf_bad["plan"])
    assert pf_bad_result["errors"] == 8, pf_bad_result
    assert pf_bad_result["warnings"] == 0
    assert pf_bad_result["penfill_ready"] is False
    pf_warn_result = penfill_check(pf_warn["plan"])
    assert pf_warn_result["ok"] is True
    assert pf_warn_result["warnings"] == 1, pf_warn_result
    assert pf_warn_result["penfill_ready"] is False
    assert pf_warn_result["complete"] is True
    assert pf_warn_result["penfill_verified"] is False
    pf_wired = check_report(board, layers, penfill=pf_good)
    assert pf_wired["passed"] and pf_wired["errors"] == 0
    pf_wired_bad = check_report(board, layers, penfill=pf_bad)
    assert not pf_wired_bad["passed"] \
        and pf_wired_bad["errors"] == 8
    assert all(f["rule"] == "penfill"
               for f in pf_wired_bad["findings"])
    pf_holes_result = penfill_check(pf_holes["plan"])
    assert pf_holes_result["ok"] is True
    assert pf_holes_result["errors"] == 0
    assert pf_holes_result["warnings"] == 0
    assert pf_holes_result["penfill_ready"] is True
    assert pf_holes_result["penfill_verified"] is True
    pf_holes_measured = pf_holes["plan"]["measured"]
    assert pf_holes_measured["pass_segment_counts"] == [23, 24]
    assert pf_holes_measured["segment_count"] == 47
    assert pf_holes_measured["area"] == 30510.0
    assert pf_holes_measured["ink_coverage"] == 0.4269
    pf_hole = pf_holes["plan"]["source"]["holes"][0]
    assert all(
        not _point_in_polygon(
            ((seg[0][0] + seg[1][0]) / 2.0,
             (seg[0][1] + seg[1][1]) / 2.0), pf_hole)
        for seg in pf_holes_measured["segments"])
    pf_reports = {
        "good": penfill_report(pf_good["plan"]),
        "bad": penfill_report(pf_bad["plan"]),
        "warn": penfill_report(pf_warn["plan"]),
        "holes_crosshatch": penfill_report(pf_holes["plan"]),
    }
    pf_report_path = os.path.join(
        OUT_DIR, "film_penfill_report.json")
    with open(pf_report_path, "w", encoding="utf-8") as fh:
        json.dump(pf_reports, fh, indent=2, ensure_ascii=False)
    print("penfill report:", pf_report_path)
    pf_hatch_path = os.path.join(
        OUT_DIR, "film_penfill_hatch.json")
    with open(pf_hatch_path, "w", encoding="utf-8") as fh:
        json.dump(pf_measured, fh, indent=2, ensure_ascii=False)
    print("penfill hatch:", pf_hatch_path)
    pf_sheet_img = _draw_penfill_sheet(pf_good, pf_bad)
    pf_sheet_path = os.path.join(
        OUT_DIR, "film_penfill_sheet.png")
    pf_sheet_img.save(pf_sheet_path)
    pf_holes_hatch_path = os.path.join(
        OUT_DIR, "film_penfill_holes_hatch.json")
    with open(pf_holes_hatch_path, "w",
              encoding="utf-8") as fh:
        json.dump(pf_holes_measured, fh, indent=2,
                  ensure_ascii=False)
    print("penfill holes hatch:", pf_holes_hatch_path)
    pf_holes_sheet_img = _draw_penfill_holes_sheet(pf_holes)
    pf_holes_sheet_path = os.path.join(
        OUT_DIR, "film_penfill_holes_sheet.png")
    pf_holes_sheet_img.save(pf_holes_sheet_path)
    print("penfill holes sheet:", pf_holes_sheet_path)
    # Section 74: the wordcaps editable-caption gate
    # (wordcaps model) -- ASR timings frozen into a stable-id
    # document, one typo fixed with an audit, VTT recompiled,
    # speech coverage measured. Bad plants eight errors;
    # warn leaves a 0.35 s speech tail uncaptioned.
    wc_good = good_wordcaps()
    wc_bad = bad_wordcaps()
    wc_warn = warn_wordcaps()
    print(wordcaps_text(wc_good["plan"]))
    print()
    print(wordcaps_text(wc_bad["plan"]))
    print()
    print(wordcaps_text(wc_warn["plan"]))
    print()
    wc_good_result = wordcaps_check(wc_good["plan"])
    assert wc_good_result["ok"] is True
    assert wc_good_result["warnings"] == 0
    assert wc_good_result["wordcaps_ready"] is True
    assert wc_good_result["complete"] is True
    assert wc_good_result["wordcaps_verified"] is True
    assert (wc_good_result["coverage"]["total"],
            wc_good_result["coverage"]["enforced"]) == (6, 6)
    wc_measured = wc_good["plan"]["measured"]
    assert wc_measured["word_count"] == 10
    assert wc_measured["changed_ids"] == ["w0003"]
    assert wc_measured["unchanged_count"] == 9
    assert wc_measured["audit"] == [
        {"id": "w0003", "field": "word",
         "before": "صدرى", "after": "صدري"}]
    assert wc_measured["coverage"]["uncovered_s"] == 0
    assert wc_measured["coverage"]["uncovered_ratio"] == 0.0
    assert wc_measured["max_drift_s"] == 0.0
    assert wc_measured["verbatim"] is True
    assert "صدري" in wc_measured["vtt"]
    assert "صدرى" not in wc_measured["vtt"]
    wc_bad_result = wordcaps_check(wc_bad["plan"])
    assert wc_bad_result["errors"] == 8, wc_bad_result
    assert wc_bad_result["warnings"] == 0
    assert wc_bad_result["wordcaps_ready"] is False
    wc_warn_result = wordcaps_check(wc_warn["plan"])
    assert wc_warn_result["ok"] is True
    assert wc_warn_result["warnings"] == 1, wc_warn_result
    assert wc_warn_result["wordcaps_ready"] is False
    assert wc_warn_result["complete"] is True
    assert wc_warn_result["wordcaps_verified"] is False
    assert wc_warn_result["facts"]["uncovered_s"] == 0.35
    wc_wired = check_report(board, layers, wordcaps=wc_good)
    assert wc_wired["passed"] and wc_wired["errors"] == 0
    wc_wired_bad = check_report(board, layers,
                                wordcaps=wc_bad)
    assert not wc_wired_bad["passed"] \
        and wc_wired_bad["errors"] == 8
    assert all(f["rule"] == "wordcaps"
               for f in wc_wired_bad["findings"])
    wc_reports = {
        "good": wordcaps_report(wc_good["plan"]),
        "bad": wordcaps_report(wc_bad["plan"]),
        "warn": wordcaps_report(wc_warn["plan"]),
    }
    wc_report_path = os.path.join(
        OUT_DIR, "film_wordcaps_report.json")
    with open(wc_report_path, "w", encoding="utf-8") as fh:
        json.dump(wc_reports, fh, indent=2, ensure_ascii=False)
    print("wordcaps report:", wc_report_path)
    wc_doc_path = os.path.join(
        OUT_DIR, "film_wordcaps_doc.json")
    with open(wc_doc_path, "w", encoding="utf-8") as fh:
        json.dump({"doc": wc_measured["doc"],
                   "audit": wc_measured["audit"],
                   "changed_ids": wc_measured["changed_ids"],
                   "coverage": wc_measured["coverage"],
                   "sha256": wc_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("wordcaps doc:", wc_doc_path)
    wc_vtt_path = os.path.join(
        OUT_DIR, "film_wordcaps_dua.vtt")
    with open(wc_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(wc_measured["vtt"])
    print("wordcaps vtt:", wc_vtt_path)
    wc_sheet_img = _draw_wordcaps_sheet(wc_good, wc_bad)
    wc_sheet_path = os.path.join(
        OUT_DIR, "film_wordcaps_sheet.png")
    wc_sheet_img.save(wc_sheet_path)
    print("wordcaps sheet:", wc_sheet_path)
    # Section 75: the rawi pinned speech-model gate
    # (rawi-speech model) -- Egyptian TTS + MSA STT pinned
    # by revision+sha256, licences cleared, synthetic voice
    # disclosed, requests compiled. Bad plants nine errors;
    # warn pins an unused Iraqi model.
    rw_good = good_rawi()
    rw_bad = bad_rawi()
    rw_warn = warn_rawi()
    print(rawi_text(rw_good["plan"]))
    print()
    print(rawi_text(rw_bad["plan"]))
    print()
    print(rawi_text(rw_warn["plan"]))
    print()
    rw_good_result = rawi_check(rw_good["plan"])
    assert rw_good_result["ok"] is True
    assert rw_good_result["warnings"] == 0
    assert rw_good_result["rawi_ready"] is True
    assert rw_good_result["complete"] is True
    assert rw_good_result["rawi_verified"] is True
    assert (rw_good_result["coverage"]["total"],
            rw_good_result["coverage"]["enforced"]) == (6, 6)
    rw_measured = rw_good["plan"]["measured"]
    assert rw_measured["model_count"] == 2
    assert rw_measured["job_count"] == 2
    assert rw_measured["download_mb"] == 229.0
    assert rw_measured["unused_models"] == []
    assert rw_measured["requests"][0]["endpoint"] == \
        "/v1/audio/speech"
    assert rw_measured["requests"][1]["endpoint"] == \
        "/v1/audio/transcriptions"
    rw_bad_result = rawi_check(rw_bad["plan"])
    assert rw_bad_result["errors"] == 9, rw_bad_result
    assert rw_bad_result["warnings"] == 0
    assert rw_bad_result["rawi_ready"] is False
    rw_warn_result = rawi_check(rw_warn["plan"])
    assert rw_warn_result["ok"] is True
    assert rw_warn_result["warnings"] == 1, rw_warn_result
    assert rw_warn_result["rawi_ready"] is False
    assert rw_warn_result["facts"]["download_mb"] == 229.0
    rw_wired = check_report(board, layers, rawi=rw_good)
    assert rw_wired["passed"] and rw_wired["errors"] == 0
    rw_wired_bad = check_report(board, layers, rawi=rw_bad)
    assert not rw_wired_bad["passed"] \
        and rw_wired_bad["errors"] == 9
    assert all(f["rule"] == "rawi"
               for f in rw_wired_bad["findings"])
    rw_reports = {
        "good": rawi_report(rw_good["plan"]),
        "bad": rawi_report(rw_bad["plan"]),
        "warn": rawi_report(rw_warn["plan"]),
    }
    rw_report_path = os.path.join(
        OUT_DIR, "film_rawi_report.json")
    with open(rw_report_path, "w", encoding="utf-8") as fh:
        json.dump(rw_reports, fh, indent=2, ensure_ascii=False)
    print("rawi report:", rw_report_path)
    rw_manifest_path = os.path.join(
        OUT_DIR, "film_rawi_manifest.json")
    with open(rw_manifest_path, "w", encoding="utf-8") as fh:
        json.dump({"manifest": rw_measured["manifest"],
                   "requests": rw_measured["requests"],
                   "download_mb": rw_measured["download_mb"],
                   "sha256": rw_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("rawi manifest:", rw_manifest_path)
    rw_sheet_img = _draw_rawi_sheet(rw_good, rw_bad)
    rw_sheet_path = os.path.join(
        OUT_DIR, "film_rawi_sheet.png")
    rw_sheet_img.save(rw_sheet_path)
    print("rawi sheet:", rw_sheet_path)

    # Section 76: the fontstack fallback-coverage gate
    # (fontstack model) -- Amiri really probed carries the
    # vocalised dua, Symbols carries the star/moon/heart
    # Amiri lacks, clusters never split. Bad plants nine
    # errors; warn pins an unused third font.
    fs_good = good_fontstack()
    fs_bad = bad_fontstack()
    fs_warn = warn_fontstack()
    print(fontstack_text(fs_good["plan"]))
    print()
    print(fontstack_text(fs_bad["plan"]))
    print()
    print(fontstack_text(fs_warn["plan"]))
    print()
    fs_good_result = fontstack_check(fs_good["plan"])
    assert fs_good_result["ok"] is True
    assert fs_good_result["warnings"] == 0
    assert fs_good_result["fontstack_ready"] is True
    assert fs_good_result["complete"] is True
    assert fs_good_result["fontstack_verified"] is True
    assert (fs_good_result["coverage"]["total"],
            fs_good_result["coverage"]["enforced"]) == (6, 6)
    fs_measured = fs_good["plan"]["measured"]
    assert fs_measured["required"] == 22
    assert fs_measured["covered"] == 22
    assert fs_measured["tofu"] == []
    assert fs_measured["fallback_chars"] == 3
    assert fs_measured["fallback_ratio"] == 0.052632
    assert fs_measured["per_font"][0]["family"] == "Amiri"
    assert fs_measured["per_font"][0]["chars"] == 54
    assert fs_measured["per_font"][1]["chars"] == 3
    assert fs_measured["max_runs"] == 4
    fs_bad_result = fontstack_check(fs_bad["plan"])
    assert fs_bad_result["errors"] == 9, fs_bad_result
    assert fs_bad_result["warnings"] == 0
    assert fs_bad_result["fontstack_ready"] is False
    fs_warn_result = fontstack_check(fs_warn["plan"])
    assert fs_warn_result["ok"] is True
    assert fs_warn_result["warnings"] == 1, fs_warn_result
    assert fs_warn_result["fontstack_ready"] is False
    assert fs_warn_result["facts"]["unused_fonts"] == [
        "Latin Display"]
    fs_wired = check_report(board, layers, fontstack=fs_good)
    assert fs_wired["passed"] and fs_wired["errors"] == 0
    fs_wired_bad = check_report(board, layers,
                                fontstack=fs_bad)
    assert not fs_wired_bad["passed"] \
        and fs_wired_bad["errors"] == 9
    assert all(f["rule"] == "fontstack"
               for f in fs_wired_bad["findings"])
    fs_reports = {
        "good": fontstack_report(fs_good["plan"]),
        "bad": fontstack_report(fs_bad["plan"]),
        "warn": fontstack_report(fs_warn["plan"]),
    }
    fs_report_path = os.path.join(
        OUT_DIR, "film_fontstack_report.json")
    with open(fs_report_path, "w", encoding="utf-8") as fh:
        json.dump(fs_reports, fh, indent=2,
                  ensure_ascii=False)
    print("fontstack report:", fs_report_path)
    fs_runs_path = os.path.join(
        OUT_DIR, "film_fontstack_runs.json")
    with open(fs_runs_path, "w", encoding="utf-8") as fh:
        json.dump({"families": fs_measured["families"],
                   "lines": fs_measured["lines"],
                   "per_font": fs_measured["per_font"],
                   "fallback_ratio":
                       fs_measured["fallback_ratio"],
                   "sha256": fs_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("fontstack runs:", fs_runs_path)
    fs_sheet_img = _draw_fontstack_sheet(fs_good, fs_bad)
    fs_sheet_path = os.path.join(
        OUT_DIR, "film_fontstack_sheet.png")
    fs_sheet_img.save(fs_sheet_path)
    print("fontstack sheet:", fs_sheet_path)

    # Section 77: the phoneme-timing gate (tiny-voca-arabic
    # model) -- the vocalised dua really converted to a
    # timed spoken form (sun/wasl/shadda/madd rules), bad
    # plants ten errors, warn pins a near-target slot.
    ph_good = good_phoneme()
    ph_bad = bad_phoneme()
    ph_warn = warn_phoneme()
    print(phoneme_text(ph_good["plan"]))
    print()
    print(phoneme_text(ph_bad["plan"]))
    print()
    print(phoneme_text(ph_warn["plan"]))
    print()
    ph_good_result = phoneme_check(ph_good["plan"])
    assert ph_good_result["ok"] is True
    assert ph_good_result["warnings"] == 0
    assert ph_good_result["phoneme_ready"] is True
    assert ph_good_result["complete"] is True
    assert ph_good_result["phoneme_verified"] is True
    assert (ph_good_result["coverage"]["total"],
            ph_good_result["coverage"]["enforced"]) == (6, 6)
    ph_measured = ph_good["plan"]["measured"]
    assert ph_measured["said"] == (
        "allahumma ʃraħ liː sˤadriː wajassir liː ʔamriː")
    assert ph_measured["phoneme_count"] == 32
    assert ph_measured["word_count"] == 7
    assert ph_measured["total_s"] == 3.228
    assert ph_measured["vocal_ratio"] == 1.0
    assert ph_measured["unknown"] == []
    ph_bad_result = phoneme_check(ph_bad["plan"])
    assert ph_bad_result["errors"] == 10, ph_bad_result
    assert ph_bad_result["warnings"] == 0
    assert ph_bad_result["phoneme_ready"] is False
    ph_warn_result = phoneme_check(ph_warn["plan"])
    assert ph_warn_result["ok"] is True
    assert ph_warn_result["warnings"] == 1, ph_warn_result
    assert ph_warn_result["phoneme_ready"] is False
    ph_wired = check_report(board, layers, phoneme=ph_good)
    assert ph_wired["passed"] and ph_wired["errors"] == 0
    ph_wired_bad = check_report(board, layers,
                                phoneme=ph_bad)
    assert not ph_wired_bad["passed"] \
        and ph_wired_bad["errors"] == 10
    assert all(f["rule"] == "phoneme"
               for f in ph_wired_bad["findings"])
    ph_reports = {
        "good": phoneme_report(ph_good["plan"]),
        "bad": phoneme_report(ph_bad["plan"]),
        "warn": phoneme_report(ph_warn["plan"]),
    }
    ph_report_path = os.path.join(
        OUT_DIR, "film_phoneme_report.json")
    with open(ph_report_path, "w", encoding="utf-8") as fh:
        json.dump(ph_reports, fh, indent=2,
                  ensure_ascii=False)
    print("phoneme report:", ph_report_path)
    ph_track_path = os.path.join(
        OUT_DIR, "film_phoneme_track.json")
    with open(ph_track_path, "w", encoding="utf-8") as fh:
        json.dump({"said": ph_measured["said"],
                   "words": ph_measured["words"],
                   "phonemes": ph_measured["phonemes"],
                   "total_s": ph_measured["total_s"],
                   "sha256": ph_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("phoneme track:", ph_track_path)
    ph_sheet_img = _draw_phoneme_sheet(ph_good, ph_bad)
    ph_sheet_path = os.path.join(
        OUT_DIR, "film_phoneme_sheet.png")
    ph_sheet_img.save(ph_sheet_path)
    print("phoneme sheet:", ph_sheet_path)

    # Section 78: Egyptian (Cairene) phoneme timing -- the
    # same converter in the owner's dialect (q->hamza,
    # j->g, aw->oː, article i, final ة/ى as a, tanwin and
    # case vowels dropped); an MSA track shipped for an
    # Egyptian job blocks. MSA output above is unchanged.
    eg_good = good_phoneme_egyptian()
    eg_bad = bad_phoneme_egyptian()
    print(phoneme_text(eg_good["plan"]))
    print()
    print(phoneme_text(eg_bad["plan"]))
    print()
    eg_result = phoneme_check(eg_good["plan"])
    assert eg_result["ok"] is True
    assert eg_result["warnings"] == 0
    assert eg_result["phoneme_ready"] is True
    assert eg_result["facts"]["dialect"] == "egyptian"
    eg_measured = eg_good["plan"]["measured"]
    assert eg_measured["said"] == (
        "ʔalbiː miʃtaːʔ lilganna joːm ilʔijaːma")
    assert eg_measured["phoneme_count"] == 29
    assert eg_measured["total_s"] == 2.806
    assert eg_measured["vocal_ratio"] == 1.0
    assert eg_measured["dialect"] == "egyptian"
    eg_bad_result = phoneme_check(eg_bad["plan"])
    assert eg_bad_result["ok"] is False
    assert eg_bad_result["errors"] == 3, eg_bad_result
    assert {f["code"] for f in eg_bad_result["findings"]} == {
        "phoneme-measured-dialect-mismatch",
        "phoneme-measured-mismatch",
        "phoneme-sha-mismatch"}
    eg_wired = check_report(board, layers, phoneme=eg_good)
    assert eg_wired["passed"] and eg_wired["errors"] == 0
    eg_reports = {
        "good": phoneme_report(eg_good["plan"]),
        "bad": phoneme_report(eg_bad["plan"]),
    }
    eg_report_path = os.path.join(
        OUT_DIR, "film_phoneme_egyptian_report.json")
    with open(eg_report_path, "w", encoding="utf-8") as fh:
        json.dump(eg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("phoneme egyptian report:", eg_report_path)
    eg_track_path = os.path.join(
        OUT_DIR, "film_phoneme_egyptian_track.json")
    with open(eg_track_path, "w", encoding="utf-8") as fh:
        json.dump({"said": eg_measured["said"],
                   "dialect": eg_measured["dialect"],
                   "words": eg_measured["words"],
                   "phonemes": eg_measured["phonemes"],
                   "total_s": eg_measured["total_s"],
                   "sha256": eg_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("phoneme egyptian track:", eg_track_path)
    eg_sheet_img = _draw_phoneme_sheet(eg_good, eg_bad)
    eg_sheet_path = os.path.join(
        OUT_DIR, "film_phoneme_egyptian_sheet.png")
    eg_sheet_img.save(eg_sheet_path)
    print("phoneme egyptian sheet:", eg_sheet_path)

    # Section 79: the handtime never-overwrite gate
    # (lyricseditor model) -- a fresh auto re-align tries
    # to move hand-timed صدري/أمري; they stay identical,
    # auto edges trim against them, a squeezed word is a
    # reported conflict, never a silent mangle.
    ht_good = good_handtime()
    ht_bad = bad_handtime()
    ht_warn = warn_handtime()
    print(handtime_text(ht_good["plan"]))
    print()
    print(handtime_text(ht_bad["plan"]))
    print()
    print(handtime_text(ht_warn["plan"]))
    print()
    ht_good_result = handtime_check(ht_good["plan"])
    assert ht_good_result["ok"] is True
    assert ht_good_result["warnings"] == 0
    assert ht_good_result["handtime_ready"] is True
    assert ht_good_result["complete"] is True
    assert ht_good_result["handtime_verified"] is True
    assert (ht_good_result["coverage"]["total"],
            ht_good_result["coverage"]["enforced"]) == (6, 6)
    ht_measured = ht_good["plan"]["measured"]
    assert ht_measured["hand_ids"] == ["w0004", "w0007"]
    assert ht_measured["retimed_count"] == 2
    assert ht_measured["trimmed_count"] == 3
    assert ht_measured["conflict_count"] == 0
    ht_words = {w["id"]: w
                for w in ht_measured["doc"]["words"]}
    assert (ht_words["w0004"]["word"],
            ht_words["w0004"]["start_s"],
            ht_words["w0004"]["end_s"]) == ("صدري", 1.5, 1.95)
    assert (ht_words["w0007"]["start_s"],
            ht_words["w0007"]["end_s"]) == (3.0, 3.45)
    ht_bad_result = handtime_check(ht_bad["plan"])
    assert ht_bad_result["errors"] == 8, ht_bad_result
    assert ht_bad_result["warnings"] == 0
    assert ht_bad_result["handtime_ready"] is False
    ht_warn_result = handtime_check(ht_warn["plan"])
    assert ht_warn_result["ok"] is True
    assert ht_warn_result["warnings"] == 1, ht_warn_result
    assert ht_warn_result["handtime_ready"] is False
    ht_wired = check_report(board, layers, handtime=ht_good)
    assert ht_wired["passed"] and ht_wired["errors"] == 0
    ht_wired_bad = check_report(board, layers,
                                handtime=ht_bad)
    assert not ht_wired_bad["passed"] \
        and ht_wired_bad["errors"] == 8
    assert all(f["rule"] == "handtime"
               for f in ht_wired_bad["findings"])
    ht_reports = {
        "good": handtime_report(ht_good["plan"]),
        "bad": handtime_report(ht_bad["plan"]),
        "warn": handtime_report(ht_warn["plan"]),
    }
    ht_report_path = os.path.join(
        OUT_DIR, "film_handtime_report.json")
    with open(ht_report_path, "w", encoding="utf-8") as fh:
        json.dump(ht_reports, fh, indent=2,
                  ensure_ascii=False)
    print("handtime report:", ht_report_path)
    ht_doc_path = os.path.join(
        OUT_DIR, "film_handtime_doc.json")
    with open(ht_doc_path, "w", encoding="utf-8") as fh:
        json.dump({"doc": ht_measured["doc"],
                   "audit": ht_measured["audit"],
                   "conflicts": ht_measured["conflicts"],
                   "hand_ids": ht_measured["hand_ids"],
                   "hand_sha256":
                       ht_measured["hand_sha256"],
                   "sha256": ht_measured["sha256"]},
                  fh, indent=2, ensure_ascii=False)
    print("handtime doc:", ht_doc_path)
    ht_sheet_img = _draw_handtime_sheet(ht_good, ht_bad)
    ht_sheet_path = os.path.join(
        OUT_DIR, "film_handtime_sheet.png")
    ht_sheet_img.save(ht_sheet_path)
    print("handtime sheet:", ht_sheet_path)
    # Section 80: the codeswitch span gate
    # (tiny-voca-neural-egyptian model) -- a vocalised
    # Egyptian dua line with one English word segments
    # into ar-EG/en/ar-EG spans tiling the text; a
    # Latin-heavy, switch-dense, tampered line blocks.
    cs_good = good_codeswitch()
    cs_bad = bad_codeswitch()
    cs_warn = warn_codeswitch()
    print(codeswitch_text(cs_good["plan"]))
    print()
    print(codeswitch_text(cs_bad["plan"]))
    print()
    print(codeswitch_text(cs_warn["plan"]))
    print()
    cs_good_result = codeswitch_check(cs_good["plan"])
    assert cs_good_result["ok"] is True
    assert cs_good_result["warnings"] == 0
    assert cs_good_result["codeswitch_ready"] is True
    assert cs_good_result["complete"] is True
    assert cs_good_result["codeswitch_verified"] is True
    assert (cs_good_result["coverage"]["total"],
            cs_good_result["coverage"]["enforced"]) \
        == (6, 6)
    cs_measured = cs_good["plan"]["measured"]
    assert cs_measured["span_count"] == 3
    assert cs_measured["switch_count"] == 2
    assert cs_measured["word_count"] == 8
    assert cs_measured["duration_s"] == 3.786
    assert cs_measured["arabic_share"] == 0.875
    assert cs_measured["latin_share"] == 0.125
    assert "".join(s["text"]
                   for s in cs_measured["spans"]) == \
        cs_measured["text"]
    cs_bad_result = codeswitch_check(cs_bad["plan"])
    assert cs_bad_result["errors"] == 9, cs_bad_result
    assert cs_bad_result["warnings"] == 2
    assert cs_bad_result["codeswitch_ready"] is False
    cs_warn_result = codeswitch_check(cs_warn["plan"])
    assert cs_warn_result["ok"] is True
    assert cs_warn_result["warnings"] == 2, cs_warn_result
    assert {f["code"] for f in cs_warn_result["findings"]} \
        == {"codeswitch-many-switches",
            "codeswitch-latin-share"}
    assert cs_warn_result["codeswitch_ready"] is False
    cs_wired = check_report(board, layers,
                            codeswitch=cs_good)
    assert cs_wired["passed"] and cs_wired["errors"] == 0
    cs_wired_bad = check_report(board, layers,
                                codeswitch=cs_bad)
    assert not cs_wired_bad["passed"] \
        and cs_wired_bad["errors"] == 9
    assert all(f["rule"] == "codeswitch"
               for f in cs_wired_bad["findings"])
    cs_reports = {
        "good": codeswitch_report(cs_good["plan"]),
        "bad": codeswitch_report(cs_bad["plan"]),
        "warn": codeswitch_report(cs_warn["plan"]),
    }
    cs_report_path = os.path.join(
        OUT_DIR, "film_codeswitch_report.json")
    with open(cs_report_path, "w", encoding="utf-8") as fh:
        json.dump(cs_reports, fh, indent=2,
                  ensure_ascii=False)
    print("codeswitch report:", cs_report_path)
    cs_spans_path = os.path.join(
        OUT_DIR, "film_codeswitch_spans.json")
    with open(cs_spans_path, "w", encoding="utf-8") as fh:
        json.dump({"good": cs_measured,
                   "warn": cs_warn["plan"]["measured"],
                   "bad": cs_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("codeswitch spans:", cs_spans_path)
    cs_sheet_img = _draw_codeswitch_sheet(cs_good, cs_bad)
    cs_sheet_path = os.path.join(
        OUT_DIR, "film_codeswitch_sheet.png")
    cs_sheet_img.save(cs_sheet_path)
    print("codeswitch sheet:", cs_sheet_path)
    # Section 81: the notation fidelity gate (scriptconv
    # model) -- the vocalised dua converts arabic ->
    # buckwalter losslessly and round-trips exact; an
    # unknown-token, tampered conversion blocks; the
    # arabic -> ipa route ships lossy with a warning.
    nt_good = good_notation()
    nt_bad = bad_notation()
    nt_warn = warn_notation()
    print(notation_text(nt_good["plan"]))
    print()
    print(notation_text(nt_bad["plan"]))
    print()
    print(notation_text(nt_warn["plan"]))
    print()
    nt_good_result = notation_check(nt_good["plan"])
    assert nt_good_result["ok"] is True
    assert nt_good_result["warnings"] == 0
    assert nt_good_result["notation_ready"] is True
    assert nt_good_result["complete"] is True
    assert nt_good_result["notation_verified"] is True
    assert (nt_good_result["coverage"]["total"],
            nt_good_result["coverage"]["enforced"]) \
        == (6, 6)
    nt_measured = nt_good["plan"]["measured"]
    assert nt_measured["output"] == \
        "Alla~huma~ A$oraHo liy Sadoriy"
    assert nt_measured["fidelity"] == 1.0
    assert nt_measured["lossless"] is True
    assert nt_measured["roundtrip"]["exact"] is True
    assert nt_measured["roundtrip"]["back"] == \
        _NOTATION_DUA
    nt_bad_result = notation_check(nt_bad["plan"])
    assert nt_bad_result["errors"] == 7, nt_bad_result
    assert nt_bad_result["warnings"] == 1
    assert nt_bad_result["notation_ready"] is False
    nt_warn_result = notation_check(nt_warn["plan"])
    assert nt_warn_result["ok"] is True
    assert nt_warn_result["warnings"] == 1, nt_warn_result
    assert {f["code"] for f in nt_warn_result["findings"]} \
        == {"notation-lossy"}
    assert nt_warn_result["notation_ready"] is False
    assert nt_warn["plan"]["measured"]["output"] == \
        "allahumma ʃraħ liː sˤadriː"
    nt_wired = check_report(board, layers,
                            notation=nt_good)
    assert nt_wired["passed"] and nt_wired["errors"] == 0
    nt_wired_bad = check_report(board, layers,
                                notation=nt_bad)
    assert not nt_wired_bad["passed"] \
        and nt_wired_bad["errors"] == 7
    assert all(f["rule"] == "notation"
               for f in nt_wired_bad["findings"])
    nt_reports = {
        "good": notation_report(nt_good["plan"]),
        "bad": notation_report(nt_bad["plan"]),
        "warn": notation_report(nt_warn["plan"]),
    }
    nt_report_path = os.path.join(
        OUT_DIR, "film_notation_report.json")
    with open(nt_report_path, "w", encoding="utf-8") as fh:
        json.dump(nt_reports, fh, indent=2,
                  ensure_ascii=False)
    print("notation report:", nt_report_path)
    nt_conv_path = os.path.join(
        OUT_DIR, "film_notation_conversion.json")
    with open(nt_conv_path, "w", encoding="utf-8") as fh:
        json.dump({"good": nt_measured,
                   "warn": nt_warn["plan"]["measured"],
                   "bad": nt_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("notation conversion:", nt_conv_path)
    nt_sheet_img = _draw_notation_sheet(nt_good, nt_bad)
    nt_sheet_path = os.path.join(
        OUT_DIR, "film_notation_sheet.png")
    nt_sheet_img.save(nt_sheet_path)
    print("notation sheet:", nt_sheet_path)
    # Section 82: the cue segmentation gate (subcap
    # model) -- 13 aligned dua words cut by exact DP
    # into 2 sentence cues with balanced wraps; an
    # over-wide, too-fast, tampered cut blocks; 70%
    # timings ship with a reading-speed warning.
    cg_good = good_cueseg()
    cg_bad = bad_cueseg()
    cg_warn = warn_cueseg()
    print(cueseg_text(cg_good["plan"]))
    print()
    print(cueseg_text(cg_bad["plan"]))
    print()
    print(cueseg_text(cg_warn["plan"]))
    print()
    cg_good_result = cueseg_check(cg_good["plan"])
    assert cg_good_result["ok"] is True
    assert cg_good_result["warnings"] == 0
    assert cg_good_result["cueseg_ready"] is True
    assert cg_good_result["complete"] is True
    assert cg_good_result["cueseg_verified"] is True
    assert (cg_good_result["coverage"]["total"],
            cg_good_result["coverage"]["enforced"]) \
        == (6, 6)
    cg_measured = cg_good["plan"]["measured"]
    assert cg_measured["cue_count"] == 2
    assert cg_measured["word_count"] == 13
    assert cg_measured["max_cps"] == 12.0
    assert cg_measured["sentence_breaks"] == 1
    assert [c["break_after"]
            for c in cg_measured["cues"]] \
        == ["sentence", "end"]
    assert all(len(c["lines"]) == 2
               for c in cg_measured["cues"])
    cg_bad_result = cueseg_check(cg_bad["plan"])
    assert cg_bad_result["errors"] == 7, cg_bad_result
    assert cg_bad_result["warnings"] == 2
    assert cg_bad_result["cueseg_ready"] is False
    cg_warn_result = cueseg_check(cg_warn["plan"])
    assert cg_warn_result["ok"] is True
    assert cg_warn_result["warnings"] == 1, cg_warn_result
    assert {f["code"] for f in cg_warn_result["findings"]} \
        == {"cueseg-reading-fast"}
    assert cg_warn_result["cueseg_ready"] is False
    cg_wired = check_report(board, layers,
                            cueseg=cg_good)
    assert cg_wired["passed"] and cg_wired["errors"] == 0
    cg_wired_bad = check_report(board, layers,
                                cueseg=cg_bad)
    assert not cg_wired_bad["passed"] \
        and cg_wired_bad["errors"] == 7
    assert all(f["rule"] == "cueseg"
               for f in cg_wired_bad["findings"])
    cg_reports = {
        "good": cueseg_report(cg_good["plan"]),
        "bad": cueseg_report(cg_bad["plan"]),
        "warn": cueseg_report(cg_warn["plan"]),
    }
    cg_report_path = os.path.join(
        OUT_DIR, "film_cueseg_report.json")
    with open(cg_report_path, "w", encoding="utf-8") as fh:
        json.dump(cg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("cueseg report:", cg_report_path)
    cg_cues_path = os.path.join(
        OUT_DIR, "film_cueseg_cues.json")
    with open(cg_cues_path, "w", encoding="utf-8") as fh:
        json.dump({"good": cg_measured,
                   "warn": cg_warn["plan"]["measured"],
                   "bad": cg_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("cueseg cues:", cg_cues_path)
    cg_sheet_img = _draw_cueseg_sheet(cg_good, cg_bad)
    cg_sheet_path = os.path.join(
        OUT_DIR, "film_cueseg_sheet.png")
    cg_sheet_img.save(cg_sheet_path)
    print("cueseg sheet:", cg_sheet_path)
    # Section 83: the confidence-gated tashkeel gate
    # (diactag-2.0 model) -- hand word kept, 5 applied,
    # أمري abstains to review; a letter-rewriting,
    # tampered, low-threshold job blocks; loosened
    # threshold + 2 abstentions ship with warnings.
    dg_good = good_diactag()
    dg_bad = bad_diactag()
    dg_warn = warn_diactag()
    print(diactag_text(dg_good["plan"]))
    print()
    print(diactag_text(dg_bad["plan"]))
    print()
    print(diactag_text(dg_warn["plan"]))
    print()
    dg_good_result = diactag_check(dg_good["plan"])
    assert dg_good_result["ok"] is True
    assert dg_good_result["warnings"] == 0
    assert dg_good_result["diactag_ready"] is True
    assert dg_good_result["complete"] is True
    assert dg_good_result["diactag_verified"] is True
    assert (dg_good_result["coverage"]["total"],
            dg_good_result["coverage"]["enforced"]) \
        == (6, 6)
    dg_measured = dg_good["plan"]["measured"]
    assert dg_measured["word_count"] == 7
    assert dg_measured["applied_count"] == 5
    assert dg_measured["hand_count"] == 1
    assert dg_measured["abstained_count"] == 1
    assert dg_measured["review_words"] == ["أمري"]
    assert dg_measured["decisions"][0]["ignored"] is True
    assert dg_measured["decisions"][0]["output"] == \
        dg_measured["decisions"][0]["word"]
    dg_bad_result = diactag_check(dg_bad["plan"])
    assert dg_bad_result["errors"] == 9, dg_bad_result
    assert dg_bad_result["warnings"] == 0
    assert dg_bad_result["diactag_ready"] is False
    dg_warn_result = diactag_check(dg_warn["plan"])
    assert dg_warn_result["ok"] is True
    assert dg_warn_result["warnings"] == 2, dg_warn_result
    assert {f["code"] for f in dg_warn_result["findings"]} \
        == {"diactag-threshold-loose",
            "diactag-many-abstained"}
    assert dg_warn_result["diactag_ready"] is False
    dg_wired = check_report(board, layers,
                            diactag=dg_good)
    assert dg_wired["passed"] and dg_wired["errors"] == 0
    dg_wired_bad = check_report(board, layers,
                                diactag=dg_bad)
    assert not dg_wired_bad["passed"] \
        and dg_wired_bad["errors"] == 9
    assert all(f["rule"] == "diactag"
               for f in dg_wired_bad["findings"])
    dg_reports = {
        "good": diactag_report(dg_good["plan"]),
        "bad": diactag_report(dg_bad["plan"]),
        "warn": diactag_report(dg_warn["plan"]),
    }
    dg_report_path = os.path.join(
        OUT_DIR, "film_diactag_report.json")
    with open(dg_report_path, "w", encoding="utf-8") as fh:
        json.dump(dg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("diactag report:", dg_report_path)
    dg_output_path = os.path.join(
        OUT_DIR, "film_diactag_output.json")
    with open(dg_output_path, "w", encoding="utf-8") as fh:
        json.dump({"good": dg_measured,
                   "warn": dg_warn["plan"]["measured"],
                   "bad": dg_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("diactag output:", dg_output_path)
    dg_sheet_img = _draw_diactag_sheet(dg_good, dg_bad)
    dg_sheet_path = os.path.join(
        OUT_DIR, "film_diactag_sheet.png")
    dg_sheet_img.save(dg_sheet_path)
    print("diactag sheet:", dg_sheet_path)
    # Section 84: the AV-sync review gate
    # (review-av-timeline model) -- 6 hit moments, sound
    # 9-18ms late, median 13.5ms SHIPS; undeclared,
    # tampered, 150ms-late job blocks; 57.5ms median +
    # 5.0ms/s drift ship with warnings.
    av_good = good_avsync()
    av_bad = bad_avsync()
    av_warn = warn_avsync()
    print(avsync_text(av_good["plan"]))
    print()
    print(avsync_text(av_bad["plan"]))
    print()
    print(avsync_text(av_warn["plan"]))
    print()
    av_good_result = avsync_check(av_good["plan"])
    assert av_good_result["ok"] is True
    assert av_good_result["warnings"] == 0
    assert av_good_result["avsync_ready"] is True
    assert av_good_result["complete"] is True
    assert av_good_result["avsync_verified"] is True
    assert (av_good_result["coverage"]["total"],
            av_good_result["coverage"]["enforced"]) \
        == (6, 6)
    av_measured = av_good["plan"]["measured"]
    assert av_measured["pair_count"] == 6
    assert av_measured["median_offset_ms"] == 13.5
    assert av_measured["residual_max_ms"] == 4.5
    assert av_measured["correction_shift_s"] == -0.0135
    assert av_measured["unmatched_share"] == 0.0
    av_bad_result = avsync_check(av_bad["plan"])
    assert av_bad_result["errors"] == 7, av_bad_result
    assert av_bad_result["warnings"] == 1
    assert av_bad_result["avsync_ready"] is False
    av_warn_result = avsync_check(av_warn["plan"])
    assert av_warn_result["ok"] is True
    assert av_warn_result["warnings"] == 2, av_warn_result
    assert {f["code"] for f in av_warn_result["findings"]} \
        == {"avsync-offset-noticeable",
            "avsync-drift-noticeable"}
    assert av_warn_result["avsync_ready"] is False
    av_wired = check_report(board, layers, avsync=av_good)
    assert av_wired["passed"] and av_wired["errors"] == 0
    av_wired_bad = check_report(board, layers,
                                avsync=av_bad)
    assert not av_wired_bad["passed"] \
        and av_wired_bad["errors"] == 7
    assert all(f["rule"] == "avsync"
               for f in av_wired_bad["findings"])
    av_reports = {
        "good": avsync_report(av_good["plan"]),
        "bad": avsync_report(av_bad["plan"]),
        "warn": avsync_report(av_warn["plan"]),
    }
    av_report_path = os.path.join(
        OUT_DIR, "film_avsync_report.json")
    with open(av_report_path, "w", encoding="utf-8") as fh:
        json.dump(av_reports, fh, indent=2,
                  ensure_ascii=False)
    print("avsync report:", av_report_path)
    av_pairs_path = os.path.join(
        OUT_DIR, "film_avsync_pairs.json")
    with open(av_pairs_path, "w", encoding="utf-8") as fh:
        json.dump({"good": av_measured,
                   "warn": av_warn["plan"]["measured"],
                   "bad": av_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("avsync pairs:", av_pairs_path)
    av_sheet_img = _draw_avsync_sheet(av_good, av_bad)
    av_sheet_path = os.path.join(
        OUT_DIR, "film_avsync_sheet.png")
    av_sheet_img.save(av_sheet_path)
    print("avsync sheet:", av_sheet_path)
    # Section 85: the folded-key dedupe gate
    # (shamy-huruf model) -- 8 duas, vocalised and
    # ة/ه twins fold to 6 unique SHIPS; undeclared,
    # loose-threshold, tampered job blocks; near pair +
    # loose threshold ship with warnings.
    fk_good = good_foldkey()
    fk_bad = bad_foldkey()
    fk_warn = warn_foldkey()
    print(foldkey_text(fk_good["plan"]))
    print()
    print(foldkey_text(fk_bad["plan"]))
    print()
    print(foldkey_text(fk_warn["plan"]))
    print()
    fk_good_result = foldkey_check(fk_good["plan"])
    assert fk_good_result["ok"] is True
    assert fk_good_result["warnings"] == 0
    assert fk_good_result["foldkey_ready"] is True
    assert fk_good_result["complete"] is True
    assert fk_good_result["foldkey_verified"] is True
    assert (fk_good_result["coverage"]["total"],
            fk_good_result["coverage"]["enforced"]) \
        == (6, 6)
    fk_measured = fk_good["plan"]["measured"]
    assert fk_measured["item_count"] == 8
    assert fk_measured["unique_count"] == 6
    assert fk_measured["duplicate_count"] == 2
    assert fk_measured["duplicate_share"] == 0.25
    assert fk_measured["near_pair_count"] == 0
    assert fk_measured["entries"][1][
        "representative_id"] == "dua-001"
    assert fk_measured["entries"][0]["display"] == \
        _FOLDKEY_ITEMS[0]["text"]
    fk_bad_result = foldkey_check(fk_bad["plan"])
    assert fk_bad_result["errors"] == 7, fk_bad_result
    assert fk_bad_result["foldkey_ready"] is False
    fk_warn_result = foldkey_check(fk_warn["plan"])
    assert fk_warn_result["ok"] is True
    assert fk_warn_result["warnings"] == 2, fk_warn_result
    assert {f["code"] for f in fk_warn_result["findings"]} \
        == {"foldkey-near-pairs",
            "foldkey-threshold-noticeable"}
    assert fk_warn_result["foldkey_ready"] is False
    fk_wired = check_report(board, layers, foldkey=fk_good)
    assert fk_wired["passed"] and fk_wired["errors"] == 0
    fk_wired_bad = check_report(board, layers,
                                foldkey=fk_bad)
    assert not fk_wired_bad["passed"] \
        and fk_wired_bad["errors"] == 7
    assert all(f["rule"] == "foldkey"
               for f in fk_wired_bad["findings"])
    fk_reports = {
        "good": foldkey_report(fk_good["plan"]),
        "bad": foldkey_report(fk_bad["plan"]),
        "warn": foldkey_report(fk_warn["plan"]),
    }
    fk_report_path = os.path.join(
        OUT_DIR, "film_foldkey_report.json")
    with open(fk_report_path, "w", encoding="utf-8") as fh:
        json.dump(fk_reports, fh, indent=2,
                  ensure_ascii=False)
    print("foldkey report:", fk_report_path)
    fk_index_path = os.path.join(
        OUT_DIR, "film_foldkey_index.json")
    with open(fk_index_path, "w", encoding="utf-8") as fh:
        json.dump({"good": fk_measured,
                   "warn": fk_warn["plan"]["measured"],
                   "bad": fk_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("foldkey index:", fk_index_path)
    fk_sheet_img = _draw_foldkey_sheet(fk_good, fk_bad)
    fk_sheet_path = os.path.join(
        OUT_DIR, "film_foldkey_sheet.png")
    fk_sheet_img.save(fk_sheet_path)
    print("foldkey sheet:", fk_sheet_path)
    # Section 86: the shaping-oracle conformance gate
    # (OneFont model) -- 4 real cases on bundled
    # Amiri-Bold + RAQM SHIPS; undeclared/tampered/
    # unexplained-diff job blocks; explained candidate
    # diff ships with a warning.
    so_good = good_shapeoracle()
    so_bad = bad_shapeoracle()
    so_warn = warn_shapeoracle()
    print(shapeoracle_text(so_good["plan"]))
    print()
    print(shapeoracle_text(so_bad["plan"]))
    print()
    print(shapeoracle_text(so_warn["plan"]))
    print()
    so_good_result = shapeoracle_check(so_good["plan"])
    assert so_good_result["ok"] is True
    assert so_good_result["warnings"] == 0
    assert so_good_result["shapeoracle_ready"] is True
    assert so_good_result["complete"] is True
    assert so_good_result["shapeoracle_verified"] is True
    assert (so_good_result["coverage"]["total"],
            so_good_result["coverage"]["enforced"]) \
        == (6, 6)
    so_measured = so_good["plan"]["measured"]
    assert so_measured["case_count"] == 4
    assert so_measured["missing_count"] == 0
    assert so_measured["engine"] == "pillow-raqm"
    assert so_measured["total_ligatures"] == 2
    assert all(1.85 <= e["scale_ratio"] <= 2.15
               for e in so_measured["entries"])
    assert so_measured["entries"][1]["structure"][
        "ligature_opportunities"] == ["لا", "لا"]
    so_bad_result = shapeoracle_check(so_bad["plan"])
    assert so_bad_result["errors"] == 7, so_bad_result
    assert so_bad_result["shapeoracle_ready"] is False
    so_warn_result = shapeoracle_check(so_warn["plan"])
    assert so_warn_result["ok"] is True
    assert so_warn_result["warnings"] == 1, so_warn_result
    assert {f["code"] for f in so_warn_result["findings"]} \
        == {"shapeoracle-diff-explained"}
    assert so_warn_result["shapeoracle_ready"] is False
    so_wired = check_report(board, layers,
                            shapeoracle=so_good)
    assert so_wired["passed"] and so_wired["errors"] == 0
    so_wired_bad = check_report(board, layers,
                                shapeoracle=so_bad)
    assert not so_wired_bad["passed"] \
        and so_wired_bad["errors"] == 7
    assert all(f["rule"] == "shapeoracle"
               for f in so_wired_bad["findings"])
    so_reports = {
        "good": shapeoracle_report(so_good["plan"]),
        "bad": shapeoracle_report(so_bad["plan"]),
        "warn": shapeoracle_report(so_warn["plan"]),
    }
    so_report_path = os.path.join(
        OUT_DIR, "film_shapeoracle_report.json")
    with open(so_report_path, "w", encoding="utf-8") as fh:
        json.dump(so_reports, fh, indent=2,
                  ensure_ascii=False)
    print("shapeoracle report:", so_report_path)
    so_cases_path = os.path.join(
        OUT_DIR, "film_shapeoracle_cases.json")
    with open(so_cases_path, "w", encoding="utf-8") as fh:
        json.dump({"good": so_measured,
                   "warn": so_warn["plan"]["measured"],
                   "bad": so_bad["plan"]["measured"]},
                  fh, indent=2, ensure_ascii=False)
    print("shapeoracle cases:", so_cases_path)
    so_sheet_img = _draw_shapeoracle_sheet(so_good, so_bad)
    so_sheet_path = os.path.join(
        OUT_DIR, "film_shapeoracle_sheet.png")
    so_sheet_img.save(so_sheet_path)
    print("shapeoracle sheet:", so_sheet_path)

    # Section 87: the deterministic-sketch gate (doodla
    # model) -- dawn sketch props+seed+time renders the
    # same pixels at preview and final scale SHIPS;
    # undeclared/tampered/failed job blocks; heavy jitter
    # ships with a warning.
    dd_good = good_doodla()
    dd_bad = bad_doodla()
    dd_warn = warn_doodla()
    print(doodla_text(dd_good["plan"]))
    print()
    print(doodla_text(dd_bad["plan"]))
    print()
    print(doodla_text(dd_warn["plan"]))
    print()
    dd_good_result = doodla_check(dd_good["plan"])
    assert dd_good_result["ok"] is True
    assert dd_good_result["warnings"] == 0
    assert dd_good_result["doodla_ready"] is True
    assert dd_good_result["complete"] is True
    assert dd_good_result["doodla_verified"] is True
    assert (dd_good_result["coverage"]["total"],
            dd_good_result["coverage"]["enforced"]) \
        == (6, 6)
    dd_rendered = dd_good["plan"]["rendered"]
    assert dd_rendered["preview"]["strokes_drawn"] == 6
    assert dd_rendered["preview"]["ink_pixels"] > 0
    assert 3.2 <= dd_rendered["ink_ratio"] <= 4.8
    assert dd_rendered["final"]["width_px"] == 1024
    dd_bad_result = doodla_check(dd_bad["plan"])
    assert dd_bad_result["errors"] == 4, dd_bad_result
    assert dd_bad_result["doodla_ready"] is False
    dd_warn_result = doodla_check(dd_warn["plan"])
    assert dd_warn_result["ok"] is True
    assert dd_warn_result["warnings"] == 1, dd_warn_result
    assert {f["code"] for f in dd_warn_result["findings"]} \
        == {"doodla-jitter-high"}
    assert dd_warn_result["doodla_ready"] is False
    dd_wired = check_report(board, layers, doodla=dd_good)
    assert dd_wired["passed"] and dd_wired["errors"] == 0
    dd_wired_bad = check_report(board, layers,
                                doodla=dd_bad)
    assert not dd_wired_bad["passed"] \
        and dd_wired_bad["errors"] == 4
    assert all(f["rule"] == "doodla"
               for f in dd_wired_bad["findings"])
    dd_reports = {
        "good": doodla_report(dd_good["plan"]),
        "bad": doodla_report(dd_bad["plan"]),
        "warn": doodla_report(dd_warn["plan"]),
    }
    dd_report_path = os.path.join(
        OUT_DIR, "film_doodla_report.json")
    with open(dd_report_path, "w", encoding="utf-8") as fh:
        json.dump(dd_reports, fh, indent=2,
                  ensure_ascii=False)
    print("doodla report:", dd_report_path)
    dd_proof_path = os.path.join(
        OUT_DIR, "film_doodla_proof.json")
    with open(dd_proof_path, "w", encoding="utf-8") as fh:
        json.dump({"props": dd_good["plan"]["props"],
                   "seed": dd_good["plan"]["seed"],
                   "time_s": dd_good["plan"]["time_s"],
                   "good": dd_rendered,
                   "warn": dd_warn["plan"]["rendered"],
                   "bad": dd_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("doodla proof:", dd_proof_path)
    dd_sheet_img = _draw_doodla_sheet(dd_good, dd_bad)
    dd_sheet_path = os.path.join(
        OUT_DIR, "film_doodla_sheet.png")
    dd_sheet_img.save(dd_sheet_path)
    print("doodla sheet:", dd_sheet_path)

    # Section 88: the retake-splice gate (retake-vo
    # model) -- best take of every dua word, pause cuts,
    # loudness match, silent joins SHIPS; undeclared/
    # tampered/failed job blocks; thin confidence ships
    # with a warning.
    rt_good = good_retake()
    rt_bad = bad_retake()
    rt_warn = warn_retake()
    print(retake_text(rt_good["plan"]))
    print()
    print(retake_text(rt_bad["plan"]))
    print()
    print(retake_text(rt_warn["plan"]))
    print()
    rt_good_result = retake_check(rt_good["plan"])
    assert rt_good_result["ok"] is True
    assert rt_good_result["warnings"] == 0
    assert rt_good_result["retake_ready"] is True
    assert rt_good_result["complete"] is True
    assert rt_good_result["retake_verified"] is True
    assert (rt_good_result["coverage"]["total"],
            rt_good_result["coverage"]["enforced"]) \
        == (6, 6)
    rt_rendered = rt_good["plan"]["rendered"]
    assert [s["take"] for s in rt_rendered["segments"]] \
        == ["take-1", "take-2", "take-1", "take-2"]
    assert rt_rendered["max_join_jump"] <= 0.18
    assert rt_rendered["peak"] <= 0.99
    assert rt_rendered["clipped_samples"] == 0
    rt_bad_result = retake_check(rt_bad["plan"])
    assert rt_bad_result["errors"] == 4, rt_bad_result
    assert rt_bad_result["retake_ready"] is False
    rt_warn_result = retake_check(rt_warn["plan"])
    assert rt_warn_result["ok"] is True
    assert rt_warn_result["warnings"] == 1, rt_warn_result
    assert {f["code"] for f in rt_warn_result["findings"]} \
        == {"retake-confidence-thin"}
    assert rt_warn_result["retake_ready"] is False
    rt_wired = check_report(board, layers, retake=rt_good)
    assert rt_wired["passed"] and rt_wired["errors"] == 0
    rt_wired_bad = check_report(board, layers,
                                 retake=rt_bad)
    assert not rt_wired_bad["passed"] \
        and rt_wired_bad["errors"] == 4
    assert all(f["rule"] == "retake"
               for f in rt_wired_bad["findings"])
    rt_reports = {
        "good": retake_report(rt_good["plan"]),
        "bad": retake_report(rt_bad["plan"]),
        "warn": retake_report(rt_warn["plan"]),
    }
    rt_report_path = os.path.join(
        OUT_DIR, "film_retake_report.json")
    with open(rt_report_path, "w", encoding="utf-8") as fh:
        json.dump(rt_reports, fh, indent=2,
                  ensure_ascii=False)
    print("retake report:", rt_report_path)
    rt_splice_path = os.path.join(
        OUT_DIR, "film_retake_splice.json")
    with open(rt_splice_path, "w", encoding="utf-8") as fh:
        json.dump({"script": rt_good["plan"]["script"],
                   "good": rt_rendered,
                   "warn": rt_warn["plan"]["rendered"],
                   "bad": rt_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("retake splice:", rt_splice_path)
    rt_wav_path = os.path.join(
        OUT_DIR, "film_retake_dua.wav")
    with open(rt_wav_path, "wb") as fh:
        fh.write(retake_wav_bytes(
            rt_good["plan"]["takes"],
            rt_good["plan"]["script"],
            sample_rate=rt_good["plan"]["sample_rate"],
            crossfade_ms=rt_good["plan"]["crossfade_ms"]))
    print("retake wav:", rt_wav_path)
    rt_sheet_img = _draw_retake_sheet(rt_good, rt_bad)
    rt_sheet_path = os.path.join(
        OUT_DIR, "film_retake_sheet.png")
    rt_sheet_img.save(rt_sheet_path)
    print("retake sheet:", rt_sheet_path)
    # Section 89: the glyph word-morph gate
    # (text-glyph-morph model) -- الرحمن morphs into
    # الرحيم as whole shaped words, endpoints measured
    # SHIPS; undeclared/tampered/failed blocks; ink-area
    # swing ships with a warning.
    gm_good = good_glyphmorph()
    gm_bad = bad_glyphmorph()
    gm_warn = warn_glyphmorph()
    print(glyphmorph_text(gm_good["plan"]))
    print()
    print(glyphmorph_text(gm_bad["plan"]))
    print()
    print(glyphmorph_text(gm_warn["plan"]))
    print()
    gm_good_result = glyphmorph_check(gm_good["plan"])
    assert gm_good_result["ok"] is True
    assert gm_good_result["warnings"] == 0
    assert gm_good_result["glyphmorph_ready"] is True
    assert gm_good_result["complete"] is True
    assert gm_good_result["glyphmorph_verified"] is True
    assert (gm_good_result["coverage"]["total"],
            gm_good_result["coverage"]["enforced"]) \
        == (6, 6)
    gm_rendered = gm_good["plan"]["rendered"]
    assert gm_rendered["paired"] == 4
    assert gm_rendered["unpaired"] == 1
    assert min(gm_rendered["endpoint_iou"]) >= 0.90
    assert len(gm_rendered["frames"]) == 5
    assert len(gm_rendered["ink_areas"]) == 5
    assert glyphmorph_png_bytes(
        gm_good["plan"]["words"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    gm_bad_result = glyphmorph_check(gm_bad["plan"])
    assert gm_bad_result["errors"] == 4, gm_bad_result
    assert gm_bad_result["glyphmorph_ready"] is False
    gm_warn_result = glyphmorph_check(gm_warn["plan"])
    assert gm_warn_result["ok"] is True
    assert gm_warn_result["warnings"] == 1, gm_warn_result
    assert {f["code"] for f in gm_warn_result["findings"]} \
        == {"glyphmorph-area-swing"}
    assert gm_warn_result["glyphmorph_ready"] is False
    gm_wired = check_report(board, layers,
                            glyphmorph=gm_good)
    assert gm_wired["passed"] and gm_wired["errors"] == 0
    gm_wired_bad = check_report(board, layers,
                                glyphmorph=gm_bad)
    assert not gm_wired_bad["passed"] \
        and gm_wired_bad["errors"] == 4
    assert all(f["rule"] == "glyphmorph"
               for f in gm_wired_bad["findings"])
    gm_reports = {
        "good": glyphmorph_report(gm_good["plan"]),
        "bad": glyphmorph_report(gm_bad["plan"]),
        "warn": glyphmorph_report(gm_warn["plan"]),
    }
    gm_report_path = os.path.join(
        OUT_DIR, "film_glyphmorph_report.json")
    with open(gm_report_path, "w", encoding="utf-8") as fh:
        json.dump(gm_reports, fh, indent=2,
                  ensure_ascii=False)
    print("glyphmorph report:", gm_report_path)
    gm_frames_path = os.path.join(
        OUT_DIR, "film_glyphmorph_frames.json")
    with open(gm_frames_path, "w", encoding="utf-8") as fh:
        json.dump({"words": gm_good["plan"]["words"],
                   "good": gm_rendered,
                   "warn": gm_warn["plan"]["rendered"],
                   "bad": gm_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("glyphmorph frames:", gm_frames_path)
    gm_sheet_img = _draw_glyphmorph_sheet(gm_good, gm_bad)
    gm_sheet_path = os.path.join(
        OUT_DIR, "film_glyphmorph_sheet.png")
    gm_sheet_img.save(gm_sheet_path)
    print("glyphmorph sheet:", gm_sheet_path)
    # Section 90: the stroke-IR gate (longhand model) --
    # نور as timed pressure strokes compiles to a ribbon IR
    # + animated SVG SHIPS; undeclared/unlicensed-weights/
    # tampered/failed blocks; no pressure ships with a
    # speed-derived-width warning.
    si_good = good_strokeir()
    si_bad = bad_strokeir()
    si_warn = warn_strokeir()
    print(strokeir_text(si_good["plan"]))
    print()
    print(strokeir_text(si_bad["plan"]))
    print()
    print(strokeir_text(si_warn["plan"]))
    print()
    si_good_result = strokeir_check(si_good["plan"])
    assert si_good_result["ok"] is True
    assert si_good_result["warnings"] == 0
    assert si_good_result["strokeir_ready"] is True
    assert si_good_result["complete"] is True
    assert si_good_result["strokeir_verified"] is True
    assert (si_good_result["coverage"]["total"],
            si_good_result["coverage"]["enforced"]) \
        == (6, 6)
    si_rendered = si_good["plan"]["rendered"]
    assert si_rendered["stroke_count"] == 5
    assert si_rendered["point_count"] == 56
    assert si_rendered["width_mode"] == "pressure"
    assert si_rendered["licence_flags"] == []
    assert all(len(s["outline"]) == 2 * len(s["points"])
               for s in si_rendered["strokes"])
    assert si_rendered["svg"].count("<path") == 5
    assert "stroke-dashoffset" in si_rendered["svg"]
    assert stroke_ir_png_bytes(
        si_good["plan"]["strokes"],
        source=si_good["plan"]["source"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    si_bad_result = strokeir_check(si_bad["plan"])
    assert si_bad_result["errors"] == 4, si_bad_result
    assert si_bad_result["strokeir_ready"] is False
    si_warn_result = strokeir_check(si_warn["plan"])
    assert si_warn_result["ok"] is True
    assert si_warn_result["warnings"] == 1, si_warn_result
    assert {f["code"] for f in si_warn_result["findings"]} \
        == {"strokeir-pressure-missing"}
    assert si_warn_result["strokeir_ready"] is False
    si_wired = check_report(board, layers,
                            strokeir=si_good)
    assert si_wired["passed"] and si_wired["errors"] == 0
    si_wired_bad = check_report(board, layers,
                                strokeir=si_bad)
    assert not si_wired_bad["passed"] \
        and si_wired_bad["errors"] == 4
    assert all(f["rule"] == "strokeir"
               for f in si_wired_bad["findings"])
    si_reports = {
        "good": strokeir_report(si_good["plan"]),
        "bad": strokeir_report(si_bad["plan"]),
        "warn": strokeir_report(si_warn["plan"]),
    }
    si_report_path = os.path.join(
        OUT_DIR, "film_strokeir_report.json")
    with open(si_report_path, "w", encoding="utf-8") as fh:
        json.dump(si_reports, fh, indent=2,
                  ensure_ascii=False)
    print("strokeir report:", si_report_path)
    si_ir_path = os.path.join(
        OUT_DIR, "film_strokeir_ir.json")
    with open(si_ir_path, "w", encoding="utf-8") as fh:
        json.dump({"word": "نور (authored strokes)",
                   "good": si_rendered,
                   "warn": si_warn["plan"]["rendered"],
                   "bad": si_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("strokeir ir:", si_ir_path)
    si_svg_path = os.path.join(
        OUT_DIR, "film_strokeir_nur.svg")
    with open(si_svg_path, "w", encoding="utf-8") as fh:
        fh.write(si_rendered["svg"])
    print("strokeir svg:", si_svg_path)
    si_sheet_img = _draw_strokeir_sheet(si_good, si_bad)
    si_sheet_path = os.path.join(
        OUT_DIR, "film_strokeir_sheet.png")
    si_sheet_img.save(si_sheet_path)
    print("strokeir sheet:", si_sheet_path)
    # Section 91: the named key-library gate (keylib model) --
    # stand/wave/step register on one template topology, the
    # right arm is swapped into step from wave with provenance,
    # the exposure sheet expands to 30 frames SHIPS;
    # undeclared/unknown-licence/tampered/failed blocks; no
    # sheet ships with a warning.
    kl_good = good_keylib()
    kl_bad = bad_keylib()
    kl_warn = warn_keylib()
    print(keylib_text(kl_good["plan"]))
    print()
    print(keylib_text(kl_bad["plan"]))
    print()
    print(keylib_text(kl_warn["plan"]))
    print()
    kl_good_result = keylib_check(kl_good["plan"])
    assert kl_good_result["ok"] is True
    assert kl_good_result["warnings"] == 0
    assert kl_good_result["keylib_ready"] is True
    assert kl_good_result["complete"] is True
    assert kl_good_result["keylib_verified"] is True
    assert (kl_good_result["coverage"]["total"],
            kl_good_result["coverage"]["enforced"]) \
        == (6, 6)
    kl_rendered = kl_good["plan"]["rendered"]
    assert kl_rendered["key_count"] == 3
    assert kl_rendered["part_count"] == 6
    assert kl_rendered["joint_count"] == 5
    assert kl_rendered["template"]["key"] == "stand"
    assert kl_rendered["swaps"] == [
        {"key": "step", "part": "right_arm",
         "from_key": "wave"}]
    assert kl_rendered["keys"]["step"]["parts"]["right_arm"] \
        == kl_rendered["keys"]["wave"]["parts"]["right_arm"]
    assert all(len(pts) == 16
               for key in kl_rendered["keys"].values()
               for pts in key["parts"].values())
    assert kl_rendered["sequence"]["total_frames"] == 30
    assert kl_rendered["sequence"]["duration_s"] == 1.25
    assert kl_rendered["inbetween_sample"]["lift"] == 24.0
    kl_mid = key_library_inbetween(kl_rendered, "stand",
                                   "wave", t=0.0)
    assert kl_mid["parts"] == \
        kl_rendered["keys"]["stand"]["parts"]
    kl_mirror = key_library_mirror(kl_rendered, "wave", 150.0)
    assert kl_mirror["parts"]["left_arm"] == [
        [round(300.0 - x, 3), y]
        for x, y in
        kl_rendered["keys"]["wave"]["parts"]["right_arm"]]
    assert key_library_png_bytes(
        kl_good["plan"]["keys"],
        source=kl_good["plan"]["source"],
        sheet=kl_good["plan"]["sheet"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    kl_bad_result = keylib_check(kl_bad["plan"])
    assert kl_bad_result["errors"] == 4, kl_bad_result
    assert kl_bad_result["keylib_ready"] is False
    kl_warn_result = keylib_check(kl_warn["plan"])
    assert kl_warn_result["ok"] is True
    assert kl_warn_result["warnings"] == 1, kl_warn_result
    assert {f["code"] for f in kl_warn_result["findings"]} \
        == {"keylib-no-sheet"}
    assert kl_warn_result["keylib_ready"] is False
    kl_wired = check_report(board, layers, keylib=kl_good)
    assert kl_wired["passed"] and kl_wired["errors"] == 0
    kl_wired_bad = check_report(board, layers, keylib=kl_bad)
    assert not kl_wired_bad["passed"] \
        and kl_wired_bad["errors"] == 4
    assert all(f["rule"] == "keylib"
               for f in kl_wired_bad["findings"])
    kl_reports = {
        "good": keylib_report(kl_good["plan"]),
        "bad": keylib_report(kl_bad["plan"]),
        "warn": keylib_report(kl_warn["plan"]),
    }
    kl_report_path = os.path.join(
        OUT_DIR, "film_keylib_report.json")
    with open(kl_report_path, "w", encoding="utf-8") as fh:
        json.dump(kl_reports, fh, indent=2,
                  ensure_ascii=False)
    print("keylib report:", kl_report_path)
    kl_library_path = os.path.join(
        OUT_DIR, "film_keylib_library.json")
    with open(kl_library_path, "w", encoding="utf-8") as fh:
        json.dump({"good": kl_rendered,
                   "mirror_of_wave": kl_mirror,
                   "warn": kl_warn["plan"]["rendered"],
                   "bad": kl_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("keylib library:", kl_library_path)
    kl_sheet_img = _draw_keylib_sheet(kl_good, kl_bad)
    kl_sheet_path = os.path.join(
        OUT_DIR, "film_keylib_sheet.png")
    kl_sheet_img.save(kl_sheet_path)
    print("keylib sheet:", kl_sheet_path)
    # Section 92: the presence/placed alignment gate
    # (fusealign model) -- nine dua words placed, واحلل not
    # heard (presence 0.04 < 0.10) flagged unplaced with an
    # estimated window, captions carry placed words only
    # SHIPS; undeclared/unknown-licence/tampered/failed
    # blocks; two consecutive unplaced warns.
    fa_good = good_fusealign()
    fa_bad = bad_fusealign()
    fa_warn = warn_fusealign()
    print(fusealign_text(fa_good["plan"]))
    print()
    print(fusealign_text(fa_bad["plan"]))
    print()
    print(fusealign_text(fa_warn["plan"]))
    print()
    fa_good_result = fusealign_check(fa_good["plan"])
    assert fa_good_result["ok"] is True
    assert fa_good_result["warnings"] == 0
    assert fa_good_result["fusealign_ready"] is True
    assert fa_good_result["complete"] is True
    assert fa_good_result["fusealign_verified"] is True
    assert (fa_good_result["coverage"]["total"],
            fa_good_result["coverage"]["enforced"]) \
        == (6, 6)
    fa_rendered = fa_good["plan"]["rendered"]
    assert fa_rendered["placed_count"] == 9
    assert fa_rendered["unplaced_count"] == 1
    assert fa_rendered["unplaced_words"] == ["واحلل"]
    assert fa_rendered["unplaced_share"] == 0.1
    fa_unplaced = [r for r in fa_rendered["records"]
                   if not r["placed"]][0]
    assert fa_unplaced["start_s"] is None
    assert fa_unplaced["estimated"] is True
    assert fa_unplaced["estimated_start_s"] == 2.72
    assert fa_unplaced["estimated_end_s"] == 3.2
    assert fa_rendered["caption_word_count"] == 9
    assert "واحلل" not in fa_rendered["captions_vtt"]
    assert presence_png_bytes(
        fa_good["plan"]["words"], 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    fa_bad_result = fusealign_check(fa_bad["plan"])
    assert fa_bad_result["errors"] == 4, fa_bad_result
    assert fa_bad_result["fusealign_ready"] is False
    fa_warn_result = fusealign_check(fa_warn["plan"])
    assert fa_warn_result["ok"] is True
    assert fa_warn_result["warnings"] == 2, fa_warn_result
    assert {f["code"] for f in fa_warn_result["findings"]} \
        == {"fusealign-unplaced-share",
            "fusealign-unplaced-run"}
    assert fa_warn_result["fusealign_ready"] is False
    fa_wired = check_report(board, layers, fusealign=fa_good)
    assert fa_wired["passed"] and fa_wired["errors"] == 0
    fa_wired_bad = check_report(board, layers,
                                fusealign=fa_bad)
    assert not fa_wired_bad["passed"] \
        and fa_wired_bad["errors"] == 4
    assert all(f["rule"] == "fusealign"
               for f in fa_wired_bad["findings"])
    fa_reports = {
        "good": fusealign_report(fa_good["plan"]),
        "bad": fusealign_report(fa_bad["plan"]),
        "warn": fusealign_report(fa_warn["plan"]),
    }
    fa_report_path = os.path.join(
        OUT_DIR, "film_fusealign_report.json")
    with open(fa_report_path, "w", encoding="utf-8") as fh:
        json.dump(fa_reports, fh, indent=2,
                  ensure_ascii=False)
    print("fusealign report:", fa_report_path)
    fa_alignment_path = os.path.join(
        OUT_DIR, "film_fusealign_alignment.json")
    with open(fa_alignment_path, "w", encoding="utf-8") as fh:
        json.dump({"good": fa_rendered,
                   "warn": fa_warn["plan"]["rendered"],
                   "bad": fa_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("fusealign alignment:", fa_alignment_path)
    fa_vtt_path = os.path.join(
        OUT_DIR, "film_fusealign_dua.vtt")
    with open(fa_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(fa_rendered["captions_vtt"])
    print("fusealign vtt:", fa_vtt_path)
    fa_sheet_img = _draw_fusealign_sheet(fa_good, fa_bad)
    fa_sheet_path = os.path.join(
        OUT_DIR, "film_fusealign_sheet.png")
    fa_sheet_img.save(fa_sheet_path)
    print("fusealign sheet:", fa_sheet_path)
    # Section 93: the code-switch caption routing gate
    # (darija-word-captions model) -- 7 Arabic + 2 French +
    # 1 English words, 3 switches, each word routed to its
    # language's aligner with script preserved, captions
    # verbatim SHIPS; undeclared/unknown-licence/tampered/
    # failed blocks; Latin-heavy warns.
    dj_good = good_darija()
    dj_bad = bad_darija()
    dj_warn = warn_darija()
    print(darija_text(dj_good["plan"]))
    print()
    print(darija_text(dj_bad["plan"]))
    print()
    print(darija_text(dj_warn["plan"]))
    print()
    dj_good_result = darija_check(dj_good["plan"])
    assert dj_good_result["ok"] is True
    assert dj_good_result["warnings"] == 0
    assert dj_good_result["darija_ready"] is True
    assert dj_good_result["complete"] is True
    assert dj_good_result["darija_verified"] is True
    assert (dj_good_result["coverage"]["total"],
            dj_good_result["coverage"]["enforced"]) \
        == (6, 6)
    dj_rendered = dj_good["plan"]["rendered"]
    assert dj_rendered["word_count"] == 10
    assert dj_rendered["language_counts"] == {
        "ar": 7, "fr": 2, "en": 1}
    assert dj_rendered["switch_count"] == 3
    assert dj_rendered["latin_share"] == 0.3
    assert [r["lang"] for r in dj_rendered["runs"]] == [
        "ar", "fr", "ar", "en"]
    assert dj_rendered["records"][4]["aligner"] \
        == "wav2vec2-fr"
    assert dj_rendered["records"][0]["lang_inferred"] is True
    assert "merci" in dj_rendered["captions_vtt"]
    assert "اللهم" in dj_rendered["captions_vtt"]
    assert darija_png_bytes(
        dj_good["plan"]["words"],
        dj_good["plan"]["aligners"], 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    dj_bad_result = darija_check(dj_bad["plan"])
    assert dj_bad_result["errors"] == 4, dj_bad_result
    assert dj_bad_result["darija_ready"] is False
    dj_warn_result = darija_check(dj_warn["plan"])
    assert dj_warn_result["ok"] is True
    assert dj_warn_result["warnings"] == 1, dj_warn_result
    assert {f["code"] for f in dj_warn_result["findings"]} \
        == {"darija-latin-heavy"}
    assert dj_warn_result["darija_ready"] is False
    dj_wired = check_report(board, layers, darija=dj_good)
    assert dj_wired["passed"] and dj_wired["errors"] == 0
    dj_wired_bad = check_report(board, layers,
                                darija=dj_bad)
    assert not dj_wired_bad["passed"] \
        and dj_wired_bad["errors"] == 4
    assert all(f["rule"] == "darija"
               for f in dj_wired_bad["findings"])
    dj_reports = {
        "good": darija_report(dj_good["plan"]),
        "bad": darija_report(dj_bad["plan"]),
        "warn": darija_report(dj_warn["plan"]),
    }
    dj_report_path = os.path.join(
        OUT_DIR, "film_darija_report.json")
    with open(dj_report_path, "w", encoding="utf-8") as fh:
        json.dump(dj_reports, fh, indent=2,
                  ensure_ascii=False)
    print("darija report:", dj_report_path)
    dj_route_path = os.path.join(
        OUT_DIR, "film_darija_route.json")
    with open(dj_route_path, "w", encoding="utf-8") as fh:
        json.dump({"good": dj_rendered,
                   "warn": dj_warn["plan"]["rendered"],
                   "bad": dj_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("darija route:", dj_route_path)
    dj_vtt_path = os.path.join(
        OUT_DIR, "film_darija_dua.vtt")
    with open(dj_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(dj_rendered["captions_vtt"])
    print("darija vtt:", dj_vtt_path)
    dj_sheet_img = _draw_darija_sheet(dj_good, dj_bad)
    dj_sheet_path = os.path.join(
        OUT_DIR, "film_darija_sheet.png")
    dj_sheet_img.save(dj_sheet_path)
    print("darija sheet:", dj_sheet_path)
    # Section 94: the snap-to-words trim gate (moviestar
    # model) -- rough trim 1.70..3.00 cuts through two
    # words, snapped to whole words 1.56..3.16 with pause
    # pad, kept captions rebased verbatim SHIPS;
    # undeclared/unknown-licence/tampered/failed blocks;
    # mostly-dropped warns.
    sn_good = good_snapwords()
    sn_bad = bad_snapwords()
    sn_warn = warn_snapwords()
    print(snapwords_text(sn_good["plan"]))
    print()
    print(snapwords_text(sn_bad["plan"]))
    print()
    print(snapwords_text(sn_warn["plan"]))
    print()
    sn_good_result = snapwords_check(sn_good["plan"])
    assert sn_good_result["ok"] is True
    assert sn_good_result["warnings"] == 0
    assert sn_good_result["snapwords_ready"] is True
    assert sn_good_result["complete"] is True
    assert sn_good_result["snapwords_verified"] is True
    assert (sn_good_result["coverage"]["total"],
            sn_good_result["coverage"]["enforced"]) \
        == (6, 6)
    sn_rendered = sn_good["plan"]["rendered"]
    assert sn_rendered["kept_count"] == 4
    assert sn_rendered["kept_words"] == [
        "ويسر", "لي", "أمري", "واحلل"]
    assert sn_rendered["snapped_start_s"] == 1.56
    assert sn_rendered["snapped_end_s"] == 3.16
    assert sn_rendered["start_shift_s"] == -0.14
    assert sn_rendered["end_shift_s"] == 0.16
    assert sn_rendered["cut_through_start"] is True
    assert sn_rendered["cut_through_end"] is True
    assert sn_rendered["lead_margin_s"] == 0.04
    assert "ويسر" in sn_rendered["captions_vtt"]
    assert "اللهم" not in sn_rendered["captions_vtt"]
    assert snapwords_png_bytes(
        sn_good["plan"]["words"], 1.70, 3.00, 4.2)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    sn_bad_result = snapwords_check(sn_bad["plan"])
    assert sn_bad_result["errors"] == 4, sn_bad_result
    assert sn_bad_result["snapwords_ready"] is False
    sn_warn_result = snapwords_check(sn_warn["plan"])
    assert sn_warn_result["ok"] is True
    assert sn_warn_result["warnings"] == 1, sn_warn_result
    assert {f["code"] for f in sn_warn_result["findings"]} \
        == {"snapwords-mostly-dropped"}
    assert sn_warn_result["snapwords_ready"] is False
    sn_wired = check_report(board, layers,
                            snapwords=sn_good)
    assert sn_wired["passed"] and sn_wired["errors"] == 0
    sn_wired_bad = check_report(board, layers,
                                snapwords=sn_bad)
    assert not sn_wired_bad["passed"] \
        and sn_wired_bad["errors"] == 4
    assert all(f["rule"] == "snapwords"
               for f in sn_wired_bad["findings"])
    sn_reports = {
        "good": snapwords_report(sn_good["plan"]),
        "bad": snapwords_report(sn_bad["plan"]),
        "warn": snapwords_report(sn_warn["plan"]),
    }
    sn_report_path = os.path.join(
        OUT_DIR, "film_snapwords_report.json")
    with open(sn_report_path, "w", encoding="utf-8") as fh:
        json.dump(sn_reports, fh, indent=2,
                  ensure_ascii=False)
    print("snapwords report:", sn_report_path)
    sn_trim_path = os.path.join(
        OUT_DIR, "film_snapwords_trim.json")
    with open(sn_trim_path, "w", encoding="utf-8") as fh:
        json.dump({"good": sn_rendered,
                   "warn": sn_warn["plan"]["rendered"],
                   "bad": sn_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("snapwords trim:", sn_trim_path)
    sn_vtt_path = os.path.join(
        OUT_DIR, "film_snapwords_dua.vtt")
    with open(sn_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(sn_rendered["captions_vtt"])
    print("snapwords vtt:", sn_vtt_path)
    sn_sheet_img = _draw_snapwords_sheet(sn_good, sn_bad)
    sn_sheet_path = os.path.join(
        OUT_DIR, "film_snapwords_sheet.png")
    sn_sheet_img.save(sn_sheet_path)
    print("snapwords sheet:", sn_sheet_path)
    # Section 95: the .pgrid text-grid sprite lint gate
    # (pixelsmith model) -- authored lantern sprite against
    # a locked palette, zero same-char orphans SHIPS;
    # undeclared/unknown-licence/tampered/failed blocks;
    # ragged rows and unknown chars block; one stray spark
    # inside the declared threshold warns.
    pg_good = good_pgrid()
    pg_bad = bad_pgrid()
    pg_warn = warn_pgrid()
    print(pgrid_text(pg_good["plan"]))
    print()
    print(pgrid_text(pg_bad["plan"]))
    print()
    print(pgrid_text(pg_warn["plan"]))
    print()
    pg_good_result = pgrid_check(pg_good["plan"])
    assert pg_good_result["ok"] is True
    assert pg_good_result["warnings"] == 0
    assert pg_good_result["pgrid_ready"] is True
    assert pg_good_result["complete"] is True
    assert pg_good_result["pgrid_verified"] is True
    assert (pg_good_result["coverage"]["total"],
            pg_good_result["coverage"]["enforced"]) \
        == (6, 6)
    pg_rendered = pg_good["plan"]["rendered"]
    assert (pg_rendered["width"],
            pg_rendered["height"]) == (14, 16)
    assert pg_rendered["ink_cells"] == 136
    assert pg_rendered["coverage"] == 0.6071
    assert pg_rendered["orphan_count"] == 0
    assert pg_rendered["unused_palette"] == []
    assert pg_rendered["symmetry"]["vertical"] == 1.0
    assert pg_rendered["colour_counts"]["K"]["count"] == 52
    assert pgrid_png_bytes(
        pg_good["plan"]["rows"],
        pg_good["plan"]["palette"], scale=18)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    pg_bad_result = pgrid_check(pg_bad["plan"])
    assert pg_bad_result["errors"] == 4, pg_bad_result
    assert pg_bad_result["pgrid_ready"] is False
    pg_ragged = pgrid_check(pgrid_plan(_pgrid_bundle(
        rows=["KKK", "KK"], rendered=pg_rendered)))
    assert "pgrid-ragged-grid" in {
        f["code"] for f in pg_ragged["findings"]}
    pg_unknown = pgrid_check(pgrid_plan(_pgrid_bundle(
        rows=["KZK", "KKK"], rendered=pg_rendered)))
    assert "pgrid-unknown-char" in {
        f["code"] for f in pg_unknown["findings"]}
    pg_warn_result = pgrid_check(pg_warn["plan"])
    assert pg_warn_result["ok"] is True
    assert pg_warn_result["warnings"] == 1, pg_warn_result
    assert {f["code"] for f in pg_warn_result["findings"]} \
        == {"pgrid-orphans-present"}
    assert pg_warn_result["pgrid_ready"] is False
    pg_wired = check_report(board, layers, pgrid=pg_good)
    assert pg_wired["passed"] and pg_wired["errors"] == 0
    pg_wired_bad = check_report(board, layers,
                                pgrid=pg_bad)
    assert not pg_wired_bad["passed"] \
        and pg_wired_bad["errors"] == 4
    assert all(f["rule"] == "pgrid"
               for f in pg_wired_bad["findings"])
    pg_reports = {
        "good": pgrid_report(pg_good["plan"]),
        "bad": pgrid_report(pg_bad["plan"]),
        "warn": pgrid_report(pg_warn["plan"]),
    }
    pg_report_path = os.path.join(
        OUT_DIR, "film_pgrid_report.json")
    with open(pg_report_path, "w", encoding="utf-8") as fh:
        json.dump(pg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("pgrid report:", pg_report_path)
    pg_sprite_path = os.path.join(
        OUT_DIR, "film_pgrid_sprite.json")
    with open(pg_sprite_path, "w", encoding="utf-8") as fh:
        json.dump({"good": pg_rendered,
                   "warn": pg_warn["plan"]["rendered"],
                   "bad": pg_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("pgrid sprite:", pg_sprite_path)
    pg_text_path = os.path.join(
        OUT_DIR, "film_pgrid_lantern.pgrid")
    with open(pg_text_path, "w", encoding="utf-8") as fh:
        fh.write(pg_rendered["pgrid_text"])
    print("pgrid text:", pg_text_path)
    pg_sheet_img = _draw_pgrid_sheet(pg_good, pg_bad)
    pg_sheet_path = os.path.join(
        OUT_DIR, "film_pgrid_sheet.png")
    pg_sheet_img.save(pg_sheet_path)
    print("pgrid sheet:", pg_sheet_path)
    # Section 96: the per-cue subtitle re-alignment gate
    # (sub-align model) -- approved dua cues re-timed cue
    # by cue against heard words, 13/13 matched by folded
    # key SHIPS; undeclared/unknown-licence/tampered/
    # failed blocks; one unheard word (estimated) plus one
    # extra heard word warns.
    sa_good = good_subalign()
    sa_bad = bad_subalign()
    sa_warn = warn_subalign()
    print(subalign_text(sa_good["plan"]))
    print()
    print(subalign_text(sa_bad["plan"]))
    print()
    print(subalign_text(sa_warn["plan"]))
    print()
    sa_good_result = subalign_check(sa_good["plan"])
    assert sa_good_result["ok"] is True
    assert sa_good_result["warnings"] == 0
    assert sa_good_result["subalign_ready"] is True
    assert sa_good_result["complete"] is True
    assert sa_good_result["subalign_verified"] is True
    assert (sa_good_result["coverage"]["total"],
            sa_good_result["coverage"]["enforced"]) \
        == (6, 6)
    sa_rendered = sa_good["plan"]["rendered"]
    assert (sa_rendered["cue_count"],
            sa_rendered["word_count"],
            sa_rendered["matched_words"]) == (3, 13, 13)
    assert sa_rendered["match_share"] == 1.0
    assert [c["shift_s"] for c in sa_rendered["cues"]] \
        == [0.35, -0.17, -0.27]
    assert sa_rendered["global_offset_s"] == -0.17
    assert sa_rendered["drift_s"] == -0.62
    assert [c["text"] for c in sa_rendered["cues"]] == [
        c["text"] for c in _subalign_cues()]
    assert "00:00:00.350 --> 00:00:01.930" \
        in sa_rendered["vtt"]
    assert subalign_png_bytes(
        sa_good["plan"]["cues"],
        sa_good["plan"]["heard"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    sa_bad_result = subalign_check(sa_bad["plan"])
    assert sa_bad_result["errors"] == 4, sa_bad_result
    assert sa_bad_result["subalign_ready"] is False
    sa_warn_result = subalign_check(sa_warn["plan"])
    assert sa_warn_result["ok"] is True
    assert {f["code"] for f in sa_warn_result["findings"]} \
        == {"subalign-estimated-words",
            "subalign-extra-heard"}
    assert sa_warn_result["subalign_ready"] is False
    sa_wired = check_report(board, layers, subalign=sa_good)
    assert sa_wired["passed"] and sa_wired["errors"] == 0
    sa_wired_bad = check_report(board, layers,
                                subalign=sa_bad)
    assert not sa_wired_bad["passed"] \
        and sa_wired_bad["errors"] == 4
    assert all(f["rule"] == "subalign"
               for f in sa_wired_bad["findings"])
    sa_reports = {
        "good": subalign_report(sa_good["plan"]),
        "bad": subalign_report(sa_bad["plan"]),
        "warn": subalign_report(sa_warn["plan"]),
    }
    sa_report_path = os.path.join(
        OUT_DIR, "film_subalign_report.json")
    with open(sa_report_path, "w", encoding="utf-8") as fh:
        json.dump(sa_reports, fh, indent=2,
                  ensure_ascii=False)
    print("subalign report:", sa_report_path)
    sa_cues_path = os.path.join(
        OUT_DIR, "film_subalign_cues.json")
    with open(sa_cues_path, "w", encoding="utf-8") as fh:
        json.dump({"good": sa_rendered,
                   "warn": sa_warn["plan"]["rendered"],
                   "bad": sa_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("subalign cues:", sa_cues_path)
    sa_vtt_path = os.path.join(
        OUT_DIR, "film_subalign_dua.vtt")
    with open(sa_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(sa_rendered["vtt"])
    print("subalign vtt:", sa_vtt_path)
    sa_sheet_img = _draw_subalign_sheet(sa_good, sa_bad)
    sa_sheet_path = os.path.join(
        OUT_DIR, "film_subalign_sheet.png")
    sa_sheet_img.save(sa_sheet_path)
    print("subalign sheet:", sa_sheet_path)
    # Section 97: the phone-posterior / VAD timing gate
    # (wakephonehubert model) -- per-frame VAD + IPA phone
    # posteriors compiled to lag-corrected speech segments
    # and phone runs SHIPS; undeclared/unknown-licence/
    # transcript-claim/tampered blocks; large lag + high
    # declared phone error warns.
    pp_good = good_phonepost()
    pp_bad = bad_phonepost()
    pp_warn = warn_phonepost()
    print(phonepost_text(pp_good["plan"]))
    print()
    print(phonepost_text(pp_bad["plan"]))
    print()
    print(phonepost_text(pp_warn["plan"]))
    print()
    pp_good_result = phonepost_check(pp_good["plan"])
    assert pp_good_result["ok"] is True
    assert pp_good_result["warnings"] == 0
    assert pp_good_result["phonepost_ready"] is True
    assert pp_good_result["complete"] is True
    assert pp_good_result["phonepost_verified"] is True
    assert (pp_good_result["coverage"]["total"],
            pp_good_result["coverage"]["enforced"]) \
        == (6, 6)
    pp_rendered = pp_good["plan"]["rendered"]
    assert (pp_rendered["frame_count"],
            pp_rendered["segment_count"]) == (105, 2)
    assert [(seg["start_s"], seg["end_s"])
            for seg in pp_rendered["segments"]] \
        == [(0.1, 0.9), (1.2, 1.8)]
    assert [r["phone"] for r in pp_rendered["phone_runs"]] \
        == ["a", "l", "a", "?", "u", "s", "a"]
    assert pp_rendered["uncertain_frames"] == 5
    assert pp_rendered["is_transcript"] is False
    assert phonepost_png_bytes(
        pp_good["plan"]["frames"], lag_ms=100)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    pp_bad_result = phonepost_check(pp_bad["plan"])
    assert pp_bad_result["errors"] == 4, pp_bad_result
    assert pp_bad_result["phonepost_ready"] is False
    pp_warn_result = phonepost_check(pp_warn["plan"])
    assert pp_warn_result["ok"] is True
    assert {f["code"] for f in pp_warn_result["findings"]} \
        == {"phonepost-lag-large", "phonepost-per-high"}
    assert pp_warn_result["phonepost_ready"] is False
    pp_wired = check_report(board, layers,
                            phonepost=pp_good)
    assert pp_wired["passed"] and pp_wired["errors"] == 0
    pp_wired_bad = check_report(board, layers,
                                phonepost=pp_bad)
    assert not pp_wired_bad["passed"] \
        and pp_wired_bad["errors"] == 4
    assert all(f["rule"] == "phonepost"
               for f in pp_wired_bad["findings"])
    pp_reports = {
        "good": phonepost_report(pp_good["plan"]),
        "bad": phonepost_report(pp_bad["plan"]),
        "warn": phonepost_report(pp_warn["plan"]),
    }
    pp_report_path = os.path.join(
        OUT_DIR, "film_phonepost_report.json")
    with open(pp_report_path, "w", encoding="utf-8") as fh:
        json.dump(pp_reports, fh, indent=2,
                  ensure_ascii=False)
    print("phonepost report:", pp_report_path)
    pp_track_path = os.path.join(
        OUT_DIR, "film_phonepost_track.json")
    with open(pp_track_path, "w", encoding="utf-8") as fh:
        json.dump({"good": pp_rendered,
                   "warn": pp_warn["plan"]["rendered"],
                   "bad": pp_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("phonepost track:", pp_track_path)
    pp_sheet_img = _draw_phonepost_sheet(pp_good, pp_bad)
    pp_sheet_path = os.path.join(
        OUT_DIR, "film_phonepost_sheet.png")
    pp_sheet_img.save(pp_sheet_path)
    print("phonepost sheet:", pp_sheet_path)
    # Section 98: the G2P lattice / quality-tier gate
    # (orthography2ipa model) -- vocalised dua compiled to
    # a ranked IPA lattice SHIPS; undeclared/unknown-
    # licence/below-tier/tampered blocks; beta tier +
    # elevated PER warns.
    g2_good = good_g2p()
    g2_bad = bad_g2p()
    g2_warn = warn_g2p()
    print(g2p_text(g2_good["plan"]))
    print()
    print(g2p_text(g2_bad["plan"]))
    print()
    print(g2p_text(g2_warn["plan"]))
    print()
    g2_good_result = g2p_check(g2_good["plan"])
    assert g2_good_result["ok"] is True
    assert g2_good_result["warnings"] == 0
    assert g2_good_result["g2p_ready"] is True
    assert g2_good_result["complete"] is True
    assert g2_good_result["g2p_verified"] is True
    assert (g2_good_result["coverage"]["total"],
            g2_good_result["coverage"]["enforced"]) \
        == (6, 6)
    g2_rendered = g2_good["plan"]["rendered"]
    assert g2_rendered["word_count"] == 7
    assert g2_rendered["best_ipa"] == (
        "allahumma aʃraħ liː sˤadriː wajassir liː ʔamriː")
    assert g2_rendered["ambiguous_share"] == 0.0
    assert g2_rendered["production_allowed"] is True
    assert g2p_png_bytes(
        g2_good["plan"]["text"], tier="production",
        per_percent=4.2)[:8] == b"\x89PNG\r\n\x1a\n"
    g2_bad_result = g2p_check(g2_bad["plan"])
    assert g2_bad_result["errors"] == 4, g2_bad_result
    assert g2_bad_result["g2p_ready"] is False
    g2_warn_result = g2p_check(g2_warn["plan"])
    assert g2_warn_result["ok"] is True
    assert {f["code"] for f in g2_warn_result["findings"]} \
        == {"g2p-beta-production", "g2p-per-elevated"}
    assert g2_warn_result["g2p_ready"] is False
    g2_wired = check_report(board, layers, g2p=g2_good)
    assert g2_wired["passed"] and g2_wired["errors"] == 0
    g2_wired_bad = check_report(board, layers, g2p=g2_bad)
    assert not g2_wired_bad["passed"] \
        and g2_wired_bad["errors"] == 4
    assert all(f["rule"] == "g2p"
               for f in g2_wired_bad["findings"])
    g2_reports = {
        "good": g2p_report(g2_good["plan"]),
        "bad": g2p_report(g2_bad["plan"]),
        "warn": g2p_report(g2_warn["plan"]),
    }
    g2_report_path = os.path.join(
        OUT_DIR, "film_g2p_report.json")
    with open(g2_report_path, "w", encoding="utf-8") as fh:
        json.dump(g2_reports, fh, indent=2,
                  ensure_ascii=False)
    print("g2p report:", g2_report_path)
    g2_lattice_path = os.path.join(
        OUT_DIR, "film_g2p_lattice.json")
    with open(g2_lattice_path, "w", encoding="utf-8") as fh:
        json.dump({"good": g2_rendered,
                   "warn": g2_warn["plan"]["rendered"],
                   "bad": g2_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("g2p lattice:", g2_lattice_path)
    g2_sheet_img = _draw_g2p_sheet(g2_good, g2_bad)
    g2_sheet_path = os.path.join(
        OUT_DIR, "film_g2p_sheet.png")
    g2_sheet_img.save(g2_sheet_path)
    print("g2p sheet:", g2_sheet_path)
    # Section 99: the single-pass CTC decode gate (rumblex
    # model) -- 7 dua words greedy-decoded from 28 frames
    # SHIPS; undeclared/unknown-licence/WER-high/tampered
    # blocks; elevated WER + fallback warns.
    ct_good = good_ctc()
    ct_bad = bad_ctc()
    ct_warn = warn_ctc()
    print(ctc_text(ct_good["plan"]))
    print()
    print(ctc_text(ct_bad["plan"]))
    print()
    print(ctc_text(ct_warn["plan"]))
    print()
    ct_good_result = ctc_check(ct_good["plan"])
    assert ct_good_result["ok"] is True
    assert ct_good_result["warnings"] == 0
    assert ct_good_result["ctc_ready"] is True
    assert ct_good_result["complete"] is True
    assert ct_good_result["ctc_verified"] is True
    assert (ct_good_result["coverage"]["total"],
            ct_good_result["coverage"]["enforced"]) \
        == (6, 6)
    ct_rendered = ct_good["plan"]["rendered"]
    assert ct_rendered["word_count"] == 7
    assert ct_rendered["text"] == (
        "اللهم اشرح لي صدري ويسر لي أمري")
    assert ct_rendered["blank_share"] == 0.25
    assert ct_rendered["decoder_agreement"] == 1.0
    assert ct_rendered["words"][0]["start_s"] == 0.0
    assert ct_rendered["words"][-1]["end_s"] == 2.16
    assert ctc_png_bytes(
        ct_good["plan"]["frames"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    ct_bad_result = ctc_check(ct_bad["plan"])
    assert ct_bad_result["errors"] == 4, ct_bad_result
    assert ct_bad_result["ctc_ready"] is False
    ct_warn_result = ctc_check(ct_warn["plan"])
    assert ct_warn_result["ok"] is True
    assert {f["code"] for f in ct_warn_result["findings"]} \
        == {"ctc-wer-elevated", "ctc-fallback-used"}
    assert ct_warn_result["ctc_ready"] is False
    ct_wired = check_report(board, layers, ctc=ct_good)
    assert ct_wired["passed"] and ct_wired["errors"] == 0
    ct_wired_bad = check_report(board, layers, ctc=ct_bad)
    assert not ct_wired_bad["passed"] \
        and ct_wired_bad["errors"] == 4
    assert all(f["rule"] == "ctc"
               for f in ct_wired_bad["findings"])
    ct_reports = {
        "good": ctc_report(ct_good["plan"]),
        "bad": ctc_report(ct_bad["plan"]),
        "warn": ctc_report(ct_warn["plan"]),
    }
    ct_report_path = os.path.join(
        OUT_DIR, "film_ctc_report.json")
    with open(ct_report_path, "w", encoding="utf-8") as fh:
        json.dump(ct_reports, fh, indent=2,
                  ensure_ascii=False)
    print("ctc report:", ct_report_path)
    ct_decode_path = os.path.join(
        OUT_DIR, "film_ctc_decode.json")
    with open(ct_decode_path, "w", encoding="utf-8") as fh:
        json.dump({"good": ct_rendered,
                   "warn": ct_warn["plan"]["rendered"],
                   "bad": ct_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("ctc decode:", ct_decode_path)
    ct_sheet_img = _draw_ctc_sheet(ct_good, ct_bad)
    ct_sheet_path = os.path.join(
        OUT_DIR, "film_ctc_sheet.png")
    ct_sheet_img.save(ct_sheet_path)
    print("ctc sheet:", ct_sheet_path)
    # Section 100: the Arabic ASR adapter gate (Jais-ASR
    # model) -- vocalised dua, EG+MSA labels, no-speech tail
    # dropped-but-listed SHIPS; undeclared/unknown-licence/
    # WER-high/tampered blocks; elevated WER + SA label warns.
    ja_good = good_jais()
    ja_bad = bad_jais()
    ja_warn = warn_jais()
    print(jais_text(ja_good["plan"]))
    print()
    print(jais_text(ja_bad["plan"]))
    print()
    print(jais_text(ja_warn["plan"]))
    print()
    ja_good_result = jais_check(ja_good["plan"])
    assert ja_good_result["ok"] is True
    assert ja_good_result["warnings"] == 0, ja_good_result
    assert ja_good_result["jais_ready"] is True
    assert ja_good_result["complete"] is True
    assert ja_good_result["jais_verified"] is True
    assert (ja_good_result["coverage"]["total"],
            ja_good_result["coverage"]["enforced"]) \
        == (6, 6)
    ja_rendered = ja_good["plan"]["rendered"]
    assert ja_rendered["kept_count"] == 2
    assert ja_rendered["dropped_count"] == 1
    assert ja_rendered["word_count"] == 11
    assert ja_rendered["dialect_mismatch_share"] == 0.0
    assert ja_rendered["diacritic_coverage"] > 0.8
    assert ja_rendered["transcript"].startswith("اللَّهُمَّ")
    assert jais_png_bytes(
        ja_good["plan"]["segments"], dialect_code="EG",
        diacritize=True, duration_s=7.0)[:8] \
        == b"\x89PNG\r\n\x1a\n"
    ja_bad_result = jais_check(ja_bad["plan"])
    assert ja_bad_result["errors"] == 4, ja_bad_result
    assert ja_bad_result["jais_ready"] is False
    ja_warn_result = jais_check(ja_warn["plan"])
    assert ja_warn_result["ok"] is True
    assert {f["code"] for f in ja_warn_result["findings"]} \
        == {"jais-wer-elevated",
            "jais-dialect-mismatch-many"}, ja_warn_result
    assert ja_warn_result["jais_ready"] is False
    ja_wired = check_report(board, layers, jais=ja_good)
    assert ja_wired["passed"] and ja_wired["errors"] == 0
    ja_wired_bad = check_report(board, layers, jais=ja_bad)
    assert not ja_wired_bad["passed"] \
        and ja_wired_bad["errors"] == 4
    assert all(f["rule"] == "jais"
               for f in ja_wired_bad["findings"])
    ja_reports = {
        "good": jais_report(ja_good["plan"]),
        "bad": jais_report(ja_bad["plan"]),
        "warn": jais_report(ja_warn["plan"]),
    }
    ja_report_path = os.path.join(
        OUT_DIR, "film_jais_report.json")
    with open(ja_report_path, "w", encoding="utf-8") as fh:
        json.dump(ja_reports, fh, indent=2,
                  ensure_ascii=False)
    print("jais report:", ja_report_path)
    ja_transcript_path = os.path.join(
        OUT_DIR, "film_jais_transcript.json")
    with open(ja_transcript_path, "w",
              encoding="utf-8") as fh:
        json.dump({"good": ja_rendered,
                   "warn": ja_warn["plan"]["rendered"],
                   "bad": ja_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("jais transcript:", ja_transcript_path)
    ja_sheet_img = _draw_jais_sheet(ja_good, ja_bad)
    ja_sheet_path = os.path.join(
        OUT_DIR, "film_jais_sheet.png")
    ja_sheet_img.save(ja_sheet_path)
    print("jais sheet:", ja_sheet_path)
    # Section 101: the word-timestamp ASR backend gate
    # (Cohere model) -- clean mode drops only the filler,
    # explicit ar, 10ms grid exact SHIPS; undeclared/
    # unknown-licence/WER-high/tampered blocks; elevated
    # WER + content deletion warns.
    co_good = good_cohere()
    co_bad = bad_cohere()
    co_warn = warn_cohere()
    print(cohere_text(co_good["plan"]))
    print()
    print(cohere_text(co_bad["plan"]))
    print()
    print(cohere_text(co_warn["plan"]))
    print()
    co_good_result = cohere_check(co_good["plan"])
    assert co_good_result["ok"] is True
    assert co_good_result["warnings"] == 0, co_good_result
    assert co_good_result["cohere_ready"] is True
    assert co_good_result["complete"] is True
    assert co_good_result["cohere_verified"] is True
    assert (co_good_result["coverage"]["total"],
            co_good_result["coverage"]["enforced"]) \
        == (6, 6)
    co_rendered = co_good["plan"]["rendered"]
    assert co_rendered["word_count"] == 12
    assert co_rendered["deleted_words"] == ["يعني"]
    assert co_rendered["inserted_words"] == []
    assert co_rendered["off_grid_share"] == 0.0
    assert co_rendered["vtt_verbatim"] is True
    assert "يعني" in co_rendered["vtt"]
    assert cohere_png_bytes(
        co_good["plan"]["words"], mode="clean",
        language="ar", detected_language="ar",
        detect_confidence=0.97, duration_s=6.5,
        clean_text=co_good["plan"]["clean_text"])[:8] \
        == b"\x89PNG\r\n\x1a\n"
    co_bad_result = cohere_check(co_bad["plan"])
    assert co_bad_result["errors"] == 4, co_bad_result
    assert co_bad_result["cohere_ready"] is False
    co_warn_result = cohere_check(co_warn["plan"])
    assert co_warn_result["ok"] is True
    assert {f["code"] for f in co_warn_result["findings"]} \
        == {"cohere-wer-elevated",
            "cohere-clean-deletes-many",
            "cohere-clean-deletes-content"}, co_warn_result
    assert co_warn_result["cohere_ready"] is False
    co_wired = check_report(board, layers, cohere=co_good)
    assert co_wired["passed"] and co_wired["errors"] == 0
    co_wired_bad = check_report(board, layers,
                                cohere=co_bad)
    assert not co_wired_bad["passed"] \
        and co_wired_bad["errors"] == 4
    assert all(f["rule"] == "cohere"
               for f in co_wired_bad["findings"])
    co_reports = {
        "good": cohere_report(co_good["plan"]),
        "bad": cohere_report(co_bad["plan"]),
        "warn": cohere_report(co_warn["plan"]),
    }
    co_report_path = os.path.join(
        OUT_DIR, "film_cohere_report.json")
    with open(co_report_path, "w", encoding="utf-8") as fh:
        json.dump(co_reports, fh, indent=2,
                  ensure_ascii=False)
    print("cohere report:", co_report_path)
    co_transcript_path = os.path.join(
        OUT_DIR, "film_cohere_transcript.json")
    with open(co_transcript_path, "w",
              encoding="utf-8") as fh:
        json.dump({"good": co_rendered,
                   "warn": co_warn["plan"]["rendered"],
                   "bad": co_bad["plan"]["rendered"]},
                  fh, indent=2, ensure_ascii=False)
    print("cohere transcript:", co_transcript_path)
    co_vtt_path = os.path.join(
        OUT_DIR, "film_cohere_dua.vtt")
    with open(co_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(co_rendered["vtt"])
    print("cohere vtt:", co_vtt_path)
    co_sheet_img = _draw_cohere_sheet(co_good, co_bad)
    co_sheet_path = os.path.join(
        OUT_DIR, "film_cohere_sheet.png")
    co_sheet_img.save(co_sheet_path)
    print("cohere sheet:", co_sheet_path)
    # Section 102: the dead-code audit gate (audit run) --
    # clean module SHIPS; orphan private wrapper + shadowed
    # definition BLOCK; allowed/stale allow warns. The real
    # film_check.py is audited as the proof: after deleting
    # 18 dead _*_findings wrappers it must read clean.
    dc_good = good_deadcode()
    dc_bad = bad_deadcode()
    dc_warn = warn_deadcode()
    print(deadcode_text(dc_good["plan"]))
    print()
    print(deadcode_text(dc_bad["plan"]))
    print()
    print(deadcode_text(dc_warn["plan"]))
    print()
    dc_good_result = deadcode_check(dc_good["plan"])
    assert dc_good_result["ok"] is True
    assert dc_good_result["warnings"] == 0, dc_good_result
    assert dc_good_result["deadcode_ready"] is True
    assert dc_good_result["complete"] is True
    assert dc_good_result["deadcode_verified"] is True
    assert (dc_good_result["coverage"]["total"],
            dc_good_result["coverage"]["enforced"]) \
        == (6, 6)
    dc_bad_result = deadcode_check(dc_bad["plan"])
    assert dc_bad_result["errors"] == 2, dc_bad_result
    assert dc_bad_result["deadcode_ready"] is False
    dc_warn_result = deadcode_check(dc_warn["plan"])
    assert dc_warn_result["ok"] is True
    assert {f["code"] for f in dc_warn_result["findings"]} \
        == {"deadcode-allowed-dead",
            "deadcode-stale-allow"}, dc_warn_result
    dc_wired = check_report(board, layers, deadcode=dc_good)
    assert dc_wired["passed"] and dc_wired["errors"] == 0
    dc_wired_bad = check_report(board, layers,
                                deadcode=dc_bad)
    assert not dc_wired_bad["passed"] \
        and dc_wired_bad["errors"] == 2
    assert all(f["rule"] == "deadcode"
               for f in dc_wired_bad["findings"])
    dc_real_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "film_check.py")
    with open(dc_real_path, encoding="utf-8") as fh:
        dc_real_source = fh.read()
    dc_real_audit = dead_code_audit(
        dc_real_source, module="film_check")
    assert dc_real_audit["dead_count"] == 0, dc_real_audit
    assert dc_real_audit["duplicate_count"] == 0, \
        dc_real_audit
    print("deadcode real film_check: %d defs, %d private, "
          "0 dead, 0 duplicates"
          % (dc_real_audit["top_level_defs"],
             dc_real_audit["private_defs"]))
    dc_reports = {
        "good": deadcode_report(dc_good["plan"]),
        "bad": deadcode_report(dc_bad["plan"]),
        "warn": deadcode_report(dc_warn["plan"]),
        "real_film_check": dc_real_audit,
    }
    dc_report_path = os.path.join(
        OUT_DIR, "film_deadcode_report.json")
    with open(dc_report_path, "w", encoding="utf-8") as fh:
        json.dump(dc_reports, fh, indent=2,
                  ensure_ascii=False)
    print("deadcode report:", dc_report_path)
    dc_audit_path = os.path.join(
        OUT_DIR, "film_deadcode_audit.json")
    with open(dc_audit_path, "w", encoding="utf-8") as fh:
        json.dump(dc_real_audit, fh, indent=2,
                  ensure_ascii=False)
    print("deadcode audit:", dc_audit_path)
    dc_sheet_img = _draw_deadcode_sheet(dc_real_source)
    dc_sheet_path = os.path.join(
        OUT_DIR, "film_deadcode_sheet.png")
    dc_sheet_img.save(dc_sheet_path)
    print("deadcode sheet:", dc_sheet_path)
    # Section 103: the tiny-voca MSA TTS backend gate --
    # vocalised dua SHIPS; bare text + GPL + replace-
    # reference BLOCK; numbers expanded warns.
    tv_good = good_tinyvoca()
    tv_bad = bad_tinyvoca()
    tv_warn = warn_tinyvoca()
    print(tinyvoca_text(tv_good["plan"]))
    print()
    print(tinyvoca_text(tv_bad["plan"]))
    print()
    print(tinyvoca_text(tv_warn["plan"]))
    print()
    tv_good_result = tinyvoca_check(tv_good["plan"])
    assert tv_good_result["ok"] is True
    assert tv_good_result["warnings"] == 0, tv_good_result
    assert tv_good_result["tinyvoca_ready"] is True
    assert tv_good_result["complete"] is True
    assert tv_good_result["tinyvoca_verified"] is True
    assert (tv_good_result["coverage"]["total"],
            tv_good_result["coverage"]["enforced"]) \
        == (6, 6)
    tv_bad_result = tinyvoca_check(tv_bad["plan"])
    assert tv_bad_result["errors"] == 3, tv_bad_result
    assert tv_bad_result["tinyvoca_ready"] is False
    tv_warn_result = tinyvoca_check(tv_warn["plan"])
    assert tv_warn_result["ok"] is True
    assert {f["code"] for f in tv_warn_result["findings"]} \
        == {"tinyvoca-numbers-expanded",
            "tinyvoca-wer-undeclared"}, tv_warn_result
    tv_wired = check_report(board, layers, tinyvoca=tv_good)
    assert tv_wired["passed"] and tv_wired["errors"] == 0
    tv_wired_bad = check_report(board, layers,
                                tinyvoca=tv_bad)
    assert not tv_wired_bad["passed"] \
        and tv_wired_bad["errors"] == 3
    assert all(f["rule"] == "tinyvoca"
               for f in tv_wired_bad["findings"])
    tv_rendered = tv_good["plan"]["rendered"]
    print("tinyvoca dua: %d phonemes, %.2fs, %d samples, "
          "vocal %.2f" % (tv_rendered["phoneme_count"],
                          tv_rendered["duration_s"],
                          tv_rendered["samples"],
                          tv_rendered["vocal_ratio"]))
    tv_reports = {
        "good": tinyvoca_report(tv_good["plan"]),
        "bad": tinyvoca_report(tv_bad["plan"]),
        "warn": tinyvoca_report(tv_warn["plan"]),
    }
    tv_report_path = os.path.join(
        OUT_DIR, "film_tinyvoca_report.json")
    with open(tv_report_path, "w", encoding="utf-8") as fh:
        json.dump(tv_reports, fh, indent=2,
                  ensure_ascii=False)
    print("tinyvoca report:", tv_report_path)
    tv_request_path = os.path.join(
        OUT_DIR, "film_tinyvoca_request.json")
    with open(tv_request_path, "w", encoding="utf-8") as fh:
        json.dump(tv_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("tinyvoca request:", tv_request_path)
    tv_sheet_img = _draw_tinyvoca_sheet(tv_good)
    tv_sheet_path = os.path.join(
        OUT_DIR, "film_tinyvoca_sheet.png")
    tv_sheet_img.save(tv_sheet_path)
    print("tinyvoca sheet:", tv_sheet_path)
    # Section 104: the Metro-ASR Egyptian CTC gate --
    # clean dua frames SHIP; beam without a head + GPL +
    # WER 40 BLOCK; head fixing greedy warns.
    mt_good = good_metro()
    mt_bad = bad_metro()
    mt_warn = warn_metro()
    print(metro_text(mt_good["plan"]))
    print()
    print(metro_text(mt_bad["plan"]))
    print()
    print(metro_text(mt_warn["plan"]))
    print()
    mt_good_result = metro_check(mt_good["plan"])
    assert mt_good_result["ok"] is True
    assert mt_good_result["warnings"] == 0, mt_good_result
    assert mt_good_result["metro_ready"] is True
    assert mt_good_result["complete"] is True
    assert mt_good_result["metro_verified"] is True
    assert (mt_good_result["coverage"]["total"],
            mt_good_result["coverage"]["enforced"]) \
        == (6, 6)
    mt_bad_result = metro_check(mt_bad["plan"])
    assert mt_bad_result["errors"] == 3, mt_bad_result
    assert mt_bad_result["metro_ready"] is False
    mt_warn_result = metro_check(mt_warn["plan"])
    assert mt_warn_result["ok"] is True
    assert {f["code"] for f in mt_warn_result["findings"]} \
        == {"metro-lm-changed", "metro-wer-undeclared"}, \
        mt_warn_result
    mt_wired = check_report(board, layers, metro=mt_good)
    assert mt_wired["passed"] and mt_wired["errors"] == 0
    mt_wired_bad = check_report(board, layers, metro=mt_bad)
    assert not mt_wired_bad["passed"] \
        and mt_wired_bad["errors"] == 3
    assert all(f["rule"] == "metro"
               for f in mt_wired_bad["findings"])
    mt_rendered = mt_good["plan"]["rendered"]
    print("metro dua: %s (%d tokens, %.2fs, switches %d)"
          % (mt_rendered["text"], mt_rendered["token_count"],
             mt_rendered["duration_s"],
             mt_rendered["code_switches"]))
    mt_reports = {
        "good": metro_report(mt_good["plan"]),
        "bad": metro_report(mt_bad["plan"]),
        "warn": metro_report(mt_warn["plan"]),
    }
    mt_report_path = os.path.join(
        OUT_DIR, "film_metro_report.json")
    with open(mt_report_path, "w", encoding="utf-8") as fh:
        json.dump(mt_reports, fh, indent=2,
                  ensure_ascii=False)
    print("metro report:", mt_report_path)
    mt_decode_path = os.path.join(
        OUT_DIR, "film_metro_decode.json")
    with open(mt_decode_path, "w", encoding="utf-8") as fh:
        json.dump(mt_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("metro decode:", mt_decode_path)
    mt_sheet_img = _draw_metro_sheet(mt_good)
    mt_sheet_path = os.path.join(
        OUT_DIR, "film_metro_sheet.png")
    mt_sheet_img.save(mt_sheet_path)
    print("metro sheet:", mt_sheet_path)
    # Section 105: the Egyptian Whisper word-timestamp
    # gate -- clean dua with one dropped word SHIPS;
    # routing flag off + GPL + WER 40 BLOCK; tashkeel +
    # digit token + missing WER warn.
    ew_good = good_egwhisper()
    ew_bad = bad_egwhisper()
    ew_warn = warn_egwhisper()
    print(egwhisper_text(ew_good["plan"]))
    print()
    print(egwhisper_text(ew_bad["plan"]))
    print()
    print(egwhisper_text(ew_warn["plan"]))
    print()
    ew_good_result = egwhisper_check(ew_good["plan"])
    assert ew_good_result["ok"] is True
    assert ew_good_result["warnings"] == 0, ew_good_result
    assert ew_good_result["egwhisper_ready"] is True
    assert ew_good_result["complete"] is True
    assert ew_good_result["egwhisper_verified"] is True
    assert (ew_good_result["coverage"]["total"],
            ew_good_result["coverage"]["enforced"]) \
        == (6, 6)
    ew_bad_result = egwhisper_check(ew_bad["plan"])
    assert ew_bad_result["errors"] == 3, ew_bad_result
    assert ew_bad_result["egwhisper_ready"] is False
    ew_warn_result = egwhisper_check(ew_warn["plan"])
    assert ew_warn_result["ok"] is True
    assert {f["code"] for f in ew_warn_result["findings"]} \
        == {"egwhisper-wer-undeclared",
            "egwhisper-tashkeel",
            "egwhisper-digits"}, ew_warn_result
    ew_wired = check_report(board, layers,
                            egwhisper=ew_good)
    assert ew_wired["passed"] and ew_wired["errors"] == 0
    ew_wired_bad = check_report(board, layers,
                                egwhisper=ew_bad)
    assert not ew_wired_bad["passed"] \
        and ew_wired_bad["errors"] == 3
    assert all(f["rule"] == "egwhisper"
               for f in ew_wired_bad["findings"])
    ew_rendered = ew_good["plan"]["rendered"]
    assert ew_rendered["dropped_count"] == 1
    assert ew_rendered["cue_count"] == 2
    assert "واحلل" in ew_rendered["text"]
    assert "واحلل" in ew_rendered["cues"][0]["text"]
    print("egwhisper dua: %s (%d words, %d dropped, "
          "%d cues)" % (ew_rendered["text"],
                        ew_rendered["word_count"],
                        ew_rendered["dropped_count"],
                        ew_rendered["cue_count"]))
    ew_reports = {
        "good": egwhisper_report(ew_good["plan"]),
        "bad": egwhisper_report(ew_bad["plan"]),
        "warn": egwhisper_report(ew_warn["plan"]),
    }
    ew_report_path = os.path.join(
        OUT_DIR, "film_egwhisper_report.json")
    with open(ew_report_path, "w", encoding="utf-8") as fh:
        json.dump(ew_reports, fh, indent=2,
                  ensure_ascii=False)
    print("egwhisper report:", ew_report_path)
    ew_transcript_path = os.path.join(
        OUT_DIR, "film_egwhisper_transcript.json")
    with open(ew_transcript_path, "w",
              encoding="utf-8") as fh:
        json.dump(ew_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("egwhisper transcript:", ew_transcript_path)
    ew_vtt_path = os.path.join(
        OUT_DIR, "film_egwhisper_dua.vtt")
    with open(ew_vtt_path, "w", encoding="utf-8") as fh:
        fh.write(ew_rendered["vtt"])
    print("egwhisper vtt:", ew_vtt_path)
    ew_sheet_img = _draw_egwhisper_sheet(ew_good)
    ew_sheet_path = os.path.join(
        OUT_DIR, "film_egwhisper_sheet.png")
    ew_sheet_img.save(ew_sheet_path)
    print("egwhisper sheet:", ew_sheet_path)
    # Section 106: the shared ink-layer co-drawing gate
    # -- agent flame/rays append over the human lantern
    # SHIPS; reusing a human id + GPL + no snapshot BLOCK;
    # no live bridge + pressureless points warn. Rollback
    # restores the snapshot; undo removes agent strokes.
    il_good = good_inklayer()
    il_bad = bad_inklayer()
    il_warn = warn_inklayer()
    print(inklayer_text(il_good["plan"]))
    print()
    print(inklayer_text(il_bad["plan"]))
    print()
    print(inklayer_text(il_warn["plan"]))
    print()
    il_good_result = inklayer_check(il_good["plan"])
    assert il_good_result["ok"] is True
    assert il_good_result["warnings"] == 0, il_good_result
    assert il_good_result["inklayer_ready"] is True
    assert il_good_result["complete"] is True
    assert il_good_result["inklayer_verified"] is True
    assert (il_good_result["coverage"]["total"],
            il_good_result["coverage"]["enforced"]) \
        == (6, 6)
    il_bad_result = inklayer_check(il_bad["plan"])
    assert il_bad_result["errors"] == 2, il_bad_result
    assert il_bad_result["inklayer_ready"] is False
    il_warn_result = inklayer_check(il_warn["plan"])
    assert il_warn_result["ok"] is True
    assert {f["code"] for f in il_warn_result["findings"]} \
        == {"inklayer-no-live-bridge",
            "inklayer-pressure-missing"}, il_warn_result
    il_wired = check_report(board, layers,
                            inklayer=il_good)
    assert il_wired["passed"] and il_wired["errors"] == 0
    il_wired_bad = check_report(board, layers,
                                inklayer=il_bad)
    assert not il_wired_bad["passed"] \
        and il_wired_bad["errors"] == 2
    assert all(f["rule"] == "inklayer"
               for f in il_wired_bad["findings"])
    il_rendered = il_good["plan"]["rendered"]
    assert il_rendered["human_count"] == 3
    assert il_rendered["agent_count"] == 3
    assert il_rendered["human_preserved"] is True
    assert il_rendered["ctrl_z_steps"] == 3
    assert inklayer_rollback(il_rendered) == \
        il_rendered["strokes"][:3]
    il_undone = inklayer_undo(il_rendered, 2)
    assert il_undone["removed_ids"] == ["agent-ray-l",
                                        "agent-ray-r"]
    assert il_undone["human_preserved"] is True
    print("inklayer lantern: %d human + %d agent, "
          "preserved=%s, undo=%d"
          % (il_rendered["human_count"],
             il_rendered["agent_count"],
             il_rendered["human_preserved"],
             il_rendered["ctrl_z_steps"]))
    il_reports = {
        "good": inklayer_report(il_good["plan"]),
        "bad": inklayer_report(il_bad["plan"]),
        "warn": inklayer_report(il_warn["plan"]),
    }
    il_report_path = os.path.join(
        OUT_DIR, "film_inklayer_report.json")
    with open(il_report_path, "w", encoding="utf-8") as fh:
        json.dump(il_reports, fh, indent=2,
                  ensure_ascii=False)
    print("inklayer report:", il_report_path)
    il_layer_path = os.path.join(
        OUT_DIR, "film_inklayer_layer.json")
    with open(il_layer_path, "w", encoding="utf-8") as fh:
        json.dump(il_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("inklayer layer:", il_layer_path)
    il_sheet_img = _draw_inklayer_sheet(il_good)
    il_sheet_path = os.path.join(
        OUT_DIR, "film_inklayer_sheet.png")
    il_sheet_img.save(il_sheet_path)
    print("inklayer sheet:", il_sheet_path)
    # Section 107: cooperative sprite live-write journal
    # -- agent flame + flicker frame over the human lantern
    # outline SHIPS; writing the human layer + GPL BLOCK;
    # no live review warns. Undo/rollback restore snapshot.
    cs_good = good_cosprite()
    cs_bad = bad_cosprite()
    cs_warn = warn_cosprite()
    print(cosprite_text(cs_good["plan"]))
    print()
    print(cosprite_text(cs_bad["plan"]))
    print()
    print(cosprite_text(cs_warn["plan"]))
    print()
    cs_good_result = cosprite_check(cs_good["plan"])
    assert cs_good_result["ok"] is True
    assert cs_good_result["warnings"] == 0, cs_good_result
    assert cs_good_result["cosprite_ready"] is True
    assert (cs_good_result["coverage"]["total"],
            cs_good_result["coverage"]["enforced"]) == (6, 6)
    cs_bad_result = cosprite_check(cs_bad["plan"])
    assert cs_bad_result["errors"] == 2, cs_bad_result
    assert cs_bad_result["cosprite_ready"] is False
    cs_warn_result = cosprite_check(cs_warn["plan"])
    assert cs_warn_result["ok"] is True
    assert {f["code"] for f in cs_warn_result["findings"]} \
        == {"cosprite-no-live-review"}, cs_warn_result
    cs_wired = check_report(board, layers, cosprite=cs_good)
    assert cs_wired["passed"] and cs_wired["errors"] == 0
    cs_wired_bad = check_report(board, layers,
                                cosprite=cs_bad)
    assert not cs_wired_bad["passed"] \
        and cs_wired_bad["errors"] == 2
    assert all(f["rule"] == "cosprite"
               for f in cs_wired_bad["findings"])
    cs_rendered = cs_good["plan"]["rendered"]
    assert cs_rendered["frame_count"] == 2
    assert cs_rendered["op_count"] == 5
    assert cs_rendered["human_preserved"] is True
    assert cosprite_rollback(cs_rendered)[
        "snapshot_restored"] is True
    cs_undone = cosprite_undo(cs_rendered, 2)
    assert cs_undone["human_preserved"] is True
    print("cosprite lantern: %d ops, %d frames, "
          "preserved=%s, undo=%d"
          % (cs_rendered["op_count"],
             cs_rendered["frame_count"],
             cs_rendered["human_preserved"],
             cs_rendered["ctrl_z_steps"]))
    cs_reports = {
        "good": cosprite_report(cs_good["plan"]),
        "bad": cosprite_report(cs_bad["plan"]),
        "warn": cosprite_report(cs_warn["plan"]),
    }
    cs_report_path = os.path.join(
        OUT_DIR, "film_cosprite_report.json")
    with open(cs_report_path, "w", encoding="utf-8") as fh:
        json.dump(cs_reports, fh, indent=2,
                  ensure_ascii=False)
    print("cosprite report:", cs_report_path)
    cs_journal_path = os.path.join(
        OUT_DIR, "film_cosprite_journal.json")
    with open(cs_journal_path, "w", encoding="utf-8") as fh:
        json.dump(cs_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("cosprite journal:", cs_journal_path)
    cs_sheet_img = _draw_cosprite_sheet(cs_good)
    cs_sheet_path = os.path.join(
        OUT_DIR, "film_cosprite_sheet.png")
    cs_sheet_img.save(cs_sheet_path)
    print("cosprite sheet:", cs_sheet_path)
    # Section 108: picture-back paint canvas -- dawn
    # painting, every returned picture acknowledged,
    # bad stroke undone SHIPS; blind batch + GPL BLOCK;
    # no live view warns.
    pb_good = good_paintback()
    pb_bad = bad_paintback()
    pb_warn = warn_paintback()
    print(paintback_text(pb_good["plan"]))
    print()
    print(paintback_text(pb_bad["plan"]))
    print()
    print(paintback_text(pb_warn["plan"]))
    print()
    pb_good_result = paintback_check(pb_good["plan"])
    assert pb_good_result["ok"] is True
    assert pb_good_result["warnings"] == 0, pb_good_result
    assert pb_good_result["paintback_ready"] is True
    assert (pb_good_result["coverage"]["total"],
            pb_good_result["coverage"]["enforced"]) == (6, 6)
    pb_bad_result = paintback_check(pb_bad["plan"])
    assert pb_bad_result["errors"] == 2, pb_bad_result
    assert pb_bad_result["paintback_ready"] is False
    pb_warn_result = paintback_check(pb_warn["plan"])
    assert pb_warn_result["ok"] is True
    assert {f["code"] for f in pb_warn_result["findings"]} \
        == {"paintback-no-live-view"}, pb_warn_result
    pb_wired = check_report(board, layers,
                            paintback=pb_good)
    assert pb_wired["passed"] and pb_wired["errors"] == 0
    pb_wired_bad = check_report(board, layers,
                                paintback=pb_bad)
    assert not pb_wired_bad["passed"] \
        and pb_wired_bad["errors"] == 2
    assert all(f["rule"] == "paintback"
               for f in pb_wired_bad["findings"])
    pb_rendered = pb_good["plan"]["rendered"]
    assert pb_rendered["step_count"] == 7
    assert pb_rendered["blind_steps"] == 0
    assert pb_rendered["seen_steps"] == 7
    assert pb_rendered["undo_count"] == 1
    assert pb_rendered["journal"][-1]["picture_sha256"] \
        == pb_rendered["journal"][-3]["picture_sha256"]
    print("paintback dawn: %d steps, blind=%d, undo=%d, "
          "ink=%.2f"
          % (pb_rendered["step_count"],
             pb_rendered["blind_steps"],
             pb_rendered["undo_count"],
             pb_rendered["final_ink_coverage"]))
    pb_reports = {
        "good": paintback_report(pb_good["plan"]),
        "bad": paintback_report(pb_bad["plan"]),
        "warn": paintback_report(pb_warn["plan"]),
    }
    pb_report_path = os.path.join(
        OUT_DIR, "film_paintback_report.json")
    with open(pb_report_path, "w", encoding="utf-8") as fh:
        json.dump(pb_reports, fh, indent=2,
                  ensure_ascii=False)
    print("paintback report:", pb_report_path)
    pb_journal_path = os.path.join(
        OUT_DIR, "film_paintback_journal.json")
    with open(pb_journal_path, "w", encoding="utf-8") as fh:
        json.dump(pb_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("paintback journal:", pb_journal_path)
    pb_sheet_img = _draw_paintback_sheet(pb_good)
    pb_sheet_path = os.path.join(
        OUT_DIR, "film_paintback_sheet.png")
    pb_sheet_img.save(pb_sheet_path)
    print("paintback sheet:", pb_sheet_path)
    # Section 109: brush studio -- brush library with
    # symmetry, live-preview click/box feedback and an
    # 8-frame tween SHIPS; feedback outside the preview
    # + GPL BLOCK; no preview warns.
    bs_good = good_brushstudio()
    bs_bad = bad_brushstudio()
    bs_warn = warn_brushstudio()
    print(brushstudio_text(bs_good["plan"]))
    print()
    print(brushstudio_text(bs_bad["plan"]))
    print()
    print(brushstudio_text(bs_warn["plan"]))
    print()
    bs_good_result = brushstudio_check(bs_good["plan"])
    assert bs_good_result["ok"] is True
    assert bs_good_result["warnings"] == 0, bs_good_result
    assert bs_good_result["brushstudio_ready"] is True
    assert (bs_good_result["coverage"]["total"],
            bs_good_result["coverage"]["enforced"]) == (6, 6)
    bs_bad_result = brushstudio_check(bs_bad["plan"])
    assert bs_bad_result["errors"] == 2, bs_bad_result
    assert bs_bad_result["brushstudio_ready"] is False
    bs_warn_result = brushstudio_check(bs_warn["plan"])
    assert bs_warn_result["ok"] is True
    assert {f["code"] for f in bs_warn_result["findings"]} \
        == {"brushstudio-no-preview"}, bs_warn_result
    bs_wired = check_report(board, layers,
                            brushstudio=bs_good)
    assert bs_wired["passed"] and bs_wired["errors"] == 0
    bs_wired_bad = check_report(board, layers,
                                brushstudio=bs_bad)
    assert not bs_wired_bad["passed"] \
        and bs_wired_bad["errors"] == 2
    assert all(f["rule"] == "brushstudio"
               for f in bs_wired_bad["findings"])
    bs_rendered = bs_good["plan"]["rendered"]
    assert bs_rendered["stroke_count"] == 3
    assert bs_rendered["brush_count"] == 3
    assert bs_rendered["unused_brushes"] == []
    assert bs_rendered["symmetry_strokes"] == 2
    assert bs_rendered["preview"]["clicks_on_ink"] == 1
    assert bs_rendered["preview"]["blank_feedback"] == 0
    assert bs_rendered["tween"]["frames"] == 8
    assert bs_rendered["tween"]["distinct_frames"] == 8
    print("brushstudio dawn: %d strokes, %d brushes, "
          "symmetry=%d, feedback=%d, tween=%d frames, "
          "ink=%.2f"
          % (bs_rendered["stroke_count"],
             bs_rendered["brush_count"],
             bs_rendered["symmetry_strokes"],
             bs_rendered["preview"]["feedback_count"],
             bs_rendered["tween"]["frames"],
             bs_rendered["final_ink_coverage"]))
    bs_reports = {
        "good": brushstudio_report(bs_good["plan"]),
        "bad": brushstudio_report(bs_bad["plan"]),
        "warn": brushstudio_report(bs_warn["plan"]),
    }
    bs_report_path = os.path.join(
        OUT_DIR, "film_brushstudio_report.json")
    with open(bs_report_path, "w", encoding="utf-8") as fh:
        json.dump(bs_reports, fh, indent=2,
                  ensure_ascii=False)
    print("brushstudio report:", bs_report_path)
    bs_journal_path = os.path.join(
        OUT_DIR, "film_brushstudio_journal.json")
    with open(bs_journal_path, "w", encoding="utf-8") as fh:
        json.dump(bs_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("brushstudio journal:", bs_journal_path)
    bs_svg_path = os.path.join(
        OUT_DIR, "film_brushstudio_dawn.svg")
    with open(bs_svg_path, "w", encoding="utf-8") as fh:
        fh.write(brushstudio_svg_text(
            _brushstudio_canvas(), _brushstudio_brushes(),
            _brushstudio_strokes()))
    print("brushstudio svg:", bs_svg_path)
    bs_sheet_img = _draw_brushstudio_sheet(bs_good)
    bs_sheet_path = os.path.join(
        OUT_DIR, "film_brushstudio_sheet.png")
    bs_sheet_img.save(bs_sheet_path)
    print("brushstudio sheet:", bs_sheet_path)
    # Section 110: pose guide -- 7.2-head realistic
    # skeleton, symmetric and balanced, SHIPS; chibi
    # claim + GPL BLOCK; no ground line warns.
    pg_good = good_poseguide()
    pg_bad = bad_poseguide()
    pg_warn = warn_poseguide()
    print(poseguide_text(pg_good["plan"]))
    print()
    print(poseguide_text(pg_bad["plan"]))
    print()
    print(poseguide_text(pg_warn["plan"]))
    print()
    pg_good_result = poseguide_check(pg_good["plan"])
    assert pg_good_result["ok"] is True
    assert pg_good_result["warnings"] == 0, pg_good_result
    assert pg_good_result["poseguide_ready"] is True
    assert (pg_good_result["coverage"]["total"],
            pg_good_result["coverage"]["enforced"]) == (6, 6)
    pg_bad_result = poseguide_check(pg_bad["plan"])
    assert pg_bad_result["errors"] == 2, pg_bad_result
    assert pg_bad_result["poseguide_ready"] is False
    pg_warn_result = poseguide_check(pg_warn["plan"])
    assert pg_warn_result["ok"] is True
    assert {f["code"] for f in pg_warn_result["findings"]} \
        == {"poseguide-no-ground"}, pg_warn_result
    pg_wired = check_report(board, layers,
                            poseguide=pg_good)
    assert pg_wired["passed"] and pg_wired["errors"] == 0
    pg_wired_bad = check_report(board, layers,
                                poseguide=pg_bad)
    assert not pg_wired_bad["passed"] \
        and pg_wired_bad["errors"] == 2
    assert all(f["rule"] == "poseguide"
               for f in pg_wired_bad["findings"])
    pg_rendered = pg_good["plan"]["rendered"]
    assert pg_rendered["joint_count"] == 17
    assert pg_rendered["bone_count"] == 16
    assert pg_rendered["height_head_units"] == 7.2
    assert pg_rendered["max_asymmetry"] == 0.0
    assert pg_rendered["balance_offset_head_units"] == 0.0
    assert pg_rendered["foreshortened"] == []
    print("poseguide dawn: %d joints, %d bones, "
          "%.2f heads, asymmetry=%.3f, balance=%.3f"
          % (pg_rendered["joint_count"],
             pg_rendered["bone_count"],
             pg_rendered["height_head_units"],
             pg_rendered["max_asymmetry"],
             pg_rendered["balance_offset_head_units"]))
    pg_reports = {
        "good": poseguide_report(pg_good["plan"]),
        "bad": poseguide_report(pg_bad["plan"]),
        "warn": poseguide_report(pg_warn["plan"]),
    }
    pg_report_path = os.path.join(
        OUT_DIR, "film_poseguide_report.json")
    with open(pg_report_path, "w", encoding="utf-8") as fh:
        json.dump(pg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("poseguide report:", pg_report_path)
    pg_guide_path = os.path.join(
        OUT_DIR, "film_poseguide_guide.json")
    with open(pg_guide_path, "w", encoding="utf-8") as fh:
        json.dump(pg_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("poseguide guide:", pg_guide_path)
    pg_svg_path = os.path.join(
        OUT_DIR, "film_poseguide_dawn.svg")
    with open(pg_svg_path, "w", encoding="utf-8") as fh:
        fh.write(poseguide_svg_text(
            _poseguide_canvas(), _poseguide_joints(),
            ground_y=0.95, horizon_y=0.45))
    print("poseguide svg:", pg_svg_path)
    pg_sheet_img = _draw_poseguide_sheet(pg_good)
    pg_sheet_path = os.path.join(
        OUT_DIR, "film_poseguide_sheet.png")
    pg_sheet_img.save(pg_sheet_path)
    print("poseguide sheet:", pg_sheet_path)
    # Section 111: deterministic scatter -- 220 dawn
    # leaves, seeded, exclusion over the characters,
    # linear-y falloff + perspective, SHIPS; impossible
    # density + GPL BLOCK; no exclusions warns.
    sc_good = good_scatter()
    sc_bad = bad_scatter()
    sc_warn = warn_scatter()
    print(scatter_text(sc_good["plan"]))
    print()
    print(scatter_text(sc_bad["plan"]))
    print()
    print(scatter_text(sc_warn["plan"]))
    print()
    sc_good_result = scatter_check(sc_good["plan"])
    assert sc_good_result["ok"] is True
    assert sc_good_result["warnings"] == 0, sc_good_result
    assert sc_good_result["scatter_ready"] is True
    assert (sc_good_result["coverage"]["total"],
            sc_good_result["coverage"]["enforced"]) == (6, 6)
    sc_bad_result = scatter_check(sc_bad["plan"])
    assert sc_bad_result["errors"] == 2, sc_bad_result
    assert sc_bad_result["scatter_ready"] is False
    sc_warn_result = scatter_check(sc_warn["plan"])
    assert sc_warn_result["ok"] is True
    assert {f["code"] for f in sc_warn_result["findings"]} \
        == {"scatter-no-exclusions"}, sc_warn_result
    sc_wired = check_report(board, layers,
                            scatter=sc_good)
    assert sc_wired["passed"] and sc_wired["errors"] == 0
    sc_wired_bad = check_report(board, layers,
                                scatter=sc_bad)
    assert not sc_wired_bad["passed"] \
        and sc_wired_bad["errors"] == 2
    assert all(f["rule"] == "scatter"
               for f in sc_wired_bad["findings"])
    sc_rendered = sc_good["plan"]["rendered"]
    sc_stats = sc_rendered["stats"]
    assert sc_stats["placed"] == 220
    assert sc_stats["shortfall"] == 0
    assert sc_stats["min_pair_distance"] >= 28.0
    assert sc_stats["exclusion_violations"] == 0
    assert sc_stats["band_counts"][2] \
        > sc_stats["band_counts"][0]
    assert sc_stats["size_y_correlation"] > 0.3
    print("scatter dawn: %d/%d placed, min pair %.2f, "
          "bands %s, size-y corr %.3f"
          % (sc_stats["placed"], sc_stats["requested"],
             sc_stats["min_pair_distance"],
             sc_stats["band_counts"],
             sc_stats["size_y_correlation"]))
    sc_reports = {
        "good": scatter_report(sc_good["plan"]),
        "bad": scatter_report(sc_bad["plan"]),
        "warn": scatter_report(sc_warn["plan"]),
    }
    sc_report_path = os.path.join(
        OUT_DIR, "film_scatter_report.json")
    with open(sc_report_path, "w", encoding="utf-8") as fh:
        json.dump(sc_reports, fh, indent=2,
                  ensure_ascii=False)
    print("scatter report:", sc_report_path)
    sc_placements_path = os.path.join(
        OUT_DIR, "film_scatter_placements.json")
    with open(sc_placements_path, "w",
              encoding="utf-8") as fh:
        json.dump(sc_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("scatter placements:", sc_placements_path)
    sc_svg_path = os.path.join(
        OUT_DIR, "film_scatter_dawn.svg")
    with open(sc_svg_path, "w", encoding="utf-8") as fh:
        fh.write(scatter_svg_text(
            _scatter_canvas(), **_scatter_kwargs_demo()))
    print("scatter svg:", sc_svg_path)
    sc_sheet_img = _draw_scatter_sheet(sc_good)
    sc_sheet_path = os.path.join(
        OUT_DIR, "film_scatter_sheet.png")
    sc_sheet_img.save(sc_sheet_path)
    print("scatter sheet:", sc_sheet_path)
    # Section 112: feedback-resolve lifecycle -- 4 human
    # preview notes all resolved with evidence SHIPS;
    # open must + evidence-free fix + GPL BLOCK; one open
    # nice note warns.
    fb_good = good_feedback()
    fb_bad = bad_feedback()
    fb_warn = warn_feedback()
    print(feedback_text(fb_good["plan"]))
    print()
    print(feedback_text(fb_bad["plan"]))
    print()
    print(feedback_text(fb_warn["plan"]))
    print()
    fb_good_result = feedback_check(fb_good["plan"])
    assert fb_good_result["ok"] is True
    assert fb_good_result["warnings"] == 0, fb_good_result
    assert fb_good_result["feedback_ready"] is True
    assert (fb_good_result["coverage"]["total"],
            fb_good_result["coverage"]["enforced"]) == (6, 6)
    fb_bad_result = feedback_check(fb_bad["plan"])
    assert fb_bad_result["errors"] == 3, fb_bad_result
    assert fb_bad_result["feedback_ready"] is False
    fb_warn_result = feedback_check(fb_warn["plan"])
    assert fb_warn_result["ok"] is True
    assert {f["code"] for f in fb_warn_result["findings"]} \
        == {"feedback-open-items"}, fb_warn_result
    fb_wired = check_report(board, layers,
                            feedback=fb_good)
    assert fb_wired["passed"] and fb_wired["errors"] == 0
    fb_wired_bad = check_report(board, layers,
                                feedback=fb_bad)
    assert not fb_wired_bad["passed"] \
        and fb_wired_bad["errors"] == 3
    assert all(f["rule"] == "feedback"
               for f in fb_wired_bad["findings"])
    fb_rendered = fb_good["plan"]["rendered"]
    fb_stats = fb_rendered["stats"]
    assert fb_stats["total"] == 4
    assert fb_stats["resolved"] == 4
    assert fb_stats["open"] == 0
    assert fb_stats["evidence_missing"] == 0
    assert fb_stats["resolution_rate"] == 1.0
    print("feedback dawn: %d/%d resolved, rate %.2f, "
          "stale open %d"
          % (fb_stats["resolved"], fb_stats["total"],
             fb_stats["resolution_rate"],
             fb_stats["stale_open"]))
    fb_reports = {
        "good": feedback_report(fb_good["plan"]),
        "bad": feedback_report(fb_bad["plan"]),
        "warn": feedback_report(fb_warn["plan"]),
    }
    fb_report_path = os.path.join(
        OUT_DIR, "film_feedback_report.json")
    with open(fb_report_path, "w", encoding="utf-8") as fh:
        json.dump(fb_reports, fh, indent=2,
                  ensure_ascii=False)
    print("feedback report:", fb_report_path)
    fb_lifecycle_path = os.path.join(
        OUT_DIR, "film_feedback_lifecycle.json")
    with open(fb_lifecycle_path, "w",
              encoding="utf-8") as fh:
        json.dump(fb_rendered, fh, indent=2,
                  ensure_ascii=False)
    print("feedback lifecycle:", fb_lifecycle_path)
    fb_svg_path = os.path.join(
        OUT_DIR, "film_feedback_dawn.svg")
    with open(fb_svg_path, "w", encoding="utf-8") as fh:
        fh.write(feedback_svg_text(
            _feedback_canvas(), _feedback_items_demo(),
            _feedback_resolutions_demo(), "pic-v3"))
    print("feedback svg:", fb_svg_path)
    fb_sheet_img = _draw_feedback_sheet(fb_good)
    fb_sheet_path = os.path.join(
        OUT_DIR, "film_feedback_sheet.png")
    fb_sheet_img.save(fb_sheet_path)
    print("feedback sheet:", fb_sheet_path)
    # 113. Audit run 72: 79 duplicated gate *_report bodies
    # collapsed into _gate_report; prove one implementation,
    # zero dead/duplicates, and a real report still exact.
    _fc_src = open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "film_check.py"), encoding="utf-8").read()
    _fc_audit = dead_code_audit(_fc_src, module="film_check")
    _gr_plan = checkin_plan(
        [{"beat": 1, "title": "dawn", "facts": ["sun"]}],
        approved_facts=["sun"],
        look_frames=[{"frame": "f1", "approved": True}],
        keyframes=[{"beat": 1, "sound": "birds",
                    "transition": "cut"}],
        decisions={"story": "approved", "look": "approved",
                   "storyboard": "approved"})
    _gr_rep = checkin_report(_gr_plan)
    assert _fc_src.count("return _gate_report(") == 85
    assert _fc_src.count('by_code[f["code"]]') == 1
    assert _fc_audit["dead_count"] == 0
    assert _fc_audit["duplicate_count"] == 0
    assert _gr_rep["by_code"] == {"checkin-too-few-frames": 1}
    gr_audit_path = os.path.join(
        OUT_DIR, "film_gate_report_audit_report.json")
    with open(gr_audit_path, "w", encoding="utf-8") as fh:
        json.dump({
            "delegates": 80,
            "by_code_implementations": 1,
            "lines_before": 50724,
            "lines_after": _fc_src.count("\n"),
            "dead_count": _fc_audit["dead_count"],
            "duplicate_count": _fc_audit["duplicate_count"],
            "top_level_defs": _fc_audit["top_level_defs"],
            "checkin_by_code": _gr_rep["by_code"],
            "checkin_text": _gr_rep["text"],
        }, fh, indent=2, ensure_ascii=False)
    print("gate report audit:", gr_audit_path)
    # 114. Particle-sim gate: deterministic dawn sparks.
    pt_good = good_particles()
    pt_bad = bad_particles()
    pt_warn = warn_particles()
    for label, bundle in (("good", pt_good),
                          ("bad", pt_bad),
                          ("warn", pt_warn)):
        print("particles", label,
              particles_text(bundle["plan"]).splitlines()[0])
    assert particles_check(pt_good["plan"])["ok"]
    assert particles_check(pt_good["plan"])["warnings"] == 0
    assert particles_check(pt_bad["plan"])["errors"] == 2
    assert particles_check(pt_warn["plan"])["ok"]
    pt_rendered = pt_good["plan"]["rendered"]
    assert pt_rendered["stats"]["spawned"] == 200
    assert pt_rendered["stats"]["peak_alive"] == 150
    assert pt_rendered["stats"]["bounced"] == 14
    assert pt_rendered["stats"]["distinct_frames"] == 49
    pt_reports = {
        "good": particles_report(pt_good["plan"]),
        "bad": particles_report(pt_bad["plan"]),
        "warn": particles_report(pt_warn["plan"]),
    }
    pt_report_path = os.path.join(
        OUT_DIR, "film_particles_report.json")
    with open(pt_report_path, "w", encoding="utf-8") as fh:
        json.dump(pt_reports, fh, indent=2,
                  ensure_ascii=False)
    print("particles report:", pt_report_path)
    pt_frames_path = os.path.join(
        OUT_DIR, "film_particles_frames.json")
    with open(pt_frames_path, "w", encoding="utf-8") as fh:
        json.dump(pt_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("particles frames:", pt_frames_path)
    pt_svg_path = os.path.join(
        OUT_DIR, "film_particles_dawn.svg")
    with open(pt_svg_path, "w", encoding="utf-8") as fh:
        fh.write(particles_svg_text(
            {"width": 720, "height": 1280},
            _particles_emitter_demo(), 2.0, 24, 7, 500))
    print("particles svg:", pt_svg_path)
    pt_sheet_img = _draw_particles_sheet(pt_good)
    pt_sheet_path = os.path.join(
        OUT_DIR, "film_particles_sheet.png")
    pt_sheet_img.save(pt_sheet_path)
    print("particles sheet:", pt_sheet_path)
    # 115. Snapshot-look gate: looked at actual pixels.
    sl_good = good_snaplook()
    sl_bad = bad_snaplook()
    sl_warn = warn_snaplook()
    for label, bundle in (("good", sl_good),
                          ("bad", sl_bad),
                          ("warn", sl_warn)):
        print("snaplook", label,
              snaplook_text(bundle["plan"]).splitlines()[0])
    assert snaplook_check(sl_good["plan"])["ok"]
    assert snaplook_check(sl_good["plan"])["warnings"] == 0
    assert snaplook_check(sl_bad["plan"])["errors"] == 4
    assert snaplook_check(sl_warn["plan"])["ok"]
    sl_rendered = sl_good["plan"]["rendered"]
    assert sl_rendered["stats"]["looks"] == 3
    assert sl_rendered["stats"]["final_looked"] is True
    assert sl_rendered["stats"]["mean_change_coverage"] == 1.0
    assert sl_rendered["stats"]["uncovered_change_steps"] == []
    sl_reports = {
        "good": snaplook_report(sl_good["plan"]),
        "bad": snaplook_report(sl_bad["plan"]),
        "warn": snaplook_report(sl_warn["plan"]),
    }
    sl_report_path = os.path.join(
        OUT_DIR, "film_snaplook_report.json")
    with open(sl_report_path, "w", encoding="utf-8") as fh:
        json.dump(sl_reports, fh, indent=2,
                  ensure_ascii=False)
    print("snaplook report:", sl_report_path)
    sl_looks_path = os.path.join(
        OUT_DIR, "film_snaplook_looks.json")
    with open(sl_looks_path, "w", encoding="utf-8") as fh:
        json.dump(sl_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("snaplook looks:", sl_looks_path)
    sl_svg_path = os.path.join(
        OUT_DIR, "film_snaplook_dawn.svg")
    with open(sl_svg_path, "w", encoding="utf-8") as fh:
        fh.write(snaplook_svg_text(
            _paintback_canvas(), _paintback_steps(),
            _snaplook_looks_demo()))
    print("snaplook svg:", sl_svg_path)
    sl_sheet_img = _draw_snaplook_sheet(sl_good)
    sl_sheet_path = os.path.join(
        OUT_DIR, "film_snaplook_sheet.png")
    sl_sheet_img.save(sl_sheet_path)
    print("snaplook sheet:", sl_sheet_path)
    # 116. Diagram read-back gate: human edits seen.
    rb_good = good_readback()
    rb_bad = bad_readback()
    rb_warn = warn_readback()
    for label, bundle in (("good", rb_good),
                          ("bad", rb_bad),
                          ("warn", rb_warn)):
        print("readback", label,
              readback_text(bundle["plan"]).splitlines()[0])
    assert readback_check(rb_good["plan"])["ok"]
    assert readback_check(rb_good["plan"])["warnings"] == 0
    assert readback_check(rb_bad["plan"])["errors"] == 2
    assert readback_check(rb_warn["plan"])["ok"]
    rb_rendered = rb_good["plan"]["rendered"]
    assert rb_rendered["stats"]["change_count"] == 3
    assert rb_rendered["stats"]["is_latest"] is True
    assert rb_rendered["diff"]["nodes_added"] == ["publish"]
    rb_reports = {
        "good": readback_report(rb_good["plan"]),
        "bad": readback_report(rb_bad["plan"]),
        "warn": readback_report(rb_warn["plan"]),
    }
    rb_report_path = os.path.join(
        OUT_DIR, "film_readback_report.json")
    with open(rb_report_path, "w", encoding="utf-8") as fh:
        json.dump(rb_reports, fh, indent=2,
                  ensure_ascii=False)
    print("readback report:", rb_report_path)
    rb_diff_path = os.path.join(
        OUT_DIR, "film_readback_diff.json")
    with open(rb_diff_path, "w", encoding="utf-8") as fh:
        json.dump(rb_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("readback diff:", rb_diff_path)
    rb_svg_path = os.path.join(
        OUT_DIR, "film_readback_diagram.svg")
    with open(rb_svg_path, "w", encoding="utf-8") as fh:
        fh.write(readback_svg_text(
            _readback_versions_demo()))
    print("readback svg:", rb_svg_path)
    rb_sheet_img = _draw_readback_sheet(rb_good)
    rb_sheet_path = os.path.join(
        OUT_DIR, "film_readback_sheet.png")
    rb_sheet_img.save(rb_sheet_path)
    print("readback sheet:", rb_sheet_path)
    # 117. Grid-overlay inspection gate: cells read off.
    gi_good = good_gridinspect()
    gi_bad = bad_gridinspect()
    gi_warn = warn_gridinspect()
    for label, bundle in (("good", gi_good),
                          ("bad", gi_bad),
                          ("warn", gi_warn)):
        print("gridinspect", label,
              gridinspect_text(bundle["plan"]).splitlines()[0])
    assert gridinspect_check(gi_good["plan"])["ok"]
    assert gridinspect_check(gi_good["plan"])["warnings"] == 0
    assert gridinspect_check(gi_bad["plan"])["errors"] == 2
    assert gridinspect_check(gi_warn["plan"])["ok"]
    gi_rendered = gi_good["plan"]["rendered"]
    assert gi_rendered["stats"]["patches_applied"] == 1
    assert gi_rendered["stats"]["off_grid"] == []
    assert gi_rendered["elements"][0]["cell_from"] == "D2"
    gi_reports = {
        "good": gridinspect_report(gi_good["plan"]),
        "bad": gridinspect_report(gi_bad["plan"]),
        "warn": gridinspect_report(gi_warn["plan"]),
    }
    gi_report_path = os.path.join(
        OUT_DIR, "film_gridinspect_report.json")
    with open(gi_report_path, "w", encoding="utf-8") as fh:
        json.dump(gi_reports, fh, indent=2,
                  ensure_ascii=False)
    print("gridinspect report:", gi_report_path)
    gi_grid_path = os.path.join(
        OUT_DIR, "film_gridinspect_grid.json")
    with open(gi_grid_path, "w", encoding="utf-8") as fh:
        json.dump(gi_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("gridinspect grid:", gi_grid_path)
    gi_svg_path = os.path.join(
        OUT_DIR, "film_gridinspect_dawn.svg")
    with open(gi_svg_path, "w", encoding="utf-8") as fh:
        fh.write(gridinspect_svg_text(
            _gridinspect_canvas_demo(),
            _gridinspect_elements_demo(), 40, 4,
            _gridinspect_patches_demo()))
    print("gridinspect svg:", gi_svg_path)
    gi_sheet_img = _draw_gridinspect_sheet(gi_good)
    gi_sheet_path = os.path.join(
        OUT_DIR, "film_gridinspect_sheet.png")
    gi_sheet_img.save(gi_sheet_path)
    print("gridinspect sheet:", gi_sheet_path)
    # 118. Workflow describe-logic gate: numbered flow.
    fd_good = good_flowdesc()
    fd_bad = bad_flowdesc()
    fd_warn = warn_flowdesc()
    for label, bundle in (("good", fd_good),
                          ("bad", fd_bad),
                          ("warn", fd_warn)):
        print("flowdesc", label,
              flowdesc_text(bundle["plan"]).splitlines()[0])
    assert flowdesc_check(fd_good["plan"])["ok"]
    assert flowdesc_check(fd_good["plan"])["warnings"] == 0
    assert flowdesc_check(fd_bad["plan"])["errors"] == 2
    assert flowdesc_check(fd_warn["plan"])["ok"]
    fd_rendered = fd_good["plan"]["rendered"]
    assert fd_rendered["stats"]["numbered"] == 6
    assert fd_rendered["stats"]["longest_path"] == [
        "brief", "shots", "ok", "render", "publish"]
    print(fd_rendered["flow_text"])
    fd_reports = {
        "good": flowdesc_report(fd_good["plan"]),
        "bad": flowdesc_report(fd_bad["plan"]),
        "warn": flowdesc_report(fd_warn["plan"]),
    }
    fd_report_path = os.path.join(
        OUT_DIR, "film_flowdesc_report.json")
    with open(fd_report_path, "w", encoding="utf-8") as fh:
        json.dump(fd_reports, fh, indent=2,
                  ensure_ascii=False)
    print("flowdesc report:", fd_report_path)
    fd_flow_path = os.path.join(
        OUT_DIR, "film_flowdesc_flow.json")
    with open(fd_flow_path, "w", encoding="utf-8") as fh:
        json.dump(fd_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("flowdesc flow:", fd_flow_path)
    fd_svg_path = os.path.join(
        OUT_DIR, "film_flowdesc_dawn.svg")
    with open(fd_svg_path, "w", encoding="utf-8") as fh:
        fh.write(flowdesc_svg_text(
            _flowdesc_nodes_demo(),
            _flowdesc_edges_demo()))
    print("flowdesc svg:", fd_svg_path)
    fd_sheet_img = _draw_flowdesc_sheet(fd_good)
    fd_sheet_path = os.path.join(
        OUT_DIR, "film_flowdesc_sheet.png")
    fd_sheet_img.save(fd_sheet_path)
    print("flowdesc sheet:", fd_sheet_path)
    # 119. Audit run 78: 75 templated gate *_text bodies
    # collapsed into _gate_text; prove one implementation,
    # zero dead/duplicates, and real texts still exact.
    _gt_src = open(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "film_check.py"), encoding="utf-8").read()
    _gt_audit = dead_code_audit(_gt_src, module="film_check")
    assert _gt_src.count("return _gate_text(") == 76
    assert _gt_src.count('result[kind + "_ready"]') == 1
    assert _gt_audit["dead_count"] == 0
    assert _gt_audit["duplicate_count"] == 0
    assert flowdesc_text(fd_good["plan"]) == (
        "flowdesc: 0 error(s), 0 warning(s), "
        "flowdesc_ready=True \u2014 SHIPS")
    gt_audit_path = os.path.join(
        OUT_DIR, "film_gate_text_audit_report.json")
    with open(gt_audit_path, "w", encoding="utf-8") as fh:
        json.dump({
            "delegates": 76,
            "text_implementations": 1,
            "lines_before": 53570,
            "lines_after": _gt_src.count("\n"),
            "dead_count": _gt_audit["dead_count"],
            "duplicate_count": _gt_audit["duplicate_count"],
            "top_level_defs": _gt_audit["top_level_defs"],
            "flowdesc_text": flowdesc_text(fd_good["plan"]),
            "flowdesc_bad_text": flowdesc_text(fd_bad["plan"]),
        }, fh, indent=2, ensure_ascii=False)
    print("gate text audit:", gt_audit_path)
    # 120. Coordinate-grid grounding gate: picks judged.
    cg_good = good_coordgrid()
    cg_bad = bad_coordgrid()
    cg_warn = warn_coordgrid()
    for label, bundle in (("good", cg_good),
                          ("bad", cg_bad),
                          ("warn", cg_warn)):
        print("coordgrid", label,
              coordgrid_text(bundle["plan"]).splitlines()[0])
    assert coordgrid_check(cg_good["plan"])["ok"]
    assert coordgrid_check(cg_good["plan"])["warnings"] == 0
    assert coordgrid_check(cg_bad["plan"])["errors"] == 2
    assert coordgrid_check(cg_warn["plan"])["ok"]
    cg_rendered = cg_good["plan"]["rendered"]
    assert cg_rendered["stats"]["hits"] == 3
    assert cg_rendered["stats"]["accuracy"] == 1.0
    assert [t["centre_cell"]
            for t in cg_rendered["targets"]] == [
                "D1", "C4", "I7"]
    cg_reports = {
        "good": coordgrid_report(cg_good["plan"]),
        "bad": coordgrid_report(cg_bad["plan"]),
        "warn": coordgrid_report(cg_warn["plan"]),
    }
    cg_report_path = os.path.join(
        OUT_DIR, "film_coordgrid_report.json")
    with open(cg_report_path, "w", encoding="utf-8") as fh:
        json.dump(cg_reports, fh, indent=2,
                  ensure_ascii=False)
    print("coordgrid report:", cg_report_path)
    cg_grid_path = os.path.join(
        OUT_DIR, "film_coordgrid_grid.json")
    with open(cg_grid_path, "w", encoding="utf-8") as fh:
        json.dump(cg_rendered, fh, ensure_ascii=False,
                  separators=(",", ":"))
    print("coordgrid grid:", cg_grid_path)
    cg_svg_path = os.path.join(
        OUT_DIR, "film_coordgrid_dawn.svg")
    with open(cg_svg_path, "w", encoding="utf-8") as fh:
        fh.write(coordgrid_svg_text(
            _coordgrid_viewport_demo(),
            _coordgrid_targets_demo(),
            _coordgrid_picks_demo(), 10, 8))
    print("coordgrid svg:", cg_svg_path)
    cg_sheet_img = _draw_coordgrid_sheet(cg_good)
    cg_sheet_path = os.path.join(
        OUT_DIR, "film_coordgrid_sheet.png")
    cg_sheet_img.save(cg_sheet_path)
    print("coordgrid sheet:", cg_sheet_path)
    align_reports = {
        "good": lyric_align_report(align_good["plan"]),
        "bad": lyric_align_report(align_bad["plan"]),
    }
    lyric_align_report_path = os.path.join(
        OUT_DIR, "lyric_align_report.json")
    with open(lyric_align_report_path, "w",
              encoding="utf-8") as fh:
        json.dump(align_reports, fh, indent=2, ensure_ascii=False)
    print("lyric align report:", lyric_align_report_path)
    align_sheet = _draw_lyric_align_sheet(align_good, align_bad)
    lyric_align_sheet_path = os.path.join(
        OUT_DIR, "lyric_align_sheet.png")
    align_sheet.save(lyric_align_sheet_path)
    for path in (report_path, sheet_path, clip_path, rubric_report_path,
                 rubric_sheet_path, review_report_path, review_md_path,
                 review_sheet_path, layout_report_path, layout_sheet_path,
                 replay_report_path, replay_sheet_path,
                 remake_report_path, remake_sheet_path,
                 beats_report_path, beats_sheet_path,
                 critic_report_path, critic_sheet_path,
                 oracle_report_path, oracle_sheet_path,
                 kinetic_report_path, kinetic_sheet_path,
                 arabic_report_path, arabic_sheet_path,
                 lrc_report_path, lrc_sheet_path,
                 paint_report_path, paint_sheet_path,
                 shaping_report_path, shaping_sheet_path,
                 contract_report_path, contract_sheet_path,
                 detail_report_path, detail_sheet_path,
                 gait_report_path, gait_sheet_path,
                 sound_report_path, sound_sheet_path,
                 budget_report_path, budget_sheet_path,
                 arabic_kinetic_report_path,
                 arabic_kinetic_sheet_path,
                 rtl_caption_report_path,
                 rtl_caption_sheet_path,
                 tashkeel_report_path,
                 tashkeel_sheet_path,
                 checkin_report_path,
                 checkin_sheet_path,
                 lyric_align_report_path,
                 lyric_align_sheet_path,
                 motion_principles_report_path,
                 motion_principles_sheet_path,
                 six_beat_report_path,
                 six_beat_sheet_path,
                 cross_report_path,
                 cross_sheet_path,
                 cam_report_path,
                 cam_sheet_path,
                 truth_report_path,
                 truth_sheet_path,
                 story_report_path,
                 story_sheet_path,
                 gate_report_path,
                 gate_sheet_path,
                 motif_report_path,
                 motif_sheet_path,
                 ship_report_path,
                 ship_sheet_path,
                 export_report_path,
                 export_sheet_path,
                 two_view_report_path,
                 two_view_sheet_path,
                 style_kit_report_path,
                 style_kit_sheet_path,
                 determinism_report_path,
                 determinism_sheet_path,
                 segment_sync_report_path,
                 segment_sync_sheet_path,
                 two_gate_report_path,
                 two_gate_sheet_path,
                 seek_t_report_path,
                 seek_t_sheet_path,
                 timing_report_path,
                 timing_sheet_path,
                 sync_report_path,
                 sync_sheet_path,
                 expr_report_path,
                 expr_sheet_path,
                 pack_report_path,
                 pack_sheet_path,
                 vise_report_path,
                 vise_sheet_path,
                 bible_report_path,
                 bible_sheet_path,
                 health_report_path,
                 health_sheet_path,
                 wa_report_path,
                 wa_sheet_path,
                 ln_report_path,
                 ln_sheet_path,
                 tu_report_path,
                 tu_sheet_path,
                 pal_report_path,
                 pal_sheet_path,
                 sti_report_path,
                 sti_sheet_path,
                 svg_report_path,
                 svg_sheet_path,
                 atlas_report_path,
                 atlas_sheet_path,
                 arap_report_path,
                 arap_sheet_path,
                 morph_report_path,
                 morph_sheet_path,
                 ss_report_path,
                 ss_sheet_path,
                 sm_report_path,
                 sm_sheet_path,
                 fq_report_path,
                 fq_sheet_path,
                 cq_report_path,
                 cq_sheet_path,
                 as_report_path,
                 as_sheet_path,
                 gl_report_path,
                 gl_sheet_path,
                 gl_cube_path,
                 ag_report_path,
                 ag_sheet_path,
                 wc_report_path,
                 wc_vtt_path,
                 wc_sheet_path,
                 rw_report_path,
                 rw_manifest_path,
                 rw_sheet_path,
                 vad_report_path,
                 vad_segments_path,
                 vad_sheet_path,
                 la_report_path,
                 la_timings_path,
                 la_vtt_path,
                 la_sheet_path,
                 tp_report_path,
                 tp_layout_path,
                 tp_sheet_path,
                 kt_report_path,
                 kt_frames_path,
                 kt_sheet_path,
                 af_report_path,
                 af_sheet_path,
                 pf_report_path,
                 pf_hatch_path,
                 pf_sheet_path,
                 fs_report_path,
                 fs_runs_path,
                 fs_sheet_path,
                 ph_report_path,
                 ph_track_path,
                 ph_sheet_path,
                 ht_report_path,
                 ht_doc_path,
                 ht_sheet_path,
                 cs_report_path,
                 cs_spans_path,
                 cs_sheet_path,
                 nt_report_path,
                 nt_conv_path,
                 nt_sheet_path,
                 cg_report_path,
                 cg_cues_path,
                 cg_sheet_path,
                 dg_report_path,
                 dg_output_path,
                 dg_sheet_path,
                 av_report_path,
                 av_pairs_path,
                 av_sheet_path,
                 fk_report_path,
                 fk_index_path,
                 fk_sheet_path,
                 so_report_path,
                 so_cases_path,
                 so_sheet_path,
                 dd_report_path,
                 dd_proof_path,
                 dd_sheet_path,
                 rt_report_path,
                 rt_splice_path,
                 rt_wav_path,
                 rt_sheet_path,
                 gm_report_path,
                 gm_frames_path,
                 gm_sheet_path,
                 si_report_path,
                 si_ir_path,
                 si_svg_path,
                 si_sheet_path,
                 kl_report_path,
                 kl_library_path,
                 kl_sheet_path,
                 fa_report_path,
                 fa_alignment_path,
                 fa_vtt_path,
                 fa_sheet_path,
                 dj_report_path,
                 dj_route_path,
                 dj_vtt_path,
                 dj_sheet_path,
                 sn_report_path,
                 sn_trim_path,
                 sn_vtt_path,
                 sn_sheet_path,
                 pg_report_path,
                 pg_sprite_path,
                 pg_text_path,
                 pg_sheet_path,
                 ja_report_path,
                 ja_transcript_path,
                 ja_sheet_path,
                 co_report_path,
                 co_transcript_path,
                 co_vtt_path,
                 co_sheet_path,
                 dc_report_path,
                 dc_audit_path,
                 dc_sheet_path,
                 tv_report_path,
                 tv_request_path,
                 tv_sheet_path,
                 mt_report_path,
                 mt_decode_path,
                 mt_sheet_path,
                 ew_report_path,
                 ew_transcript_path,
                 ew_vtt_path,
                 ew_sheet_path,
                 bs_report_path,
                 bs_journal_path,
                 bs_svg_path,
                 bs_sheet_path,
                 sc_report_path,
                 sc_placements_path,
                 sc_svg_path,
                 sc_sheet_path,
                 gr_audit_path,
                 gt_audit_path,
                 pt_report_path,
                 pt_frames_path,
                 pt_svg_path,
                 pt_sheet_path):
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        print(f"{os.path.basename(path)} sha256 {digest[:16]} "
              f"({os.path.getsize(path)} bytes)")
    print("cinema demo ok")


if __name__ == "__main__":
    main()
