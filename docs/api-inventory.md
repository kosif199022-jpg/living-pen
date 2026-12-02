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
