# Living Pen — public repo state (installed 2026-12-03)

## Repo

- **Repo:** kosif199022-jpg/living-pen, branch `main`, public, licence MIT.
- **Verified state 2026-12-03 ~00:47** (fresh `git clone` + full-tree diff against
  `~/workspace/living-pen-build/`): **189 commits / 831 files at HEAD `25e8323`**
  ("living-pen teaching: montage lessons"). Zero files missing from the remote;
  the only content diffs are blank lines in 7 known files (6 decade files +
  `kosif-montage-motion.md`) — cosmetic.
- **Local trees:** `~/workspace/living-pen-build/` (authoritative local build) and
  `~/workspace/living-pen-verify/` (the fresh clone used for verification).
- **API push stays blocked** (Muse GitHub App installation does not include
  living-pen); the repo was built by browser upload. Do not run more API probes
  unless the owner reports a verified App change.

## What the repo holds

- `engine/` — the Stage 1 deterministic engine (212 files) + 5 ported modules
  (`risk_gate.py`, `cove.py`, `delivery.py`, `anatomy.py`, `deterministic.py`)
  + 6 Mitch Leeuwe modules (`gesture.py`, `squash_stretch.py`, `painting.py`,
  `perspective.py`, `colour.py`, `character_build.py`) + tests.
- `docs/` — the docs snapshot (159 files in batches 01–11).
- `deep/` — the deep analysis (140 files): ~187 skills read deeply, 3 books
  rebuilt from scratch (`deep/books/01-thinking-patterns.md`,
  `02-montage-editing.md`, `03-programming-patterns.md`), `CAPABILITIES_REPORT.md`
  is local-only (not pushed).
- `teach/` — the teaching corpus: **220 lessons / 8,750 rules / 2,242 exercises**
  (wave 8 closed 2026-12-02 23:20, corrected totals), in `teach/scribd/` (135),
  `teach/drawing/` (26), `teach/archive/` (25), `teach/external/` (24),
  `teach/repos/` (16), `teach/novels/` (13), `teach/code/` (7),
  `teach/thinking/` (7), `teach/planning-thinking/` (7), `teach/math-physics/` (5),
  `teach/math/` (4, incl. `axler-notes.md` uploaded by another agent),
  `teach/local/` (3), `teach/montage/` (2), plus top-level track indexes and
  `PROGRESS.md`. Full-read rule: a lesson counts only when its book was read
  in full; partial reads are queued, never counted.

## This skill's copy of the new engine

- `code/engine/` holds the 11 new modules + 2 test files copied from the repo.
- Verified from this folder 2026-12-03: `PYTHONPATH=. python3 -m unittest
  test_mitch_leeuwe test_living_pen_integration` → **74/74 OK**.
- The base V74 engine still runs from `../red-rose/code/red-rose` (see SKILL.md);
  the new modules are standalone additions, not a replacement.
- The skill's `code/engine/` copy is a snapshot: if the repo gains new engine
  modules, copy them here and re-run the tests before claiming the skill has them.

## Honest limits (unchanged)

- Stages 2–7 are spec-only (Arabic calligraphy shaping, ink/paper physics,
  inverse painting, mesh animation, audio sync). Do not claim them as built.
- `test_sample` fails by design (fixture `sample_salam.png` kept out by owner
  decision); the CI badge on the repo reflects that one known failure.
- Style packs must not be republished; the five book schools need a rights
  review before publication; copyleft atlas material stays do-not-embed.

## Development from main — 2026-12-03

- **Upstream state:** main HEAD verified still `5fa3e39` (merged 2026-12-01
  19:50 UTC) — no new commits since the Dec 2–3 adoption/install. Full
  upstream tree fetched via the GitHub connector: **753 files under
  `red-rose/` (138 under `living_pen/`)**, 46 directories — this also closed
  the adoption report's open item: the previously unlisted nested dirs
  (`evals/decoder`, `evals/journey`, `evals/routing`,
  `questions/owner_1400`, `characters/el-ragel-wel-sit`) are now listed.
- **Diff result:** every file present in both local copies was byte-identical
  to upstream (0 SHA differences). The `living_pen/` package was already
  complete locally (138/138 files in the skill; 137/138 in the build — the
  build lacks only `living_pen/sample_salam.png`, the fixture kept out by
  owner decision). The development gap was upstream content the adoption had
  deliberately left out, not new commits.
