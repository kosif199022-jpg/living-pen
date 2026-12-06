# Living Pen API inventory (adopted 2026-12-02)

Source: kosif199022-jpg/golden-dragon-alloy-private, branch main, path red-rose/living_pen.
Code home: `../red-rose/code/red-rose/living_pen` (fetched tree, 178 files recursively including five_books, science, workers and runtime_profiles).
No standalone main or console script for Living Pen itself. It registers a `pen` tree into the parent `rose.py` through `living_pen/__init__.py` and `living_pen/cli.py`. Only four files carry `if __name__ == "__main__"`: `five_books/upgrade_cli.py`, `language_lab.py`, `disney_study.py`, `science/demo_paris_rain.py`.
Core runtime needs stdlib plus NumPy plus Pillow only. Optional: cv2, cairosvg, numba, bpy and mathutils (Blender only), lupa.lua54 (Lua path only), ffmpeg for MP4.

## Core pen (Stage 1)

- `strokes.py`: Stroke, StrokeSample, Catmull-Rom centreline, minimum-jerk smoothing.
- `tools.py`: Qalam ideal reed nib. No fluid or paper simulation.
- `render.py`: render_strokes, render_spec, png_bytes. CPU swept-nib rasteriser, deterministic PNG.
- `description_plan.py`: compile_plan. Compiles teacher JSON to qalam strokes. No prose parsing.
- `cli.py` and `__init__.py`: register the pen tree, shared PNG handler, requires --approve-write, new .png only, returns ok, output, width, height, sha256.
- `stage_primitives.py`: primitives only. Not a fluid simulation or character rig.

## Scene and story

- `scene.py`: LivingPen, export_video (ffmpeg, ffprobe frame-count check).
- `unified_scene.py`: LivingPenScene, load, export.
- `story_painter.py`, `story_workflow.py`, `story_commands.py`: primary five-pass painting method, digest-checked exact replay, build_plan, validate, render_plan.
- `character_sheet.py`: likeness by Delta E. Cannot prove the same character to the millimetre.
- `form_painter.py`: FormCanvas volumetric shading.
- `toon_ink.py`: inked cartoon lines.
- `global_media.py`: render_media, pigment_field. Six approximate media presets.
- `reference_school.py`: palette and ratio only.
- `reference_reconstruction_v3.py`: needs cv2 and cairosvg.
- `fusion_runtime.py`: fusion runtime.
- `video_repaint.py`: VideoPainter, cv2, numba, ffmpeg. Reference-driven repaint.

## Motion and Magic Ink

- `magic_ink.py`: motion_plan, pose, two_bone, spring. Seven clips: idle, sway, side-step, arm-flow, stretch, squat, side-bend. Explicit XYZ joints, ground-contact flags, lean, cloth and braid secondary offsets, two-bone IK preserving lengths, critically damped spring. Output is a JSON pose plan, not a video.
- `animation_academy.py`: squash, arc, acting, support, head landmarks, tone.
- `attached_motion.py`: bilinear-cage prototype of Stage 6 mesh animation.
- `five_books/motion_bridge.py` and `five_books/enhanced_magic_ink.py`: Magic Ink v2 bridges.

## Disney, figure and anatomy

- `disney_study.py`: 12 lessons, each a closed-form motion(name, p, t) plus error(name, p) calibration. Not a renderer.
- `disney_acting.py`: look (gaze under blink), attitude (concern, resolve, relief), beat_frames, retarget (bone preserving), stage (framing).
- `figure_school.py`: six stages across three topics. `figure_canon.py`: proportion, balance, line-of-action rules.
- `science/gait.py`: WalkCycle, stance about 60 percent, swing about 40 percent. `science/ik.py`: two-bone plus FABRIK.
- `book_algorithms.py`: two-bone IK, centre-of-mass, balance, line-of-action.
- `five_books/life_anatomy_school.py`: Bammes canons, contrapposto rig, locomotion.
- `five_books/manga_planning_school.py`: circle-and-X head, figure rig, fabric, cel shade.

## Book school

- `book_school.py`: 198 LESSONS, 10 BOOKS, 18 KITS, 13 TRACKS. Functions: syllabus, lessons_for, lesson_card, validate_lessons.
- `book_exercises.py`: NATIVE 26 plus ALGO_EXERCISES 4, 30 through all_exercises and exercise.
- `book_deep.py`: lip-sync, stagger, growth, contact shadows, eye pair.
- `book_media.py`: VerletChain, Kubelka-Munk media, mannequin SDF.
- `book_algorithms.py`: see above.
- `continuous_learning.py`: brief, record, status, next_lessons. Local journal only.
- `learning_units.py` and `learning_library.py`: lesson cards. Evidence candidates, never commands.
- `five_books/shading_media_school.py`: Lee Hammond five-element shading.
- `five_books/cartoon_cinematography_school.py`: CameraDirector, gag storyboard.
- `five_books/daily_practice_curriculum.py`: Scobie 365-day curriculum, CurriculumTracker.
- `five_books/master_pipeline.py`: FiveBooksMasterPipeline.
- `five_books/core_compat.py`, `five_books/native_bridge.py`, `five_books/registry_bridge.py` (dispatch uses strict routes, no arbitrary CLI execution), `five_books/motion_bridge.py`.
- `five_books/upgrade_cli.py`: build_standalone_parser, living-pen-v75 console script.

