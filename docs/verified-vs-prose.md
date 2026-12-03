# Living Pen verified versus prose-only (adopted 2026-12-02)

## Verified in code

- Stage 1 qalam to PNG: Catmull-Rom centreline, nib law, minimum-jerk smoothing, SHA-256 determinism. The real-nib photo comparison was not tested.
- Five-pass brush painting with exact replay from saved ordered marks.
- Magic Ink seven-clip motion plans as JSON, with two-bone IK and critically damped springs. 840 pose frames claimed tested in docs, not re-run here.
- Scene render to PNG and MP4 through ffmpeg, with ffprobe frame-count checks.
- Video repaint in code with cv2, numba and ffmpeg.
- Science library: curves, integrators, Verlet rope and cloth, IK, gait, rain, optics, randomness, ink fluid, 3D space. Each module carries a selftest function. 39 lessons in LESSONS.json.
- Numerics: 30 functions plus selftest, covering Hermite, Chebyshev, Newton, CG, heat, Poisson, FEM, PSOR, Gauss-Legendre, Nystrom and spherical harmonics.
- Book school: 198 lessons, 30 exercises and a local learning journal in code as data plus generators.
- Disney 12 principles in code as closed-form motion calibrations, not as animation.
- Anatomy and figure in code as parametric rules and rigs, schematic and not fitted or validated.
- Language workers as narrow fixed-geometry executors with oracle validation.
- No network, credential or exfiltration code in the 91 Python files scanned. No requests, urllib or socket imports in Living Pen code.

## Partial

- Arabic typesetting (`living_pen/calligraphy.py`, 2026-12-03): real Naskh font through PIL + libraqm (fallback `arabic_shape`), kashida at allowed joins, right-to-left word sprites revealed on onsets, stacked rows. Tested in `test_living_pen_song`. Not hand calligraphy.
- Lyric timing (`living_pen/audio_sync.py`, 2026-12-03): caption windows and per-row on/full/out/off from the reel's white caption pixels; optional faster-whisper word onsets, else letter-count spread. Tested on synthetic video; the words themselves are read by a person or a vision model from the crops.
- Camera measure (`living_pen/motion_measure.py`, 2026-12-03): ECC affine pan/zoom per second and a still-photo verdict. Tested on synthetic pan (12.0 px/s exact) and on a real reel (4.98 px/s, residual 1.2/255).
- Song engine (`living_pen/song/`): `remake.py` tested; `make.sh` + `web/main.js` + `render.mjs` copied from delivered work and not run in CI; `gen.py` paid, CI runs `--dry-run` only. Cast registry `living_pen/cast/` holds prompt words and lessons, no face images or private links.

- Mixed-media presets: six approximate presets in global_media.py. Not calibrated material simulations.
- Paper and wet media (`paper.py`, `media.py`, 2026-12-03): procedural sheet (height, absorbency, fibres), wet-area diffusion, capillary creep, rim-weighted evaporation (edge darkening), granulation into valleys, Kubelka-Munk layer optics in 3 bands. Mass conserved. Tested in `test_living_pen_media`.
- Inverse painting (`inverse.py`, 2026-12-03): greedy coarse-to-fine straight strokes after Hertzmann 1998, exact replay. Tested.
- Stroke plan (`plan.py`, 2026-12-03): kind order, nearest-neighbour pen travel, RTL writing order, timeline. Tested.
- Mesh animation: `attached_motion.py` bilinear cage, and `animate.py` (2026-12-03): triangle mesh, 2D ARAP local-global with cotangent weights, per-triangle affine warp, flicker metric, Farneback flow (cv2). Tested.
- Five books: lesson cards with page references, not ingested book text. Rights review required before redistributing or claiming the books were ingested.

## Prose-only

- Hand calligraphy in Arabic scripts with Ibn Muqla dot proportions. `calligraphy.py` (2026-12-03) is typesetting only: font shaping, kashida, word-by-word layout. Only a six-stroke sample_salam.json exists for drawn strokes.
- Ink physics beyond media.py: shallow-water velocity solver, back-runs and blooms, Kubelka-Munk with 16 plus bands, Cosserat bristles.
- Differentiable rasterisation and gradient-based stroke optimisation (inverse.py is greedy only).
- Igarashi two-step ARAP, automatic skinning from a skeleton, temporal coherence of re-drawn lines.
- Teacher, student and examiner multi-agent system. Checklists and deterministic roles only.
- Continuous and autonomous learning and model training. Explicitly not in code.
- magic_pen as an engine. One SKILL.md file only, a production workflow.
- The 107 language academy as 107 working languages. Five lessons exist, 102 entries are proposed exercises.
- Full V74 stages 2 to 8, the V78 fusion release and a main release. Blocked by a failed regression and a Stroke type incompatibility, with exact-head CI and owner sample review pending.