- **Integrated 2026-12-03 (all fetched files verified byte-identical to
  upstream by blob SHA, installed into both
  `~/workspace/custom-skills/red-rose/code/red-rose/` and
  `~/workspace/living-pen-build/engine/`):**
  - 53 upstream pen test files: `test_pen_*` (35), `test_five_books_*` (5),
    `test_animation_academy`, `test_cartoon_school`, `test_disney_acting`,
    `test_disney_study`, `test_japanese_art`, `test_language_lab`,
    `test_magic_ink`, `test_reference_reconstruction_v3`,
    `test_story_commands`, `test_story_painter`, `test_story_workflow`,
    `test_unified_scene`, `test_video_repaint`.
  - 2 CLI adapters: `rose_pen_math_v75.py` (V75 `pen-math selftest`, 9
    measured numerics guarantees) and `rose_pen_science_v77.py` (V77
    `pen-science selftest|lessons|lesson|find`, 39 lessons). Both were
    already listed in `rose_ext.py` EXT_MODULES, so `pen-math` previously
    crashed with `ModuleNotFoundError` and `pen-science` was unavailable;
    both commands now work.
  - 2 support modules needed by the tests: `rose_run.py` (needed by
    `test_five_books_registry`) and `rose_io.py` (needed by `rose_run`;
    stdlib-only, closes the chain).
  - 7 pen docs: `V74_INTEGRATION_LEDGER.md`, `V74_LIVING_PEN_SPEC.md`,
    `V77_PEN_ACADEMY_GUIDE.md`, `V77_PEN_READING_SYLLABUS.md`,
    `V77_PEN_TEACHER_STUDENT.md`, `V77_PEN_TRAINING_CURRICULUM.md`,
    `V78_GLOBAL_PEN_FUSION.md` — in this skill's `references/pen-docs/`
    and in the build's `docs/pen/`.
- **Test results 2026-12-03 (Python 3.12, NumPy 1.26.4, Pillow 10.2.0):**
  - New pen suite (53 modules, 350 tests): **350 run / 0 errors / 0
    failures / 12 skips, identical in both trees** — re-verified after
    OpenCV was installed (see below). Before the install it was 344 pass /
    6 errors / 12 skips, the 6 errors all `ModuleNotFoundError: cv2`
    (trace/centerline schools import OpenCV). 12 skips: optional
    runtimes/tools missing here by design (Ruby, Go, Nadesiko, Tonyu,
    reference-reconstruction deps ×5, video tools, repaint packages,
    media tools).
  - `test_mitch_leeuwe` + `test_living_pen_integration`: **74/74 OK** in
    both engine folders (unchanged).
  - `test_living_pen_scene` + `test_living_pen_v74`: 19/20 in the skill
    tree (1 known `test_sample` golden-drift failure, unchanged) and 19/20
    in the build tree (1 known `test_sample` error: fixture missing by
    owner decision, unchanged).
  - `rose.py pen-math selftest`: exit 0, `all_ok: true` (both trees).
    `rose.py pen-science selftest`: exit 0, `all_ok: true` (both trees,
    after the patch below); `pen-science lessons` lists 39 lessons.
  - `rose.py capabilities`: 78 total, 13 pen.\*, 12 ready,
    `pen.video_repaint` still not ready — unchanged (its tests skip here
    on missing optional media tools).
- **The one local code patch:** `living_pen/science/optics.py:118` uses
  `np.trapezoid` (NumPy >= 2.0); this machine has NumPy 1.26.4. Both local
  copies carry the same 4-line compat patch (`getattr(np, "trapezoid",
  np.trapz)` — the identical trapezoidal rule), marked in the code. It is
  the ONLY divergence from upstream in either tree (verified by diff
  against the upstream blob; the two trees still share 269 files with zero
  differences). Without it `pen-science selftest` fails; with it the GGX
  projected integral is 1.00000019 and `all_ok` is true.
- **OpenCV — installed 2026-12-03 by owner decision:** `opencv-python-headless`
  4.9.0.80 (pinned — the latest OpenCV needs NumPy ≥ 2.0, this machine has
  Debian's NumPy 1.26.4 which pip cannot replace; installed with
  `--break-system-packages`). `cv2` 4.9.0 imports cleanly; the 6
  trace/centerline tests now pass in both trees. Nothing else needs a
  decision from this item.
- **Still not integrated (deliberate, out of Living Pen scope):** the other
  ~450 upstream files the adoption left out (other `rose_*` extension
  modules, the full upstream test suite, `questions/`, `evals/`,
  `references/OPS_CATALOG.json`, the dua scripts — the dua scripts already
  run from `~/workspace/red-rose-dua/`). The V78 fusion doc is a candidate,
  not built code: PR #78 has a failed regression and incompatible Stroke
  types; do not claim the fused pipeline as working.