## Science and numerics

- `science/curves.py`: Bezier and NURBS. `science/integrators.py`: Euler, symplectic, Verlet, RK4.
- `science/verlet_rope.py`: Strand, Cloth. `science/ik.py`: see above. `science/gait.py`: see above.
- `science/rain.py`: RainField, Gunn-Kinzer, Marshall-Palmer. `science/optics.py`: Fresnel, GGX, wet street, Beer-Lambert.
- `science/randomness.py`: Perlin, Poisson-disk. `science/ink_fluid.py`: InkTank, Stam Stable Fluids.
- `science/space3d.py`: quaternions, slerp, look-at. `science/LESSONS.json`: 39 lessons.
- `science/demo_paris_rain.py`: Paris rain proof scene.
- `numerics.py`: 434 lines, 30 functions. Hermite and Chebyshev, Dykstra, Haar, Newton and CG, heat, Poisson, FEM, PSOR, Gauss-Legendre, Nystrom, spherical harmonics, plus selftest.
- Every science module carries a selftest function.

## Languages and workers

- `language_lab.py`: LESSONS with five real lessons. cast (JavaScript and node, sine follow-through), blink (Ruby, Gaussian blink), gust (Go, wind), splash (Java, parabola), camera (Python, Gaussian emphasis). Each is one 1D animation channel.
- `language_curriculum_107.json`: schema living-pen.language-curriculum.v1, exactly 107 entries, 5 implemented_lesson, 102 proposed_exercise.
- `language_workers.py`: Ruby and JavaScript rosette. `global_drawing.py`: Wenyan, Lua, HSP, Paper.js, one fixed 17-point curve each.
- `nadesiko_worker.py`: Nadesiko spiral. `compiled_curve.py`: C, C++, WASM Bezier. `go_physics.py`: Go worker, 120 samples at 24 Hz, 48 particle slots, Python oracle at 1e-9. `tonyu_motion_probe.py`: experimental.
- `bootstrap.py`, `device_preflight.py`, `workforce_catalog.py`, `workforce_director.py`: setup and workforce direction.
- `workers/dragon_blender.py`: Blender and bpy, only through the workforce director. `workers/physics.go`: fixed Go worker, stdlib only. `workers/spiral.nako3`: Nadesiko spiral, 237 bytes.
- `academy.py`: eye lesson 01. `academy_coordinator.py`: deterministic roles, not independent LLM agents.
- `description_training.py`: no model training. `vector_preview.py`: no SVG parsing.

## Schools

- `construction_school.py`, `centerline_school.py` (thinning to strokes), `trace_school.py` (OpenCV contours), `training_school.py`, `cartoon_school.py`, `cartoon_devices.py`, `japanese_school.py`, `japanese_art.py`, `motion_school.py`, `delta_school.py`, `optics_school.py`, `science_school.py`, `reference_school.py`, `student_commands.py`.

## New engine modules (2026-12-04 — in this skill's `code/engine/` and on main's `engine/`)

- **Local film pipeline:** `film_pipeline.py` (9 stages: storyboard → animatic → animation → camera → lighting → rendering → compositing → sound → grade → export, 9:16 + 16:9), `film_character.py` (two-character rigs), `film_camera.py` (moves, framing), `film_lighting.py` (three-point + practicals), `film_composite.py` (layers, grade), `film_audio.py` (beat/onset sync, lyric timing), `film_export.py` (ffmpeg encode, contact-sheet QA). `film_check.py`: oxframe-check-style QA, 7 rules (out_of_frame, safe_area, text_overflow, low_contrast WCAG 4.5:1, too_fast, dead_time, nondeterministic). Tests: 84/84 across 8 `test_film_*.py` files. Later additions (2026-12-05/06, local): `motion_tracks.spring_track/step_time_to/EASING_PRESETS/preset_ease/scene_envelope/series_layout/frame_interpolate` (34/34), `film_audio.subdivision_grid/snap_to_subdivision` (26/26), `film_check` seek gates G1/G2/G3 + `detect_pops` + `loop_seam` + `beat_frame_plan` + `flash_audit` + `karaoke_cues/karaoke_active` + `rerender_plan` + `shutter_subframe_plan` + `cue_mark_audit` (67/67); `colour.day_night_palette` (3/3), `perspective.nested_radius/dimension_sheet_check` (3/3), `pixel_fx.visual_hull_slices/stack_render_plan/idle_loop_plan/walk_slip_check/loop_pick/sprite_drift_check/atlas_layout/atlas_manifest_check/pixel_grid_lint/essence_plan/compile_text_sprite/sprite_variant/silhouette_edge_check/smooth_mask/onion_skin_plan/frame_tag_check/direction_from_vector/directional_clip_plan/strip_split_plan/anchor_align_plan/glyph_flipbook_plan/foot_travel_check` (33/33), `motion_tracks.clip_validate/clip_inspect/tween_plan/shape_hint_check/retarget_pose/actor_crossfade_plan/anim_group_plan/anim_group_phase/scene_layer_plan/scene_layer_draws` (49/49), `painting.draw_on_stage_plan/composition_check` (3/3), `deterministic.keyed_random/determinism_plan` (3/3). `film_character.shot_cache_plan/silhouette_iou/avatar_part_plan/avatar_idle_pose/face_anchor_check/timeline_motion_value/coordinate_accuracy_check/pose_review_plan/illustration_layer_plan/avatar_output_plan/state_machine_plan/blend1d_weights/duplicate_frame_plan/history_stack_plan/layer_timeline_plan/layer_state_at/solo_visibility_plan/editable_scene_plan/inbetween_plan/shared_timeline_plan` (40/40), `lip_sync.energy_tier/mouth_shape_for/mouth_crossfade_plan` (3/3), `film_character.symbol_swap_plan/nine_slice_plan` (43/43), `motion_tracks.parallax_loop_check/cel_loop_plan` (52/52), `film_pipeline.shot_take_plan/edit_decision_plan/storyboard_canvas_plan/previs_capture_plan` (37/37), `film_camera.camera_solve_plan/control_bundle_plan` (24/24).
- **Film looks:** `film_styles.py` (ink_wash, watercolor, chalkboard, ukiyoe), `manim_style.py` (Manim-style animated scenes), `pixel_fx.py` (palette quantize + hit-effect GIFs), `studio_pixel.py` (pixel-art studio checks), `shotcraft.py` (shot recipes), `toon_timeline.py` (Xsheet timeline + easing), `blender_bridge.py` (Blender MCP payload builder, from-scratch — GPL source DO-NOT-EMBED), `rapier_physics.py` (planning physics, pure NumPy), `audio_descriptors.py` (SciPy audio descriptors).
- **Director mode:** `pen_director.py` — `direct()` builds an image-generation prompt from taught lesson rules (39 rules), `critique()` checks a result against them and revises the prompt. Stdlib-only, deterministic; 13/13 tests.
- **Beat sync:** `beat_sync.py` — onset-envelope / tempo / beat tracking from the librosa lessons, from-scratch NumPy/SciPy with an optional librosa backend; `segment_story` maps story scenes onto beats (the lyric-video timing hook). Self-test demo: 120 BPM click track, pure + librosa backends.
- **Whiteboard doodle:** `whiteboard_doodle.py` — whiteboard-animation-prompt skill engine adapter: 9 doodle kinds (lightbulb, arrow, stick figure, bar chart, check mark, heart, scale, ladder, mind map) as deterministic seeded stroke polylines, rasterized on a white board with PIL; black + at most 2 accent colours per scene, 30–40% whitespace rule with an ink-coverage report. NumPy + Pillow only, no engine imports. Self-test 14/14 (determinism + ink coverage per region + accent pixels), verified 2026-12-05 04:18.
- **Creative tool adapters (package modules, `living_pen/creative_*.py` — NOT in this skill's flat `code/engine/`, relative package imports):** `creative_audio.py` (bounded local music analysis + beat markers), `creative_blender.py` (editable Blender/MCP handoff, never starts a server), `creative_manim.py` (bounded native Manim animation), `creative_pixelfx.py` (opt-in PixelFX), `creative_rapier.py` (React Three Rapier rig on Pen strokes, via `workers/creative-rapier.cjs`), `creative_recipes.py` (offline style/shot/brush bridges, catalogues are data only), `creative_tools.py` (the seven together). Tests: 21 across `test_living_pen_creative_*.py` + `test_creative_rapier.py` — 14 pass, 7 skipped (optional native deps), verified 2026-12-05 01:15 from the build engine.
- **Full build-engine suite (2026-12-05 01:10): 609 tests, 0 errors, 46 skipped** (under `teach/.venv-demos`; cv2 5.1.0.95 installed there; `test_living_pen_v74` 17/17 after the `sample_salam.png` fixture was regenerated and uploaded to main, commit `8f54a85`).
- **Owner-repos integration (17 modules):** `superskills_forge.py`, `omni_council.py`, `atlas_router.py`, `think_framework.py`, `moon_themes.py`, `see_review.py`, `one_motion.py`, `tool_motion_styles.py`, `render_lab.py`, `fastify_motion.py`, `audit_governance.py`, `whatsapp_queue.py` (token-gated queue + kill-switch), `rose_quality.py`, `style_atlas_index.py`, `reel_tools.py`, `toolbox.py`. Each carries a `__main__` demo; all exit 0.
